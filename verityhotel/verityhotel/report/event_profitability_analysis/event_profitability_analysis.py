import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": _("Event"), "fieldname": "name", "fieldtype": "Link", "options": "Event Booking", "width": 140},
		{"label": _("Event Name"), "fieldname": "event_name", "fieldtype": "Data", "width": 170},
		{"label": _("Customer"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 150},
		{"label": _("Event Date"), "fieldname": "event_date", "fieldtype": "Date", "width": 100},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Attendees"), "fieldname": "attendees", "fieldtype": "Int", "width": 90},
		{"label": _("Contract Value"), "fieldname": "contract_value", "fieldtype": "Currency", "width": 120},
		{"label": _("Deposit Received"), "fieldname": "deposit_received", "fieldtype": "Currency", "width": 120},
		{"label": _("Outstanding"), "fieldname": "outstanding_balance", "fieldtype": "Currency", "width": 120},
		{"label": _("Rev / Attendee"), "fieldname": "rev_per_attendee", "fieldtype": "Currency", "width": 120},
	]
	conds = ["status != 'Cancelled'"]
	if filters.get("company"):
		conds.append("company = %(company)s")
	rows = frappe.db.sql(
		f"""
		SELECT name, event_name, customer, event_date, status,
		       COALESCE(NULLIF(actual_attendees, 0), expected_attendees) AS attendees,
		       contract_value, deposit_received, outstanding_balance
		FROM `tabEvent Booking`
		WHERE {' AND '.join(conds)}
		ORDER BY event_date DESC
		""",
		filters,
		as_dict=True,
	)
	for r in rows:
		r["rev_per_attendee"] = flt(flt(r.contract_value) / r.attendees, 2) if r.attendees else 0.0
	return columns, rows
