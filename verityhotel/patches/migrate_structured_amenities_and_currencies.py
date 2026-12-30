import frappe

from verityhotel.setup.install_helpers import ensure_standard_amenities


def execute():
	"""Migrate legacy text amenities/equipment into structured Hospitality Amenity items and backfill Room Type currency."""
	ensure_standard_amenities()

	# 1. Backfill Room Type currency and migrate text amenities
	if frappe.db.exists("DocType", "Room Type"):
		for rt_name in frappe.get_all("Room Type", pluck="name"):
			rt = frappe.get_doc("Room Type", rt_name)
			changed = False
			if not rt.currency:
				curr = None
				if rt.property:
					curr = frappe.db.get_value("Hospitality Property", rt.property, "currency")
				if not curr and rt.company:
					curr = frappe.db.get_value("Company", rt.company, "default_currency")
				if curr:
					rt.currency = curr
					changed = True

			if rt.amenities and not rt.get("amenity_items"):
				leftover = _migrate_text_to_amenities(rt, "amenity_items", rt.amenities, "Room Amenity")
				rt.amenities = leftover
				changed = True

			if changed:
				rt.flags.ignore_validate = True
				rt.save(ignore_permissions=True)

	# 2. Migrate Event Venue legacy equipment_included text
	if frappe.db.exists("DocType", "Event Venue"):
		for ev_name in frappe.get_all("Event Venue", pluck="name"):
			ev = frappe.get_doc("Event Venue", ev_name)
			if ev.equipment_included and not ev.get("included_equipment"):
				leftover = _migrate_text_to_amenities(ev, "included_equipment", ev.equipment_included, "Event Equipment")
				ev.equipment_included = leftover
				ev.flags.ignore_validate = True
				ev.save(ignore_permissions=True)


def _migrate_text_to_amenities(doc, table_field, raw_text, default_category):
	parts = [p.strip() for p in raw_text.replace("\n", ",").split(",") if p.strip()]
	unclassified = []
	existing = {r.amenity for r in (doc.get(table_field) or [])}
	for p in parts:
		if len(p) <= 60:
			if not frappe.db.exists("Hospitality Amenity", p):
				frappe.get_doc(
					{
						"doctype": "Hospitality Amenity",
						"amenity_name": p,
						"category": default_category,
						"is_active": 1,
					}
				).insert(ignore_permissions=True)
			if p not in existing:
				doc.append(table_field, {"amenity": p})
				existing.add(p)
		else:
			unclassified.append(p)
	return ", ".join(unclassified)
