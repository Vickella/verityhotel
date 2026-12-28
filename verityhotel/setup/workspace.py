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
	pos_on = cint(settings.enable_veritypos_integration) if settings else 1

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
				("Hotel Reservation", "Hotel Reservation", "DocType", None),
				("Guest Folio", "Guest Folio", "DocType", None),
			]
		)
	if rest_on:
		quick_shortcuts.append(("Restaurant Order", "Restaurant Order", "DocType", None))
		if kds_on:
			quick_shortcuts.append(("Kitchen Display", "kitchen-display", "Page", None))
		if pos_on:
			quick_shortcuts.append(("Open VerityPOS", "", "URL", "/pos"))
	if evt_on:
		quick_shortcuts.append(("Event Booking", "Event Booking", "DocType", None))
	quick_shortcuts.append(("VerityHotel Settings", "VerityHotel Settings", "DocType", None))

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

	# Structured Link Cards (matching ERPNext Accounting / Selling layout)
	blocks.append(
		{
			"id": "vh_hdr_modules",
			"type": "header",
			"data": {"text": '<span class="h4"><b>Operations, Reports & Setup</b></span>', "col": 12},
		}
	)

	card_defs = []
	if acc_on:
		acc_links = [
			("Hotel Reservation", "DocType"),
			("Guest Folio", "DocType"),
			("Guest Profile", "DocType"),
			("Hotel Room", "DocType"),
			("Room Type", "DocType"),
			("Rate Plan", "DocType"),
			("Night Audit", "DocType"),
		]
		if hk_on:
			acc_links.extend(
				[
					("Housekeeping Task", "DocType"),
					("Lost and Found", "DocType"),
					("Laundry Request", "DocType"),
				]
			)
		card_defs.append(("Accommodation", acc_links))

	if rest_on:
		rest_links = [
			("Restaurant Order", "DocType"),
			("Restaurant Table", "DocType"),
			("Dining Area", "DocType"),
			("Table Reservation", "DocType"),
			("Menu Category", "DocType"),
			("Preparation Station", "DocType"),
			("Product Bundle", "DocType"),
		]
		if kds_on:
			rest_links.append(("Kitchen Order Ticket", "DocType"))
		if cint(settings.enable_meal_plans) if settings else 1:
			rest_links.extend([("Meal Plan", "DocType"), ("Meal Subscription", "DocType")])
		card_defs.append(("Restaurant & Food Service", rest_links))

	if evt_on:
		card_defs.append(
			(
				"Catering & Events",
				[
					("Event Booking", "DocType"),
					("Event Venue", "DocType"),
				],
			)
		)

	if cint(settings.enable_meal_plans) if settings else 1:
		if not rest_on:
			card_defs.append(
				(
					"Canteen & Meal Plans",
					[
						("Meal Plan", "DocType"),
						("Meal Subscription", "DocType"),
					],
				)
			)

	card_defs.append(
		(
			"Operations & Stock",
			[
				("Stock Entry", "DocType"),
				("Purchase Invoice", "DocType"),
				("Asset", "DocType"),
				("Asset Maintenance", "DocType"),
			],
		)
	)

	report_links = [("Hospitality Revenue by Stream", "Report")]
	if acc_on:
		report_links.extend(
			[
				("Occupancy and Revenue Analysis", "Report"),
				("Guest Ledger and Folio Summary", "Report"),
				("Room Availability and Housekeeping Status", "Report"),
			]
		)
	if rest_on:
		report_links.extend(
			[
				("Daily Restaurant Sales", "Report"),
				("Meal Cost and Profitability", "Report"),
				("Ingredient Consumption and Wastage", "Report"),
			]
		)
	if evt_on:
		report_links.append(("Event Profitability Analysis", "Report"))
	card_defs.append(("Reports & Analytics", report_links))

	card_defs.append(
		(
			"Setup & Controls",
			[
				("VerityHotel Settings", "DocType"),
				("Hospitality Property", "DocType"),
				("Hospitality Outlet", "DocType"),
				("Hospitality Audit Log", "DocType"),
				("POS Profile", "DocType"),
			],
		)
	)

	for card_title, card_items in card_defs:
		blocks.append(
			{
				"id": f"vh_card_{card_title.lower().replace(' ', '_').replace('&', 'and')}",
				"type": "card",
				"data": {"card_name": card_title, "col": 4},
			}
		)
		links.append({"type": "Card Break", "label": card_title, "link_count": len(card_items)})
		for item_label, link_type in card_items:
			links.append(
				{
					"type": "Link",
					"label": item_label,
					"link_to": item_label,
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
	ws.is_hidden = 0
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
