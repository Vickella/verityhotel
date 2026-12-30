import frappe
from frappe.utils import cint

from verityhotel.setup.number_cards import NUMBER_CARDS, ensure_number_cards


LEGACY_CHART_NAMES = [
	"VH Reservations by Status",
	"VH Room Housekeeping Status",
	"VH Restaurant Orders by Status",
	"VH Event Bookings by Status",
]

DASHBOARD_CHARTS = [
	{
		"chart_name": "Reservations by Status",
		"chart_type": "Group By",
		"document_type": "Hotel Reservation",
		"group_by_based_on": "status",
		"group_by_type": "Count",
		"type": "Bar",
		"color": "#2563eb",
		"feature": "enable_accommodation",
	},
	{
		"chart_name": "Room Housekeeping Status",
		"chart_type": "Group By",
		"document_type": "Hotel Room",
		"group_by_based_on": "housekeeping_status",
		"group_by_type": "Count",
		"type": "Bar",
		"color": "#16a34a",
		"feature": "enable_housekeeping",
	},
	{
		"chart_name": "Restaurant Orders by Status",
		"chart_type": "Group By",
		"document_type": "Restaurant Order",
		"group_by_based_on": "status",
		"group_by_type": "Count",
		"type": "Bar",
		"color": "#ea580c",
		"feature": "enable_restaurant",
	},
	{
		"chart_name": "Event Bookings by Status",
		"chart_type": "Group By",
		"document_type": "Event Booking",
		"group_by_based_on": "status",
		"group_by_type": "Count",
		"type": "Bar",
		"color": "#7c3aed",
		"feature": "enable_catering_events",
	},
]


def ensure_dashboard(company=None):
	"""Create or update the dedicated VerityHotel Dashboard based on enabled features."""
	ensure_number_cards()

	settings = None
	if company and frappe.db.exists("VerityHotel Settings", company):
		settings = frappe.get_cached_doc("VerityHotel Settings", company)
	else:
		first = frappe.db.get_value("VerityHotel Settings", {}, "name")
		if first:
			settings = frappe.get_cached_doc("VerityHotel Settings", first)

	acc_on = cint(settings.enable_accommodation) if settings else 1
	rest_on = cint(settings.enable_restaurant) if settings else 1
	evt_on = cint(settings.enable_catering_events) if settings else 1
	hk_on = (cint(settings.enable_housekeeping) and acc_on) if settings else 1
	kds_on = (cint(settings.enable_kitchen_display) and rest_on) if settings else 1

	def _is_enabled(feat):
		return (
			(feat == "enable_accommodation" and acc_on)
			or (feat == "enable_housekeeping" and hk_on)
			or (feat == "enable_restaurant" and rest_on)
			or (feat == "enable_kitchen_display" and kds_on)
			or (feat == "enable_catering_events" and evt_on)
		)

	active_charts = []
	for ch in DASHBOARD_CHARTS:
		if frappe.db.exists("Dashboard Chart", ch["chart_name"]):
			doc = frappe.get_doc("Dashboard Chart", ch["chart_name"])
			if doc.type != ch["type"] or doc.currency:
				doc.type = ch["type"]
				doc.currency = ""
				doc.save(ignore_permissions=True)
		else:
			doc = frappe.new_doc("Dashboard Chart")
			doc.chart_name = ch["chart_name"]
			doc.chart_type = ch["chart_type"]
			doc.document_type = ch["document_type"]
			doc.group_by_based_on = ch["group_by_based_on"]
			doc.group_by_type = ch["group_by_type"]
			doc.type = ch["type"]
			doc.color = ch["color"]
			doc.currency = ""
			doc.filters_json = "[]"
			doc.dynamic_filters_json = "[]"
			doc.is_public = 1
			doc.module = "VerityHotel"
			doc.insert(ignore_permissions=True)
		if _is_enabled(ch["feature"]):
			active_charts.append({"chart": ch["chart_name"], "width": "Half"})

	active_cards = []
	for nc in NUMBER_CARDS:
		if _is_enabled(nc["feature"]):
			active_cards.append({"card": nc["label"]})

	dash_name = "VerityHotel Dashboard"
	if frappe.db.exists("Dashboard", dash_name):
		dash = frappe.get_doc("Dashboard", dash_name)
		dash.cards = []
		dash.charts = []
	else:
		dash = frappe.new_doc("Dashboard")
		dash.dashboard_name = dash_name
		dash.module = "VerityHotel"
		dash.is_default = 0
		dash.is_standard = 0

	for c in active_cards:
		dash.append("cards", c)
	for ch in active_charts:
		dash.append("charts", ch)
	dash.save(ignore_permissions=True)

	# Clean up legacy VH-prefixed charts after Dashboard no longer references them
	for old_name in LEGACY_CHART_NAMES:
		if frappe.db.exists("Dashboard Chart", old_name):
			frappe.delete_doc("Dashboard Chart", old_name, force=True, ignore_permissions=True)

	return dash_name
