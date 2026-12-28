import frappe
from frappe import _
from frappe.utils import flt, today


@frappe.whitelist()
def record_meal_wastage(company, warehouse, item_code, qty, reason_type="Spoilage", remarks=None):
	"""Create and submit a native Material Issue Stock Entry for wasted/spoiled/cancelled meals.

	If item_code is a Product Bundle, deducts its component stock items from `warehouse`.
	If item_code is a stock item, deducts the stock item directly.
	"""
	qty = flt(qty)
	if qty <= 0:
		frappe.throw(_("Wastage quantity must be greater than zero."))

	se = frappe.new_doc("Stock Entry")
	se.stock_entry_type = "Material Issue"
	se.company = company
	se.posting_date = today()
	se.remarks = f"VerityHotel {reason_type}: {item_code} x {qty}. {remarks or ''}".strip()

	if frappe.db.exists("Product Bundle", {"new_item_code": item_code}):
		pb = frappe.get_doc("Product Bundle", {"new_item_code": item_code})
		for row in pb.items:
			is_stock = frappe.db.get_value("Item", row.item_code, "is_stock_item")
			if not is_stock:
				continue
			stock_uom = frappe.db.get_value("Item", row.item_code, "stock_uom")
			conv = 1.0
			if row.uom and stock_uom and row.uom != stock_uom:
				conv = flt(
					frappe.db.get_value(
						"UOM Conversion Detail",
						{"parent": row.item_code, "uom": row.uom},
						"conversion_factor",
					)
					or 1.0
				)
			se.append(
				"items",
				{
					"item_code": row.item_code,
					"qty": flt(row.qty) * qty * conv,
					"s_warehouse": warehouse,
					"uom": stock_uom,
				},
			)
	else:
		is_stock = frappe.db.get_value("Item", item_code, "is_stock_item")
		if not is_stock:
			frappe.throw(_("Item {0} is neither a Stock Item nor a Product Bundle.").format(item_code))
		se.append(
			"items",
			{
				"item_code": item_code,
				"qty": qty,
				"s_warehouse": warehouse,
			},
		)

	if not se.items:
		frappe.throw(_("No stock components found to issue for {0}.").format(item_code))

	se.insert(ignore_permissions=True)
	se.submit()
	return se.name
