import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 150},
		{"label": _("Property"), "fieldname": "vh_property", "fieldtype": "Link", "options": "Hospitality Property", "width": 150},
		{"label": _("Outlet"), "fieldname": "vh_outlet", "fieldtype": "Link", "options": "Hospitality Outlet", "width": 150},
		{"label": _("Revenue Stream"), "fieldname": "vh_transaction_type", "fieldtype": "Data", "width": 140},
		{"label": _("Invoices"), "fieldname": "invoice_count", "fieldtype": "Int", "width": 90},
		{"label": _("Net Revenue"), "fieldname": "base_net_total", "fieldtype": "Currency", "width": 130},
		{"label": _("Gross Revenue (Incl. Tax)"), "fieldname": "base_grand_total", "fieldtype": "Currency", "width": 150},
	]
	conds = ["docstatus = 1", "COALESCE(vh_transaction_type, '') != ''"]
	if filters.get("company"):
		conds.append("company = %(company)s")
	if filters.get("from_date"):
		conds.append("posting_date >= %(from_date)s")
	if filters.get("to_date"):
		conds.append("posting_date <= %(to_date)s")

	data = frappe.db.sql(
		f"""
		SELECT company, vh_property, vh_outlet, vh_transaction_type,
		       COUNT(name) AS invoice_count,
		       SUM(base_net_total) AS base_net_total,
		       SUM(base_grand_total) AS base_grand_total
		FROM `tabSales Invoice`
		WHERE {' AND '.join(conds)}
		GROUP BY company, vh_property, vh_outlet, vh_transaction_type
		ORDER BY base_net_total DESC
		""",
		filters,
		as_dict=True,
	)
	return columns, data
