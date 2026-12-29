import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def get_custom_fields():
	sales_header_fields = [
		{
			"fieldname": "verityhotel_section",
			"fieldtype": "Section Break",
			"label": "VerityHotel Hospitality Details",
			"insert_after": "amended_from",
			"collapsible": 1,
		},
		{
			"fieldname": "vh_transaction_type",
			"fieldtype": "Select",
			"label": "Hospitality Transaction Type",
			"options": "\nAccommodation\nRestaurant\nBar\nRoom Service\nCatering & Events\nLaundry\nCanteen\nOther Hospitality",
			"insert_after": "verityhotel_section",
		},
		{
			"fieldname": "vh_property",
			"fieldtype": "Link",
			"label": "Hospitality Property",
			"options": "Hospitality Property",
			"insert_after": "vh_transaction_type",
		},
		{
			"fieldname": "vh_outlet",
			"fieldtype": "Link",
			"label": "Hospitality Outlet",
			"options": "Hospitality Outlet",
			"insert_after": "vh_property",
		},
		{
			"fieldname": "vh_reservation",
			"fieldtype": "Link",
			"label": "Hotel Reservation",
			"options": "Hotel Reservation",
			"insert_after": "vh_outlet",
		},
		{
			"fieldname": "vh_guest_folio",
			"fieldtype": "Link",
			"label": "Guest Folio",
			"options": "Guest Folio",
			"insert_after": "vh_reservation",
		},
		{
			"fieldname": "vh_col_break_1",
			"fieldtype": "Column Break",
			"insert_after": "vh_guest_folio",
		},
		{
			"fieldname": "vh_guest",
			"fieldtype": "Link",
			"label": "Guest Profile",
			"options": "Guest Profile",
			"insert_after": "vh_col_break_1",
		},
		{
			"fieldname": "vh_arrival_date",
			"fieldtype": "Date",
			"label": "Arrival Date",
			"insert_after": "vh_guest",
		},
		{
			"fieldname": "vh_departure_date",
			"fieldtype": "Date",
			"label": "Departure Date",
			"insert_after": "vh_arrival_date",
		},
		{
			"fieldname": "vh_num_nights",
			"fieldtype": "Int",
			"label": "Number of Nights",
			"insert_after": "vh_departure_date",
		},
		{
			"fieldname": "vh_num_rooms",
			"fieldtype": "Int",
			"label": "Number of Rooms",
			"insert_after": "vh_num_nights",
		},
		{
			"fieldname": "vh_num_guests",
			"fieldtype": "Int",
			"label": "Number of Guests",
			"insert_after": "vh_num_rooms",
		},
		{
			"fieldname": "vh_room_type",
			"fieldtype": "Link",
			"label": "Room Type",
			"options": "Room Type",
			"insert_after": "vh_num_guests",
		},
		{
			"fieldname": "vh_room",
			"fieldtype": "Link",
			"label": "Hotel Room",
			"options": "Hotel Room",
			"insert_after": "vh_room_type",
		},
		{
			"fieldname": "vh_restaurant_order",
			"fieldtype": "Link",
			"label": "Restaurant Order",
			"options": "Restaurant Order",
			"insert_after": "vh_room",
		},
		{
			"fieldname": "vh_event_booking",
			"fieldtype": "Link",
			"label": "Event Booking",
			"options": "Event Booking",
			"insert_after": "vh_restaurant_order",
		},
		{
			"fieldname": "vh_charged_to_room",
			"fieldtype": "Check",
			"label": "Charged to Room Folio",
			"insert_after": "vh_event_booking",
		},
	]

	return {
		"Item": [
			{
				"fieldname": "verityhotel_menu_section",
				"fieldtype": "Section Break",
				"label": "VerityHotel Menu & Hospitality",
				"insert_after": "disabled",
				"collapsible": 1,
			},
			{
				"fieldname": "vh_is_menu_item",
				"fieldtype": "Check",
				"label": "Is Hospitality Menu / Service Item",
				"insert_after": "verityhotel_menu_section",
			},
			{
				"fieldname": "vh_service_category",
				"fieldtype": "Select",
				"label": "Hospitality Service Category",
				"options": "\nFood & Beverage\nBeverage / Bar\nAccommodation\nConference & Events\nLaundry\nRoom Service\nDelivery\nRaw Ingredient",
				"insert_after": "vh_is_menu_item",
			},
			{
				"fieldname": "vh_menu_category",
				"fieldtype": "Link",
				"label": "Menu Category",
				"options": "Menu Category",
				"insert_after": "vh_service_category",
			},
			{
				"fieldname": "vh_preparation_station",
				"fieldtype": "Link",
				"label": "Preparation Station",
				"options": "Preparation Station",
				"insert_after": "vh_menu_category",
			},
			{
				"fieldname": "vh_prep_time_mins",
				"fieldtype": "Int",
				"label": "Preparation Time (Mins)",
				"insert_after": "vh_preparation_station",
			},
			{
				"fieldname": "vh_col_menu",
				"fieldtype": "Column Break",
				"insert_after": "vh_prep_time_mins",
			},
			{
				"fieldname": "vh_portion_size",
				"fieldtype": "Data",
				"label": "Portion Size",
				"insert_after": "vh_col_menu",
			},
			{
				"fieldname": "vh_sales_channels",
				"fieldtype": "Small Text",
				"label": "Available Sales Channels",
				"insert_after": "vh_portion_size",
			},
			{
				"fieldname": "vh_dietary_info",
				"fieldtype": "Data",
				"label": "Dietary Information",
				"insert_after": "vh_sales_channels",
			},
			{
				"fieldname": "vh_allergens",
				"fieldtype": "Data",
				"label": "Allergens",
				"insert_after": "vh_dietary_info",
			},
			{
				"fieldname": "vh_available_in_pos",
				"fieldtype": "Check",
				"label": "Available in VerityPOS",
				"default": "1",
				"insert_after": "vh_allergens",
			},
		],
		"Item Group": [
			{
				"fieldname": "verityhotel_menu_group_section",
				"fieldtype": "Section Break",
				"label": "VerityHotel Menu Category Settings",
				"insert_after": "is_group",
				"collapsible": 1,
			},
			{
				"fieldname": "vh_is_menu_category",
				"fieldtype": "Check",
				"label": "Is Hospitality Menu Category",
				"insert_after": "verityhotel_menu_group_section",
			},
			{
				"fieldname": "vh_default_station",
				"fieldtype": "Link",
				"label": "Default Preparation Station",
				"options": "Preparation Station",
				"insert_after": "vh_is_menu_category",
			},
			{
				"fieldname": "vh_display_order",
				"fieldtype": "Int",
				"label": "Menu Display Order",
				"default": "10",
				"insert_after": "vh_default_station",
			},
		],
		"Customer": [
			{
				"fieldname": "vh_loyalty_points",
				"fieldtype": "Float",
				"label": "Hospitality Loyalty Points",
				"insert_after": "customer_group",
				"read_only": 1,
			},
			{
				"fieldname": "vh_is_corporate_hospitality",
				"fieldtype": "Check",
				"label": "Approved Corporate Hospitality Account",
				"insert_after": "vh_loyalty_points",
			},
		],
		"Quotation": sales_header_fields,
		"Sales Order": sales_header_fields,
		"Sales Invoice": sales_header_fields,
		"POS Invoice": sales_header_fields,
		"Sales Invoice Item": [
			{
				"fieldname": "vh_room",
				"fieldtype": "Link",
				"label": "Hotel Room",
				"options": "Hotel Room",
				"insert_after": "item_code",
			},
			{
				"fieldname": "vh_nights",
				"fieldtype": "Int",
				"label": "Nights",
				"insert_after": "vh_room",
			},
			{
				"fieldname": "vh_rooms_count",
				"fieldtype": "Int",
				"label": "Rooms",
				"insert_after": "vh_nights",
			},
			{
				"fieldname": "vh_rate_per_night",
				"fieldtype": "Currency",
				"label": "Rate Per Night",
				"insert_after": "vh_rooms_count",
			},
		],
		"Payment Entry": [
			{
				"fieldname": "vh_reservation",
				"fieldtype": "Link",
				"label": "Hotel Reservation",
				"options": "Hotel Reservation",
				"insert_after": "remarks",
			},
			{
				"fieldname": "vh_guest_folio",
				"fieldtype": "Link",
				"label": "Guest Folio",
				"options": "Guest Folio",
				"insert_after": "vh_reservation",
			},
			{
				"fieldname": "vh_event_booking",
				"fieldtype": "Link",
				"label": "Event Booking",
				"options": "Event Booking",
				"insert_after": "vh_guest_folio",
			},
		],
		"POS Profile": [
			{
				"fieldname": "vh_property",
				"fieldtype": "Link",
				"label": "Hospitality Property",
				"options": "Hospitality Property",
				"insert_after": "company",
			},
			{
				"fieldname": "vh_outlet",
				"fieldtype": "Link",
				"label": "Hospitality Outlet",
				"options": "Hospitality Outlet",
				"insert_after": "vh_property",
			},
			{
				"fieldname": "vh_filter_hospitality_items",
				"fieldtype": "Check",
				"label": "Filter Only Hospitality / Menu Items",
				"insert_after": "vh_outlet",
			},
		],
		"Task": [
			{
				"fieldname": "vh_property",
				"fieldtype": "Link",
				"label": "Hospitality Property",
				"options": "Hospitality Property",
				"insert_after": "company",
			},
			{
				"fieldname": "vh_room",
				"fieldtype": "Link",
				"label": "Hotel Room",
				"options": "Hotel Room",
				"insert_after": "vh_property",
			},
		],
		"Asset": [
			{
				"fieldname": "vh_property",
				"fieldtype": "Link",
				"label": "Hospitality Property",
				"options": "Hospitality Property",
				"insert_after": "company",
			},
			{
				"fieldname": "vh_room",
				"fieldtype": "Link",
				"label": "Hotel Room",
				"options": "Hotel Room",
				"insert_after": "vh_property",
			},
		],
	}


def ensure_custom_fields():
	create_custom_fields(get_custom_fields(), update=True)
