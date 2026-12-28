import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": _("Room"), "fieldname": "name", "fieldtype": "Link", "options": "Hotel Room", "width": 160},
		{"label": _("Room No"), "fieldname": "room_number", "fieldtype": "Data", "width": 90},
		{"label": _("Property"), "fieldname": "property", "fieldtype": "Link", "options": "Hospitality Property", "width": 150},
		{"label": _("Room Type"), "fieldname": "room_type", "fieldtype": "Link", "options": "Room Type", "width": 140},
		{"label": _("Floor"), "fieldname": "floor_building", "fieldtype": "Data", "width": 100},
		{"label": _("Operational Status"), "fieldname": "operational_status", "fieldtype": "Data", "width": 140},
		{"label": _("Housekeeping Status"), "fieldname": "housekeeping_status", "fieldtype": "Data", "width": 150},
	]
	conds = ["1=1"]
	if filters.get("company"):
		conds.append("company = %(company)s")
	if filters.get("property"):
		conds.append("property = %(property)s")
	if filters.get("room_type"):
		conds.append("room_type = %(room_type)s")

	data = frappe.db.sql(
		f"""
		SELECT name, room_number, property, room_type, floor_building,
		       operational_status, housekeeping_status
		FROM `tabHotel Room`
		WHERE {' AND '.join(conds)}
		ORDER BY property, room_number ASC
		""",
		filters,
		as_dict=True,
	)
	return columns, data
