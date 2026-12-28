import frappe
from frappe import _
from frappe.model.document import Document


class HospitalityProperty(Document):
	def validate(self):
		if not self.currency and self.company:
			self.currency = frappe.db.get_value("Company", self.company, "default_currency")
		self._validate_company_links()

	def _validate_company_links(self):
		if self.cost_center:
			cc_co = frappe.db.get_value("Cost Center", self.cost_center, "company")
			if cc_co and cc_co != self.company:
				frappe.throw(_("Cost Center {0} must belong to Company {1}.").format(self.cost_center, self.company))

		for wh_field in ("main_warehouse", "kitchen_warehouse", "bar_warehouse", "housekeeping_warehouse"):
			wh = self.get(wh_field)
			if wh:
				wh_co = frappe.db.get_value("Warehouse", wh, "company")
				if wh_co and wh_co != self.company:
					frappe.throw(_("Warehouse {0} must belong to Company {1}.").format(wh, self.company))

		if self.default_pos_profile:
			pos_co = frappe.db.get_value("POS Profile", self.default_pos_profile, "company")
			if pos_co and pos_co != self.company:
				frappe.throw(
					_("POS Profile {0} must belong to Company {1}.").format(
						self.default_pos_profile, self.company
					)
				)

		for acc_field in (
			"accommodation_income_account",
			"restaurant_income_account",
			"bar_income_account",
			"catering_income_account",
			"laundry_income_account",
			"service_charge_account",
			"advance_deposit_account",
		):
			acc = self.get(acc_field)
			if acc:
				acc_co = frappe.db.get_value("Account", acc, "company")
				if acc_co and acc_co != self.company:
					frappe.throw(_("Account {0} must belong to Company {1}.").format(acc, self.company))
