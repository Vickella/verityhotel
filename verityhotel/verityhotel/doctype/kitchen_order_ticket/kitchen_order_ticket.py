import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime

from verityhotel.utils.feature_guard import require_feature


class KitchenOrderTicket(Document):
	def validate(self):
		require_feature("enable_kitchen_display", company=self.company, property_name=self.property)

	@frappe.whitelist()
	def advance_status(self, new_status):
		self.status = new_status
		for row in self.items:
			row.status = new_status
			if row.order_item_ref:
				frappe.db.set_value("Restaurant Order Item", row.order_item_ref, "kot_status", new_status)
		if new_status in ("Ready", "Served"):
			self.completed_time = now_datetime()
		self.save(ignore_permissions=True)

		if self.restaurant_order:
			if new_status == "Preparing":
				curr_status = frappe.db.get_value("Restaurant Order", self.restaurant_order, "status")
				if curr_status == "Open":
					frappe.db.set_value("Restaurant Order", self.restaurant_order, "status", "In Progress")
			elif new_status == "Ready":
				pending = frappe.db.count(
					"Kitchen Order Ticket",
					{
						"restaurant_order": self.restaurant_order,
						"status": ["in", ["New", "Accepted", "Preparing"]],
					},
				)
				if not pending:
					frappe.db.set_value("Restaurant Order", self.restaurant_order, "status", "Ready")
			elif new_status == "Served":
				pending = frappe.db.count(
					"Kitchen Order Ticket",
					{
						"restaurant_order": self.restaurant_order,
						"status": ["in", ["New", "Accepted", "Preparing", "Ready"]],
					},
				)
				if not pending:
					frappe.db.set_value("Restaurant Order", self.restaurant_order, "status", "Served")
		return self.status
