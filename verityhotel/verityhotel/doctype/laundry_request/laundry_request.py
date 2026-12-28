import frappe
from frappe.model.document import Document
from frappe.utils import cint, flt

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions


class LaundryRequest(Document):
	def validate(self):
		require_feature("enable_laundry", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)
		total = 0.0
		for row in self.items:
			row.amount = flt(flt(row.qty) * flt(row.rate), 2)
			total += row.amount
		self.total_amount = flt(total, 2)

	@frappe.whitelist()
	def post_to_guest_folio(self):
		if self.laundry_type != "Billable Guest Laundry" or not self.guest_folio:
			return None
		if cint(self.posted_to_folio):
			return self.guest_folio
		folio = frappe.get_doc("Guest Folio", self.guest_folio)
		for row in self.items:
			folio.add_charge(
				description=f"Laundry: {row.description or row.item_code} ({self.name})",
				amount=row.amount,
				category="Laundry",
				item_code=row.item_code,
				qty=row.qty,
				rate=row.rate,
				room=self.room,
			)
		self.db_set("posted_to_folio", 1)
		return folio.name
