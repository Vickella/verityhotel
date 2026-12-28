import frappe
from frappe.utils import add_to_date, now_datetime


def expire_provisional_reservations():
	"""Expire Provisional Reservations past their configured expiry window."""
	for settings_name in frappe.get_all("VerityHotel Settings", filters={"enable_accommodation": 1}, pluck="name"):
		hours = frappe.db.get_value("VerityHotel Settings", settings_name, "provisional_expiry_hours") or 24
		cutoff = add_to_date(now_datetime(), hours=-int(hours))
		expired = frappe.get_all(
			"Hotel Reservation",
			filters={
				"company": settings_name,
				"status": "Provisional Reservation",
				"creation": ["<", cutoff],
				"deposit_received": 0,
			},
			pluck="name",
		)
		for name in expired:
			frappe.db.set_value("Hotel Reservation", name, "status", "Expired")


def flag_delayed_kitchen_tickets():
	"""Log delayed Kitchen Order Tickets (> 25 mins in New/Preparing)."""
	cutoff = add_to_date(now_datetime(), minutes=-25)
	delayed = frappe.get_all(
		"Kitchen Order Ticket",
		filters={"status": ["in", ["New", "Accepted", "Preparing"]], "submission_time": ["<", cutoff]},
		fields=["name", "restaurant_order", "station_label"],
	)
	if delayed:
		frappe.logger("verityhotel").info(f"Delayed KOTs: {[d.name for d in delayed]}")
