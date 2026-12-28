"""Generate human-readable descriptive titles for VerityHotel DocTypes."""


def _fmt_date(val):
    return str(val)[:10] if val else ""


def set_human_readable_title(doc, method=None):
    """Populate `title` field on VerityHotel records for Link & List readability."""
    if not doc.meta.has_field("title"):
        return
    dt = doc.doctype
    title = None
    if dt == "Hotel Room":
        title = f"{doc.get('room_number') or doc.name} ({doc.get('room_type') or 'Room'})"
    elif dt == "Hotel Reservation":
        guest = doc.get("guest_name") or doc.get("customer") or doc.get("guest") or "Guest"
        title = f"{guest} — {doc.get('property') or ''} ({_fmt_date(doc.get('arrival_date'))})".strip()
    elif dt == "Guest Folio":
        title = f"Folio: {doc.get('customer') or doc.get('guest') or doc.name} ({doc.get('property') or ''})".strip()
    elif dt == "Event Booking":
        title = f"{doc.get('event_name') or 'Event'} — {doc.get('customer') or ''} ({_fmt_date(doc.get('event_date'))})".strip()
    elif dt == "Restaurant Order":
        title = f"{doc.get('outlet') or 'Restaurant'} — {doc.get('customer') or doc.get('order_type') or 'Order'} ({doc.get('status') or ''})"
    elif dt == "Restaurant Table":
        title = f"Table {doc.get('table_number') or doc.name} ({doc.get('outlet') or ''})".strip()
    elif dt == "Table Reservation":
        title = f"{doc.get('guest_name') or 'Reservation'} — {doc.get('outlet') or ''} ({_fmt_date(doc.get('reservation_date'))})"
    elif dt == "Kitchen Order Ticket":
        title = f"KOT: {doc.get('restaurant_order') or doc.name} ({doc.get('outlet') or ''})".strip()
    elif dt == "Housekeeping Task":
        title = f"{doc.get('room') or 'Room'} — {doc.get('task_type') or 'Housekeeping'} ({doc.get('status') or ''})"
    elif dt == "Laundry Request":
        title = f"{doc.get('room') or doc.get('guest') or 'Laundry'} ({doc.get('status') or ''})"
    elif dt == "Lost and Found":
        title = f"{(doc.get('item_description') or 'Item')[:50]} — {doc.get('property') or ''}".strip(" —")
    elif dt == "Meal Subscription":
        title = f"{doc.get('customer') or doc.get('guest') or 'Meal Plan'} — {doc.get('plan_name') or ''}".strip(" —")
    elif dt == "Night Audit":
        title = f"{doc.get('property') or 'Night Audit'} ({_fmt_date(doc.get('audit_date'))})"

    if title:
        doc.title = title[:140]
