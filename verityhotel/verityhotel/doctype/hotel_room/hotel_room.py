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
		if self.room_type:
			rt = frappe.get_cached_doc("Room Type", self.room_type)
			if not self.get("override_room_type_defaults"):
				self.max_adults = rt.max_adults
				self.max_children = rt.max_children
				self.bed_configuration = rt.default_bed_configuration
				self.default_billing_item = rt.default_item
				self.amenities = rt.amenities
				if rt.get("amenity_items"):
					self.set("amenity_items", [{"amenity": a.amenity} for a in rt.amenity_items])
			elif not self.default_billing_item:
				self.default_billing_item = rt.default_item
