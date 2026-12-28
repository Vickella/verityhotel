import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions
from verityhotel.verityhotel.doctype.hospitality_audit_log.hospitality_audit_log import (
	log_hospitality_action,
)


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
		self.status = "Inspection Required" if cint(require_inspection) else "Completed"
		if not cint(require_inspection):
			self.inspected_by = frappe.session.user
		self.save(ignore_permissions=True)
		return self.status

	@frappe.whitelist()
	def report_maintenance_issue(self, issue_description, block_room=0):
		if not issue_description:
			frappe.throw(_("Please provide a maintenance issue description."))
		self.add_comment("Comment", f"Maintenance Issue: {issue_description}")
		if cint(block_room) and self.room:
			frappe.db.set_value("Hotel Room", self.room, "operational_status", "Maintenance Block")
		log_hospitality_action(
			action_type="Maintenance Issue Reported",
			reference_doctype="Hotel Room",
			reference_name=self.room or self.name,
			original_value="Available",
			new_value="Maintenance Block" if cint(block_room) else "Issue Logged",
			reason=issue_description,
			company=self.company,
			property_name=self.property,
		)
		return "Maintenance Block" if cint(block_room) else "Logged"
