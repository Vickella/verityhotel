import frappe
from frappe import _
from frappe.model.document import Document

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions


class RoomType(Document):
	def validate(self):
		require_feature("enable_accommodation", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)
		if not self.currency and self.property:
			self.currency = frappe.db.get_value("Hospitality Property", self.property, "currency")
		if not self.currency and self.company:
			self.currency = frappe.db.get_value("Company", self.company, "default_currency")
		for row in self.get("rate_rules") or []:
			row.room_type = self.name
		if self.default_item:
			is_stock = frappe.db.get_value("Item", self.default_item, "is_stock_item")
			if is_stock:
				frappe.throw(
					_("Default Billing Item {0} for Room Type should be a non-stock service item.").format(
						self.default_item
					)
				)
