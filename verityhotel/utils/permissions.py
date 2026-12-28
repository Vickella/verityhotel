import frappe


def has_app_permission():
	if frappe.session.user == "Administrator":
		return True
	roles = set(frappe.get_roles(frappe.session.user))
	hospitality_roles = {
		"System Manager",
		"Hospitality Administrator",
		"Hotel Manager",
		"Receptionist",
		"Reservations Officer",
		"Housekeeping Supervisor",
		"Housekeeping Staff",
		"Restaurant Manager",
		"Waiter",
		"Cashier",
		"Kitchen Supervisor",
		"Kitchen Staff",
		"Bar Staff",
		"Catering Manager",
		"Event Coordinator",
		"Stores Officer",
		"Maintenance Officer",
	}
	return bool(roles & hospitality_roles)
