import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate, today

from verityhotel.utils.feature_guard import require_feature


class MealSubscription(Document):
	def validate(self):
		require_feature("enable_meal_plans", company=self.company)
		if self.valid_from and self.valid_to and getdate(self.valid_to) < getdate(self.valid_from):
			frappe.throw(_("Valid To date cannot be before Valid From date."))

	@frappe.whitelist()
	def record_meal(self, qty=1):
		if self.status != "Active":
			frappe.throw(_("Meal Subscription {0} is {1}.").format(self.name, self.status))
		if self.valid_to and getdate(today()) > getdate(self.valid_to):
			frappe.throw(_("Meal Subscription {0} expired on {1}.").format(self.name, self.valid_to))
		if cint(self.meals_consumed) + cint(qty) > cint(self.meals_entitled):
			frappe.throw(_("Meal entitlement exceeded ({0}/{1}).").format(self.meals_consumed, self.meals_entitled))
		self.meals_consumed = cint(self.meals_consumed) + cint(qty)
		self.save(ignore_permissions=True)
		return self.meals_consumed

	@frappe.whitelist()
	def generate_consolidated_invoice(self, submit=1):
		plan = frappe.get_doc("Meal Plan", self.meal_plan)
		billable_meals = cint(self.meals_consumed) - cint(self.invoiced_meals)
		if billable_meals <= 0:
			frappe.throw(_("No unbilled meals consumed to invoice (consumed: {0}, invoiced: {1}).").format(
				cint(self.meals_consumed), cint(self.invoiced_meals)
			))
		net_rate = flt(plan.price_per_meal) * (1.0 - flt(plan.subsidy_percent) / 100.0)
		si = frappe.new_doc("Sales Invoice")
		si.company = self.company
		si.customer = self.customer
		si.posting_date = today()
		si.due_date = today()
		si.vh_transaction_type = "Canteen"
		si.vh_property = plan.property
		si.vh_outlet = plan.outlet
		if plan.outlet:
			wh, cc = frappe.db.get_value("Hospitality Outlet", plan.outlet, ["warehouse", "cost_center"]) or (None, None)
			if wh:
				si.update_stock = 1
				si.set_warehouse = wh
			if cc:
				si.cost_center = cc
		si.append(
			"items",
			{
				"item_code": plan.item_code,
				"qty": billable_meals,
				"rate": flt(net_rate, 2),
			},
		)
		si.insert(ignore_permissions=True)
		if cint(submit):
			si.submit()
		self.invoiced_meals = cint(self.meals_consumed)
		self.last_invoice = si.name
		self.save(ignore_permissions=True)
		return si.name
