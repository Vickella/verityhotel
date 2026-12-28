import frappe
from frappe import _
from frappe.utils import cint, today


@frappe.whitelist()
def run_guided_setup(
	company,
	enable_accommodation=1,
	enable_restaurant=1,
	enable_catering_events=1,
	property_name=None,
	branch=None,
	default_price_list=None,
	default_mode_of_payment=None,
	main_warehouse=None,
	kitchen_warehouse=None,
	bar_warehouse=None,
	cost_center=None,
):
	"""Idempotent guided setup API for VerityHotel first-time configuration."""
	frappe.only_for(["System Manager", "Hospitality Administrator"])

	if not frappe.db.exists("Company", company):
		frappe.throw(_("Company {0} does not exist.").format(company))

	if frappe.db.exists("VerityHotel Settings", company):
		settings = frappe.get_doc("VerityHotel Settings", company)
	else:
		settings = frappe.new_doc("VerityHotel Settings")
		settings.company = company

	settings.enable_accommodation = cint(enable_accommodation)
	settings.enable_restaurant = cint(enable_restaurant)
	settings.enable_catering_events = cint(enable_catering_events)
	settings.enable_room_service = 1 if (cint(enable_accommodation) and cint(enable_restaurant)) else 0
	settings.enable_housekeeping = 1 if cint(enable_accommodation) else 0
	settings.enable_night_audit = 1 if cint(enable_accommodation) else 0
	settings.enable_table_reservations = 1 if cint(enable_restaurant) else 0
	settings.enable_kitchen_display = 1 if cint(enable_restaurant) else 0
	settings.enable_bar_management = 1 if cint(enable_restaurant) else 0
	settings.enable_veritypos_integration = 1
	if not settings.hospitality_business_date:
		settings.hospitality_business_date = today()
	settings.save(ignore_permissions=True)

	prop_doc = None
	if property_name:
		if frappe.db.exists("Hospitality Property", property_name):
			prop_doc = frappe.get_doc("Hospitality Property", property_name)
		else:
			prop_doc = frappe.new_doc("Hospitality Property")
			prop_doc.property_name = property_name
		prop_doc.company = company
		prop_doc.branch = branch
		prop_doc.has_accommodation = cint(enable_accommodation)
		prop_doc.has_restaurant = cint(enable_restaurant)
		prop_doc.has_catering_events = cint(enable_catering_events)
		prop_doc.default_price_list = default_price_list
		prop_doc.default_mode_of_payment = default_mode_of_payment
		prop_doc.main_warehouse = main_warehouse
		prop_doc.kitchen_warehouse = kitchen_warehouse
		prop_doc.bar_warehouse = bar_warehouse
		prop_doc.cost_center = cost_center or frappe.db.get_value("Company", company, "cost_center")
		prop_doc.save(ignore_permissions=True)

	return {
		"settings": settings.name,
		"property": prop_doc.name if prop_doc else None,
	}
