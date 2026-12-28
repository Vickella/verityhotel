import frappe
from frappe import _
from frappe.utils import flt, today

from verityhotel.utils.feature_guard import require_feature


@frappe.whitelist()
def get_front_desk_dashboard(property_name=None, company=None, as_of_date=None):
	"""Return operational room board, arrivals, departures, and in-house summary for Front Desk."""
	date = as_of_date or today()
	if not property_name:
		filters = {"is_active": 1}
		if company:
			filters["company"] = company
		property_name = frappe.db.get_value("Hospitality Property", filters, "name")
	if not property_name:
		return {"property": None, "rooms": [], "arrivals": [], "departures": [], "in_house": [], "kpis": {}}

	company = company or frappe.db.get_value("Hospitality Property", property_name, "company")
	require_feature("enable_accommodation", company=company, property_name=property_name)

	rooms = frappe.get_all(
		"Hotel Room",
		filters={"property": property_name},
		fields=[
			"name",
			"room_number",
			"room_name",
			"room_type",
			"floor_building",
			"operational_status",
			"housekeeping_status",
			"default_billing_item",
		],
		order_by="room_number asc",
	)

	arrivals = frappe.get_all(
		"Hotel Reservation",
		filters={
			"property": property_name,
			"arrival_date": date,
			"status": ["in", ["Provisional Reservation", "Confirmed Reservation"]],
		},
		fields=[
			"name",
			"customer",
			"guest",
			"arrival_date",
			"departure_date",
			"num_rooms",
			"total_amount",
			"outstanding_balance",
			"status",
		],
		order_by="creation asc",
	)

	departures = frappe.get_all(
		"Hotel Reservation",
		filters={
			"property": property_name,
			"departure_date": date,
			"status": "Checked In",
		},
		fields=[
			"name",
			"customer",
			"guest",
			"arrival_date",
			"departure_date",
			"guest_folio",
			"total_amount",
			"outstanding_balance",
			"status",
		],
		order_by="creation asc",
	)

	in_house = frappe.get_all(
		"Hotel Reservation",
		filters={
			"property": property_name,
			"status": "Checked In",
		},
		fields=[
			"name",
			"customer",
			"guest",
			"arrival_date",
			"departure_date",
			"guest_folio",
			"total_amount",
			"outstanding_balance",
		],
	)

	open_folios = frappe.get_all(
		"Guest Folio",
		filters={"property": property_name, "status": ["in", ["Open", "Partially Settled"]]},
		fields=["name", "balance"],
	)
	total_outstanding = sum(flt(f.balance) for f in open_folios)

	kpis = {
		"total_rooms": len(rooms),
		"available_rooms": sum(1 for r in rooms if r.operational_status == "Available"),
		"occupied_rooms": sum(1 for r in rooms if r.operational_status == "Occupied"),
		"dirty_rooms": sum(1 for r in rooms if r.housekeeping_status in ("Dirty", "Cleaning in Progress")),
		"oos_rooms": sum(1 for r in rooms if r.operational_status in ("Out of Service", "Maintenance Block")),
		"arrivals_today": len(arrivals),
		"departures_today": len(departures),
		"in_house_count": len(in_house),
		"outstanding_balances": flt(total_outstanding, 2),
	}

	return {
		"property": property_name,
		"company": company,
		"date": date,
		"rooms": rooms,
		"arrivals": arrivals,
		"departures": departures,
		"in_house": in_house,
		"kpis": kpis,
	}
