import json
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, now_datetime

from verityhotel.utils.feature_guard import get_settings, require_feature, validate_company_dimensions
from verityhotel.verityhotel.doctype.hospitality_audit_log.hospitality_audit_log import (
	log_hospitality_action,
)


class RestaurantOrder(Document):
	def validate(self):
		require_feature("enable_restaurant", company=self.company, property_name=self.property)
		if self.order_type == "Room Service":
			require_feature("enable_room_service", company=self.company, property_name=self.property)
		if self.order_type == "Delivery":
			require_feature("enable_food_delivery", company=self.company, property_name=self.property)
		if self.order_type == "Bar":
			require_feature("enable_bar_management", company=self.company, property_name=self.property)

		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field="outlet")
		self._recalculate_totals()

	def on_update(self):
		if self.table:
			if self.status in ("Paid", "Charged to Room", "Cancelled"):
				curr = frappe.db.get_value("Restaurant Table", self.table, "current_order")
				if curr == self.name:
					frappe.db.set_value(
						"Restaurant Table",
						self.table,
						{"status": "Available", "current_order": None},
					)
			elif self.status in ("Open", "In Progress", "Ready", "Served", "Awaiting Payment"):
				tbl_status = "Awaiting Payment" if self.status == "Awaiting Payment" else "Order in Progress"
				frappe.db.set_value(
					"Restaurant Table",
					self.table,
					{"status": tbl_status, "current_order": self.name},
				)

	def _recalculate_totals(self):
		subtotal = 0.0
		price_list = frappe.db.get_value("Hospitality Outlet", self.outlet, "price_list")
		for row in self.items:
			if cint(row.is_voided) or cint(row.is_complimentary):
				row.amount = 0.0
				continue
			if not flt(row.rate) and row.item_code:
				rate = None
				if price_list:
					rate = frappe.db.get_value(
						"Item Price",
						{"item_code": row.item_code, "price_list": price_list, "selling": 1},
						"price_list_rate",
					)
				if rate is None:
					rate = frappe.db.get_value("Item", row.item_code, "standard_rate") or 0.0
				row.rate = flt(rate, 2)
			row.amount = flt(flt(row.qty) * flt(row.rate), 2)
			subtotal += row.amount

		self.subtotal = flt(subtotal, 2)
		if flt(self.discount_percent) > 0:
			self.discount_amount = flt(self.subtotal * flt(self.discount_percent) / 100.0, 2)

		settings = get_settings(company=self.company, property_name=self.property)
		if settings and flt(settings.default_service_charge_percent) and not flt(self.service_charge):
			self.service_charge = flt(
				(self.subtotal - flt(self.discount_amount))
				* flt(settings.default_service_charge_percent)
				/ 100.0,
				2,
			)

		self.total_amount = flt(max(0.0, self.subtotal - flt(self.discount_amount) + flt(self.service_charge)), 2)

	@frappe.whitelist()
	def send_to_kitchen(self):
		"""Idempotently create Kitchen Order Tickets grouped by preparation station for unsent items."""
		require_feature("enable_kitchen_display", company=self.company, property_name=self.property)

		unsent = [r for r in self.items if not cint(r.kot_sent) and not cint(r.is_voided)]
		if not unsent:
			return []

		by_station = {}
		for r in unsent:
			station = r.preparation_station or "Main Kitchen"
			by_station.setdefault(station, []).append(r)

		created_kots = []
		for station, rows in by_station.items():
			# Ensure Preparation Station exists or use null if not created
			station_link = station if frappe.db.exists("Preparation Station", station) else None
			idem_key = f"{self.name}::{station}::{','.join(r.name for r in rows)}"
			existing = frappe.db.get_value("Kitchen Order Ticket", {"idempotency_key": idem_key}, "name")
			if existing:
				created_kots.append(existing)
				continue

			kot = frappe.new_doc("Kitchen Order Ticket")
			kot.company = self.company
			kot.property = self.property
			kot.outlet = self.outlet
			kot.restaurant_order = self.name
			kot.table = self.table
			kot.order_type = self.order_type
			kot.preparation_station = station_link
			kot.station_label = station
			kot.submission_time = now_datetime()
			kot.allergy_alerts = self.allergy_notes
			kot.status = "New"
			kot.idempotency_key = idem_key
			for r in rows:
				kot.append(
					"items",
					{
						"item_code": r.item_code,
						"item_name": r.item_name,
						"qty": r.qty,
						"modifiers": r.modifiers,
						"notes": r.notes,
						"order_item_ref": r.name,
						"status": "New",
					},
				)
				r.kot_sent = 1
				r.kot_status = "New"
			kot.insert(ignore_permissions=True)
			created_kots.append(kot.name)

		if self.status == "Open":
			self.status = "In Progress"
		self.save(ignore_permissions=True)
		return created_kots

	@frappe.whitelist()
	def void_item(self, item_row_name, reason=None, approved_by=None):
		if not reason:
			frappe.throw(_("A reason is required to void an order item."))
		row = next((r for r in self.items if r.name == item_row_name), None)
		if not row:
			frappe.throw(_("Order item {0} not found.").format(item_row_name))
		orig = f"{row.item_code} x {row.qty} ({row.amount})"
		row.is_voided = 1
		row.kot_status = "Cancelled"
		row.amount = 0.0
		self.save(ignore_permissions=True)
		log_hospitality_action(
			action_type="Order Item Void",
			reference_doctype="Restaurant Order",
			reference_name=self.name,
			original_value=orig,
			new_value="Voided",
			reason=reason,
			approved_by=approved_by,
			company=self.company,
			property_name=self.property,
		)
		return self.total_amount

	@frappe.whitelist()
	def apply_discount(self, discount_percent, reason=None, approved_by=None):
		pct = flt(discount_percent)
		settings = get_settings(company=self.company, property_name=self.property)
		max_waiter = flt(settings.max_waiter_discount_percent) if settings else 5.0
		is_manager = bool(
			{"System Manager", "Hospitality Administrator", "Restaurant Manager", "Hotel Manager"}
			& set(frappe.get_roles())
		)
		if pct > max_waiter and not is_manager and not approved_by:
			frappe.throw(
				_("Discount of {0}% exceeds waiter limit ({1}%). Manager approval required.").format(
					pct, max_waiter
				),
				frappe.PermissionError,
			)
		old_pct = self.discount_percent
		self.discount_percent = pct
		self.save(ignore_permissions=True)
		log_hospitality_action(
			action_type="Order Discount",
			reference_doctype="Restaurant Order",
			reference_name=self.name,
			original_value=f"{old_pct}%",
			new_value=f"{pct}%",
			reason=reason,
			approved_by=approved_by,
			company=self.company,
			property_name=self.property,
		)
		return self.total_amount

	@frappe.whitelist()
	def transfer_table(self, new_table):
		if not new_table:
			frappe.throw(_("Target table is required."))
		old_table = self.table
		if old_table:
			frappe.db.set_value("Restaurant Table", old_table, {"status": "Available", "current_order": None})
		self.table = new_table
		self.save(ignore_permissions=True)
		return new_table

	@frappe.whitelist()
	def split_order(self, item_row_names):
		"""Split selected item rows into a new Restaurant Order."""
		if isinstance(item_row_names, str):
			item_row_names = json.loads(item_row_names)
		to_move = [r for r in self.items if r.name in item_row_names]
		if not to_move or len(to_move) >= len(self.items):
			frappe.throw(_("Select a subset of items to split into a new order."))

		new_order = frappe.new_doc("Restaurant Order")
		new_order.company = self.company
		new_order.property = self.property
		new_order.branch = self.branch
		new_order.outlet = self.outlet
		new_order.order_type = self.order_type
		new_order.table = self.table
		new_order.waiter = self.waiter
		new_order.customer = self.customer
		new_order.status = self.status
		new_order.split_from_order = self.name
		for r in to_move:
			new_order.append(
				"items",
				{
					"item_code": r.item_code,
					"item_name": r.item_name,
					"qty": r.qty,
					"rate": r.rate,
					"modifiers": r.modifiers,
					"notes": r.notes,
					"preparation_station": r.preparation_station,
					"kot_sent": r.kot_sent,
					"kot_status": r.kot_status,
				},
			)
			self.items.remove(r)

		self.save(ignore_permissions=True)
		new_order.insert(ignore_permissions=True)
		return new_order.name

	@frappe.whitelist()
	def charge_to_room(self, reservation=None, guest_folio=None):
		"""Charge this Restaurant Order to an active in-house Guest Folio (no duplicate revenue)."""
		require_feature("enable_room_service", company=self.company, property_name=self.property)
		if self.status in ("Paid", "Charged to Room", "Cancelled"):
			frappe.throw(_("Order {0} is already {1}.").format(self.name, self.status))

		res_name = reservation or self.reservation
		if not res_name and guest_folio:
			res_name = frappe.db.get_value("Guest Folio", guest_folio, "reservation")
		if not res_name:
			frappe.throw(_("An active Hotel Reservation is required to charge to room."))

		res_status, folio_name, res_cust = frappe.db.get_value(
			"Hotel Reservation", res_name, ["status", "guest_folio", "customer"]
		) or (None, None, None)
		if res_status != "Checked In":
			frappe.throw(_("Reservation {0} must be Checked In to accept room charges.").format(res_name))

		folio = frappe.get_doc("Guest Folio", guest_folio or folio_name)
		for row in self.items:
			if cint(row.is_voided) or cint(row.is_complimentary):
				continue
			folio.add_charge(
				description=f"Room Service ({self.name}): {row.item_name or row.item_code}",
				amount=row.amount,
				category="Room Service" if self.order_type == "Room Service" else "Restaurant",
				item_code=row.item_code,
				qty=row.qty,
				rate=row.rate,
				room=self.room,
				restaurant_order=self.name,
			)

		self.reservation = res_name
		self.guest_folio = folio.name
		self.customer = self.customer or res_cust
		self.status = "Charged to Room"
		self.save(ignore_permissions=True)
		return folio.name
