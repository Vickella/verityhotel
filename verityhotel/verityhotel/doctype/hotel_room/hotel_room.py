import frappe
from frappe import _
from frappe.model.document import Document

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions


class HotelRoom(Document):
	def validate(self):
		require_feature("enable_accommodation", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)
		if not self.room_name:
			self.room_name = f"Room {self.room_number}"
		if self.room_type and not self.default_billing_item:
			self.default_billing_item = frappe.db.get_value("Room Type", self.room_type, "default_item")
