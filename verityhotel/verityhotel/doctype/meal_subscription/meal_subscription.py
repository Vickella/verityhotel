import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, today

from verityhotel.utils.feature_guard import require_feature


class MealSubscription(Document):
	def validate(self):
		require_feature("enable_meal_plans", company=self.company)

	@frappe.whitelist()
	def record_meal(self, qty=1):
		if self.status != "Active":
			frappe.throw(_("Meal Subscription {0} is {1}.").format(self.name, self.status))
		if cint(self.meals_consumed) + cint(qty) > cint(self.meals_entitled):
			frappe.throw(_("Meal entitlement exceeded ({0}/{1}).").format(self.meals_consumed, self.meals_entitled))
		self.meals_consumed = cint(self.meals_consumed) + cint(qty)
		self.save(ignore_permissions=True)
		return self.meals_consumed

	@frappe.whitelist()
	def generate_consolidated_invoice(self, submit=1):
		plan = frappe.get_doc("Meal Plan", self.meal_plan)
		if not cint(self.meals_consumed):
			frappe.throw(_("No meals consumed to invoice."))
		net_rate = flt(plan.price_per_meal) * (1.0 - flt(plan.subsidy_percent) / 100.0)
		si = frappe.new_doc("Sales Invoice")
		si.company = self.company
		si.customer = self.customer
		si.posting_date = today()
		si.due_date = today()
		si.vh_transaction_type = "Canteen"
		si.append(
			"items",
			{
				"item_code": plan.item_code,
				"qty": cint(self.meals_consumed),
				"rate": flt(net_rate, 2),
			},
		)
		si.insert(ignore_permissions=True)
		if cint(submit):
			si.submit()
		return si.name
