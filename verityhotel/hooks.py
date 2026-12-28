app_name = "verityhotel"
app_title = "VerityHotel"
app_publisher = "VerityCore Consultancy (Private) Limited"
app_description = "Enterprise Hospitality and Food Service Management System for Frappe v15 and ERPNext v15"
app_email = "devs@veritycore.co.zw"
app_license = "mit"
required_apps = ["frappe", "erpnext"]

add_to_apps_screen = [
	{
		"name": "verityhotel",
		"logo": "/assets/verityhotel/images/verityhotel-icon.svg",
		"title": "VerityHotel",
		"route": "/app/verityhotel",
		"has_permission": "verityhotel.utils.permissions.has_app_permission",
	}
]

app_include_css = "/assets/verityhotel/css/verityhotel.css"
app_include_js = "/assets/verityhotel/js/verityhotel.js"

after_install = "verityhotel.install.after_install"
after_migrate = "verityhotel.install.after_migrate"

doctype_js = {
	"Item": "public/js/doctype/item.js",
	"Customer": "public/js/doctype/customer.js",
	"Quotation": "public/js/doctype/sales_doc.js",
	"Sales Order": "public/js/doctype/sales_doc.js",
	"Sales Invoice": "public/js/doctype/sales_doc.js",
	"POS Profile": "public/js/doctype/pos_profile.js",
}

doc_events = {
	"Sales Invoice": {
		"validate": "verityhotel.integrations.sales_hooks.validate_sales_invoice",
		"on_submit": "verityhotel.integrations.sales_hooks.on_submit_sales_invoice",
		"on_cancel": "verityhotel.integrations.sales_hooks.on_cancel_sales_invoice",
	},
	"POS Invoice": {
		"validate": "verityhotel.integrations.sales_hooks.validate_pos_invoice",
		"on_submit": "verityhotel.integrations.sales_hooks.on_submit_pos_invoice",
		"on_cancel": "verityhotel.integrations.sales_hooks.on_cancel_pos_invoice",
	},
	"Payment Entry": {
		"on_submit": "verityhotel.integrations.sales_hooks.on_submit_payment_entry",
		"on_cancel": "verityhotel.integrations.sales_hooks.on_cancel_payment_entry",
	},
	"Task": {
		"on_update": "verityhotel.integrations.task_hooks.on_update_task",
	},
	"Asset Maintenance": {
		"on_update": "verityhotel.integrations.asset_hooks.on_update_asset_maintenance",
	},
	"Hotel Room": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Hotel Reservation": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Guest Folio": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Event Booking": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Restaurant Order": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Restaurant Table": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Table Reservation": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Kitchen Order Ticket": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Housekeeping Task": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Laundry Request": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Lost and Found": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Meal Subscription": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
	"Night Audit": {"before_save": "verityhotel.utils.title_service.set_human_readable_title"},
}

scheduler_events = {
	"hourly": [
		"verityhotel.tasks.hourly.expire_provisional_reservations",
		"verityhotel.tasks.hourly.flag_delayed_kitchen_tickets",
	],
	"daily": [
		"verityhotel.tasks.daily.send_arrival_departure_reminders",
		"verityhotel.tasks.daily.check_low_stock_and_expiry",
		"verityhotel.tasks.daily.generate_scheduled_housekeeping_tasks",
	],
}
