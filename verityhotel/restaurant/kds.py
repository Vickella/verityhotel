import frappe

from verityhotel.utils.feature_guard import require_feature


@frappe.whitelist()
def get_active_kots(station=None, company=None):
	require_feature("enable_kitchen_display", company=company)
	filters = {"status": ["in", ["New", "Accepted", "Preparing", "Ready"]]}
	if station:
		filters["preparation_station"] = station
	if company:
		filters["company"] = company
	kots = frappe.get_all(
		"Kitchen Order Ticket",
		filters=filters,
		fields=["name", "restaurant_order", "table", "order_type", "station_label", "status", "submission_time", "priority"],
		order_by="creation asc",
	)
	for k in kots:
		k["items"] = frappe.get_all(
			"Kitchen Order Ticket Item",
			filters={"parent": k.name},
			fields=["item_code", "item_name", "qty", "modifiers", "notes", "status"],
		)
	return kots
