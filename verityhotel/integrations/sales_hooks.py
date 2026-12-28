import frappe
from frappe import _
from frappe.utils import cint, flt

from verityhotel.utils.feature_guard import get_settings


def validate_sales_invoice(doc, method=None):
	_validate_hospitality_dimensions(doc)
	_prevent_duplicate_order_invoice(doc)
	_validate_room_charge_invoice(doc)


def on_submit_sales_invoice(doc, method=None):
	if doc.get("vh_restaurant_order"):
		order = frappe.get_doc("Restaurant Order", doc.vh_restaurant_order)
		order.db_set(
			{
				"sales_invoice": doc.name,
				"paid_amount": flt(doc.grand_total),
				"status": "Charged to Room" if cint(doc.get("vh_charged_to_room")) else "Paid",
			}
		)
		if order.table:
			curr = frappe.db.get_value("Restaurant Table", order.table, "current_order")
			if curr == order.name:
				frappe.db.set_value(
					"Restaurant Table", order.table, {"status": "Available", "current_order": None}
				)

	if cint(doc.get("vh_charged_to_room")) and doc.get("vh_guest_folio"):
		folio = frappe.get_doc("Guest Folio", doc.vh_guest_folio)
		already = any(e.sales_invoice == doc.name for e in folio.entries)
		if not already:
			folio.add_charge(
				description=f"POS / Restaurant Invoice {doc.name}",
				amount=flt(doc.grand_total),
				category="Restaurant",
				sales_invoice=doc.name,
				invoiced=1,
				restaurant_order=doc.get("vh_restaurant_order"),
			)

	if doc.get("vh_event_booking") and frappe.db.exists("Event Booking", doc.vh_event_booking):
		ev = frappe.get_doc("Event Booking", doc.vh_event_booking)
		ev.db_set("sales_invoice", doc.name)


def on_cancel_sales_invoice(doc, method=None):
	if doc.get("vh_restaurant_order") and frappe.db.exists("Restaurant Order", doc.vh_restaurant_order):
		frappe.db.set_value(
			"Restaurant Order",
			doc.vh_restaurant_order,
			{"sales_invoice": None, "paid_amount": 0, "status": "Awaiting Payment"},
		)

	if doc.get("vh_guest_folio") and frappe.db.exists("Guest Folio", doc.vh_guest_folio):
		folio = frappe.get_doc("Guest Folio", doc.vh_guest_folio)
		changed = False
		for row in folio.entries:
			if row.sales_invoice == doc.name:
				row.invoiced = 0
				row.sales_invoice = None
				changed = True
		if changed:
			folio.save(ignore_permissions=True)


def validate_pos_invoice(doc, method=None):
	_validate_hospitality_dimensions(doc)


def on_submit_pos_invoice(doc, method=None):
	if doc.get("vh_restaurant_order") and frappe.db.exists("Restaurant Order", doc.vh_restaurant_order):
		frappe.db.set_value(
			"Restaurant Order",
			doc.vh_restaurant_order,
			{"pos_invoice": doc.name, "paid_amount": flt(doc.grand_total), "status": "Paid"},
		)


def on_cancel_pos_invoice(doc, method=None):
	if doc.get("vh_restaurant_order") and frappe.db.exists("Restaurant Order", doc.vh_restaurant_order):
		frappe.db.set_value(
			"Restaurant Order",
			doc.vh_restaurant_order,
			{"pos_invoice": None, "paid_amount": 0, "status": "Awaiting Payment"},
		)


def on_submit_payment_entry(doc, method=None):
	if doc.get("vh_reservation") and frappe.db.exists("Hotel Reservation", doc.vh_reservation):
		res = frappe.get_doc("Hotel Reservation", doc.vh_reservation)
		new_dep = flt(res.deposit_received) + flt(doc.paid_amount)
		res.db_set(
			{
				"deposit_received": new_dep,
				"outstanding_balance": flt(res.total_amount - new_dep, 2),
			}
		)
		if res.guest_folio and frappe.db.exists("Guest Folio", res.guest_folio):
			_record_folio_payment(res.guest_folio, doc)

	elif doc.get("vh_guest_folio") and frappe.db.exists("Guest Folio", doc.vh_guest_folio):
		_record_folio_payment(doc.vh_guest_folio, doc)

	if doc.get("vh_event_booking") and frappe.db.exists("Event Booking", doc.vh_event_booking):
		ev = frappe.get_doc("Event Booking", doc.vh_event_booking)
		new_dep = flt(ev.deposit_received) + flt(doc.paid_amount)
		ev.db_set(
			{
				"deposit_received": new_dep,
				"outstanding_balance": flt(ev.contract_value - new_dep, 2),
			}
		)


def on_cancel_payment_entry(doc, method=None):
	if doc.get("vh_reservation") and frappe.db.exists("Hotel Reservation", doc.vh_reservation):
		res = frappe.get_doc("Hotel Reservation", doc.vh_reservation)
		new_dep = max(0.0, flt(res.deposit_received) - flt(doc.paid_amount))
		res.db_set(
			{
				"deposit_received": new_dep,
				"outstanding_balance": flt(res.total_amount - new_dep, 2),
			}
		)


def _record_folio_payment(folio_name, pe_doc):
	folio = frappe.get_doc("Guest Folio", folio_name)
	if any(e.payment_entry == pe_doc.name for e in folio.entries):
		return
	folio.append(
		"entries",
		{
			"posting_date": pe_doc.posting_date,
			"entry_type": "Deposit" if pe_doc.vh_reservation else "Payment",
			"category": "Payment",
			"description": f"Payment Entry {pe_doc.name} ({pe_doc.mode_of_payment or ''})",
			"qty": 1,
			"rate": flt(pe_doc.paid_amount),
			"amount": flt(pe_doc.paid_amount),
			"payment_entry": pe_doc.name,
		},
	)
	folio.save(ignore_permissions=True)


def _validate_hospitality_dimensions(doc):
	if doc.get("vh_property"):
		prop_co = frappe.db.get_value("Hospitality Property", doc.vh_property, "company")
		if prop_co and prop_co != doc.company:
			frappe.throw(
				_("Hospitality Property {0} belongs to Company {1}, not {2}.").format(
					doc.vh_property, prop_co, doc.company
				)
			)
	if doc.get("vh_outlet"):
		out_co = frappe.db.get_value("Hospitality Outlet", doc.vh_outlet, "company")
		if out_co and out_co != doc.company:
			frappe.throw(
				_("Hospitality Outlet {0} belongs to Company {1}, not {2}.").format(
					doc.vh_outlet, out_co, doc.company
				)
			)


def _prevent_duplicate_order_invoice(doc):
	if not doc.get("vh_restaurant_order") or doc.get("is_return"):
		return
	existing = frappe.db.exists(
		"Sales Invoice",
		{
			"vh_restaurant_order": doc.vh_restaurant_order,
			"docstatus": 1,
			"name": ["!=", doc.name],
		},
	)
	if existing:
		frappe.throw(
			_("Restaurant Order {0} is already invoiced in Sales Invoice {1}.").format(
				doc.vh_restaurant_order, existing
			)
		)


def _validate_room_charge_invoice(doc):
	if not cint(doc.get("vh_charged_to_room")):
		return
	if not doc.get("vh_reservation"):
		frappe.throw(_("Hotel Reservation is required when Charged to Room Folio is checked."))
	res_status = frappe.db.get_value("Hotel Reservation", doc.vh_reservation, "status")
	if res_status != "Checked In":
		frappe.throw(_("Reservation {0} must be Checked In to charge to room.").format(doc.vh_reservation))
