import frappe

from verityhotel.setup.branding import ensure_veritypos_branding
from verityhotel.setup.custom_fields import ensure_custom_fields
from verityhotel.setup.dashboard import ensure_dashboard
from verityhotel.setup.roles import ensure_roles
from verityhotel.setup.workspace import ensure_workspace


def _apply_link_presentation_and_backfill():
	"""Ensure human-readable Link presentation and backfill VerityHotel titles."""
	from frappe.custom.doctype.property_setter.property_setter import make_property_setter
	from verityhotel.utils.title_service import set_human_readable_title

	for dt, tf, sf in (
		("Customer", "customer_name", "customer_name,customer_group,territory"),
		("Supplier", "supplier_name", "supplier_name,supplier_group"),
		("Employee", "employee_name", "employee_name,company,branch"),
	):
		if frappe.db.exists("DocType", dt):
			make_property_setter(dt, None, "title_field", tf, "Data", for_doctype=True)
			make_property_setter(dt, None, "show_title_field_in_link", "1", "Check", for_doctype=True)
			make_property_setter(dt, None, "search_fields", sf, "Data", for_doctype=True)

	for dt in (
		"Hotel Room", "Hotel Reservation", "Guest Folio", "Event Booking",
		"Restaurant Order", "Restaurant Table", "Table Reservation",
		"Kitchen Order Ticket", "Housekeeping Task", "Laundry Request",
		"Lost and Found", "Meal Subscription", "Night Audit",
	):
		if not frappe.db.exists("DocType", dt) or not frappe.db.has_column(dt, "title"):
			continue
		for name in frappe.get_all(dt, filters={"title": ["in", ["", None]]}, pluck="name", limit=500):
			doc = frappe.get_doc(dt, name)
			set_human_readable_title(doc)
			if doc.title:
				frappe.db.set_value(dt, name, "title", doc.title, update_modified=False)


def run_post_install_setup():
	ensure_roles()
	ensure_custom_fields()
	ensure_dashboard()
	ensure_workspace()
	ensure_veritypos_branding()
	_apply_link_presentation_and_backfill()


def run_post_migrate_setup():
	ensure_roles()
	ensure_custom_fields()
	ensure_dashboard()
	ensure_workspace()
	ensure_veritypos_branding()
	_apply_link_presentation_and_backfill()
