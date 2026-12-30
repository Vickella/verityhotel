import json
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, date_diff, flt, getdate, now_datetime, today

from verityhotel.accommodation.availability import get_unavailable_rooms, validate_reservation_availability
from verityhotel.accommodation.rates import calculate_nightly_rates
from verityhotel.utils.feature_guard import get_settings, require_feature, validate_company_dimensions
from verityhotel.verityhotel.doctype.hospitality_audit_log.hospitality_audit_log import (
	log_hospitality_action,
)


class HotelReservation(Document):
	def validate(self):
		require_feature("enable_accommodation", company=self.company, property_name=self.property)
		validate_company_dimensions(self, company_field="company", property_field="property", outlet_field=None)
		self._validate_status_transition()
		self._sync_occupants_and_guests()
		self._validate_dates_and_calculate()
		self._validate_room_assignments()
		validate_reservation_availability(self, lock_for_update=True)

	def _validate_status_transition(self):
		if not self.is_new() and self.has_value_changed("status") and not getattr(self.flags, "via_workflow_action", False):
			frappe.throw(
				_(
					"Reservation Status is controlled by workflow actions (Confirm Reservation, Check In, Check Out, Cancel Reservation) and cannot be changed manually."
				)
			)

	def _sync_occupants_and_guests(self):
		"""Synchronise per-room occupants_json <-> guest_names <-> hidden Reservation Guest table."""
		# 1. Backfill occupants_json on rooms from legacy self.guests when needed
		has_any_json = any(getattr(r, "occupants_json", None) for r in self.rooms)
		if not has_any_json and self.guests and self.rooms:
			by_row = {}
			for g in self.guests:
				target_row = None
				if getattr(g, "reservation_room", None):
					target_row = next((r for r in self.rooms if r.name == g.reservation_room), None)
				if not target_row and g.room:
					target_row = next((r for r in self.rooms if r.room == g.room), None)
				if not target_row:
					target_row = self.rooms[0]
				by_row.setdefault(target_row.name, []).append(
					{
						"guest": g.guest,
						"guest_name": g.guest_name,
						"guest_type": getattr(g, "guest_type", None) or "Adult",
						"phone": g.phone,
						"id_number": g.id_number,
						"is_primary": cint(g.is_primary),
					}
				)
			for row in self.rooms:
				if row.name in by_row:
					row.occupants_json = json.dumps(by_row[row.name])

		# 2. Rebuild guest_names, adults/children counts, and system-managed self.guests
		rebuilt_guests = []
		primary_profile = self.guest
		for row in self.rooms:
			occ_list = []
			if row.has_value_changed("guest_names") and not row.has_value_changed("occupants_json"):
				raw_names = (row.guest_names or "").strip()
				if raw_names and raw_names != "Unassigned":
					existing_map = {}
					if getattr(row, "occupants_json", None):
						try:
							for o in json.loads(row.occupants_json) or []:
								if o.get("guest_name"):
									existing_map[o["guest_name"].strip().lower()] = o
						except Exception:
							pass
					for nm in [s.replace("(Primary)", "").strip() for s in raw_names.split(",") if s.strip()]:
						matched = existing_map.get(nm.lower())
						occ_list.append(
							matched
							if matched
							else {"guest_name": nm, "guest_type": "Adult", "is_primary": 0}
						)
					row.occupants_json = json.dumps(occ_list)
				else:
					row.occupants_json = "[]"
			elif getattr(row, "occupants_json", None):
				try:
					parsed = json.loads(row.occupants_json)
					if isinstance(parsed, list):
						occ_list = parsed
				except Exception:
					occ_list = []

			if occ_list:
				adults = sum(1 for o in occ_list if (o.get("guest_type") or "Adult") == "Adult")
				children = sum(1 for o in occ_list if o.get("guest_type") == "Child")
				row.adults = adults if (adults > 0 or children > 0) else cint(row.adults or 1)
				row.children = children
				names = []
				for o in occ_list:
					nm = (o.get("guest_name") or "").strip()
					if not nm and o.get("guest"):
						nm = frappe.db.get_value("Guest Profile", o.get("guest"), "full_name") or o.get("guest")
						o["guest_name"] = nm
					if nm:
						names.append(f"{nm} (Primary)" if cint(o.get("is_primary")) else nm)
					if cint(o.get("is_primary")) and o.get("guest") and not primary_profile:
						primary_profile = o.get("guest")
					rebuilt_guests.append(
						{
							"guest": o.get("guest"),
							"guest_name": nm or "Guest",
							"guest_type": o.get("guest_type") or "Adult",
							"room": row.room,
							"reservation_room": row.name,
							"is_primary": cint(o.get("is_primary")),
							"id_number": o.get("id_number"),
							"phone": o.get("phone"),
						}
					)
				row.guest_names = ", ".join(names) if names else "Unassigned"
			else:
				row.guest_names = row.guest_names or "Unassigned"

		if primary_profile and not self.guest:
			self.guest = primary_profile

		if rebuilt_guests or has_any_json:
			self.set("guests", [])
			for g in rebuilt_guests:
				self.append("guests", g)

	def _validate_dates_and_calculate(self):
		if getdate(self.departure_date) < getdate(self.arrival_date):
			frappe.throw(_("Departure Date cannot be before Arrival Date."))

		nights = date_diff(self.departure_date, self.arrival_date)
		self.num_nights = max(nights, 1)
		active_rooms = [r for r in self.rooms if r.status != "Cancelled"]
		self.num_rooms = len(active_rooms)

		total = 0.0
		total_adults = 0
		total_children = 0
		for row in self.rooms:
			row.nights = self.num_nights
			if row.status == "Cancelled":
				row.amount = 0.0
				continue
			if not flt(row.rate_per_night) and row.room_type:
				calc = calculate_nightly_rates(
					room_type=row.room_type,
					arrival_date=self.arrival_date,
					departure_date=self.departure_date,
					rate_plan=self.rate_plan,
					customer=self.customer,
					adults=row.adults or 1,
					children=row.children or 0,
					property_name=self.property,
				)
				row.rate_per_night = calc["average_rate"]
				row.amount = calc["total_amount"]
			else:
				row.amount = flt(flt(row.rate_per_night) * cint(row.nights), 2)

			total += flt(row.amount)
			total_adults += cint(row.adults or 0)
			total_children += cint(row.children or 0)

		for svc in self.services:
			svc.amount = flt(flt(svc.qty) * flt(svc.rate), 2)
			total += svc.amount

		accomm_total = sum(flt(r.amount) for r in self.rooms if r.status != "Cancelled")
		svc_total = sum(flt(s.amount) for s in self.services)
		self.accommodation_amount = flt(accomm_total, 2)
		self.additional_charges = flt(svc_total, 2)
		self.num_adults = total_adults if active_rooms else cint(self.num_adults or 1)
		self.num_children = total_children
		self.total_guests = cint(self.num_adults) + cint(self.num_children)
		self.total_amount = flt(total, 2)

		if self.name and frappe.db.exists("Hotel Reservation", self.name):
			inv_total = frappe.db.sql(
				"""
				SELECT COALESCE(SUM(grand_total), 0) FROM `tabSales Invoice`
				WHERE docstatus = 1 AND (vh_reservation = %s OR vh_guest_folio = %s)
				""",
				(self.name, self.guest_folio or ""),
			)[0][0]
			self.total_invoiced = flt(inv_total, 2)

		settings = get_settings(company=self.company, property_name=self.property)
		if settings and not flt(self.deposit_required) and settings.reservation_confirmation_policy == "Partial Deposit":
			self.deposit_required = flt(self.total_amount * flt(settings.default_deposit_percent) / 100.0, 2)
		elif settings and settings.reservation_confirmation_policy == "Full Payment":
			self.deposit_required = self.total_amount

		self.outstanding_balance = flt(self.total_amount - flt(self.deposit_received), 2)
		if flt(self.total_amount) > 0 and flt(self.outstanding_balance) <= 0.01:
			self.payment_status = "Paid"
		elif flt(self.deposit_received) > 0:
			self.payment_status = "Partially Paid"
		else:
			self.payment_status = "Unpaid"

	def _validate_room_assignments(self):
		seen_rooms = set()
		primary_guest_name = (
			frappe.db.get_value("Guest Profile", self.guest, "full_name") if self.guest else None
		)
		for idx, row in enumerate(self.rooms):
			if idx == 0 and primary_guest_name and (not row.guest_names or row.guest_names == "Unassigned"):
				row.guest_names = primary_guest_name
			if row.room:
				if row.room in seen_rooms:
					frappe.throw(_("Room {0} is assigned more than once in this reservation.").format(row.room))
				seen_rooms.add(row.room)
				rm_prop, rm_type = frappe.db.get_value("Hotel Room", row.room, ["property", "room_type"]) or (
					None,
					None,
				)
				if rm_prop != self.property:
					frappe.throw(_("Room {0} does not belong to Property {1}.").format(row.room, self.property))
				if not row.room_type:
					row.room_type = rm_type
			if row.room_type and row.status != "Cancelled":
				max_a, max_c = frappe.db.get_value("Room Type", row.room_type, ["max_adults", "max_children"]) or (0, 0)
				if cint(max_a) > 0 and cint(row.adults) > cint(max_a):
					frappe.throw(
						_("Row #{0}: Adults ({1}) exceeds {2} capacity ({3}).").format(
							row.idx, row.adults, row.room_type, max_a
						)
					)
				if cint(max_a) > 0 and cint(row.children) > cint(max_c):
					frappe.throw(
						_("Row #{0}: Children ({1}) exceeds {2} capacity ({3}).").format(
							row.idx, row.children, row.room_type, max_c
						)
					)

	@frappe.whitelist()
	def allocate_available_rooms(self, room_row_name=None):
		"""Auto-allocate available rooms to unassigned allocation rows based on property, room type, and dates."""
		if not (self.property and self.arrival_date and self.departure_date):
			frappe.throw(_("Property, Arrival Date, and Departure Date are required to allocate rooms."))

		unavailable = set(
			get_unavailable_rooms(
				self.property, self.arrival_date, self.departure_date, exclude_reservation=self.name
			)
		)
		for r in self.rooms:
			if r.room:
				unavailable.add(r.room)

		allocated_count = 0
		for row in self.rooms:
			if row.status == "Cancelled" or row.room:
				continue
			if room_row_name and row.name != room_row_name:
				continue
			candidates = frappe.get_all(
				"Hotel Room",
				filters={
					"property": self.property,
					"room_type": row.room_type,
					"operational_status": ["not in", ["Out of Service", "Maintenance Block"]],
				},
				pluck="name",
				order_by="name asc",
			)
			avail = next((c for c in candidates if c not in unavailable), None)
			if not avail:
				frappe.throw(
					_("No available {0} room found at {1} for {2} to {3}.").format(
						row.room_type, self.property, self.arrival_date, self.departure_date
					)
				)
			row.room = avail
			unavailable.add(avail)
			allocated_count += 1

		if allocated_count:
			self.save(ignore_permissions=True)
		return {"allocated": allocated_count}

	@frappe.whitelist()
	def confirm_reservation(self):
		if self.status not in ("Inquiry", "Quotation", "Provisional Reservation", "Waitlisted"):
			frappe.throw(_("Only Inquiry, Quotation, Provisional, or Waitlisted reservations can be confirmed."))

		settings = get_settings(company=self.company, property_name=self.property)
		policy = settings.reservation_confirmation_policy if settings else "No Advance Payment"

		if policy == "Partial Deposit" and flt(self.deposit_received) < flt(self.deposit_required):
			frappe.throw(
				_("Confirmation requires a deposit of {0} (received: {1}).").format(
					self.deposit_required, self.deposit_received
				)
			)
		elif policy == "Full Payment" and flt(self.deposit_received) < flt(self.total_amount):
			frappe.throw(_("Confirmation requires full payment of {0}.").format(self.total_amount))
		elif policy == "Approved Credit Customer":
			is_corp = frappe.db.get_value("Customer", self.customer, "vh_is_corporate_hospitality")
			if not is_corp:
				frappe.throw(_("Customer {0} is not an Approved Corporate Hospitality Account.").format(self.customer))
		elif policy == "Manager Approval":
			if not ({"System Manager", "Hospitality Administrator", "Hotel Manager"} & set(frappe.get_roles())):
				frappe.throw(_("Confirmation requires Hotel Manager approval."), frappe.PermissionError)

		self.flags.via_workflow_action = True
		self.status = "Confirmed Reservation"
		self.save(ignore_permissions=True)

		for row in self.rooms:
			if row.room:
				op_status = frappe.db.get_value("Hotel Room", row.room, "operational_status")
				if op_status == "Available":
					frappe.db.set_value("Hotel Room", row.room, "operational_status", "Reserved")
		return self.status

	@frappe.whitelist()
	def check_in_reservation(self, room_rows=None):
		if self.status not in ("Confirmed Reservation", "Provisional Reservation", "Checked In"):
			frappe.throw(_("Reservation must be Confirmed (or Provisional Walk-In) to Check In."))

		if isinstance(room_rows, str):
			room_rows = json.loads(room_rows)
		target_set = set(room_rows) if room_rows else None

		settings = get_settings(company=self.company, property_name=self.property)
		require_hk = cint(settings.require_housekeeping_clearance) if settings else 1

		target_rows = [
			r for r in self.rooms
			if r.status == "Reserved" and (target_set is None or r.name in target_set)
		]
		if not target_rows:
			frappe.throw(_("No Reserved rooms selected for Check-In."))

		for row in target_rows:
			if not row.room:
				frappe.throw(_("Please assign a specific room for Room Type {0} before Check-In.").format(row.room_type))
			rm = frappe.db.get_value(
				"Hotel Room", row.room, ["operational_status", "housekeeping_status"], as_dict=True
			)
			if rm.operational_status in ("Out of Service", "Maintenance Block"):
				frappe.throw(_("Room {0} is {1} and cannot be checked in.").format(row.room, rm.operational_status))
			if require_hk and rm.housekeeping_status in ("Dirty", "Cleaning in Progress"):
				frappe.throw(
					_("Room {0} housekeeping status is {1}. Clearance required before check-in.").format(
						row.room, rm.housekeeping_status
					)
				)

		# Create or fetch Guest Folio
		folio = self._ensure_guest_folio()

		# Post accommodation & pre-booked service charges to folio (marked un-invoiced)
		for row in target_rows:
			row.status = "Checked In"
			frappe.db.set_value("Hotel Room", row.room, "operational_status", "Occupied")
			item_code = frappe.db.get_value("Hotel Room", row.room, "default_billing_item")
			already_posted = any(
				e.category == "Accommodation" and e.room == row.room and flt(e.amount) == flt(row.amount)
				for e in folio.entries
			)
			if not already_posted:
				folio.add_charge(
					description=f"Accommodation: {row.room} ({row.nights} night(s) @ {row.rate_per_night})",
					amount=row.amount,
					category="Accommodation",
					item_code=item_code,
					qty=row.nights,
					rate=row.rate_per_night,
					room=row.room,
				)

		if self.status != "Checked In":
			for svc in self.services:
				already_svc = any(
					e.description == (svc.item_name or svc.item_code) and flt(e.amount) == flt(svc.amount)
					for e in folio.entries
				)
				if not already_svc:
					folio.add_charge(
						description=svc.item_name or svc.item_code,
						amount=svc.amount,
						category="Laundry" if svc.charge_type == "Laundry" else "Other",
						item_code=svc.item_code,
						qty=svc.qty,
						rate=svc.rate,
					)

		self.flags.via_workflow_action = True
		self.status = "Checked In"
		self.actual_arrival = self.actual_arrival or now_datetime()
		self.save(ignore_permissions=True)
		return folio.name

	@frappe.whitelist()
	def check_out_reservation(self, generate_invoice=1, allow_credit_checkout=0, room_rows=None):
		if self.status != "Checked In":
			frappe.throw(_("Only Checked In reservations can be checked out."))

		if isinstance(room_rows, str):
			room_rows = json.loads(room_rows)
		target_set = set(room_rows) if room_rows else None

		target_rows = [
			r for r in self.rooms
			if r.status == "Checked In" and (target_set is None or r.name in target_set)
		]
		if not target_rows:
			frappe.throw(_("No Checked In rooms selected for Check-Out."))

		remaining_active = [
			r for r in self.rooms
			if r.status in ("Reserved", "Checked In") and r not in target_rows
		]

		folio = frappe.get_doc("Guest Folio", self.guest_folio) if self.guest_folio else self._ensure_guest_folio()

		if cint(generate_invoice) and not remaining_active:
			uninvoiced = [r for r in folio.entries if r.entry_type == "Charge" and not cint(r.invoiced)]
			if uninvoiced:
				folio.generate_sales_invoice(submit=1, allocate_advances=1)
				folio.reload()

		if not remaining_active:
			is_corp = frappe.db.get_value("Customer", self.customer, "vh_is_corporate_hospitality")
			if flt(folio.balance) > 0.01 and not cint(allow_credit_checkout) and not is_corp:
				frappe.throw(
					_("Guest Folio {0} has an outstanding balance of {1}. Settle before check-out or authorise credit.").format(
						folio.name, folio.balance
					)
				)

		for row in target_rows:
			row.status = "Checked Out"
			if row.room:
				frappe.db.set_value(
					"Hotel Room",
					row.room,
					{"operational_status": "Available", "housekeeping_status": "Dirty"},
				)
				_create_housekeeping_task(
					property_name=self.property,
					company=self.company,
					room=row.room,
					task_type="Checkout Cleaning",
					priority="High",
				)

		if not remaining_active:
			self.flags.via_workflow_action = True
			self.status = "Checked Out"
			self.actual_departure = now_datetime()
		self.save(ignore_permissions=True)
		return folio.name

	@frappe.whitelist()
	def transfer_room(self, reservation_room_name, new_room, reason=None):
		if self.status not in ("Confirmed Reservation", "Checked In"):
			frappe.throw(_("Room transfer is only allowed for Confirmed or Checked In reservations."))

		row = next((r for r in self.rooms if r.name == reservation_room_name), None)
		if not row:
			frappe.throw(_("Reservation Room row {0} not found.").format(reservation_room_name))

		old_room = row.room
		row.room = new_room
		row.room_type = frappe.db.get_value("Hotel Room", new_room, "room_type") or row.room_type
		self.save(ignore_permissions=True)

		if self.status == "Checked In":
			if old_room:
				frappe.db.set_value(
					"Hotel Room", old_room, {"operational_status": "Available", "housekeeping_status": "Dirty"}
				)
				_create_housekeeping_task(
					property_name=self.property,
					company=self.company,
					room=old_room,
					task_type="Checkout Cleaning",
					priority="High",
				)
			frappe.db.set_value("Hotel Room", new_room, "operational_status", "Occupied")

		log_hospitality_action(
			action_type="Room Transfer",
			reference_doctype="Hotel Reservation",
			reference_name=self.name,
			original_value=old_room,
			new_value=new_room,
			reason=reason,
			company=self.company,
			property_name=self.property,
		)
		return new_room

	@frappe.whitelist()
	def extend_stay(self, new_departure_date):
		if self.status in ("Checked Out", "Closed", "Cancelled", "No-Show"):
			frappe.throw(_("Cannot extend a {0} reservation.").format(self.status))
		if getdate(new_departure_date) <= getdate(self.departure_date):
			frappe.throw(_("New departure date must be after current departure date {0}.").format(self.departure_date))

		old_dep = self.departure_date
		old_total = self.total_amount
		self.departure_date = new_departure_date
		self.save(ignore_permissions=True)

		# If already checked in, add incremental accommodation charge to folio
		if self.status == "Checked In" and self.guest_folio:
			diff_amt = flt(self.total_amount - old_total, 2)
			if diff_amt > 0:
				folio = frappe.get_doc("Guest Folio", self.guest_folio)
				folio.add_charge(
					description=f"Stay Extension ({old_dep} to {new_departure_date})",
					amount=diff_amt,
					category="Accommodation",
					qty=date_diff(new_departure_date, old_dep),
					rate=flt(diff_amt / max(date_diff(new_departure_date, old_dep), 1), 2),
				)
		return self.total_amount

	@frappe.whitelist()
	def cancel_reservation(self, reason=None):
		if self.status in ("Checked In", "Checked Out", "Closed"):
			frappe.throw(_("Cannot cancel a reservation that is already {0}.").format(self.status))
		old_status = self.status
		self.flags.via_workflow_action = True
		self.status = "Cancelled"
		self.cancellation_reason = reason
		for row in self.rooms:
			row.status = "Cancelled"
			if row.room and frappe.db.get_value("Hotel Room", row.room, "operational_status") == "Reserved":
				frappe.db.set_value("Hotel Room", row.room, "operational_status", "Available")
		self.save(ignore_permissions=True)
		log_hospitality_action(
			action_type="Booking Cancellation",
			reference_doctype="Hotel Reservation",
			reference_name=self.name,
			original_value=old_status,
			new_value="Cancelled",
			reason=reason,
			company=self.company,
			property_name=self.property,
		)

	@frappe.whitelist()
	def mark_no_show(self, reason=None):
		if self.status not in ("Provisional Reservation", "Confirmed Reservation"):
			frappe.throw(_("Only Provisional or Confirmed reservations can be marked No-Show."))
		self.flags.via_workflow_action = True
		self.status = "No-Show"
		self.cancellation_reason = reason or "Guest did not arrive"
		for row in self.rooms:
			if row.room and frappe.db.get_value("Hotel Room", row.room, "operational_status") == "Reserved":
				frappe.db.set_value("Hotel Room", row.room, "operational_status", "Available")
		self.save(ignore_permissions=True)

	@frappe.whitelist()
	def receive_payment(
		self,
		amount,
		mode_of_payment=None,
		paid_to=None,
		reference_no=None,
		reference_date=None,
		remarks=None,
		submit=1,
	):
		"""Intelligently receive payment: allocate to an outstanding Sales Invoice if one exists, else record Customer Advance."""
		amt = flt(amount, 2)
		if amt <= 0:
			frappe.throw(_("Payment amount must be greater than zero."))

		prop = frappe.get_cached_doc("Hospitality Property", self.property)
		mop = mode_of_payment or prop.default_mode_of_payment or frappe.db.get_value(
			"Mode of Payment", {"enabled": 1}, "name"
		)
		if not paid_to:
			paid_to = frappe.db.get_value(
				"Mode of Payment Account", {"parent": mop, "company": self.company}, "default_account"
			) or frappe.db.get_value("Company", self.company, "default_cash_account")

		# Check if an unpaid submitted Sales Invoice exists for this reservation / folio
		unpaid_si = frappe.db.sql(
			"""
			SELECT name, outstanding_amount FROM `tabSales Invoice`
			WHERE docstatus = 1 AND outstanding_amount > 0.01
			  AND (vh_reservation = %s OR (%s != '' AND vh_guest_folio = %s))
			ORDER BY posting_date ASC, creation ASC
			LIMIT 1
			""",
			(self.name, self.guest_folio or "", self.guest_folio or ""),
			as_dict=True,
		)

		if unpaid_si:
			si_name = unpaid_si[0].name
			si_out = flt(unpaid_si[0].outstanding_amount, 2)
			if amt > si_out + 0.01:
				frappe.throw(
					_("Payment amount {0} exceeds the outstanding invoice balance of {1} on {2}.").format(
						amt, si_out, si_name
					)
				)
			from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

			pe = get_payment_entry("Sales Invoice", si_name, party_amount=amt)
			pe.mode_of_payment = mop
			if paid_to:
				pe.paid_to = paid_to
			pe.posting_date = today()
			if reference_no:
				pe.reference_no = reference_no
				pe.reference_date = reference_date or today()
			pe.vh_reservation = self.name
			pe.vh_guest_folio = self.guest_folio
			pe.remarks = remarks or f"Payment for Invoice {si_name} (Reservation {self.name})"
			pe.insert(ignore_permissions=True)
			if cint(submit):
				pe.submit()
			if self.guest_folio:
				folio = frappe.get_doc("Guest Folio", self.guest_folio)
				if not any(e.payment_entry == pe.name for e in folio.entries):
					folio.append(
						"entries",
						{
							"posting_date": pe.posting_date,
							"entry_type": "Payment",
							"category": "Payment",
							"description": f"Payment Entry {pe.name} ({mop or ''})",
							"qty": 1,
							"rate": amt,
							"amount": amt,
							"payment_entry": pe.name,
							"sales_invoice": si_name,
						},
					)
					folio.save(ignore_permissions=True)
			self.reload()
			self._sync_payment_summary()
			return {"payment_entry": pe.name, "allocated_to_invoice": si_name}

		# No unpaid invoice yet -> record Customer Advance / Deposit
		if flt(self.total_amount) > 0 and amt > flt(self.outstanding_balance) + 0.01:
			frappe.throw(
				_("Payment amount {0} exceeds the remaining booking balance of {1}.").format(
					amt, self.outstanding_balance
				)
			)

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
			pe.reference_date = reference_date or today()
		pe.vh_reservation = self.name
		pe.vh_guest_folio = self.guest_folio
		pe.remarks = remarks or f"Advance deposit for Reservation {self.name}"
		pe.insert(ignore_permissions=True)
		if cint(submit):
			pe.submit()
		self.reload()
		self._sync_payment_summary()
		return {"payment_entry": pe.name, "allocated_to_invoice": None}

	def _sync_payment_summary(self):
		paid_res = frappe.db.sql(
			"""
			SELECT COALESCE(SUM(paid_amount), 0) FROM `tabPayment Entry`
			WHERE docstatus = 1 AND payment_type = 'Receive'
			  AND (vh_reservation = %s OR (%s != '' AND vh_guest_folio = %s))
			""",
			(self.name, self.guest_folio or "", self.guest_folio or ""),
		)[0][0]
		inv_total = frappe.db.sql(
			"""
			SELECT COALESCE(SUM(grand_total), 0) FROM `tabSales Invoice`
			WHERE docstatus = 1 AND (vh_reservation = %s OR (%s != '' AND vh_guest_folio = %s))
			""",
			(self.name, self.guest_folio or "", self.guest_folio or ""),
		)[0][0]
		dep = flt(paid_res, 2)
		rem = flt(flt(self.total_amount) - dep, 2)
		p_status = "Paid" if (flt(self.total_amount) > 0 and rem <= 0.01) else ("Partially Paid" if dep > 0 else "Unpaid")
		frappe.db.set_value(
			"Hotel Reservation",
			self.name,
			{
				"deposit_received": dep,
				"total_invoiced": flt(inv_total, 2),
				"outstanding_balance": max(0.0, rem),
				"payment_status": p_status,
			},
			update_modified=False,
		)
		self.reload()

	@frappe.whitelist()
	def create_deposit_payment_entry(self, amount, mode_of_payment=None, submit=1):
		"""Create a native ERPNext Customer Advance Payment Entry (does NOT recognise revenue)."""
		res = self.receive_payment(amount=amount, mode_of_payment=mode_of_payment, submit=submit)
		return res["payment_entry"]

	@frappe.whitelist()
	def create_quotation(self):
		if self.quotation:
			return self.quotation
		prop = frappe.get_cached_doc("Hospitality Property", self.property)
		qt = frappe.new_doc("Quotation")
		qt.company = self.company
		qt.quotation_to = "Customer"
		qt.party_name = self.customer
		qt.transaction_date = today()
		qt.currency = self.currency or prop.currency
		qt.vh_transaction_type = "Accommodation"
		qt.vh_property = self.property
		qt.vh_reservation = self.name
		qt.vh_arrival_date = self.arrival_date
		qt.vh_departure_date = self.departure_date
		qt.vh_num_nights = self.num_nights
		qt.vh_num_rooms = self.num_rooms
		for row in self.rooms:
			item_code = frappe.db.get_value("Room Type", row.room_type, "default_item")
			qt.append(
				"items",
				{
					"item_code": item_code,
					"qty": row.nights,
					"rate": row.rate_per_night,
				},
			)
		qt.insert(ignore_permissions=True)
		self.db_set("quotation", qt.name)
		return qt.name

	def _ensure_guest_folio(self):
		if self.guest_folio and frappe.db.exists("Guest Folio", self.guest_folio):
			return frappe.get_doc("Guest Folio", self.guest_folio)
		folio = frappe.get_doc(
			{
				"doctype": "Guest Folio",
				"company": self.company,
				"property": self.property,
				"reservation": self.name,
				"customer": self.customer,
				"guest": self.guest,
				"currency": self.currency,
				"folio_type": "Master Folio",
			}
		)
		# Pull in any advance deposit Payment Entries already submitted for this reservation
		deposits = frappe.get_all(
			"Payment Entry",
			filters={"vh_reservation": self.name, "docstatus": 1},
			fields=["name", "posting_date", "mode_of_payment", "paid_amount"],
		)
		for pe in deposits:
			folio.append(
				"entries",
				{
					"posting_date": pe.posting_date,
					"entry_type": "Deposit",
					"category": "Payment",
					"description": f"Payment Entry {pe.name} ({pe.mode_of_payment or ''})",
					"qty": 1,
					"rate": flt(pe.paid_amount),
					"amount": flt(pe.paid_amount),
					"payment_entry": pe.name,
				},
			)
		folio.insert(ignore_permissions=True)
		self.guest_folio = folio.name
		return folio


def _create_housekeeping_task(property_name, company, room, task_type="Checkout Cleaning", priority="Medium"):
	from verityhotel.utils.feature_guard import is_feature_enabled

	if not is_feature_enabled("enable_housekeeping", company=company, property_name=property_name):
		return None
	if not frappe.db.exists("DocType", "Housekeeping Task"):
		return None
	hk = frappe.get_doc(
		{
			"doctype": "Housekeeping Task",
			"company": company,
			"property": property_name,
			"room": room,
			"task_type": task_type,
			"priority": priority,
			"scheduled_date": today(),
			"status": "Pending",
		}
	)
	hk.insert(ignore_permissions=True)
	return hk.name
