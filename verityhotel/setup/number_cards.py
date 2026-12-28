import frappe


NUMBER_CARDS = [
	{
		"name": "VH Available Rooms",
		"label": "Available Rooms",
		"document_type": "Hotel Room",
		"function": "Count",
		"filters_json": '[["Hotel Room","operational_status","=","Available"]]',
		"color": "#16a34a",
		"feature": "enable_accommodation",
	},
	{
		"name": "VH Occupied Rooms",
		"label": "Occupied Rooms",
		"document_type": "Hotel Room",
		"function": "Count",
		"filters_json": '[["Hotel Room","operational_status","=","Occupied"]]',
		"color": "#dc2626",
		"feature": "enable_accommodation",
	},
	{
		"name": "VH Pending Housekeeping",
		"label": "Pending Housekeeping",
		"document_type": "Housekeeping Task",
		"function": "Count",
		"filters_json": '[["Housekeeping Task","status","in",["Pending","In Progress","Inspection Required"]]]',
		"color": "#d97706",
		"feature": "enable_housekeeping",
	},
	{
		"name": "VH Open Restaurant Orders",
		"label": "Open Orders",
		"document_type": "Restaurant Order",
		"function": "Count",
		"filters_json": '[["Restaurant Order","status","in",["Open","In Progress","Ready","Served","Awaiting Payment"]]]',
		"color": "#2563eb",
		"feature": "enable_restaurant",
	},
	{
		"name": "VH Pending Kitchen Orders",
		"label": "Pending Kitchen Orders",
		"document_type": "Kitchen Order Ticket",
		"function": "Count",
		"filters_json": '[["Kitchen Order Ticket","status","in",["New","Accepted","Preparing"]]]',
		"color": "#ea580c",
		"feature": "enable_kitchen_display",
	},
	{
		"name": "VH Upcoming Events",
		"label": "Upcoming Events",
		"document_type": "Event Booking",
		"function": "Count",
		"filters_json": '[["Event Booking","status","in",["Confirmed","In Progress"]]]',
		"color": "#7c3aed",
		"feature": "enable_catering_events",
	},
]


def ensure_number_cards():
	for card in NUMBER_CARDS:
		if not frappe.db.exists("Number Card", card["label"]):
			doc = frappe.new_doc("Number Card")
			doc.label = card["label"]
			doc.type = "Document Type"
			doc.document_type = card["document_type"]
			doc.function = card["function"]
			doc.filters_json = card["filters_json"]
			doc.color = card["color"]
			doc.is_public = 1
			doc.show_percentage_stats = 0
			doc.insert(ignore_permissions=True)
