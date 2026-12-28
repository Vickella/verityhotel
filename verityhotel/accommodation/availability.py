import frappe
from frappe import _
from frappe.utils import cint, getdate

from verityhotel.utils.feature_guard import get_settings, require_feature

ACTIVE_BOOKING_STATUSES = (
	"Provisional Reservation",
	"Confirmed Reservation",
	"Checked In",
)


def _dates_overlap(start_a, end_a, start_b, end_b, allow_same_day_turnover=True):
	"""Return True if two date ranges overlap under the turnover policy."""
	a1, a2 = getdate(start_a), getdate(end_a)
	b1, b2 = getdate(start_b), getdate(end_b)
	if allow_same_day_turnover:
		return a1 < b2 and a2 > b1
	return a1 <= b2 and a2 >= b1


def get_unavailable_rooms(
	property_name,
	arrival_date,
	departure_date,
	exclude_reservation=None,
	lock_for_update=False,
):
	"""Return set of Hotel Room names unavailable for the requested dates."""
	company = frappe.db.get_value("Hospitality Property", property_name, "company")
	settings = get_settings(company=company, property_name=property_name)
	allow_turnover = cint(settings.allow_same_day_turnover) if settings else 1

	# 1. Rooms blocked by Out of Service / Maintenance Block
	blocked_rooms = set(
		frappe.get_all(
			"Hotel Room",
			filters={
				"property": property_name,
				"operational_status": ["in", ["Out of Service", "Maintenance Block"]],
			},
			pluck="name",
		)
	)

	# 2. Rooms allocated to overlapping active reservations
	res_filters = {
		"property": property_name,
		"status": ["in", list(ACTIVE_BOOKING_STATUSES)],
		"arrival_date": ["<", departure_date] if allow_turnover else ["<=", departure_date],
		"departure_date": [">", arrival_date] if allow_turnover else [">=", arrival_date],
	}
	if exclude_reservation:
		res_filters["name"] = ["!=", exclude_reservation]

	if lock_for_update:
		res_names = frappe.db.sql(
			"""
			SELECT name FROM `tabHotel Reservation`
			WHERE property = %s
			  AND status IN %s
			  AND arrival_date < %s
			  AND departure_date > %s
			  AND name != %s
			FOR UPDATE
			""",
			(
				property_name,
				ACTIVE_BOOKING_STATUSES,
				departure_date,
				arrival_date,
				exclude_reservation or "",
			),
			pluck=True,
		)
	else:
		res_names = frappe.get_all("Hotel Reservation", filters=res_filters, pluck="name")

	if res_names:
		allocated = frappe.get_all(
			"Reservation Room",
			filters={"parent": ["in", res_names], "room": ["is", "set"]},
			pluck="room",
		)
		blocked_rooms.update(allocated)

	return blocked_rooms


@frappe.whitelist()
def get_available_rooms(
	property_name,
	arrival_date,
	departure_date,
	room_type=None,
	exclude_reservation=None,
):
	"""Return available Hotel Rooms and unallocated pool capacity for a property and date range."""
	company = frappe.db.get_value("Hospitality Property", property_name, "company")
	require_feature("enable_accommodation", company=company, property_name=property_name)

	if getdate(departure_date) < getdate(arrival_date):
		frappe.throw(_("Departure Date cannot be before Arrival Date."))

	unavailable = get_unavailable_rooms(
		property_name, arrival_date, departure_date, exclude_reservation=exclude_reservation
	)

	room_filters = {"property": property_name}
	if room_type:
		room_filters["room_type"] = room_type

	all_rooms = frappe.get_all(
		"Hotel Room",
		filters=room_filters,
		fields=[
			"name",
			"room_number",
			"room_name",
			"room_type",
			"floor_building",
			"operational_status",
			"housekeeping_status",
			"max_adults",
			"max_children",
		],
		order_by="room_number asc",
	)
	available_rooms = [r for r in all_rooms if r.name not in unavailable]

	# Account for confirmed/provisional unallocated reservations by room_type
	unallocated_counts = _get_unallocated_room_type_counts(
		property_name, arrival_date, departure_date, exclude_reservation=exclude_reservation
	)

	by_type = {}
	for r in available_rooms:
		by_type.setdefault(r.room_type, []).append(r)

	summary = []
	for rt, rooms_list in by_type.items():
		unalloc = unallocated_counts.get(rt, 0)
		net_available = max(0, len(rooms_list) - unalloc)
		summary.append(
			{
				"room_type": rt,
				"physical_available": len(rooms_list),
				"unallocated_reserved": unalloc,
				"net_available": net_available,
				"rooms": rooms_list,
			}
		)

	return {
		"available_rooms": available_rooms,
		"by_room_type": summary,
	}


def _get_unallocated_room_type_counts(property_name, arrival_date, departure_date, exclude_reservation=None):
	rows = frappe.db.sql(
		"""
		SELECT rr.room_type, COUNT(rr.name) AS cnt
		FROM `tabReservation Room` rr
		INNER JOIN `tabHotel Reservation` hr ON hr.name = rr.parent
		WHERE hr.property = %s
		  AND hr.status IN %s
		  AND hr.arrival_date < %s
		  AND hr.departure_date > %s
		  AND hr.name != %s
		  AND (rr.room IS NULL OR rr.room = '')
		GROUP BY rr.room_type
		""",
		(
			property_name,
			ACTIVE_BOOKING_STATUSES,
			departure_date,
			arrival_date,
			exclude_reservation or "",
		),
		as_dict=True,
	)
	return {r.room_type: cint(r.cnt) for r in rows}


def validate_reservation_availability(res_doc, lock_for_update=True):
	"""Server-side concurrency-safe availability check for a Hotel Reservation."""
	if res_doc.status in ("Cancelled", "No-Show", "Expired", "Waitlisted", "Checked Out", "Closed"):
		return

	unavailable = get_unavailable_rooms(
		res_doc.property,
		res_doc.arrival_date,
		res_doc.departure_date,
		exclude_reservation=res_doc.name,
		lock_for_update=lock_for_update,
	)

	seen_rooms = set()
	requested_by_type = {}
	for row in res_doc.rooms:
		if row.room:
			if row.room in seen_rooms:
				frappe.throw(_("Room {0} is listed more than once in this reservation.").format(row.room))
			seen_rooms.add(row.room)
			if row.room in unavailable:
				frappe.throw(
					_("Room {0} is not available from {1} to {2}.").format(
						row.room, res_doc.arrival_date, res_doc.departure_date
					)
				)
		else:
			requested_by_type[row.room_type] = requested_by_type.get(row.room_type, 0) + 1

	if requested_by_type:
		avail = get_available_rooms(
			res_doc.property,
			res_doc.arrival_date,
			res_doc.departure_date,
			exclude_reservation=res_doc.name,
		)
		net_map = {d["room_type"]: d["net_available"] for d in avail["by_room_type"]}
		for rt, req_cnt in requested_by_type.items():
			# Subtract any already-assigned rooms in THIS reservation of the same type
			assigned_same_type = sum(1 for r in res_doc.rooms if r.room and r.room_type == rt)
			effective_net = max(0, net_map.get(rt, 0) - assigned_same_type)
			if req_cnt > effective_net:
				frappe.throw(
					_("Insufficient availability for Room Type {0}: requested {1}, available {2}.").format(
						rt, req_cnt, effective_net
					)
				)
