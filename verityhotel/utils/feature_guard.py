import frappe
from frappe import _
from frappe.utils import cint

FEATURE_DEPENDENCIES = {
	"enable_room_service": ["enable_accommodation", "enable_restaurant"],
	"enable_housekeeping": ["enable_accommodation"],
	"enable_night_audit": ["enable_accommodation"],
	"enable_table_reservations": ["enable_restaurant"],
	"enable_kitchen_display": ["enable_restaurant"],
	"enable_food_delivery": ["enable_restaurant"],
	"enable_bar_management": ["enable_restaurant"],
}


def get_settings(company=None, property_name=None):
	"""Return VerityHotel Settings doc for the resolved company, or None if not configured."""
	if not company and property_name:
		company = frappe.db.get_value("Hospitality Property", property_name, "company")
	if not company:
		company = (
			frappe.defaults.get_user_default("Company")
			or frappe.db.get_single_value("Global Defaults", "default_company")
		)
	if company and frappe.db.exists("VerityHotel Settings", company):
		return frappe.get_cached_doc("VerityHotel Settings", company)

	# Fallback to first configured settings if only one company exists
	first = frappe.db.get_value("VerityHotel Settings", {}, "name")
	if first:
		return frappe.get_cached_doc("VerityHotel Settings", first)
	return None


def is_feature_enabled(feature_name, company=None, property_name=None):
	"""Check whether a feature flag is enabled for the given company/property."""
	settings = get_settings(company=company, property_name=property_name)
	if not settings:
		return False
	if not cint(settings.get(feature_name)):
		return False
	for dep in FEATURE_DEPENDENCIES.get(feature_name, []):
		if not cint(settings.get(dep)):
			return False
	return True


def require_feature(feature_name, company=None, property_name=None, label=None):
	"""Enforce feature activation on the server; raise PermissionError if disabled."""
	if not is_feature_enabled(feature_name, company=company, property_name=property_name):
		display = label or feature_name.replace("enable_", "").replace("_", " ").title()
		frappe.throw(
			_("{0} is currently disabled in VerityHotel Settings for this company.").format(display),
			frappe.PermissionError,
		)


def validate_company_dimensions(doc, company_field="company", property_field="property", outlet_field="outlet"):
	"""Ensure property, outlet, branch, cost center, and warehouse belong to the document's company."""
	company = doc.get(company_field)
	prop = doc.get(property_field) if property_field else None
	outlet = doc.get(outlet_field) if outlet_field else None

	if outlet and not prop:
		prop = frappe.db.get_value("Hospitality Outlet", outlet, "property")
		if prop and doc.meta.has_field(property_field):
			doc.set(property_field, prop)

	if prop and not company:
		company = frappe.db.get_value("Hospitality Property", prop, "company")
		if company and doc.meta.has_field(company_field):
			doc.set(company_field, company)

	if prop:
		prop_company, prop_branch = frappe.db.get_value(
			"Hospitality Property", prop, ["company", "branch"]
		) or (None, None)
		if company and prop_company and prop_company != company:
			frappe.throw(
				_("Property {0} belongs to Company {1}, not {2}.").format(prop, prop_company, company)
			)
		if doc.meta.has_field("branch") and not doc.get("branch") and prop_branch:
			doc.set("branch", prop_branch)

	if outlet:
		outlet_company, outlet_prop = frappe.db.get_value(
			"Hospitality Outlet", outlet, ["company", "property"]
		) or (None, None)
		if company and outlet_company and outlet_company != company:
			frappe.throw(
				_("Outlet {0} belongs to Company {1}, not {2}.").format(outlet, outlet_company, company)
			)
		if prop and outlet_prop and outlet_prop != prop:
			frappe.throw(
				_("Outlet {0} belongs to Property {1}, not {2}.").format(outlet, outlet_prop, prop)
			)

	if company:
		if doc.meta.has_field("cost_center") and doc.get("cost_center"):
			cc_company = frappe.db.get_value("Cost Center", doc.cost_center, "company")
			if cc_company and cc_company != company:
				frappe.throw(
					_("Cost Center {0} belongs to Company {1}, not {2}.").format(
						doc.cost_center, cc_company, company
					)
				)
		if doc.meta.has_field("warehouse") and doc.get("warehouse"):
			wh_company = frappe.db.get_value("Warehouse", doc.warehouse, "company")
			if wh_company and wh_company != company:
				frappe.throw(
					_("Warehouse {0} belongs to Company {1}, not {2}.").format(
						doc.warehouse, wh_company, company
					)
				)
