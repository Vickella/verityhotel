import json
import frappe
from frappe import _
from frappe.utils import flt


@frappe.whitelist()
def calculate_meal_cost(item_code, warehouse=None, price_list=None):
	"""Calculate estimated meal cost and margin from native Product Bundle components."""
	if not frappe.db.exists("Product Bundle", {"new_item_code": item_code}):
		selling_price = _get_selling_price(item_code, price_list)
		val_rate = flt(frappe.db.get_value("Item", item_code, "valuation_rate"))
		gp = flt(selling_price - val_rate, 2)
		return {
			"item_code": item_code,
			"is_bundle": False,
			"ingredient_cost": val_rate,
			"selling_price": selling_price,
			"gross_profit": gp,
			"gross_profit_margin_pct": flt((gp / selling_price * 100.0) if selling_price else 0.0, 2),
			"food_cost_pct": flt((val_rate / selling_price * 100.0) if selling_price else 0.0, 2),
			"components": [],
		}

	pb = frappe.get_doc("Product Bundle", {"new_item_code": item_code})
	components = []
	total_cost = 0.0

	for row in pb.items:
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
		stock_qty = flt(row.qty) * conv
		unit_cost = 0.0
		if warehouse:
			unit_cost = flt(
				frappe.db.get_value(
					"Bin", {"item_code": row.item_code, "warehouse": warehouse}, "valuation_rate"
				)
			)
		if not unit_cost:
			unit_cost = flt(frappe.db.get_value("Item", row.item_code, "valuation_rate"))
		if not unit_cost:
			unit_cost = flt(frappe.db.get_value("Item", row.item_code, "last_purchase_rate"))

		comp_cost = flt(stock_qty * unit_cost, 4)
		total_cost += comp_cost
		components.append(
			{
				"item_code": row.item_code,
				"qty": flt(row.qty),
				"uom": row.uom or stock_uom,
				"stock_qty": stock_qty,
				"unit_cost": unit_cost,
				"total_cost": flt(comp_cost, 2),
			}
		)

	total_cost = flt(total_cost, 2)
	selling_price = _get_selling_price(item_code, price_list)
	gp = flt(selling_price - total_cost, 2)
	margin_pct = flt((gp / selling_price * 100.0) if selling_price else 0.0, 2)
	food_cost_pct = flt((total_cost / selling_price * 100.0) if selling_price else 0.0, 2)

	return {
		"item_code": item_code,
		"is_bundle": True,
		"ingredient_cost": total_cost,
		"selling_price": selling_price,
		"gross_profit": gp,
		"gross_profit_margin_pct": margin_pct,
		"food_cost_pct": food_cost_pct,
		"components": components,
	}


def _get_selling_price(item_code, price_list=None):
	filters = {"item_code": item_code, "selling": 1}
	if price_list:
		filters["price_list"] = price_list
	rate = frappe.db.get_value("Item Price", filters, "price_list_rate")
	if rate is None and price_list:
		rate = frappe.db.get_value("Item Price", {"item_code": item_code, "selling": 1}, "price_list_rate")
	if rate is None:
		rate = frappe.db.get_value("Item", item_code, "standard_rate")
	return flt(rate, 2)


@frappe.whitelist()
def create_or_update_meal(
	item_code,
	item_name,
	item_group,
	selling_price,
	price_list,
	menu_category=None,
	preparation_station=None,
	components=None,
):
	"""Simplified meal setup creating/updating a non-stock Item, Item Price, and Product Bundle."""
	if isinstance(components, str):
		components = json.loads(components)

	if frappe.db.exists("Item", item_code):
		item = frappe.get_doc("Item", item_code)
	else:
		item = frappe.new_doc("Item")
		item.item_code = item_code

	item.item_name = item_name
	item.item_group = item_group
	item.is_stock_item = 0
	item.is_sales_item = 1
	item.vh_is_menu_item = 1
	item.vh_service_category = "Food & Beverage"
	item.vh_menu_category = menu_category
	item.vh_preparation_station = preparation_station
	item.vh_available_in_pos = 1
	item.save(ignore_permissions=True)

	existing_ip = frappe.db.get_value(
		"Item Price", {"item_code": item.name, "price_list": price_list, "selling": 1}, "name"
	)
	if existing_ip:
		frappe.db.set_value("Item Price", existing_ip, "price_list_rate", flt(selling_price))
	else:
		ip = frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": item.name,
				"price_list": price_list,
				"selling": 1,
				"price_list_rate": flt(selling_price),
			}
		)
		ip.insert(ignore_permissions=True)

	if components:
		if frappe.db.exists("Product Bundle", {"new_item_code": item.name}):
			pb = frappe.get_doc("Product Bundle", {"new_item_code": item.name})
			pb.items = []
		else:
			pb = frappe.new_doc("Product Bundle")
			pb.new_item_code = item.name
		for c in components:
			stock_uom = frappe.db.get_value("Item", c["item_code"], "stock_uom")
			req_uom = c.get("uom") or stock_uom
			qty_in_stock_uom = flt(c["qty"])
			if req_uom and stock_uom and req_uom != stock_uom:
				conv = flt(
					frappe.db.get_value(
						"UOM Conversion Detail",
						{"parent": c["item_code"], "uom": req_uom},
						"conversion_factor",
					)
					or 1.0
				)
				qty_in_stock_uom = flt(c["qty"]) * conv
			pb.append(
				"items",
				{
					"item_code": c["item_code"],
					"qty": qty_in_stock_uom,
					"uom": stock_uom,
				},
			)
		pb.save(ignore_permissions=True)

	return calculate_meal_cost(item.name, price_list=price_list)
