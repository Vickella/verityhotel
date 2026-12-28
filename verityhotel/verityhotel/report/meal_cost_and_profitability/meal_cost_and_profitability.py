import frappe
from frappe import _

from verityhotel.restaurant.menu import calculate_meal_cost


def execute(filters=None):
	filters = filters or {}
	columns = [
		{"label": _("Meal Item"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 160},
		{"label": _("Item Name"), "fieldname": "item_name", "fieldtype": "Data", "width": 180},
		{"label": _("Selling Price"), "fieldname": "selling_price", "fieldtype": "Currency", "width": 120},
		{"label": _("Ingredient Cost"), "fieldname": "ingredient_cost", "fieldtype": "Currency", "width": 130},
		{"label": _("Gross Profit"), "fieldname": "gross_profit", "fieldtype": "Currency", "width": 120},
		{"label": _("Margin %"), "fieldname": "gross_profit_margin_pct", "fieldtype": "Percent", "width": 100},
		{"label": _("Food Cost %"), "fieldname": "food_cost_pct", "fieldtype": "Percent", "width": 110},
	]
	bundles = frappe.get_all("Product Bundle", fields=["new_item_code"])
	data = []
	for b in bundles:
		item_name = frappe.db.get_value("Item", b.new_item_code, "item_name")
		cost = calculate_meal_cost(
			b.new_item_code,
			warehouse=filters.get("warehouse"),
			price_list=filters.get("price_list"),
		)
		cost["item_name"] = item_name
		data.append(cost)
	return columns, data
