import frappe


def execute():
	"""Idempotently migrate Menu Category records into native ERPNext Item Group."""
	if not frappe.db.table_exists("Menu Category"):
		return

	parent_group = frappe.db.get_value("Item Group", {"is_group": 1}, "name") or "All Item Groups"
	if not frappe.db.exists("Item Group", parent_group):
		return

	categories = frappe.get_all(
		"Menu Category",
		fields=["name", "category_name", "default_station", "display_order", "is_active"],
	)
	for cat in categories:
		group_name = cat.category_name or cat.name
		if not frappe.db.exists("Item Group", group_name):
			ig = frappe.new_doc("Item Group")
			ig.item_group_name = group_name
			ig.parent_item_group = parent_group
			ig.is_group = 0
			ig.vh_is_menu_category = 1
			ig.vh_default_station = cat.default_station
			ig.vh_display_order = cat.display_order or 10
			ig.insert(ignore_permissions=True)
		else:
			frappe.db.set_value(
				"Item Group",
				group_name,
				{
					"vh_is_menu_category": 1,
					"vh_default_station": cat.default_station,
					"vh_display_order": cat.display_order or 10,
				},
			)
