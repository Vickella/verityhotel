import frappe
from frappe.model.document import Document

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions


class RatePlan(Document):
	def validate(self):
		require_feature("enable_accommodation", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)
		if not self.currency and self.company:
			self.currency = frappe.db.get_value("Company", self.company, "default_currency")
