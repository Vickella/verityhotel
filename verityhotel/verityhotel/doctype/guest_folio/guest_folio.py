import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, today

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions
from verityhotel.verityhotel.doctype.hospitality_audit_log.hospitality_audit_log import (
	log_hospitality_action,
)


class GuestFolio(Document):
	def validate(self):
		require_feature("enable_accommodation", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)
		self.recalculate_totals()

	def recalculate_totals(self):
		charges = 0.0
		discounts = 0.0
		payments = 0.0
		for row in self.entries:
			row.amount = flt(row.amount, 2)
			if row.entry_type == "Charge":
				charges += row.amount
			elif row.entry_type in ("Discount", "Adjustment"):
				discounts += row.amount
			elif row.entry_type in ("Deposit", "Payment"):
				payments += row.amount

		self.total_charges = flt(charges, 2)
		self.total_discounts = flt(discounts, 2)
		self.total_payments = flt(payments, 2)
		self.balance = flt(charges - discounts - payments, 2)

		if self.status != "Closed":
			if self.balance <= 0 and (charges > 0 or payments > 0):
				self.status = "Settled"
			elif payments > 0 and self.balance > 0:
				self.status = "Partially Settled"
			else:
				self.status = "Open"

	@frappe.whitelist()
	def add_charge(
		self,
		description,
		amount,
		category="Other",
		item_code=None,
		qty=1,
		rate=None,
		room=None,
		restaurant_order=None,
		sales_invoice=None,
		invoiced=0,
	):
		"""Add an operational charge row to the Guest Folio."""
		if self.status == "Closed":
			frappe.throw(_("Cannot add charges to a Closed Guest Folio."))

		amt = flt(amount, 2)
		if amt < 0:
			frappe.throw(_("Charge amount cannot be negative."))

		self.append(
			"entries",
			{
				"posting_date": today(),
				"entry_type": "Charge",
				"category": category,
				"description": description,
				"item_code": item_code,
				"room": room or self.room,
				"qty": flt(qty) or 1,
				"rate": flt(rate if rate is not None else amt, 2),
				"amount": amt,
				"invoiced": cint(invoiced),
				"sales_invoice": sales_invoice,
				"restaurant_order": restaurant_order,
			},
		)
		self.save(ignore_permissions=True)
		return self.balance

	@frappe.whitelist()
	def receive_payment(self, amount, mode_of_payment=None, reference_no=None, remarks=None, submit=1):
		"""Receive payment on Guest Folio, allocating to an unpaid Sales Invoice if present or recording an advance."""
		amt = flt(amount, 2)
		if amt <= 0:
			frappe.throw(_("Payment amount must be greater than zero."))
		if flt(self.balance) > 0 and amt > flt(self.balance) + 0.01:
			frappe.throw(_("Payment amount {0} exceeds folio balance of {1}.").format(amt, self.balance))

		if self.reservation:
			res_doc = frappe.get_doc("Hotel Reservation", self.reservation)
			return res_doc.receive_payment(
				amount=amt,
				mode_of_payment=mode_of_payment,
				reference_no=reference_no,
				remarks=remarks or f"Folio Payment for {self.name}",
				submit=submit,
			)

		prop = frappe.get_cached_doc("Hospitality Property", self.property)
		mop = mode_of_payment or prop.default_mode_of_payment or frappe.db.get_value(
			"Mode of Payment", {"enabled": 1}, "name"
		)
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
		pe.cost_center = prop.cost_center
		if reference_no:
			pe.reference_no = reference_no
			pe.reference_date = today()
		pe.vh_guest_folio = self.name
		pe.remarks = remarks or f"Folio Payment for {self.name}"
		pe.insert(ignore_permissions=True)
		if cint(submit):
			pe.submit()
		self.reload()
		return {"payment_entry": pe.name, "allocated_to_invoice": None}

	@frappe.whitelist()
	def generate_sales_invoice(self, submit=1, allocate_advances=1):
		"""Generate a native ERPNext Sales Invoice for all un-invoiced folio charges (idempotent per row)."""
		if self.status == "Closed":
			frappe.throw(_("Guest Folio {0} is already Closed.").format(self.name))

		uninvoiced = [r for r in self.entries if r.entry_type == "Charge" and not cint(r.invoiced)]
		if not uninvoiced:
			frappe.throw(_("No un-invoiced charges remain on Guest Folio {0}.").format(self.name))

		prop = frappe.get_cached_doc("Hospitality Property", self.property)
		si = frappe.new_doc("Sales Invoice")
		si.company = self.company
		si.customer = self.customer
		si.currency = self.currency or prop.currency
		si.posting_date = today()
		si.due_date = today()
		si.cost_center = prop.cost_center
		si.vh_transaction_type = "Accommodation"
		si.vh_property = self.property
		si.vh_reservation = self.reservation
		si.vh_guest_folio = self.name
		si.vh_guest = self.guest
		si.allocate_advances_automatically = cint(allocate_advances)

		if self.reservation:
			res = frappe.db.get_value(
				"Hotel Reservation",
				self.reservation,
				["arrival_date", "departure_date", "num_nights", "num_rooms"],
				as_dict=True,
			)
			if res:
				si.vh_arrival_date = res.arrival_date
				si.vh_departure_date = res.departure_date
				si.vh_num_nights = res.num_nights
				si.vh_num_rooms = res.num_rooms

		for r in uninvoiced:
			item_code = r.item_code or _get_default_folio_item(r.category, self.company)
			income_acc = _get_category_income_account(prop, r.category)
			si.append(
				"items",
				{
					"item_code": item_code,
					"item_name": r.description,
					"description": r.description,
					"qty": flt(r.qty) or 1,
					"rate": flt(r.rate or (r.amount / (flt(r.qty) or 1)), 2),
					"income_account": income_acc,
					"cost_center": prop.cost_center,
					"vh_room": r.room,
				},
			)

		# Apply folio-level discounts if any uninvoiced Discount rows exist
		discounts = sum(
			flt(r.amount)
			for r in self.entries
			if r.entry_type in ("Discount", "Adjustment") and not cint(r.invoiced)
		)
		if discounts > 0:
			si.apply_discount_on = "Net Total"
			si.discount_amount = flt(discounts, 2)

		si.insert(ignore_permissions=True)
		if cint(submit):
			si.submit()

		for r in uninvoiced:
			r.invoiced = 1
			r.sales_invoice = si.name
		for r in self.entries:
			if r.entry_type in ("Discount", "Adjustment") and not cint(r.invoiced):
				r.invoiced = 1
				r.sales_invoice = si.name

		self.save(ignore_permissions=True)
		return si.name

	@frappe.whitelist()
	def transfer_entry(self, entry_name, target_folio, reason=None):
		"""Transfer an un-invoiced charge entry to another open Guest Folio with audit logging."""
		target = frappe.get_doc("Guest Folio", target_folio)
		if target.company != self.company:
			frappe.throw(_("Cannot transfer folio entries across different companies."))
		if target.status == "Closed":
			frappe.throw(_("Target folio {0} is Closed.").format(target_folio))

		row = next((r for r in self.entries if r.name == entry_name), None)
		if not row:
			frappe.throw(_("Folio entry {0} not found.").format(entry_name))
		if cint(row.invoiced):
			frappe.throw(_("Cannot transfer an already-invoiced charge."))

		target.append(
			"entries",
			{
				"posting_date": row.posting_date,
				"entry_type": row.entry_type,
				"category": row.category,
				"description": row.description,
				"item_code": row.item_code,
				"room": row.room,
				"qty": row.qty,
				"rate": row.rate,
				"amount": row.amount,
				"restaurant_order": row.restaurant_order,
				"source_folio": self.name,
			},
		)
		target.save(ignore_permissions=True)

		self.entries.remove(row)
		self.save(ignore_permissions=True)

		log_hospitality_action(
			action_type="Folio Transfer",
			reference_doctype="Guest Folio",
			reference_name=self.name,
			original_value=f"{row.description} ({row.amount})",
			new_value=target.name,
			reason=reason,
			company=self.company,
			property_name=self.property,
		)
		return target.name


def _get_default_folio_item(category, company):
	"""Return a fallback service Item for folio charges if no explicit item_code was set."""
	existing = frappe.db.get_value("Item", {"vh_is_menu_item": 1, "is_stock_item": 0, "disabled": 0}, "name")
	if existing:
		return existing
	fallback = frappe.db.get_value("Item", {"is_stock_item": 0, "disabled": 0}, "name")
	if fallback:
		return fallback
	frappe.throw(_("No non-stock Service Item found to generate Sales Invoice for category {0}.").format(category))


def _get_category_income_account(prop, category):
	mapping = {
		"Accommodation": prop.accommodation_income_account,
		"Restaurant": prop.restaurant_income_account,
		"Room Service": prop.restaurant_income_account,
		"Bar": prop.bar_income_account,
		"Conference": prop.catering_income_account,
		"Laundry": prop.laundry_income_account,
	}
	return mapping.get(category) or prop.accommodation_income_account
