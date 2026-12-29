import json
import frappe
from frappe.utils import cint

from verityhotel.setup.dashboard import ensure_dashboard
from verityhotel.setup.number_cards import NUMBER_CARDS, ensure_number_cards


def ensure_workspace(company=None):
	"""Create or update the streamlined VerityHotel Workspace based on enabled features."""
	ensure_number_cards()
	ensure_dashboard(company=company)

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
	pos_on = cint(settings.enable_veritypos_integration) if settings else 1
	meal_plans_on = cint(settings.enable_meal_plans) if settings else 0

	blocks = []
	shortcuts = []
	cards = []
	links = []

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

	blocks.append(
		{
			"id": "vh_hdr_quick",
			"type": "header",
			"data": {"text": '<span class="h4"><b>Quick Actions</b></span>', "col": 12},
		}
	)

	quick_shortcuts = []
	if acc_on:
		quick_shortcuts.extend(
			[
				("Front Desk", "front-desk", "Page", None),
				("Reservations", "Hotel Reservation", "DocType", None),
				("Guest Accounts", "Guest Folio", "DocType", None),
			]
		)
	if rest_on:
		quick_shortcuts.append(("Restaurant Orders", "Restaurant Order", "DocType", None))
		if kds_on:
			quick_shortcuts.append(("Kitchen Display", "kitchen-display", "Page", None))
		if pos_on:
			quick_shortcuts.append(("Open VerityPOS", "", "URL", "/pos"))
	if evt_on:
		quick_shortcuts.append(("Event Bookings", "Event Booking", "DocType", None))
	quick_shortcuts.append(("VerityHotel Dashboard", "VerityHotel Dashboard", "Dashboard", None))

	for label, link_to, stype, url in quick_shortcuts:
		sc_id = label.lower().replace(" ", "_")
		blocks.append(
			{"id": f"vh_sc_{sc_id}", "type": "shortcut", "data": {"shortcut_name": label, "col": 3}}
		)
		sc_row = {"label": label, "type": stype}
		if stype == "URL":
			sc_row["url"] = url
		else:
			sc_row["link_to"] = link_to
		shortcuts.append(sc_row)

	# Streamlined activity-focused Link Cards
	blocks.append(
		{
			"id": "vh_hdr_modules",
			"type": "header",
			"data": {"text": '<span class="h4"><b>Operations, Analytics & Setup</b></span>', "col": 12},
		}
	)

	card_defs = []
	if acc_on:
		acc_links = [
			("Front Desk", "front-desk", "Page"),
			("Reservations", "Hotel Reservation", "DocType"),
			("Guest Accounts", "Guest Folio", "DocType"),
			("Room Types & Rates", "Room Type", "DocType"),
			("Rooms", "Hotel Room", "DocType"),
		]
		if hk_on:
			acc_links.append(("Housekeeping", "Housekeeping Task", "DocType"))
		card_defs.append(("Accommodation", acc_links))

	if rest_on:
		rest_links = [
			("Restaurant Orders", "Restaurant Order", "DocType"),
			("Tables & Dining Areas", "Restaurant Table", "DocType"),
		]
		if kds_on:
			rest_links.append(("Kitchen Display", "kitchen-display", "Page"))
		rest_links.extend(
			[
				("Menu Configuration", "Item", "DocType"),
				("Meal Bundles", "Product Bundle", "DocType"),
			]
		)
		if meal_plans_on:
			rest_links.extend(
				[
					("Institutional Meal Plans", "Meal Plan", "DocType"),
					("Meal Subscriptions", "Meal Subscription", "DocType"),
				]
			)
		card_defs.append(("Restaurant & Food Service", rest_links))

	if evt_on:
		evt_links = [
			("Event Bookings", "Event Booking", "DocType"),
			("Event Venues", "Event Venue", "DocType"),
		]
		card_defs.append(("Catering & Events", evt_links))

	if meal_plans_on and not rest_on:
		card_defs.append(
			(
				"Canteen & Meal Plans",
				[
					("Institutional Meal Plans", "Meal Plan", "DocType"),
					("Meal Subscriptions", "Meal Subscription", "DocType"),
				],
			)
		)

	report_links = [
		("Hospitality Revenue by Stream", "Hospitality Revenue by Stream", "Report"),
	]
	if acc_on:
		report_links.extend(
			[
				("Occupancy and Revenue Analysis", "Occupancy and Revenue Analysis", "Report"),
				("Guest Ledger and Folio Summary", "Guest Ledger and Folio Summary", "Report"),
				("Room Availability and Housekeeping Status", "Room Availability and Housekeeping Status", "Report"),
			]
		)
	if rest_on:
		report_links.extend(
			[
				("Daily Restaurant Sales", "Daily Restaurant Sales", "Report"),
				("Meal Cost and Profitability", "Meal Cost and Profitability", "Report"),
				("Ingredient Consumption and Wastage", "Ingredient Consumption and Wastage", "Report"),
			]
		)
	if evt_on:
		report_links.append(("Event Profitability Analysis", "Event Profitability Analysis", "Report"))
	card_defs.append(("Reports & Analytics", report_links))

	setup_links = [
		("VerityHotel Settings", "VerityHotel Settings", "DocType"),
		("Hospitality Property", "Hospitality Property", "DocType"),
		("Hospitality Outlet", "Hospitality Outlet", "DocType"),
	]
	if pos_on:
		setup_links.append(("POS Profile", "POS Profile", "DocType"))
	card_defs.append(("Setup", setup_links))

	for card_title, card_items in card_defs:
		blocks.append(
			{
				"id": f"vh_card_{card_title.lower().replace(' ', '_').replace('&', 'and')}",
				"type": "card",
				"data": {"card_name": card_title, "col": 4},
			}
		)
		links.append({"type": "Card Break", "label": card_title, "link_count": len(card_items)})
		for item_label, link_to, link_type in card_items:
			links.append(
				{
					"type": "Link",
					"label": item_label,
					"link_to": link_to,
					"link_type": link_type,
				}
			)

	if frappe.db.exists("Workspace", "VerityHotel"):
		ws = frappe.get_doc("Workspace", "VerityHotel")
		ws.shortcuts = []
		ws.number_cards = []
		ws.links = []
	else:
		ws = frappe.new_doc("Workspace")
		ws.label = "VerityHotel"
		ws.name = "VerityHotel"
		ws.title = "VerityHotel"
		ws.module = "VerityHotel"
		ws.public = 1

	ws.icon = "organization"
	ws.sequence_id = 4.0
	ws.is_hidden = 0
	ws.public = 1
	ws.parent_page = ""
	ws.for_user = ""
	ws.content = json.dumps(blocks)
	for sc in shortcuts:
		ws.append("shortcuts", sc)
	for c in cards:
		ws.append("number_cards", c)
	for ln in links:
		ws.append("links", ln)
	ws.save(ignore_permissions=True)


def sync_workspace_visibility(company=None):
	ensure_workspace(company=company)
	frappe.clear_cache(doctype="Workspace")
