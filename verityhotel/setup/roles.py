import frappe

HOSPITALITY_ROLES = [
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
]


def ensure_roles():
	for role_name in HOSPITALITY_ROLES:
		if not frappe.db.exists("Role", role_name):
			doc = frappe.get_doc(
				{
					"doctype": "Role",
					"role_name": role_name,
					"desk_access": 1,
				}
			)
			doc.insert(ignore_permissions=True)
