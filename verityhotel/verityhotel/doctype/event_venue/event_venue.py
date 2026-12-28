from frappe.model.document import Document

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions


class EventVenue(Document):
	def validate(self):
		require_feature("enable_catering_events", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)
