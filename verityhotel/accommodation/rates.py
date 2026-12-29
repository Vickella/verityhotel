import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, flt, getdate


@frappe.whitelist()
def calculate_nightly_rates(
	room_type,
	arrival_date,
	departure_date,
	rate_plan=None,
	customer=None,
	adults=1,
	children=0,
	property_name=None,
):
	"""Calculate nightly rate breakdown for a room type across arrival_date..departure_date."""
	start = getdate(arrival_date)
	end = getdate(departure_date)
	nights = date_diff(end, start)
	if nights < 0:
		frappe.throw(_("Departure Date cannot be before Arrival Date."))

	# Day-use is 0 nights -> billable as 1 day-use unit
	billable_nights = max(nights, 1)

	rt = frappe.get_cached_doc("Room Type", room_type)
	base_rate = flt(rt.base_rate)
	plan_doc = frappe.get_cached_doc("Rate Plan", rate_plan) if rate_plan else None

	# Fallback to Item Price if Price List is configured on Rate Plan (or Property when base_rate is unset)
	price_list = None
	if plan_doc and plan_doc.price_list:
		price_list = plan_doc.price_list
	elif property_name and not base_rate:
		price_list = frappe.db.get_value("Hospitality Property", property_name, "default_price_list")

	if price_list and rt.default_item:
		item_price = frappe.db.get_value(
			"Item Price",
			{"item_code": rt.default_item, "price_list": price_list, "selling": 1},
			"price_list_rate",
		)
		if item_price is not None:
			base_rate = flt(item_price)

	customer_group = frappe.db.get_value("Customer", customer, "customer_group") if customer else None
	adults = cint(adults) or 1
	children = cint(children) or 0

	nightly_breakdown = []
	total_room_amount = 0.0

	for i in range(billable_nights):
		stay_date = add_days(start, i)
		is_weekend = stay_date.weekday() in (4, 5)  # Friday & Saturday nights
		night_rate = base_rate

		matched_rate = None
		if plan_doc and plan_doc.rules:
			matched_rate = _match_rate_rule(
				plan_doc.rules,
				room_type=room_type,
				stay_date=stay_date,
				is_weekend=is_weekend,
				total_nights=billable_nights,
				customer=customer,
				customer_group=customer_group,
			)
		if matched_rate is None and rt.get("rate_rules"):
			matched_rate = _match_rate_rule(
				rt.rate_rules,
				room_type=room_type,
				stay_date=stay_date,
				is_weekend=is_weekend,
				total_nights=billable_nights,
				customer=customer,
				customer_group=customer_group,
			)
		if matched_rate is not None:
			night_rate = matched_rate

		pricing_basis = (plan_doc.pricing_basis if plan_doc else None) or rt.get("pricing_basis") or "Per Room Per Night"
		if pricing_basis == "Per Person Per Night":
			night_rate = night_rate * max(adults, 1)

		extra_adult_rate = flt(plan_doc.extra_adult_rate) if plan_doc else flt(rt.get("extra_adult_rate"))
		extra_child_rate = flt(plan_doc.extra_child_rate) if plan_doc else flt(rt.get("extra_child_rate"))

		# Extra occupant charges beyond room type standard capacity
		extra_adults = max(0, adults - cint(rt.max_adults or 2))
		if extra_adults and extra_adult_rate:
			night_rate += extra_adults * extra_adult_rate
		if children and extra_child_rate:
			night_rate += children * extra_child_rate

		nightly_breakdown.append(
			{
				"date": str(stay_date),
				"rate": flt(night_rate, 2),
				"is_weekend": is_weekend,
			}
		)
		total_room_amount += flt(night_rate, 2)

	avg_rate = flt(total_room_amount / billable_nights, 2) if billable_nights else 0.0
	return {
		"nights": billable_nights,
		"average_rate": avg_rate,
		"total_amount": flt(total_room_amount, 2),
		"breakdown": nightly_breakdown,
	}


def _match_rate_rule(rules, room_type, stay_date, is_weekend, total_nights, customer, customer_group):
	"""Select highest-specificity matching Rate Plan Rule."""
	best_score = -1
	best_rate = None

	for r in rules:
		if r.room_type != room_type:
			continue
		if r.from_date and getdate(r.from_date) > stay_date:
			continue
		if r.to_date and getdate(r.to_date) < stay_date:
			continue
		if cint(r.min_nights) and total_nights < cint(r.min_nights):
			continue
		if r.day_of_week == "Weekends" and not is_weekend:
			continue
		if r.day_of_week == "Weekdays" and is_weekend:
			continue
		if r.customer and r.customer != customer:
			continue
		if r.customer_group and r.customer_group != customer_group:
			continue

		score = 0
		if r.customer:
			score += 16
		if r.customer_group:
			score += 8
		if r.from_date or r.to_date:
			score += 4
		if r.day_of_week in ("Weekends", "Weekdays"):
			score += 2
		if cint(r.min_nights) > 1:
			score += 1

		if score > best_score:
			best_score = score
			best_rate = flt(r.rate)

	return best_rate
