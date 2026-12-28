import unittest
import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, flt, today

from verityhotel.setup.guided_setup import run_guided_setup
from verityhotel.verityhotel.tests.test_helpers import ensure_test_master_data


class TestSecurityAndConfig(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ctx = ensure_test_master_data()
		cls.company = ctx.company
		cls.property_name = ctx.property_name
		cls.customer = ctx.customer

	def test_01_feature_dependency_and_server_guard(self):
		# Room service requires both accommodation and restaurant
		settings = frappe.get_doc("VerityHotel Settings", self.company)
		settings.enable_accommodation = 0
		settings.enable_room_service = 1
		with self.assertRaises(frappe.ValidationError):
			settings.save(ignore_permissions=True)

	def test_02_disabled_feature_blocks_document_creation(self):
		# Temporarily disable catering on a separate or current company if no open events
		settings = frappe.get_doc("VerityHotel Settings", self.company)
		orig_evt = settings.enable_catering_events
		# Cancel any open events first in test scope if needed, or test enable_meal_plans
		settings.enable_meal_plans = 0
		settings.save(ignore_permissions=True)

		mp = frappe.get_doc(
			{
				"doctype": "Meal Plan",
				"plan_name": "Disabled Meal Plan Test",
				"company": self.company,
				"item_code": "VH-ROOM-STD",
				"price_per_meal": 5.0,
			}
		)
		with self.assertRaises(frappe.PermissionError):
			mp.insert(ignore_permissions=True)

		settings.enable_meal_plans = 1
		settings.save(ignore_permissions=True)

	def test_03_void_and_discount_audit_controls(self):
		outlet = "VH Main Restaurant"
		order = frappe.get_doc(
			{
				"doctype": "Restaurant Order",
				"company": self.company,
				"property": self.property_name,
				"outlet": outlet,
				"order_type": "Dine-In",
				"customer": self.customer,
				"items": [{"item_code": "VH-SODA-330", "qty": 2, "rate": 2.5}],
			}
		).insert(ignore_permissions=True)

		# Void without reason must fail
		with self.assertRaises(frappe.ValidationError):
			order.void_item(order.items[0].name, reason="")

		# Void with reason creates audit log
		order.void_item(order.items[0].name, reason="Guest changed mind")
		self.assertEqual(order.total_amount, 0.0)
		self.assertTrue(
			frappe.db.exists(
				"Hospitality Audit Log",
				{"reference_doctype": "Restaurant Order", "reference_name": order.name, "action_type": "Order Item Void"},
			)
		)
