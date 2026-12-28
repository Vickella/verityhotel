import frappe
from frappe import _
from frappe.model.document import Document

from verityhotel.utils.feature_guard import validate_company_dimensions


class HospitalityOutlet(Document):
	def validate(self):
		if self.property and not self.company:
			self.company = frappe.db.get_value("Hospitality Property", self.property, "company")
		if self.property and not self.branch:
			self.branch = frappe.db.get_value("Hospitality Property", self.property, "branch")
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)
		if self.pos_profile:
			pos_co = frappe.db.get_value("POS Profile", self.pos_profile, "company")
			if pos_co and pos_co != self.company:
				frappe.throw(_("POS Profile {0} must belong to Company {1}.").format(self.pos_profile, self.company))
		if self.income_account:
			acc_co = frappe.db.get_value("Account", self.income_account, "company")
			if acc_co and acc_co != self.company:
				frappe.throw(_("Income Account {0} must belong to Company {1}.").format(self.income_account, self.company))
