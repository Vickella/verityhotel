import frappe
from frappe.model.document import Document


class GuestProfile(Document):
	def validate(self):
		# Auto-resolve primary Contact from linked Customer if Contact is not explicitly set
		if self.customer and not self.contact:
			contact_name = frappe.db.get_value(
				"Dynamic Link",
				{"link_doctype": "Customer", "link_name": self.customer, "parenttype": "Contact"},
				"parent",
			)
			if contact_name:
				self.contact = contact_name

		# Auto-inherit email and phone from linked Contact / Customer to avoid duplicate entry
		if self.contact:
			c_email, c_mobile, c_phone = frappe.db.get_value(
				"Contact", self.contact, ["email_id", "mobile_no", "phone"]
			) or (None, None, None)
			if not self.email and c_email:
				self.email = c_email
			if not self.phone and (c_mobile or c_phone):
				self.phone = c_mobile or c_phone

		if self.customer and (not self.email or not self.phone):
			cust_email, cust_mobile = frappe.db.get_value(
				"Customer", self.customer, ["email_id", "mobile_no"]
			) or (None, None)
			if not self.email and cust_email:
				self.email = cust_email
			if not self.phone and cust_mobile:
				self.phone = cust_mobile


@frappe.whitelist()
def create_quick_guest(full_name, phone=None, email=None, customer=None, id_type=None, id_number=None):
	"""Create a Guest Profile quickly from Hotel Reservation without leaving the booking screen."""
	doc = frappe.new_doc("Guest Profile")
	doc.full_name = full_name
	doc.phone = phone
	doc.email = email
	doc.customer = customer
	doc.id_type = id_type
	doc.id_number = id_number
	doc.insert(ignore_permissions=True)
	return {"name": doc.name, "full_name": doc.full_name}
