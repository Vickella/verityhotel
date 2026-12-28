import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, flt, now_datetime

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions


class NightAudit(Document):
	def validate(self):
		require_feature("enable_night_audit", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)

	@frappe.whitelist()
	def run_audit(self):
		"""Execute idempotent Night Audit checks for business_date."""
		if self.status == "Completed":
			return self.status

		self.status = "In Progress"
		self.in_house_count = frappe.db.count(
			"Hotel Reservation", {"property": self.property, "status": "Checked In"}
		)
		self.arrivals_count = frappe.db.count(
			"Hotel Reservation",
			{
				"property": self.property,
				"arrival_date": self.business_date,
				"status": ["in", ["Provisional Reservation", "Confirmed Reservation"]],
			},
		)
		self.departures_count = frappe.db.count(
			"Hotel Reservation",
			{"property": self.property, "departure_date": self.business_date, "status": "Checked In"},
		)
		self.unprocessed_no_shows = frappe.db.count(
			"Hotel Reservation",
			{
				"property": self.property,
				"arrival_date": ["<=", self.business_date],
				"status": ["in", ["Provisional Reservation", "Confirmed Reservation"]],
			},
		)
		self.unbilled_folios_count = frappe.db.count(
			"Guest Folio",
			{"property": self.property, "status": ["in", ["Open", "Partially Settled"]]},
		)

		room_rev = frappe.db.sql(
			"""
			SELECT COALESCE(SUM(base_grand_total), 0) FROM `tabSales Invoice`
			WHERE company = %s AND vh_property = %s AND posting_date = %s
			  AND docstatus = 1 AND vh_transaction_type = 'Accommodation'
			""",
			(self.company, self.property, self.business_date),
		)[0][0]
		rest_rev = frappe.db.sql(
			"""
			SELECT COALESCE(SUM(base_grand_total), 0) FROM `tabSales Invoice`
			WHERE company = %s AND vh_property = %s AND posting_date = %s
			  AND docstatus = 1 AND vh_transaction_type IN ('Restaurant', 'Bar', 'Room Service')
			""",
			(self.company, self.property, self.business_date),
		)[0][0]
		receipts = frappe.db.sql(
			"""
			SELECT COALESCE(SUM(paid_amount), 0) FROM `tabPayment Entry`
			WHERE company = %s AND posting_date = %s AND docstatus = 1 AND payment_type = 'Receive'
			""",
			(self.company, self.business_date),
		)[0][0]

		self.total_room_revenue = flt(room_rev, 2)
		self.total_restaurant_revenue = flt(rest_rev, 2)
		self.total_receipts = flt(receipts, 2)

		notes = []
		if self.unprocessed_no_shows:
			notes.append(f"{self.unprocessed_no_shows} reservation(s) past arrival date not checked in.")
		if self.departures_count:
			notes.append(f"{self.departures_count} expected departure(s) still Checked In.")
		self.discrepancy_notes = "\n".join(notes) if notes else "No operational discrepancies."

		self.status = "Completed"
		self.completed_by = frappe.session.user
		self.completed_at = now_datetime()
		self.save(ignore_permissions=True)

		# Advance Hospitality Business Date without altering ERPNext posting dates
		if frappe.db.exists("VerityHotel Settings", self.company):
			frappe.db.set_value(
				"VerityHotel Settings",
				self.company,
				"hospitality_business_date",
				add_days(self.business_date, 1),
			)
		return self.status
