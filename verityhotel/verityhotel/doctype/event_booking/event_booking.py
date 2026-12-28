import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, today

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions


class EventBooking(Document):
	def validate(self):
		require_feature("enable_catering_events", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)
		self._validate_venue_conflict()
		self._calculate_totals()

	def _validate_venue_conflict(self):
		if not self.venue or self.status in ("Cancelled", "Completed"):
			return
		conflicts = frappe.db.sql(
			"""
			SELECT name, event_name FROM `tabEvent Booking`
			WHERE venue = %s
			  AND event_date = %s
			  AND status IN ('Confirmed', 'In Progress')
			  AND name != %s
			  AND start_time < %s
			  AND end_time > %s
			FOR UPDATE
			""",
			(self.venue, self.event_date, self.name or "", self.end_time, self.start_time),
			as_dict=True,
		)
		if conflicts and self.status in ("Confirmed", "In Progress"):
			frappe.throw(
				_("Venue {0} is already booked on {1} by {2} ({3}).").format(
					self.venue, self.event_date, conflicts[0].name, conflicts[0].event_name
				)
			)

	def _calculate_totals(self):
		total = 0.0
		for row in self.items:
			row.amount = flt(flt(row.qty) * flt(row.rate), 2)
			total += row.amount
		self.contract_value = flt(total, 2)
		self.outstanding_balance = flt(self.contract_value - flt(self.deposit_received), 2)

	@frappe.whitelist()
	def confirm_event(self):
		self.status = "Confirmed"
		self.save(ignore_permissions=True)
		return self.status

	@frappe.whitelist()
	def create_quotation(self):
		if self.quotation:
			return self.quotation
		qt = frappe.new_doc("Quotation")
		qt.company = self.company
		qt.quotation_to = "Customer"
		qt.party_name = self.customer
		qt.transaction_date = today()
		qt.vh_transaction_type = "Catering & Events"
		qt.vh_property = self.property
		qt.vh_event_booking = self.name
		for row in self.items:
			qt.append("items", {"item_code": row.item_code, "qty": row.qty, "rate": row.rate})
		qt.insert(ignore_permissions=True)
		self.db_set("quotation", qt.name)
		self.db_set("status", "Quotation")
		self.reload()
		return qt.name

	@frappe.whitelist()
	def create_deposit_payment_entry(self, amount, mode_of_payment=None, submit=1):
		amt = flt(amount, 2)
		if amt <= 0:
			frappe.throw(_("Deposit amount must be greater than zero."))
		mop = mode_of_payment or frappe.db.get_value("Mode of Payment", {"enabled": 1}, "name")
		paid_to = frappe.db.get_value(
			"Mode of Payment Account", {"parent": mop, "company": self.company}, "default_account"
		) or frappe.db.get_value("Company", self.company, "default_cash_account")
		paid_from = frappe.db.get_value("Company", self.company, "default_receivable_account")

		pe = frappe.new_doc("Payment Entry")
		pe.payment_type = "Receive"
		pe.company = self.company
		pe.posting_date = today()
		pe.mode_of_payment = mop
		pe.party_type = "Customer"
		pe.party = self.customer
		pe.paid_from = paid_from
		pe.paid_to = paid_to
		pe.paid_amount = amt
		pe.received_amount = amt
		pe.vh_event_booking = self.name
		pe.remarks = f"Event Deposit for {self.name} ({self.event_name})"
		pe.insert(ignore_permissions=True)
		if cint(submit):
			pe.submit()
			self.reload()
		return pe.name

	@frappe.whitelist()
	def complete_event(self):
		if self.status not in ("Confirmed", "In Progress"):
			frappe.throw(_("Only Confirmed or In Progress events can be marked Completed."))
		self.status = "Completed"
		self.save(ignore_permissions=True)
		return self.status

	@frappe.whitelist()
	def cancel_event(self, reason=None):
		if self.status == "Completed":
			frappe.throw(_("Cannot cancel a Completed event."))
		self.status = "Cancelled"
		if reason:
			self.notes = (self.notes + "\n" if self.notes else "") + f"Cancelled: {reason}"
		self.save(ignore_permissions=True)
		return self.status

	@frappe.whitelist()
	def generate_final_invoice(self, submit=1, allocate_advances=1):
		if self.sales_invoice and frappe.db.get_value("Sales Invoice", self.sales_invoice, "docstatus") == 1:
			return self.sales_invoice
		if not self.items:
			frappe.throw(_("Add items before generating an Event Invoice."))

		si = frappe.new_doc("Sales Invoice")
		si.company = self.company
		si.customer = self.customer
		si.posting_date = today()
		si.due_date = today()
		si.vh_transaction_type = "Catering & Events"
		si.vh_property = self.property
		si.vh_event_booking = self.name
		si.allocate_advances_automatically = cint(allocate_advances)

		prop = frappe.get_cached_doc("Hospitality Property", self.property) if self.property else None
		wh = None
		if self.property:
			wh = (
				frappe.db.get_value(
					"Hospitality Outlet", {"property": self.property, "outlet_type": "Catering"}, "warehouse"
				)
				or frappe.db.get_value(
					"Hospitality Outlet", {"property": self.property, "outlet_type": "Restaurant"}, "warehouse"
				)
				or frappe.db.get_value("Hospitality Outlet", {"property": self.property}, "warehouse")
			)
		if wh:
			si.update_stock = 1
			si.set_warehouse = wh
		for row in self.items:
			si.append(
				"items",
				{
					"item_code": row.item_code,
					"item_name": row.description,
					"qty": row.qty,
					"rate": row.rate,
					"income_account": prop.catering_income_account if prop else None,
					"cost_center": prop.cost_center if prop else None,
				},
			)
		si.insert(ignore_permissions=True)
		if cint(submit):
			si.submit()
		self.db_set("sales_invoice", si.name)
		return si.name
