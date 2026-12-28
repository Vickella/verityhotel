import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime


class HospitalityAuditLog(Document):
	pass


def log_hospitality_action(
	action_type,
	reference_doctype=None,
	reference_name=None,
	original_value=None,
	new_value=None,
	reason=None,
	approved_by=None,
	company=None,
	property_name=None,
):
	"""Write an immutable server-side audit log entry for sensitive hospitality actions."""
	doc = frappe.get_doc(
		{
			"doctype": "Hospitality Audit Log",
			"company": company,
			"property": property_name,
			"action_type": action_type,
			"reference_doctype": reference_doctype,
			"reference_name": reference_name,
			"user": frappe.session.user,
			"approved_by": approved_by,
			"action_timestamp": now_datetime(),
			"original_value": str(original_value) if original_value is not None else "",
			"new_value": str(new_value) if new_value is not None else "",
			"reason": reason or "",
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name
