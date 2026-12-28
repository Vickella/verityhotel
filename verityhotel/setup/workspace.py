import json
import frappe
from frappe.utils import cint

from verityhotel.setup.number_cards import NUMBER_CARDS, ensure_number_cards


def ensure_workspace(company=None):
	"""Create or update the VerityHotel Workspace dynamically based on enabled features."""
	ensure_number_cards()

	settings = None
	if company and frappe.db.exists("VerityHotel Settings", company):
		settings = frappe.get_cached_doc("VerityHotel Settings", company)
	else:
		first = frappe.db.get_value("VerityHotel Settings", {}, "name")
		if first:
			settings = frappe.get_cached_doc("VerityHotel Settings", first)

	acc_on = cint(settings.enable_accommodation) if settings else 1
	rest_on = cint(settings.enable_restaurant) if settings else 1
	evt_on = cint(settings.enable_catering_events) if settings else 1
	hk_on = (cint(settings.enable_housekeeping) and acc_on) if settings else 1
	kds_on = (cint(settings.enable_kitchen_display) and rest_on) if settings else 1

	blocks = []
	shortcuts = []
	cards = []

	blocks.append(
		{
			"id": "vh_hdr_overview",
			"type": "header",
			"data": {"text": '<span class="h4"><b>Overview</b></span>', "col": 12},
		}
	)
	for nc in NUMBER_CARDS:
		feat = nc["feature"]
		if (
			(feat == "enable_accommodation" and acc_on)
			or (feat == "enable_housekeeping" and hk_on)
			or (feat == "enable_restaurant" and rest_on)
			or (feat == "enable_kitchen_display" and kds_on)
			or (feat == "enable_catering_events" and evt_on)
		):
			blocks.append(
				{
					"id": f"vh_nc_{nc['label'].lower().replace(' ', '_')}",
					"type": "number_card",
					"data": {"number_card_name": nc["label"], "col": 4},
				}
			)
			cards.append({"number_card_name": nc["label"], "label": nc["label"]})

	if acc_on:
		blocks.append(
			{
				"id": "vh_hdr_acc",
				"type": "header",
				"data": {"text": '<span class="h4"><b>Accommodation & Front Desk</b></span>', "col": 12},
			}
		)
		acc_shortcuts = [
			("Front Desk", "front-desk", "Page"),
			("Hotel Reservation", "Hotel Reservation", "DocType"),
			("Guest Folio", "Guest Folio", "DocType"),
			("Hotel Room", "Hotel Room", "DocType"),
			("Night Audit", "Night Audit", "DocType"),
		]
		if hk_on:
			acc_shortcuts.append(("Housekeeping Task", "Housekeeping Task", "DocType"))
		for label, link_to, stype in acc_shortcuts:
			blocks.append(
				{"id": f"vh_sc_{link_to.lower().replace(' ', '_')}", "type": "shortcut", "data": {"shortcut_name": label, "col": 4}}
			)
			shortcuts.append({"label": label, "link_to": link_to, "type": stype})

	if rest_on:
		blocks.append(
			{
				"id": "vh_hdr_rest",
				"type": "header",
				"data": {"text": '<span class="h4"><b>Restaurant & Kitchen</b></span>', "col": 12},
			}
		)
		rest_shortcuts = [
			("Restaurant Order", "Restaurant Order", "DocType"),
			("Restaurant Table", "Restaurant Table", "DocType"),
			("Menu Items", "Item", "DocType"),
			("Meal Bundles", "Product Bundle", "DocType"),
		]
		if kds_on:
			rest_shortcuts.append(("Kitchen Display", "kitchen-display", "Page"))
			rest_shortcuts.append(("Kitchen Order Ticket", "Kitchen Order Ticket", "DocType"))
		for label, link_to, stype in rest_shortcuts:
			blocks.append(
				{"id": f"vh_sc_{link_to.lower().replace(' ', '_')}", "type": "shortcut", "data": {"shortcut_name": label, "col": 4}}
			)
			shortcuts.append({"label": label, "link_to": link_to, "type": stype})

	if evt_on:
		blocks.append(
			{
				"id": "vh_hdr_evt",
				"type": "header",
				"data": {"text": '<span class="h4"><b>Catering & Events</b></span>', "col": 12},
			}
		)
		for label, link_to, stype in [
			("Event Booking", "Event Booking", "DocType"),
			("Event Venue", "Event Venue", "DocType"),
		]:
			blocks.append(
				{"id": f"vh_sc_{link_to.lower().replace(' ', '_')}", "type": "shortcut", "data": {"shortcut_name": label, "col": 4}}
			)
			shortcuts.append({"label": label, "link_to": link_to, "type": stype})

	blocks.append(
		{
			"id": "vh_hdr_cfg",
			"type": "header",
			"data": {"text": '<span class="h4"><b>Finance, Reports & Configuration</b></span>', "col": 12},
		}
	)
	for label, link_to, stype in [
		("VerityHotel Settings", "VerityHotel Settings", "DocType"),
		("Hospitality Property", "Hospitality Property", "DocType"),
		("Hospitality Outlet", "Hospitality Outlet", "DocType"),
		("Occupancy & Revenue", "Occupancy and Revenue Analysis", "Report"),
		("Revenue by Stream", "Hospitality Revenue by Stream", "Report"),
	]:
		blocks.append(
			{"id": f"vh_sc_{link_to.lower().replace(' ', '_')}", "type": "shortcut", "data": {"shortcut_name": label, "col": 4}}
		)
		shortcuts.append({"label": label, "link_to": link_to, "type": stype})

	if frappe.db.exists("Workspace", "VerityHotel"):
		ws = frappe.get_doc("Workspace", "VerityHotel")
		ws.shortcuts = []
		ws.number_cards = []
	else:
		ws = frappe.new_doc("Workspace")
		ws.label = "VerityHotel"
		ws.name = "VerityHotel"
		ws.title = "VerityHotel"
		ws.module = "VerityHotel"
		ws.icon = "building"
		ws.public = 1

	ws.is_hidden = 0
	ws.content = json.dumps(blocks)
	for sc in shortcuts:
		ws.append("shortcuts", sc)
	for c in cards:
		ws.append("number_cards", c)
	ws.save(ignore_permissions=True)


def sync_workspace_visibility(company=None):
	ensure_workspace(company=company)
	frappe.clear_cache(doctype="Workspace")
