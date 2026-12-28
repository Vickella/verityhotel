from frappe.model.document import Document

from verityhotel.utils.feature_guard import require_feature


class MenuCategory(Document):
	def validate(self):
		require_feature("enable_restaurant", company=self.company)
