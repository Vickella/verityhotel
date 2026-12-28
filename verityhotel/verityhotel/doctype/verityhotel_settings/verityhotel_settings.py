import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, today

from verityhotel.utils.feature_guard import FEATURE_DEPENDENCIES


class VerityHotelSettings(Document):
	def validate(self):
		if not self.hospitality_business_date:
			self.hospitality_business_date = today()
		if not self.default_currency and self.company:
			self.default_currency = frappe.db.get_value("Company", self.company, "default_currency")

		self._validate_feature_dependencies()
		self._prevent_unsafe_deactivation()

	def on_update(self):
		frappe.clear_cache(doctype="VerityHotel Settings")
		try:
			from verityhotel.setup.workspace import sync_workspace_visibility

			sync_workspace_visibility(self.company)
		except Exception:
			pass

	def _validate_feature_dependencies(self):
		for feature, deps in FEATURE_DEPENDENCIES.items():
			if cint(self.get(feature)):
				for dep in deps:
					if not cint(self.get(dep)):
						frappe.throw(
							_("{0} requires {1} to be enabled.").format(
								self.meta.get_label(feature), self.meta.get_label(dep)
							)
						)

		if cint(self.enable_fiscalisation) and "frappe_fiscalisation" not in frappe.get_installed_apps():
			frappe.throw(
				_("Fiscalisation integration cannot be enabled because frappe_fiscalisation is not installed.")
			)

	def _prevent_unsafe_deactivation(self):
		if self.is_new():
			return
		prev = self.get_doc_before_save()
		if not prev:
			return

		if cint(prev.enable_accommodation) and not cint(self.enable_accommodation):
			if frappe.db.exists("DocType", "Hotel Reservation"):
				open_res = frappe.db.count(
					"Hotel Reservation",
					{
						"company": self.company,
						"status": ["in", ["Provisional Reservation", "Confirmed Reservation", "Checked In"]],
					},
				)
				if open_res:
					frappe.throw(
						_(
							"Cannot disable Accommodation while {0} active reservation(s) exist for {1}."
						).format(open_res, self.company)
					)

		if cint(prev.enable_restaurant) and not cint(self.enable_restaurant):
			if frappe.db.exists("DocType", "Restaurant Order"):
				open_orders = frappe.db.count(
					"Restaurant Order",
					{
						"company": self.company,
						"status": ["in", ["Open", "In Progress", "Ready", "Served", "Awaiting Payment"]],
					},
				)
				if open_orders:
					frappe.throw(
						_(
							"Cannot disable Restaurant Management while {0} open restaurant order(s) exist for {1}."
						).format(open_orders, self.company)
					)

		if cint(prev.enable_catering_events) and not cint(self.enable_catering_events):
			if frappe.db.exists("DocType", "Event Booking"):
				open_events = frappe.db.count(
					"Event Booking",
					{
						"company": self.company,
						"status": ["in", ["Quotation", "Confirmed", "In Progress"]],
					},
				)
				if open_events:
					frappe.throw(
						_(
							"Cannot disable Catering & Events while {0} active event booking(s) exist for {1}."
						).format(open_events, self.company)
					)
