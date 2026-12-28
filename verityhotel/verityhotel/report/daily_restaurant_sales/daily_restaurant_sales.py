import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": _("Order"), "fieldname": "name", "fieldtype": "Link", "options": "Restaurant Order", "width": 150},
		{"label": _("Outlet"), "fieldname": "outlet", "fieldtype": "Link", "options": "Hospitality Outlet", "width": 150},
		{"label": _("Order Type"), "fieldname": "order_type", "fieldtype": "Data", "width": 110},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 120},
		{"label": _("Subtotal"), "fieldname": "subtotal", "fieldtype": "Currency", "width": 110},
		{"label": _("Discount"), "fieldname": "discount_amount", "fieldtype": "Currency", "width": 100},
		{"label": _("Total"), "fieldname": "total_amount", "fieldtype": "Currency", "width": 120},
		{"label": _("Sales Invoice"), "fieldname": "sales_invoice", "fieldtype": "Link", "options": "Sales Invoice", "width": 140},
	]
	conds = ["status != 'Cancelled'"]
	if filters.get("company"):
		conds.append("company = %(company)s")
	if filters.get("outlet"):
		conds.append("outlet = %(outlet)s")
	data = frappe.db.sql(
		f"""
		SELECT name, outlet, order_type, status, subtotal, discount_amount, total_amount, sales_invoice
		FROM `tabRestaurant Order`
		WHERE {' AND '.join(conds)}
		ORDER BY creation DESC
		""",
		filters,
		as_dict=True,
	)
	return columns, data
