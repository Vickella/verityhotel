import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, flt, today

from verityhotel.accommodation.front_desk import get_front_desk_dashboard
from verityhotel.integrations.veritypos import get_restaurant_order_for_pos, settle_order_via_pos
from verityhotel.restaurant.kds import get_active_kots
from verityhotel.restaurant.menu import calculate_meal_cost
from verityhotel.restaurant.wastage import record_meal_wastage
from verityhotel.verityhotel.tests.test_helpers import ensure_test_master_data


class TestVerityHotelE2E(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.ctx = ensure_test_master_data()

	def test_01_meal_costing_and_product_bundle(self):
		cost = calculate_meal_cost(self.ctx.meal_item, warehouse=self.ctx.kitchen_wh, price_list=self.ctx.price_list)
		self.assertTrue(cost["is_bundle"])
		self.assertAlmostEqual(cost["ingredient_cost"], 2.30, places=2)
		self.assertAlmostEqual(cost["selling_price"], 8.00, places=2)
		self.assertAlmostEqual(cost["gross_profit"], 5.70, places=2)

	def test_02_pos_product_bundle_and_mixed_sale_stock_deduction(self):
		before_chick = flt(frappe.db.get_value("Bin", {"item_code": self.ctx.chicken_ing, "warehouse": self.ctx.kitchen_wh}, "actual_qty"))
		before_soda = flt(frappe.db.get_value("Bin", {"item_code": self.ctx.soda_item, "warehouse": self.ctx.kitchen_wh}, "actual_qty"))

		si = frappe.new_doc("Sales Invoice")
		si.company = self.ctx.company
		si.customer = self.ctx.customer
		si.is_pos = 1
		si.pos_profile = self.ctx.pos_profile
		si.update_stock = 1
		si.set_warehouse = self.ctx.kitchen_wh
		si.posting_date = today()
		si.due_date = today()
		si.append("items", {"item_code": self.ctx.meal_item, "qty": 5, "rate": 8.00, "warehouse": self.ctx.kitchen_wh})
		si.append("items", {"item_code": self.ctx.soda_item, "qty": 2, "rate": 2.50, "warehouse": self.ctx.kitchen_wh})
		si.append("items", {"item_code": self.ctx.laundry_item, "qty": 1, "rate": 10.00, "warehouse": self.ctx.kitchen_wh})
		si.set_missing_values()
		si.calculate_taxes_and_totals()
		si.append("payments", {"mode_of_payment": self.ctx.mop, "amount": flt(si.rounded_total or si.grand_total)})
		si.insert(ignore_permissions=True)
		si.submit()

		after_chick = flt(frappe.db.get_value("Bin", {"item_code": self.ctx.chicken_ing, "warehouse": self.ctx.kitchen_wh}, "actual_qty"))
		after_soda = flt(frappe.db.get_value("Bin", {"item_code": self.ctx.soda_item, "warehouse": self.ctx.kitchen_wh}, "actual_qty"))

		self.assertAlmostEqual(before_chick - after_chick, 1.25, places=3)
		self.assertAlmostEqual(before_soda - after_soda, 2.0, places=3)

		gl_diff = frappe.db.sql(
			"SELECT SUM(debit) - SUM(credit) FROM `tabGL Entry` WHERE voucher_no = %s AND is_cancelled = 0",
			(si.name,),
		)[0][0]
		self.assertAlmostEqual(flt(gl_diff), 0.0, places=2)

	def test_03_accommodation_reservation_folio_deposit_and_checkout(self):
		arr = add_days(today(), 30)
		dep = add_days(today(), 34)  # 4 nights
		room_102 = f"{self.ctx.property_name}-102"

		res = frappe.get_doc(
			{
				"doctype": "Hotel Reservation",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"customer": self.ctx.customer,
				"arrival_date": arr,
				"departure_date": dep,
				"rooms": [{"room_type": "Standard Room", "room": room_102, "rate_per_night": 60.0}],
			}
		).insert(ignore_permissions=True)

		self.assertEqual(res.num_nights, 4)
		self.assertAlmostEqual(res.total_amount, 240.0, places=2)

		# Double-booking same room & dates must fail
		dup = frappe.get_doc(
			{
				"doctype": "Hotel Reservation",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"customer": self.ctx.customer,
				"arrival_date": arr,
				"departure_date": dep,
				"rooms": [{"room_type": "Standard Room", "room": room_102, "rate_per_night": 60.0}],
			}
		)
		with self.assertRaises(frappe.ValidationError):
			dup.insert(ignore_permissions=True)

		# Advance deposit of 120 (50% required by policy)
		res.create_deposit_payment_entry(amount=120.0, mode_of_payment=self.ctx.mop, submit=1)
		res.reload()
		self.assertAlmostEqual(res.deposit_received, 120.0, places=2)
		self.assertAlmostEqual(res.outstanding_balance, 120.0, places=2)

		res.confirm_reservation()
		folio_name = res.check_in_reservation()

		# Charge a restaurant order to the room!
		order = frappe.get_doc(
			{
				"doctype": "Restaurant Order",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"outlet": self.ctx.rest_outlet,
				"order_type": "Room Service",
				"customer": self.ctx.customer,
				"reservation": res.name,
				"room": room_102,
				"items": [{"item_code": self.ctx.meal_item, "qty": 1, "rate": 8.0}],
			}
		).insert(ignore_permissions=True)
		kots = order.send_to_kitchen()
		self.assertEqual(len(kots), 1)
		self.assertEqual(order.send_to_kitchen(), [])
		self.assertTrue(any(k.name == kots[0] for k in get_active_kots(company=self.ctx.company)))

		order.charge_to_room(reservation=res.name)
		self.assertEqual(order.status, "Charged to Room")

		folio = frappe.get_doc("Guest Folio", folio_name)
		self.assertAlmostEqual(folio.total_charges, 248.0, places=2)
		self.assertAlmostEqual(folio.balance, 128.0, places=2)

		res.check_out_reservation(generate_invoice=1, allow_credit_checkout=1)
		res.reload()
		self.assertEqual(res.status, "Checked Out")
		self.assertEqual(frappe.db.get_value("Hotel Room", room_102, "housekeeping_status"), "Dirty")

		inv_name = frappe.db.get_value("Guest Folio Entry", {"parent": folio_name, "invoiced": 1}, "sales_invoice")
		self.assertTrue(inv_name)
		inv = frappe.get_doc("Sales Invoice", inv_name)
		self.assertAlmostEqual(inv.grand_total, 248.0, places=2)

	def test_04_restaurant_order_to_veritypos_and_duplicate_prevention(self):
		order = frappe.get_doc(
			{
				"doctype": "Restaurant Order",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"outlet": self.ctx.rest_outlet,
				"order_type": "Dine-In",
				"customer": self.ctx.customer,
				"items": [{"item_code": self.ctx.soda_item, "qty": 2, "rate": 2.5}],
			}
		).insert(ignore_permissions=True)

		payload = get_restaurant_order_for_pos(order.name)
		self.assertEqual(len(payload["items"]), 1)

		si_name = settle_order_via_pos(order.name, pos_profile=self.ctx.pos_profile)
		order.reload()
		self.assertEqual(order.status, "Paid")
		self.assertEqual(order.sales_invoice, si_name)

		with self.assertRaises(frappe.ValidationError):
			settle_order_via_pos(order.name, pos_profile=self.ctx.pos_profile)

	def test_05_wastage_event_and_night_audit(self):
		se_name = record_meal_wastage(
			company=self.ctx.company,
			warehouse=self.ctx.kitchen_wh,
			item_code=self.ctx.meal_item,
			qty=1,
			reason_type="Spoilage",
		)
		self.assertEqual(frappe.db.get_value("Stock Entry", se_name, "docstatus"), 1)

		if not frappe.db.exists("Event Venue", "VH Grand Ballroom"):
			frappe.get_doc(
				{
					"doctype": "Event Venue",
					"venue_name": "VH Grand Ballroom",
					"company": self.ctx.company,
					"property": self.ctx.property_name,
					"capacity": 200,
					"daily_rate": 200.0,
				}
			).insert(ignore_permissions=True)

		ev_date = add_days(today(), 40)
		ev1 = frappe.get_doc(
			{
				"doctype": "Event Booking",
				"event_name": "Annual Summit",
				"event_type": "Conference",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"customer": self.ctx.customer,
				"venue": "VH Grand Ballroom",
				"event_date": ev_date,
				"start_time": "09:00:00",
				"end_time": "17:00:00",
				"items": [{"item_code": self.ctx.venue_item, "qty": 1, "rate": 200.0}],
			}
		).insert(ignore_permissions=True)
		ev1.confirm_event()

		ev2 = frappe.get_doc(
			{
				"doctype": "Event Booking",
				"event_name": "Conflicting Workshop",
				"event_type": "Workshop",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"customer": self.ctx.customer,
				"venue": "VH Grand Ballroom",
				"event_date": ev_date,
				"start_time": "10:00:00",
				"end_time": "14:00:00",
				"status": "Confirmed",
				"items": [{"item_code": self.ctx.venue_item, "qty": 1, "rate": 200.0}],
			}
		)
		with self.assertRaises(frappe.ValidationError):
			ev2.insert(ignore_permissions=True)

		na = frappe.get_doc(
			{
				"doctype": "Night Audit",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"business_date": today(),
			}
		).insert(ignore_permissions=True)
		self.assertEqual(na.run_audit(), "Completed")

	def test_06_pos_next_item_visibility_and_bundle_availability(self):
		from pos_next.api.items import get_items

		items = get_items(pos_profile=self.ctx.pos_profile, start=0, limit=100)
		by_code = {i["item_code"]: i for i in items}
		# Product Bundle meal visible with calculated component availability
		self.assertIn(self.ctx.meal_item, by_code)
		self.assertTrue(by_code[self.ctx.meal_item].get("is_bundle"))
		self.assertGreater(by_code[self.ctx.meal_item].get("actual_qty", 0), 0)
		# Service item visible despite is_stock_item=0
		self.assertIn(self.ctx.laundry_item, by_code)
		# Stock item visible
		self.assertIn(self.ctx.soda_item, by_code)

	def test_07_front_desk_and_reports_execution(self):
		from frappe.desk.query_report import run as run_report

		fd = get_front_desk_dashboard(property_name=self.ctx.property_name, company=self.ctx.company)
		self.assertEqual(fd["property"], self.ctx.property_name)
		self.assertGreaterEqual(fd["kpis"]["total_rooms"], 2)

		for report_name in (
			"Occupancy and Revenue Analysis",
			"Daily Restaurant Sales",
			"Meal Cost and Profitability",
			"Event Profitability Analysis",
			"Hospitality Revenue by Stream",
		):
			res = run_report(report_name, filters={"company": self.ctx.company})
			self.assertIn("result", res)

	def test_07_unified_room_guest_allocation_and_group_lifecycle(self):
		"""Verify unified Room & Guest Allocation: multi-guest sharing, capacity, group booking, partial check-in/out, transfer, and no duplicate charges."""
		import json

		rt = "Standard Room"
		guest_id = frappe.db.get_value("Guest Profile", {}, "name")
		if not guest_id:
			guest_id = frappe.get_doc({"doctype": "Guest Profile", "full_name": "Lead Coordinator"}).insert(ignore_permissions=True).name

		arr = add_days(today(), 35)
		dep = add_days(today(), 37)

		# 1. Capacity restriction check
		cap_res = frappe.get_doc({
			"doctype": "Hotel Reservation",
			"company": self.ctx.company,
			"property": self.ctx.property_name,
			"customer": self.ctx.customer,
			"arrival_date": arr,
			"departure_date": dep,
			"rooms": [{
				"room_type": rt,
				"occupants_json": json.dumps([
					{"guest_name": "Adult 1", "guest_type": "Adult", "is_primary": 1},
					{"guest_name": "Adult 2", "guest_type": "Adult"},
					{"guest_name": "Adult 3", "guest_type": "Adult"},
					{"guest_name": "Adult 4", "guest_type": "Adult"},
					{"guest_name": "Adult 5", "guest_type": "Adult"},
				]),
			}],
		})
		self.assertRaises(frappe.ValidationError, cap_res.insert, ignore_permissions=True)

		# 2. Group booking with 2 rooms: Room 1 shared by 2 Adults (no duplicate charge), Room 2 provisional (unassigned guest/room)
		grp = frappe.get_doc({
			"doctype": "Hotel Reservation",
			"company": self.ctx.company,
			"property": self.ctx.property_name,
			"booking_type": "Group",
			"customer": self.ctx.customer,
			"arrival_date": arr,
			"departure_date": dep,
			"rooms": [
				{
					"room_type": rt,
					"rate_per_night": 120.0,
					"occupants_json": json.dumps([
						{"guest": guest_id, "guest_name": "Lead Coordinator", "guest_type": "Adult", "is_primary": 1},
						{"guest_name": "Family Member", "guest_type": "Child"},
					]),
				},
				{
					"room_type": rt,
					"rate_per_night": 120.0,
					"adults": 1,
					"children": 0,
				},
			],
		}).insert(ignore_permissions=True)

		self.assertEqual(grp.num_rooms, 2)
		self.assertEqual(grp.num_nights, 2)
		self.assertEqual(grp.num_adults, 2)
		self.assertEqual(grp.num_children, 1)
		self.assertEqual(grp.total_guests, 3)
		# Accommodation charge must be 2 rooms * 2 nights * 120 = 480 (NOT multiplied by 3 guests)
		self.assertAlmostEqual(flt(grp.accommodation_amount), 480.0, places=2)
		self.assertEqual(len(grp.guests), 2)
		self.assertIn("Lead Coordinator (Primary)", grp.rooms[0].guest_names)
		self.assertEqual(grp.rooms[1].guest_names, "Unassigned")

		# 3. Bulk allocate available rooms, pay required 50% deposit (240.0) & confirm
		alloc = grp.allocate_available_rooms()
		self.assertEqual(alloc["allocated"], 2)
		grp.reload()
		self.assertTrue(grp.rooms[0].room and grp.rooms[1].room)
		self.assertNotEqual(grp.rooms[0].room, grp.rooms[1].room)
		for rm_row in grp.rooms:
			frappe.db.set_value("Hotel Room", rm_row.room, {"operational_status": "Available", "housekeeping_status": "Clean"})
		grp.receive_payment(amount=240.0)
		grp.reload()
		grp.confirm_reservation()

		# 4. Partial Group Check-In (Room 1 only)
		folio_name = grp.check_in_reservation(room_rows=[grp.rooms[0].name])
		grp.reload()
		self.assertEqual(grp.status, "Checked In")
		self.assertEqual(grp.rooms[0].status, "Checked In")
		self.assertEqual(grp.rooms[1].status, "Reserved")

		# Check-In Room 2 afterwards -> folio must not duplicate Room 1 charge
		grp.check_in_reservation(room_rows=[grp.rooms[1].name])
		grp.reload()
		self.assertEqual(grp.rooms[1].status, "Checked In")
		folio = frappe.get_doc("Guest Folio", folio_name)
		accomm_entries = [e for e in folio.entries if e.category == "Accommodation"]
		self.assertEqual(len(accomm_entries), 2)
		self.assertAlmostEqual(sum(flt(e.amount) for e in accomm_entries), 480.0, places=2)

		# 5. Receive Remaining Payment (240.0) & Partial Check-Out (Room 1 only -> reservation stays Checked In)
		grp.receive_payment(amount=240.0)
		grp.check_out_reservation(generate_invoice=0, room_rows=[grp.rooms[0].name])
		grp.reload()
		self.assertEqual(grp.status, "Checked In")
		self.assertEqual(grp.rooms[0].status, "Checked Out")
		self.assertEqual(grp.rooms[1].status, "Checked In")

		# 6. Final Check-Out of Room 2 -> generates invoice & marks Checked Out
		grp.check_out_reservation(generate_invoice=1, room_rows=[grp.rooms[1].name])
		grp.reload()
		self.assertEqual(grp.status, "Checked Out")
		self.assertEqual(grp.rooms[1].status, "Checked Out")

		# 7. Cancellation test on a separate provisional reservation
		canc = frappe.get_doc({
			"doctype": "Hotel Reservation",
			"company": self.ctx.company,
			"property": self.ctx.property_name,
			"customer": self.ctx.customer,
			"arrival_date": add_days(today(), 40),
			"departure_date": add_days(today(), 41),
			"rooms": [{"room_type": rt, "rate_per_night": 100.0}],
		}).insert(ignore_permissions=True)
		canc.cancel_reservation(reason="Group postponed")
		canc.reload()
		self.assertEqual(canc.status, "Cancelled")
		self.assertEqual(canc.num_rooms, 0)
