import frappe
from frappe.utils import today


def send_arrival_departure_reminders():
	"""Log/notify upcoming arrivals and departures for active properties."""
	pass


def check_low_stock_and_expiry():
	"""Check low stock and expiring batches for hospitality warehouses."""
	pass


def generate_scheduled_housekeeping_tasks():
	"""Create stayover cleaning tasks for Checked In rooms when housekeeping is enabled."""
	for settings in frappe.get_all(
		"VerityHotel Settings",
		filters={"enable_accommodation": 1, "enable_housekeeping": 1},
		fields=["company"],
	):
		checked_in = frappe.get_all(
			"Hotel Reservation",
			filters={"company": settings.company, "status": "Checked In"},
			fields=["name", "property"],
		)
		for res in checked_in:
			rooms = frappe.get_all(
				"Reservation Room",
				filters={"parent": res.name, "status": "Checked In", "room": ["is", "set"]},
				pluck="room",
			)
			for rm in rooms:
				exists = frappe.db.exists(
					"Housekeeping Task",
					{
						"room": rm,
						"scheduled_date": today(),
						"task_type": "Stayover Cleaning",
						"status": ["!=", "Cancelled"],
					},
				)
				if not exists:
					frappe.get_doc(
						{
							"doctype": "Housekeeping Task",
							"company": settings.company,
							"property": res.property,
							"room": rm,
							"task_type": "Stayover Cleaning",
							"priority": "Medium",
							"scheduled_date": today(),
							"status": "Pending",
						}
					).insert(ignore_permissions=True)
