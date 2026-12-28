import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, flt, today

from verityhotel.verityhotel.tests.test_helpers import ensure_test_master_data


class TestPhase4Scenarios(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.ctx = ensure_test_master_data()
		settings = frappe.get_doc("VerityHotel Settings", cls.ctx.company)
		settings.enable_accommodation = 1
		settings.enable_restaurant = 1
		settings.enable_catering_events = 1
		settings.enable_housekeeping = 1
		settings.enable_meal_plans = 1
		settings.save(ignore_permissions=True)
		frappe.clear_cache(doctype="VerityHotel Settings")

	def test_01_canteen_institutional_meal_plan_subsidy_and_double_billing_guard(self):
		plan_name = "VH Canteen Lunch Subsidised"
		if not frappe.db.exists("Meal Plan", plan_name):
			plan = frappe.get_doc(
				{
					"doctype": "Meal Plan",
					"plan_name": plan_name,
					"company": self.ctx.company,
					"property": self.ctx.property_name,
					"outlet": self.ctx.rest_outlet,
					"item_code": self.ctx.meal_item,
					"price_per_meal": 10.0,
					"subsidy_percent": 25.0,
				}
			).insert(ignore_permissions=True)
		else:
			plan = frappe.get_doc("Meal Plan", plan_name)

		sub = frappe.get_doc(
			{
				"doctype": "Meal Subscription",
				"company": self.ctx.company,
				"customer": self.ctx.customer,
				"member_id": "EMP-VH-001",
				"meal_plan": plan.name,
				"valid_from": today(),
				"valid_to": add_days(today(), 30),
				"meals_entitled": 5,
				"status": "Active",
			}
		).insert(ignore_permissions=True)

		consumed = sub.record_meal(3)
		self.assertEqual(consumed, 3)

		with self.assertRaises(frappe.ValidationError):
			sub.record_meal(3)

		si_name = sub.generate_consolidated_invoice(submit=1)
		si = frappe.get_doc("Sales Invoice", si_name)
		self.assertEqual(si.docstatus, 1)
		self.assertEqual(si.vh_transaction_type, "Canteen")
		self.assertEqual(flt(si.items[0].qty), 3.0)
		self.assertEqual(flt(si.items[0].rate), 7.5)
		self.assertEqual(flt(si.grand_total), 22.5)
		self.assertEqual(si.update_stock, 1)

		sles = frappe.get_all("Stock Ledger Entry", filters={"voucher_no": si_name, "is_cancelled": 0})
		self.assertGreaterEqual(len(sles), 1)

		sub.reload()
		self.assertEqual(sub.invoiced_meals, 3)
		with self.assertRaises(frappe.ValidationError):
			sub.generate_consolidated_invoice(submit=1)

	def test_02_event_full_lifecycle_deposit_bundle_and_completion(self):
		venue = frappe.db.get_value("Event Venue", {"property": self.ctx.property_name}, "name")
		eb = frappe.get_doc(
			{
				"doctype": "Event Booking",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"customer": self.ctx.customer,
				"event_name": "Phase4 Corporate Summit",
				"event_type": "Conference",
				"event_date": add_days(today(), 15),
				"start_time": "09:00:00",
				"end_time": "17:00:00",
				"venue": venue,
				"expected_attendees": 20,
				"status": "Inquiry",
				"items": [
					{
						"item_code": self.ctx.venue_item,
						"description": "Conference Venue Hire",
						"qty": 1,
						"rate": 200.0,
					},
					{
						"item_code": self.ctx.meal_item,
						"description": "Lunch Catering Package",
						"qty": 10,
						"rate": 8.0,
					},
				],
			}
		).insert(ignore_permissions=True)

		qt_name = eb.create_quotation()
		self.assertTrue(frappe.db.exists("Quotation", qt_name))
		eb.reload()
		self.assertEqual(eb.status, "Quotation")
		self.assertEqual(flt(eb.contract_value), 280.0)

		pe_name = eb.create_deposit_payment_entry(amount=100.0, submit=1)
		self.assertEqual(frappe.db.get_value("Payment Entry", pe_name, "docstatus"), 1)
		eb.reload()
		self.assertEqual(flt(eb.deposit_received), 100.0)
		self.assertEqual(flt(eb.outstanding_balance), 180.0)

		eb.confirm_event()
		self.assertEqual(eb.status, "Confirmed")

		eb.complete_event()
		self.assertEqual(eb.status, "Completed")

		with self.assertRaises(frappe.ValidationError):
			eb.cancel_event("Too late")

		si_name = eb.generate_final_invoice(submit=1, allocate_advances=1)
		si = frappe.get_doc("Sales Invoice", si_name)
		self.assertEqual(si.docstatus, 1)
		self.assertEqual(flt(si.grand_total), 280.0)

	def test_03_housekeeping_maintenance_block_and_audit_log(self):
		room, room_type = frappe.db.get_value(
			"Hotel Room", {"property": self.ctx.property_name, "operational_status": "Available"}, ["name", "room_type"]
		)
		hk = frappe.get_doc(
			{
				"doctype": "Housekeeping Task",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"room": room,
				"task_type": "Deep Cleaning",
				"priority": "High",
				"scheduled_date": today(),
				"status": "Pending",
			}
		).insert(ignore_permissions=True)

		try:
			# Create a Confirmed Reservation first, then block room and verify check-in is rejected
			res = frappe.get_doc(
				{
					"doctype": "Hotel Reservation",
					"company": self.ctx.company,
					"property": self.ctx.property_name,
					"customer": self.ctx.customer,
					"arrival_date": add_days(today(), 20),
					"departure_date": add_days(today(), 21),
					"status": "Confirmed Reservation",
					"rooms": [
						{
							"room_type": room_type,
							"room": room,
							"rate_per_night": 60.0,
							"adults": 1,
						}
					],
				}
			).insert(ignore_permissions=True)

			res_status = hk.report_maintenance_issue("AC compressor fault", block_room=1)
			self.assertEqual(res_status, "Maintenance Block")
			self.assertEqual(
				frappe.db.get_value("Hotel Room", room, "operational_status"),
				"Maintenance Block",
			)
			self.assertTrue(
				frappe.db.exists(
					"Hospitality Audit Log",
					{"action_type": "Maintenance Issue Reported", "reference_name": room},
				)
			)

			with self.assertRaises(frappe.ValidationError):
				res.check_in_reservation()
		finally:
			frappe.db.set_value(
				"Hotel Room",
				room,
				{"operational_status": "Available", "housekeeping_status": "Ready for Occupancy"},
			)

	def test_04_diversified_non_hospitality_erpnext_invoice_unhindered(self):
		si = frappe.get_doc(
			{
				"doctype": "Sales Invoice",
				"company": self.ctx.company,
				"customer": self.ctx.customer,
				"posting_date": today(),
				"due_date": today(),
				"items": [
					{
						"item_code": self.ctx.laundry_item,
						"qty": 1,
						"rate": 15.0,
					}
				],
			}
		)
		si.insert(ignore_permissions=True)
		si.submit()
		self.assertEqual(si.docstatus, 1)
		self.assertFalse(si.vh_transaction_type)

	def test_05_veritypos_branding_idempotent_and_no_duplicates(self):
		from verityhotel.setup.branding import ensure_veritypos_branding

		ensure_veritypos_branding()
		ensure_veritypos_branding()

		if frappe.db.exists("Workspace", "VerityPOS"):
			ws = frappe.get_doc("Workspace", "VerityPOS")
			self.assertEqual(ws.label, "VerityPOS")
			self.assertEqual(ws.title, "VerityPOS")
			self.assertEqual(frappe.db.count("Workspace", {"name": "VerityPOS"}), 1)
			self.assertFalse(frappe.db.exists("Workspace", "POSNext"))

		self.assertEqual(
			frappe.db.get_value("Translation", {"source_text": "POS Next", "language": "en"}, "translated_text"),
			"VerityPOS",
		)
		self.assertEqual(frappe.db.count("Translation", {"source_text": "POS Next", "language": "en"}), 1)

	def test_06_receive_payment_advance_and_invoice_allocation(self):
		room, room_type = frappe.db.get_value(
			"Hotel Room", {"property": self.ctx.property_name, "operational_status": "Available"}, ["name", "room_type"]
		)
		res = frappe.get_doc(
			{
				"doctype": "Hotel Reservation",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"customer": self.ctx.customer,
				"arrival_date": today(),
				"departure_date": add_days(today(), 2),
				"status": "Confirmed Reservation",
				"rooms": [
					{
						"room_type": room_type,
						"room": room,
						"rate_per_night": 80.0,
						"adults": 1,
					}
				],
			}
		).insert(ignore_permissions=True)
		self.assertEqual(flt(res.accommodation_amount), 160.0)
		self.assertEqual(res.payment_status, "Unpaid")

		# 1. Pre-invoice payment -> Advance Payment Entry
		p1 = res.receive_payment(amount=60.0)
		self.assertIsNone(p1["allocated_to_invoice"])
		self.assertEqual(flt(res.deposit_received), 60.0)
		self.assertEqual(flt(res.outstanding_balance), 100.0)
		self.assertEqual(res.payment_status, "Partially Paid")

		# Overpayment beyond remaining balance must be rejected
		with self.assertRaises(frappe.ValidationError):
			res.receive_payment(amount=150.0)

		# 2. Check in -> generate unallocated invoice -> settle remaining via receive_payment
		res.check_in_reservation()
		folio = frappe.get_doc("Guest Folio", res.guest_folio)
		si_name = folio.generate_sales_invoice(submit=1, allocate_advances=0)
		res.reload()
		p2 = res.receive_payment(amount=100.0)
		self.assertEqual(p2["allocated_to_invoice"], si_name)
		self.assertEqual(res.payment_status, "Paid")

		# Cleanup room status
		frappe.db.set_value("Hotel Room", room, {"operational_status": "Available", "housekeeping_status": "Ready for Occupancy"})
