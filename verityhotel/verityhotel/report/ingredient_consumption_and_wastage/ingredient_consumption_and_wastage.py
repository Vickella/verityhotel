import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": _("Ingredient"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 160},
		{"label": _("Warehouse"), "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 180},
		{"label": _("POS / Sales Issued Qty"), "fieldname": "sales_qty", "fieldtype": "Float", "width": 150},
		{"label": _("Wastage / Spoilage Qty"), "fieldname": "wastage_qty", "fieldtype": "Float", "width": 150},
		{"label": _("Total Stock Value Out"), "fieldname": "total_value_out", "fieldtype": "Currency", "width": 150},
	]
	conds = ["sle.is_cancelled = 0", "sle.actual_qty < 0"]
	if filters.get("company"):
		conds.append("sle.company = %(company)s")
	if filters.get("warehouse"):
		conds.append("sle.warehouse = %(warehouse)s")
	if filters.get("from_date"):
		conds.append("sle.posting_date >= %(from_date)s")
	if filters.get("to_date"):
		conds.append("sle.posting_date <= %(to_date)s")

	rows = frappe.db.sql(
		f"""
		SELECT sle.item_code, sle.warehouse,
		       SUM(CASE WHEN sle.voucher_type = 'Sales Invoice' THEN ABS(sle.actual_qty) ELSE 0 END) AS sales_qty,
		       SUM(CASE WHEN sle.voucher_type = 'Stock Entry' THEN ABS(sle.actual_qty) ELSE 0 END) AS wastage_qty,
		       SUM(ABS(sle.stock_value_difference)) AS total_value_out
		FROM `tabStock Ledger Entry` sle
		WHERE {' AND '.join(conds)}
		GROUP BY sle.item_code, sle.warehouse
		ORDER BY total_value_out DESC
		""",
		filters,
		as_dict=True,
	)
	for r in rows:
		r["sales_qty"] = flt(r["sales_qty"], 3)
		r["wastage_qty"] = flt(r["wastage_qty"], 3)
		r["total_value_out"] = flt(r["total_value_out"], 2)
	return columns, rows
