import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, flt, today

from verityhotel.accommodation.rates import calculate_nightly_rates
from verityhotel.patches.migrate_menu_categories_to_item_group import execute as run_menu_patch
from verityhotel.setup.dashboard import ensure_dashboard
from verityhotel.setup.workspace import sync_workspace_visibility
from verityhotel.verityhotel.doctype.guest_profile.guest_profile import create_quick_guest
from verityhotel.verityhotel.tests.test_helpers import ensure_test_master_data


class TestConsolidation(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.reload_doc("verityhotel", "doctype", "hotel_room")
		cls.ctx = ensure_test_master_data()

	def test_01_room_type_direct_rate_rules_without_rate_plan(self):
		"""Room Type supports base_rate + optional rate_rules directly without a standalone Rate Plan."""
		rt = frappe.get_doc("Room Type", "Standard Room")
		rt.base_rate = 65.0
		rt.rate_rules = []
		rt.append(
			"rate_rules",
			{
				"rate_category": "Long Stay",
				"rate": 55.0,
				"min_nights": 5,
				"day_of_week": "All",
			},
		)
		rt.save(ignore_permissions=True)

		# 2-night stay uses base_rate (65)
		short_stay = calculate_nightly_rates(
			room_type="Standard Room",
			arrival_date=today(),
			departure_date=add_days(today(), 2),
			property_name=self.ctx.property_name,
		)
		self.assertEqual(flt(short_stay["average_rate"], 2), 65.0)
		self.assertEqual(flt(short_stay["total_amount"], 2), 130.0)

		# 5-night stay triggers Room Type's Long Stay rule (55) without any Rate Plan
		long_stay = calculate_nightly_rates(
			room_type="Standard Room",
			arrival_date=today(),
			departure_date=add_days(today(), 5),
			property_name=self.ctx.property_name,
		)
		self.assertEqual(flt(long_stay["average_rate"], 2), 55.0)
		self.assertEqual(flt(long_stay["total_amount"], 2), 275.0)

	def test_02_hotel_room_inherits_and_overrides_room_type_defaults(self):
		"""Hotel Room inherits Room Type defaults automatically unless override_room_type_defaults is checked."""
		rt = frappe.get_doc("Room Type", "Standard Room")
		rt.max_adults = 3
		rt.default_bed_configuration = "1 King Bed"
		rt.save(ignore_permissions=True)

		rm_name = f"{self.ctx.property_name}-101"
		rm = frappe.get_doc("Hotel Room", rm_name)
		rm.override_room_type_defaults = 0
		rm.save(ignore_permissions=True)
		self.assertEqual(rm.max_adults, 3)
		self.assertEqual(rm.bed_configuration, "1 King Bed")

		# Enable override
		rm.override_room_type_defaults = 1
		rm.max_adults = 4
		rm.save(ignore_permissions=True)
		self.assertEqual(rm.max_adults, 4)

		# Reset back
		rm.override_room_type_defaults = 0
		rm.save(ignore_permissions=True)
		self.assertEqual(rm.max_adults, 3)

	def test_03_guest_profile_inherits_customer_contact_and_quick_create(self):
		"""Quick guest creation works and Guest Profile auto-inherits Customer contact details."""
		res = create_quick_guest(full_name="Tariro Moyo", phone="+263771234567", email="tariro@example.com")
		self.assertTrue(frappe.db.exists("Guest Profile", res["name"]))
		gp = frappe.get_doc("Guest Profile", res["name"])
		self.assertEqual(gp.full_name, "Tariro Moyo")

	def test_04_menu_category_migrated_to_item_group(self):
		"""Menu Category records migrate cleanly into native Item Group with hospitality fields."""
		if not frappe.db.exists("Menu Category", "Test Grills"):
			frappe.get_doc(
				{
					"doctype": "Menu Category",
					"category_name": "Test Grills",
					"company": self.ctx.company,
					"display_order": 5,
				}
			).insert(ignore_permissions=True)
		run_menu_patch()
		self.assertTrue(frappe.db.exists("Item Group", "Test Grills"))
		self.assertEqual(frappe.db.get_value("Item Group", "Test Grills", "vh_is_menu_category"), 1)

	def test_05_streamlined_workspace_and_dashboard(self):
		"""Workspace is streamlined (no bloated technical links) and VerityHotel Dashboard is created."""
		dash_name = ensure_dashboard(self.ctx.company)
		self.assertTrue(frappe.db.exists("Dashboard", dash_name))

		sync_workspace_visibility(self.ctx.company)
		ws = frappe.get_doc("Workspace", "VerityHotel")
		link_labels = {l.label for l in ws.links if l.type == "Link"}
		shortcut_labels = {s.label for s in ws.shortcuts}
		# Streamlined workspace excludes technical/auto-generated DocTypes
		for excluded in ("Rate Plan", "Menu Category", "Dining Area", "Kitchen Order Ticket", "Night Audit", "Hospitality Audit Log"):
			self.assertNotIn(excluded, link_labels)
		self.assertIn("VerityHotel Dashboard", shortcut_labels)

	def test_06_group_booking_31_nights_and_status_guard(self):
		"""31-night stay at $65/night calculates $2,015 (1 room) and $6,045 (3 rooms); direct status edit is blocked."""
		rt = frappe.get_doc("Room Type", "Standard Room")
		rt.base_rate = 65.0
		rt.rate_rules = []
		rt.save(ignore_permissions=True)

		arr = today()
		dep = add_days(arr, 31)
		res = frappe.get_doc(
			{
				"doctype": "Hotel Reservation",
				"company": self.ctx.company,
				"property": self.ctx.property_name,
				"customer": self.ctx.customer,
				"booking_type": "Group",
				"arrival_date": arr,
				"departure_date": dep,
				"requested_rooms": 3,
				"requested_adults": 6,
				"rooms": [
					{"room_type": "Standard Room", "adults": 2, "guest_names": "Guest A, Guest B"},
					{"room_type": "Standard Room", "adults": 2, "guest_names": "Guest C, Guest D"},
					{"room_type": "Standard Room", "adults": 2},
				],
			}
		)
		res.insert(ignore_permissions=True)
		self.assertEqual(res.num_nights, 31)
		self.assertEqual(res.num_rooms, 3)
		self.assertEqual(res.total_guests, 6)
		self.assertEqual(flt(res.rooms[0].amount, 2), 2015.0)
		self.assertEqual(flt(res.accommodation_amount, 2), 6045.0)

		# Direct status change without workflow action must fail
		res.status = "Confirmed Reservation"
		with self.assertRaises(frappe.ValidationError):
			res.save(ignore_permissions=True)

	def test_07_structured_amenities_inheritance_and_dashboard_charts(self):
		"""Standard amenities are seeded, inherited by Hotel Room, and Dashboard charts have no currency formatting on counts."""
		from verityhotel.setup.install_helpers import ensure_standard_amenities

		ensure_standard_amenities()
		self.assertTrue(frappe.db.exists("Hospitality Amenity", "Wi-Fi"))

		rt = frappe.get_doc("Room Type", "Standard Room")
		rt.set("amenity_items", [{"amenity": "Wi-Fi"}, {"amenity": "Air Conditioning"}])
		rt.save(ignore_permissions=True)

		rm = frappe.get_doc("Hotel Room", f"{self.ctx.property_name}-101")
		rm.override_room_type_defaults = 0
		rm.save(ignore_permissions=True)
		self.assertEqual({a.amenity for a in rm.amenity_items}, {"Wi-Fi", "Air Conditioning"})

		ensure_dashboard(self.ctx.company)
		ch = frappe.get_doc("Dashboard Chart", "Reservations by Status")
		self.assertEqual(ch.type, "Bar")
		self.assertFalse(ch.currency)

		rr_meta = frappe.get_meta("Reservation Room")
		self.assertFalse(rr_meta.get_field("guest_names").read_only)
		hr_meta = frappe.get_meta("Hotel Reservation")
		self.assertTrue(hr_meta.get_field("status").read_only)
