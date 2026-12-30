import json
import frappe


def execute():
    """Idempotently backfill Reservation Room occupants_json and guest_names from existing Reservation Guest rows."""
    if not frappe.db.exists("DocType", "Hotel Reservation"):
        return
    if not frappe.db.has_column("Reservation Room", "occupants_json"):
        return

    res_names = frappe.get_all("Hotel Reservation", pluck="name")
    for rname in res_names:
        doc = frappe.get_doc("Hotel Reservation", rname)
        if not doc.rooms:
            continue
        changed = False
        has_any_json = any(r.occupants_json for r in doc.rooms)
        if not has_any_json and doc.guests:
            doc._sync_occupants_and_guests()
            for r in doc.rooms:
                frappe.db.set_value(
                    "Reservation Room",
                    r.name,
                    {
                        "occupants_json": r.occupants_json,
                        "guest_names": r.guest_names,
                        "adults": r.adults,
                        "children": r.children,
                    },
                    update_modified=False,
                )
            frappe.db.set_value(
                "Hotel Reservation",
                doc.name,
                {"total_guests": doc.num_adults + doc.num_children},
                update_modified=False,
            )
            changed = True
        elif not has_any_json:
            for r in doc.rooms:
                if not r.guest_names:
                    frappe.db.set_value("Reservation Room", r.name, "guest_names", "Unassigned", update_modified=False)
                    changed = True
        if changed:
            frappe.clear_document_cache("Hotel Reservation", doc.name)
