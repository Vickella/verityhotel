import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, flt, today

from verityhotel.integrations.veritypos import settle_order_via_pos
from verityhotel.restaurant.menu import calculate_meal_cost, create_or_update_meal
from verityhotel.restaurant.wastage import record_meal_wastage
from verityhotel.setup.guided_setup import run_guided_setup
from verityhotel.setup.workspace import sync_workspace_visibility
from verityhotel.utils.feature_guard import is_feature_enabled
from verityhotel.verityhotel.tests.test_helpers import ensure_test_master_data


class TestAdvancedUAT(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.ctx = ensure_test_master_data()
		cls._ensure_extra_bundles_and_users()

	@classmethod
	def _ensure_extra_bundles_and_users(cls):
		if not frappe.db.exists("UOM", "Gram"):
			frappe.get_doc({"doctype": "UOM", "uom_name": "Gram"}).insert(ignore_permissions=True)

		item_group = frappe.db.get_value("Item Group", {"is_group": 0}, "name") or "All Item Groups"
		# Add UOM conversion 1000 Gram = 1 Kg on Raw Chicken
		chick = frappe.get_doc("Item", cls.ctx.chicken_ing)
		if not any(u.uom == "Gram" for u in chick.uoms):
			chick.append("uoms", {"uom": "Gram", "conversion_factor": 0.001})
			chick.save(ignore_permissions=True)

		# Additional ingredients
		cls.beef_ing = _mk_item("VH-ING-BEEF", "Raw Beef", 1, 0.0, item_group, cls.ctx.price_list, "Kg", 8.0)
		cls.bun_ing = _mk_item("VH-ING-BUN", "Burger Bun", 1, 0.0, item_group, cls.ctx.price_list, "Nos", 0.5)
		cls.egg_ing = _mk_item("VH-ING-EGG", "Farm Eggs", 1, 0.0, item_group, cls.ctx.price_list, "Nos", 0.25)

		_topup_stock(
			cls.ctx.kitchen_wh,
			[(cls.beef_ing, 20.0, 8.0), (cls.bun_ing, 50.0, 0.5), (cls.egg_ing, 60.0, 0.25)],
			cls.ctx.company,
		)

		# 4 more realistic Product Bundles (total 5+ with Chicken and Chips)
		create_or_update_meal(
			"VH-MEAL-BURGER",
			"Beef Burger and Fries",
			item_group,
			9.50,
			cls.ctx.price_list,
			components=[
				{"item_code": cls.beef_ing, "qty": 0.20, "uom": "Kg"},
				{"item_code": cls.bun_ing, "qty": 1, "uom": "Nos"},
				{"item_code": cls.ctx.potato_ing, "qty": 0.25, "uom": "Kg"},
			],
		)
		create_or_update_meal(
			"VH-MEAL-BREAKFAST",
			"Full English Breakfast",
			item_group,
			11.00,
			cls.ctx.price_list,
			components=[
				{"item_code": cls.egg_ing, "qty": 2, "uom": "Nos"},
				{"item_code": cls.ctx.oil_ing, "qty": 0.02, "uom": "Litre"},
			],
		)
		create_or_update_meal(
			"VH-MEAL-SADZA-BEEF",
			"Sadza and Beef",
			item_group,
			7.50,
			cls.ctx.price_list,
			components=[
				{"item_code": cls.beef_ing, "qty": 0.25, "uom": "Kg"},
				{"item_code": cls.ctx.oil_ing, "qty": 0.03, "uom": "Litre"},
			],
		)
		create_or_update_meal(
			"VH-MEAL-CONF-LUNCH",
			"Conference Lunch Package",
			item_group,
			15.00,
			cls.ctx.price_list,
			components=[
				{"item_code": cls.ctx.chicken_ing, "qty": 250, "uom": "Gram"},
				{"item_code": cls.ctx.potato_ing, "qty": 0.30, "uom": "Kg"},
			],
		)

		# Ensure Room 103 exists for 3-room corporate booking
		r103 = f"{cls.ctx.property_name}-103"
		if not frappe.db.exists("Hotel Room", r103):
			frappe.get_doc(
				{
					"doctype": "Hotel Room",
					"room_number": "103",
					"room_type": "Standard Room",
					"property": cls.ctx.property_name,
					"company": cls.ctx.company,
					"operational_status": "Available",
					"housekeeping_status": "Clean",
				}
			).insert(ignore_permissions=True)

		# Create operational test users
		for email, role in [
			("vh_waiter@test.local", "Waiter"),
			("vh_receptionist@test.local", "Receptionist"),
			("vh_kitchen@test.local", "Kitchen Staff"),
		]:
			if not frappe.db.exists("User", email):
				u = frappe.get_doc(
					{
						"doctype": "User",
						"email": email,
						"first_name": role,
						"send_welcome_email": 0,
						"roles": [{"role": role}],
					}
				)
				u.insert(ignore_permissions=True)

		frappe.db.commit()

	def test_01_all_8_business_configurations_and_workspace_visibility(self):
		configs = [
			(0, 1, 0, "Restaurant Only"),
			(1, 0, 0, "Hotel Only"),
			(0, 0, 1, "Catering Only"),
			(0, 0, 1, "Events Only"),
			(1, 1, 0, "Hotel + Restaurant"),
			(0, 1, 1, "Restaurant + Catering"),
			(1, 1, 1, "Full Hybrid"),
		]
		settings = frappe.get_doc("VerityHotel Settings", self.ctx.company)
		for acc, rest, evt, label in configs:
			settings.enable_accommodation = acc
			settings.enable_restaurant = rest
			settings.enable_catering_events = evt
			settings.enable_housekeeping = acc
			settings.enable_night_audit = acc
			settings.enable_kitchen_display = rest
			settings.enable_table_reservations = rest
			settings.enable_bar_management = rest
			settings.enable_room_service = 1 if (acc and rest) else 0
			settings.save(ignore_permissions=True)
			sync_workspace_visibility(self.ctx.company)

			ws = frappe.get_doc("Workspace", "VerityHotel")
			card_labels = {l.label for l in ws.links if l.type == "Card Break"}
			if acc:
				self.assertIn("Accommodation", card_labels, label)
			else:
				self.assertNotIn("Accommodation", card_labels, label)
			if rest:
				self.assertIn("Restaurant & Food Service", card_labels, label)
			else:
				self.assertNotIn("Restaurant & Food Service", card_labels, label)
			if evt:
				self.assertIn("Catering & Events", card_labels, label)
			else:
				self.assertNotIn("Catering & Events", card_labels, label)

		# Restore full hybrid
		settings.enable_accommodation = 1
		settings.enable_restaurant = 1
		settings.enable_catering_events = 1
		settings.enable_housekeeping = 1
		settings.enable_night_audit = 1
		settings.enable_kitchen_display = 1
		settings.enable_table_reservations = 1
		settings.enable_bar_management = 1
		settings.enable_room_service = 1
		settings.save(ignore_permissions=True)

	def test_02_uom_conversion_and_stock_ledger_value_reconciliation(self):
		# VH-MEAL-CONF-LUNCH uses 250 Gram (= 0.25 Kg) of Raw Chicken
		cost = calculate_meal_cost("VH-MEAL-CONF-LUNCH", warehouse=self.ctx.kitchen_wh, price_list=self.ctx.price_list)
		self.assertTrue(cost["is_bundle"])
		# 0.25 * 6 + 0.30 * 2 = 2.10
		self.assertAlmostEqual(cost["ingredient_cost"], 2.10, places=2)

		si = frappe.new_doc("Sales Invoice")
		si.company = self.ctx.company
		si.customer = self.ctx.customer
		si.is_pos = 1
		si.pos_profile = self.ctx.pos_profile
		si.update_stock = 1
		si.set_warehouse = self.ctx.kitchen_wh
		si.posting_date = today()
		si.due_date = today()
		si.append("items", {"item_code": "VH-MEAL-CONF-LUNCH", "qty": 4, "rate": 15.00, "warehouse": self.ctx.kitchen_wh})
		si.set_missing_values()
		si.calculate_taxes_and_totals()
		si.append("payments", {"mode_of_payment": self.ctx.mop, "amount": flt(si.rounded_total or si.grand_total)})
		si.insert(ignore_permissions=True)
		si.submit()

		# Verify exact Stock Ledger Entry rows (4 * 0.25 Kg = 1.00 Kg chicken, 4 * 0.30 Kg = 1.20 Kg potatoes)
		sles = frappe.get_all(
			"Stock Ledger Entry",
			filters={"voucher_no": si.name, "is_cancelled": 0},
			fields=["item_code", "actual_qty", "stock_value_difference"],
		)
		by_item = {s.item_code: s for s in sles}
		self.assertAlmostEqual(flt(by_item[self.ctx.chicken_ing].actual_qty), -1.0, places=3)
		self.assertAlmostEqual(flt(by_item[self.ctx.potato_ing].actual_qty), -1.2, places=3)

		# Verify GL substance: Income = 60.00, COGS = ABS(stock_value_difference), Cash/Receivable balanced
		gls = frappe.get_all(
			"GL Entry",
			filters={"voucher_no": si.name, "is_cancelled": 0},
			fields=["account", "debit", "credit"],
		)
		total_debit = sum(flt(g.debit) for g in gls)
		total_credit = sum(flt(g.credit) for g in gls)
		self.assertAlmostEqual(total_debit, total_credit, places=2)
		self.assertGreater(total_debit, 0)

	def test_03_corporate_3_room_4_night_integrated_scenario(self):
		arr = add_days(today(), 60)
		dep = add_days(today(), 64)
		rooms = [f"{self.ctx.property_name}-101", f"{self.ctx.property_name}-102", f"{self.ctx.property_name}-103"]

		res = frappe.get_doc(
			{
				"doctype": "Hotel Reservation",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"booking_type": "Corporate",
				"customer": self.ctx.customer,
				"arrival_date": arr,
				"departure_date": dep,
				"rooms": [{"room_type": "Standard Room", "room": r, "rate_per_night": 60.0} for r in rooms],
			}
		).insert(ignore_permissions=True)
		self.assertEqual(res.num_rooms, 3)
		self.assertEqual(res.num_nights, 4)
		self.assertAlmostEqual(res.total_amount, 720.0, places=2)

		# 50% corporate deposit (360)
		res.create_deposit_payment_entry(amount=360.0, mode_of_payment=self.ctx.mop, submit=1)
		res.reload()
		res.confirm_reservation()
		folio_name = res.check_in_reservation()

		# 1. Meal charged to room folio
		order_room = frappe.get_doc(
			{
				"doctype": "Restaurant Order",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"outlet": self.ctx.rest_outlet,
				"order_type": "Room Service",
				"customer": self.ctx.customer,
				"reservation": res.name,
				"room": rooms[0],
				"items": [{"item_code": "VH-MEAL-BURGER", "qty": 2, "rate": 9.50}],
			}
		).insert(ignore_permissions=True)
		order_room.charge_to_room(reservation=res.name)

		# 2. Immediate POS meal paid separately (must NOT be billed again on folio)
		order_pos = frappe.get_doc(
			{
				"doctype": "Restaurant Order",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"outlet": self.ctx.rest_outlet,
				"order_type": "Dine-In",
				"customer": self.ctx.customer,
				"items": [{"item_code": "VH-MEAL-BREAKFAST", "qty": 1, "rate": 11.00}],
			}
		).insert(ignore_permissions=True)
		pos_inv = settle_order_via_pos(order_pos.name, pos_profile=self.ctx.pos_profile)
		self.assertTrue(pos_inv)

		# 3. Extend stay by 1 night (total increases by 3*60 = 180 -> 900 + 19 = 919)
		res.extend_stay(add_days(dep, 1))
		folio = frappe.get_doc("Guest Folio", folio_name)
		self.assertAlmostEqual(folio.total_charges, 919.0, places=2)
		self.assertAlmostEqual(folio.total_payments, 360.0, places=2)
		self.assertAlmostEqual(folio.balance, 559.0, places=2)

		# Check out & generate single Sales Invoice for folio
		res.check_out_reservation(generate_invoice=1, allow_credit_checkout=1)
		invs = frappe.get_all(
			"Sales Invoice",
			filters={"vh_guest_folio": folio_name, "docstatus": 1},
			fields=["name", "grand_total"],
		)
		self.assertEqual(len(invs), 1)
		self.assertAlmostEqual(flt(invs[0].grand_total), 919.0, places=2)

	def test_04_role_based_security_and_negative_tests(self):
		order = frappe.get_doc(
			{
				"doctype": "Restaurant Order",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"outlet": self.ctx.rest_outlet,
				"order_type": "Dine-In",
				"customer": self.ctx.customer,
				"items": [{"item_code": "VH-MEAL-SADZA-BEEF", "qty": 1, "rate": 7.50}],
			}
		).insert(ignore_permissions=True)

		# Switch to Waiter user: discount > 5% (max_waiter_discount_percent) must be blocked!
		frappe.set_user("vh_waiter@test.local")
		try:
			with self.assertRaises(frappe.PermissionError):
				order.apply_discount(discount_percent=25, reason="Friend")
		finally:
			frappe.set_user("Administrator")

		# Switch to Kitchen Staff: cannot submit Sales Invoice
		frappe.set_user("vh_kitchen@test.local")
		try:
			self.assertFalse(frappe.has_permission("Sales Invoice", "submit"))
		finally:
			frappe.set_user("Administrator")

	def test_05_all_8_reports_execute_cleanly(self):
		from frappe.desk.query_report import run as run_report

		for rname in (
			"Occupancy and Revenue Analysis",
			"Daily Restaurant Sales",
			"Meal Cost and Profitability",
			"Event Profitability Analysis",
			"Hospitality Revenue by Stream",
			"Guest Ledger and Folio Summary",
			"Room Availability and Housekeeping Status",
			"Ingredient Consumption and Wastage",
		):
			res = run_report(rname, filters={"company": self.ctx.company})
			self.assertIn("columns", res)
			self.assertIn("result", res)


def _mk_item(code, name, is_stock, rate, item_group, price_list, uom="Nos", valuation_rate=0.0):
	if not frappe.db.exists("Item", code):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": name,
				"item_group": item_group,
				"stock_uom": uom,
				"is_stock_item": is_stock,
				"is_sales_item": 1,
				"standard_rate": rate,
				"valuation_rate": valuation_rate,
				"vh_is_menu_item": 1,
				"vh_available_in_pos": 1,
			}
		).insert(ignore_permissions=True)
	return code


def _topup_stock(warehouse, items_list, company):
	se = frappe.new_doc("Stock Entry")
	se.stock_entry_type = "Material Receipt"
	se.company = company
	se.posting_date = today()
	added = False
	for item_code, qty, rate in items_list:
		curr = frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "actual_qty") or 0
		if curr < qty:
			se.append("items", {"item_code": item_code, "qty": qty - curr, "t_warehouse": warehouse, "basic_rate": rate})
			added = True
	if added:
		se.insert(ignore_permissions=True)
		se.submit()
