import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": _("Folio"), "fieldname": "name", "fieldtype": "Link", "options": "Guest Folio", "width": 150},
		{"label": _("Property"), "fieldname": "property", "fieldtype": "Link", "options": "Hospitality Property", "width": 150},
		{"label": _("Reservation"), "fieldname": "reservation", "fieldtype": "Link", "options": "Hotel Reservation", "width": 150},
		{"label": _("Customer"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 160},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("Total Charges"), "fieldname": "total_charges", "fieldtype": "Currency", "width": 120},
		{"label": _("Discounts"), "fieldname": "total_discounts", "fieldtype": "Currency", "width": 110},
		{"label": _("Payments / Deposits"), "fieldname": "total_payments", "fieldtype": "Currency", "width": 130},
		{"label": _("Balance"), "fieldname": "balance", "fieldtype": "Currency", "width": 120},
	]
	conds = ["1=1"]
	if filters.get("company"):
		conds.append("company = %(company)s")
	if filters.get("property"):
		conds.append("property = %(property)s")
	if filters.get("status"):
		conds.append("status = %(status)s")

	data = frappe.db.sql(
		f"""
		SELECT name, property, reservation, customer, status,
		       total_charges, total_discounts, total_payments, balance
		FROM `tabGuest Folio`
		WHERE {' AND '.join(conds)}
		ORDER BY modified DESC
		""",
		filters,
		as_dict=True,
	)
	return columns, data
