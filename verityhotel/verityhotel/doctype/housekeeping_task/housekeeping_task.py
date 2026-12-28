import frappe
from frappe.model.document import Document

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions


class HousekeepingTask(Document):
	def validate(self):
		require_feature("enable_housekeeping", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)

	def on_update(self):
		self._sync_room_housekeeping_status()

	def _sync_room_housekeeping_status(self):
		if not self.room:
			return
		mapping = {
			"In Progress": "Cleaning in Progress",
			"Inspection Required": "Inspection Required",
			"Completed": "Ready for Occupancy",
		}
		new_hk_status = mapping.get(self.status)
		if new_hk_status:
			frappe.db.set_value("Hotel Room", self.room, "housekeeping_status", new_hk_status)

	@frappe.whitelist()
	def complete_cleaning(self, require_inspection=0):
		self.status = "Inspection Required" if int(require_inspection) else "Completed"
		if not int(require_inspection):
			self.inspected_by = frappe.session.user
		self.save(ignore_permissions=True)
		return self.status
