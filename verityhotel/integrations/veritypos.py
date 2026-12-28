import json
import frappe
from frappe import _
from frappe.utils import cint, flt, today

from verityhotel.utils.feature_guard import require_feature


@frappe.whitelist()
def get_restaurant_order_for_pos(order_name):
	"""Return Restaurant Order payload ready for VerityPOS (pos_next) checkout without re-entry."""
	order = frappe.get_doc("Restaurant Order", order_name)
	require_feature("enable_restaurant", company=order.company, property_name=order.property)

	if order.status in ("Paid", "Charged to Room", "Cancelled"):
		frappe.throw(_("Restaurant Order {0} is already {1}.").format(order.name, order.status))

	outlet = frappe.get_cached_doc("Hospitality Outlet", order.outlet)
	items = []
	for row in order.items:
		if cint(row.is_voided):
			continue
		items.append(
			{
				"item_code": row.item_code,
				"item_name": row.item_name,
				"qty": flt(row.qty),
				"rate": 0.0 if cint(row.is_complimentary) else flt(row.rate),
				"amount": 0.0 if cint(row.is_complimentary) else flt(row.amount),
				"warehouse": outlet.warehouse,
				"uom": frappe.db.get_value("Item", row.item_code, "stock_uom"),
			}
		)

	return {
		"order_name": order.name,
		"company": order.company,
		"property": order.property,
		"outlet": order.outlet,
		"pos_profile": outlet.pos_profile,
		"warehouse": outlet.warehouse,
		"customer": order.customer or frappe.db.get_value("POS Profile", outlet.pos_profile, "customer"),
		"discount_amount": flt(order.discount_amount),
		"service_charge": flt(order.service_charge),
		"total_amount": flt(order.total_amount),
		"items": items,
	}


@frappe.whitelist()
def settle_order_via_pos(order_name, pos_profile=None, payments=None, customer=None, submit=1):
	"""Create and submit a VerityPOS-compatible Sales Invoice (is_pos=1, update_stock=1) for an order."""
	order = frappe.get_doc("Restaurant Order", order_name)
	require_feature("enable_restaurant", company=order.company, property_name=order.property)

	if order.sales_invoice and frappe.db.get_value("Sales Invoice", order.sales_invoice, "docstatus") == 1:
		frappe.throw(
			_("Restaurant Order {0} is already billed under Sales Invoice {1}.").format(
				order.name, order.sales_invoice
			)
		)

	outlet = frappe.get_cached_doc("Hospitality Outlet", order.outlet)
	profile_name = pos_profile or outlet.pos_profile
	if not profile_name:
		frappe.throw(_("No POS Profile configured on Outlet {0}.").format(outlet.name))

	profile = frappe.get_cached_doc("POS Profile", profile_name)
	cust = customer or order.customer or profile.customer
	if not cust:
		frappe.throw(_("A Customer is required to settle via POS."))

	if isinstance(payments, str):
		payments = json.loads(payments)

	si = frappe.new_doc("Sales Invoice")
	si.company = order.company
	si.customer = cust
	si.is_pos = 1
	si.pos_profile = profile.name
	si.update_stock = 1
	si.set_warehouse = outlet.warehouse or profile.warehouse
	si.cost_center = outlet.cost_center or profile.cost_center
	si.posting_date = today()
	si.due_date = today()
	si.vh_transaction_type = "Bar" if order.order_type == "Bar" else "Restaurant"
	si.vh_property = order.property
	si.vh_outlet = order.outlet
	si.vh_restaurant_order = order.name

	for row in order.items:
		if cint(row.is_voided):
			continue
		si.append(
			"items",
			{
				"item_code": row.item_code,
				"qty": flt(row.qty),
				"rate": 0.0 if cint(row.is_complimentary) else flt(row.rate),
				"warehouse": outlet.warehouse or profile.warehouse,
				"income_account": outlet.income_account,
				"cost_center": outlet.cost_center or profile.cost_center,
			},
		)

	if flt(order.discount_amount) > 0:
		si.apply_discount_on = "Net Total"
		si.discount_amount = flt(order.discount_amount)

	si.set_missing_values()
	si.calculate_taxes_and_totals()

	if payments:
		si.payments = []
		for p in payments:
			si.append(
				"payments",
				{
					"mode_of_payment": p["mode_of_payment"],
					"amount": flt(p["amount"]),
				},
			)
	else:
		mop = outlet.default_mode_of_payment or (
			profile.payments[0].mode_of_payment if profile.payments else None
		)
		if not mop:
			frappe.throw(_("No Mode of Payment configured on POS Profile {0}.").format(profile.name))
		si.payments = []
		si.append("payments", {"mode_of_payment": mop, "amount": flt(si.rounded_total or si.grand_total)})

	si.insert(ignore_permissions=True)
	if cint(submit):
		si.submit()

	return si.name
