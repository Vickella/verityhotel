import frappe
from frappe import _
from frappe.model.document import Document

from verityhotel.utils.feature_guard import require_feature, validate_company_dimensions


class TableReservation(Document):
	def validate(self):
		require_feature("enable_table_reservations", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field="outlet")
		if self.status == "Confirmed":
			conflict = frappe.db.exists(
				"Table Reservation",
				{
					"table": self.table,
					"reservation_date": self.reservation_date,
					"start_time": self.start_time,
					"status": ["in", ["Confirmed", "Seated"]],
					"name": ["!=", self.name],
				},
			)
			if conflict:
				frappe.throw(_("Table {0} already has a reservation at {1} on {2}.").format(
					self.table, self.start_time, self.reservation_date
				))
