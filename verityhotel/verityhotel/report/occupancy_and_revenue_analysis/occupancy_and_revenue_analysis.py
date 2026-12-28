import frappe
from frappe import _
from frappe.utils import date_diff, flt, getdate, today


def execute(filters=None):
	filters = filters or {}
	from_date = getdate(filters.get("from_date") or today())
	to_date = getdate(filters.get("to_date") or today())
	days = max(date_diff(to_date, from_date) + 1, 1)

	columns = [
		{"label": _("Property"), "fieldname": "property", "fieldtype": "Link", "options": "Hospitality Property", "width": 160},
		{"label": _("Room Type"), "fieldname": "room_type", "fieldtype": "Link", "options": "Room Type", "width": 150},
		{"label": _("Rooms"), "fieldname": "room_count", "fieldtype": "Int", "width": 80},
		{"label": _("Available Nights"), "fieldname": "available_nights", "fieldtype": "Int", "width": 120},
		{"label": _("Occupied Nights"), "fieldname": "occupied_nights", "fieldtype": "Int", "width": 120},
		{"label": _("Occupancy %"), "fieldname": "occupancy_pct", "fieldtype": "Percent", "width": 110},
		{"label": _("Room Revenue"), "fieldname": "room_revenue", "fieldtype": "Currency", "width": 130},
		{"label": _("ADR"), "fieldname": "adr", "fieldtype": "Currency", "width": 110},
		{"label": _("RevPAR"), "fieldname": "revpar", "fieldtype": "Currency", "width": 110},
	]

	prop_filter = {}
	if filters.get("company"):
		prop_filter["company"] = filters["company"]
	if filters.get("property"):
		prop_filter["property"] = filters["property"]

	room_groups = frappe.db.sql(
		"""
		SELECT property, room_type, COUNT(name) AS room_count
		FROM `tabHotel Room`
		WHERE operational_status NOT IN ('Out of Service', 'Maintenance Block')
		  {company_cond} {prop_cond}
		GROUP BY property, room_type
		""".format(
			company_cond="AND company = %(company)s" if filters.get("company") else "",
			prop_cond="AND property = %(property)s" if filters.get("property") else "",
		),
		filters,
		as_dict=True,
	)

	data = []
	for rg in room_groups:
		avail_nights = rg.room_count * days
		sold = frappe.db.sql(
			"""
			SELECT COALESCE(SUM(rr.nights), 0) AS nights, COALESCE(SUM(rr.amount), 0) AS rev
			FROM `tabReservation Room` rr
			INNER JOIN `tabHotel Reservation` hr ON hr.name = rr.parent
			WHERE hr.property = %s
			  AND rr.room_type = %s
			  AND hr.status IN ('Confirmed Reservation', 'Checked In', 'Checked Out', 'Closed')
			  AND hr.arrival_date <= %s
			  AND hr.departure_date >= %s
			""",
			(rg.property, rg.room_type, to_date, from_date),
			as_dict=True,
		)[0]

		occ_nights = int(sold.nights or 0)
		rev = flt(sold.rev, 2)
		occ_pct = flt((occ_nights / avail_nights * 100.0) if avail_nights else 0.0, 2)
		adr = flt((rev / occ_nights) if occ_nights else 0.0, 2)
		revpar = flt((rev / avail_nights) if avail_nights else 0.0, 2)

		data.append(
			{
				"property": rg.property,
				"room_type": rg.room_type,
				"room_count": rg.room_count,
				"available_nights": avail_nights,
				"occupied_nights": occ_nights,
				"occupancy_pct": occ_pct,
				"room_revenue": rev,
				"adr": adr,
				"revpar": revpar,
			}
		)

	return columns, data
