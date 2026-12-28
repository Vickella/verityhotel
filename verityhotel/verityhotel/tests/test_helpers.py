import frappe
from frappe.utils import today

from verityhotel.restaurant.menu import create_or_update_meal
from verityhotel.setup.guided_setup import run_guided_setup


def ensure_test_master_data():
	company = frappe.db.get_single_value("Global Defaults", "default_company") or frappe.db.get_value(
		"Company", {}, "name"
	)
	currency = frappe.db.get_value("Company", company, "default_currency") or "USD"
	abbr = frappe.db.get_value("Company", company, "abbr")
	cost_center = frappe.db.get_value("Company", company, "cost_center")
	income_account = (
		frappe.db.get_value("Company", company, "default_income_account")
		or frappe.db.get_value("Account", {"company": company, "root_type": "Income", "is_group": 0}, "name")
	)
	expense_account = (
		frappe.db.get_value("Company", company, "default_expense_account")
		or frappe.db.get_value("Account", {"company": company, "root_type": "Expense", "is_group": 0}, "name")
	)

	for uom in ("Nos", "Kg", "Litre"):
		if not frappe.db.exists("UOM", uom):
			frappe.get_doc({"doctype": "UOM", "uom_name": uom}).insert(ignore_permissions=True)

	item_group = frappe.db.get_value("Item Group", {"is_group": 0}, "name") or "All Item Groups"
	price_list = frappe.db.get_value("Price List", {"selling": 1, "enabled": 1}, "name")
	if not price_list:
		pl = frappe.get_doc(
			{"doctype": "Price List", "price_list_name": "VH Standard Selling", "selling": 1, "enabled": 1, "currency": currency}
		).insert(ignore_permissions=True)
		price_list = pl.name

	parent_wh = frappe.db.get_value("Warehouse", {"company": company, "is_group": 1}, "name")
	kitchen_wh = _get_or_create_wh("VH Kitchen Store", company, abbr, parent_wh)
	bar_wh = _get_or_create_wh("VH Bar Store", company, abbr, parent_wh)

	mop = frappe.db.get_value("Mode of Payment", {"enabled": 1}, "name") or "Cash"
	if not frappe.db.exists("Mode of Payment Account", {"parent": mop, "company": company}):
		cash_acc = frappe.db.get_value("Company", company, "default_cash_account") or frappe.db.get_value(
			"Account", {"company": company, "account_type": "Cash", "is_group": 0}, "name"
		)
		if cash_acc:
			mop_doc = frappe.get_doc("Mode of Payment", mop)
			mop_doc.append("accounts", {"company": company, "default_account": cash_acc})
			mop_doc.save(ignore_permissions=True)

	customer = frappe.db.get_value("Customer", {"customer_name": "VH Test Guest"}, "name")
	if not customer:
		cust = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "VH Test Guest",
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}, "name") or "All Customer Groups",
				"territory": frappe.db.get_value("Territory", {"is_group": 0}, "name") or "All Territories",
			}
		).insert(ignore_permissions=True)
		customer = cust.name

	pos_profile = f"VH POS - {abbr}"
	if not frappe.db.exists("POS Profile", pos_profile):
		pp = frappe.get_doc(
			{
				"doctype": "POS Profile",
				"name": pos_profile,
				"company": company,
				"warehouse": kitchen_wh,
				"currency": currency,
				"selling_price_list": price_list,
				"write_off_account": expense_account,
				"write_off_cost_center": cost_center,
				"payments": [{"mode_of_payment": mop, "default": 1}],
			}
		).insert(ignore_permissions=True)
		pos_profile = pp.name

	property_name = "VH Grand Hotel"
	run_guided_setup(
		company=company,
		enable_accommodation=1,
		enable_restaurant=1,
		enable_catering_events=1,
		property_name=property_name,
		default_price_list=price_list,
		default_mode_of_payment=mop,
		main_warehouse=kitchen_wh,
		kitchen_warehouse=kitchen_wh,
		bar_warehouse=bar_wh,
		cost_center=cost_center,
	)
	frappe.db.set_value(
		"Hospitality Property",
		property_name,
		{
			"accommodation_income_account": income_account,
			"restaurant_income_account": income_account,
			"bar_income_account": income_account,
			"catering_income_account": income_account,
			"laundry_income_account": income_account,
			"default_pos_profile": pos_profile,
		},
	)

	rest_outlet = _get_or_create_outlet(
		"VH Main Restaurant", "Restaurant", kitchen_wh, property_name, company, pos_profile, price_list, income_account, cost_center, mop
	)
	bar_outlet = _get_or_create_outlet(
		"VH Lounge Bar", "Bar", bar_wh, property_name, company, pos_profile, price_list, income_account, cost_center, mop
	)

	room_svc_item = _get_or_create_item("VH-ROOM-STD", "Standard Room Night", 0, 60.0, item_group, price_list)
	laundry_item = _get_or_create_item("VH-LAUNDRY", "Laundry Service", 0, 10.0, item_group, price_list)
	venue_item = _get_or_create_item("VH-VENUE-CONF", "Conference Hall Hire", 0, 200.0, item_group, price_list)
	soda_item = _get_or_create_item("VH-SODA-330", "Bottled Soda 330ml", 1, 2.50, item_group, price_list, valuation_rate=1.0)

	chicken_ing = _get_or_create_item("VH-ING-CHICK", "Raw Chicken", 1, 0.0, item_group, price_list, uom="Kg", valuation_rate=6.0)
	potato_ing = _get_or_create_item("VH-ING-POTATO", "Raw Potatoes", 1, 0.0, item_group, price_list, uom="Kg", valuation_rate=2.0)
	oil_ing = _get_or_create_item("VH-ING-OIL", "Cooking Oil", 1, 0.0, item_group, price_list, uom="Litre", valuation_rate=4.0)

	# Ensure sufficient opening stock
	_ensure_stock(kitchen_wh, [(chicken_ing, 10.0, 6.0), (potato_ing, 20.0, 2.0), (oil_ing, 5.0, 4.0), (soda_item, 50.0, 1.0)], company)
	_ensure_stock(bar_wh, [(soda_item, 50.0, 1.0)], company)

	meal_item = "VH-MEAL-CHICK-CHIPS"
	create_or_update_meal(
		item_code=meal_item,
		item_name="Chicken and Chips",
		item_group=item_group,
		selling_price=8.00,
		price_list=price_list,
		components=[
			{"item_code": chicken_ing, "qty": 0.25, "uom": "Kg"},
			{"item_code": potato_ing, "qty": 0.30, "uom": "Kg"},
			{"item_code": oil_ing, "qty": 0.05, "uom": "Litre"},
		],
	)

	if not frappe.db.exists("Room Type", "Standard Room"):
		frappe.get_doc(
			{
				"doctype": "Room Type",
				"room_type_name": "Standard Room",
				"company": company,
				"property": property_name,
				"default_item": room_svc_item,
				"base_rate": 60.0,
				"max_adults": 2,
			}
		).insert(ignore_permissions=True)

	for rnum in ("101", "102"):
		rname = f"{property_name}-{rnum}"
		if not frappe.db.exists("Hotel Room", rname):
			frappe.get_doc(
				{
					"doctype": "Hotel Room",
					"room_number": rnum,
					"room_type": "Standard Room",
					"property": property_name,
					"company": company,
					"operational_status": "Available",
					"housekeeping_status": "Clean",
				}
			).insert(ignore_permissions=True)

	frappe.db.commit()
	return frappe._dict(
		company=company,
		currency=currency,
		abbr=abbr,
		cost_center=cost_center,
		income_account=income_account,
		expense_account=expense_account,
		price_list=price_list,
		kitchen_wh=kitchen_wh,
		bar_wh=bar_wh,
		mop=mop,
		customer=customer,
		pos_profile=pos_profile,
		property_name=property_name,
		rest_outlet=rest_outlet,
		bar_outlet=bar_outlet,
		room_svc_item=room_svc_item,
		laundry_item=laundry_item,
		venue_item=venue_item,
		soda_item=soda_item,
		chicken_ing=chicken_ing,
		potato_ing=potato_ing,
		oil_ing=oil_ing,
		meal_item=meal_item,
	)


def _get_or_create_wh(name, company, abbr, parent_wh):
	full_name = f"{name} - {abbr}"
	if frappe.db.exists("Warehouse", full_name):
		return full_name
	return frappe.get_doc(
		{"doctype": "Warehouse", "warehouse_name": name, "company": company, "parent_warehouse": parent_wh}
	).insert(ignore_permissions=True).name


def _get_or_create_outlet(name, outlet_type, warehouse, property_name, company, pos_profile, price_list, income_account, cost_center, mop):
	if frappe.db.exists("Hospitality Outlet", name):
		return name
	return frappe.get_doc(
		{
			"doctype": "Hospitality Outlet",
			"outlet_name": name,
			"property": property_name,
			"company": company,
			"outlet_type": outlet_type,
			"warehouse": warehouse,
			"pos_profile": pos_profile,
			"price_list": price_list,
			"income_account": income_account,
			"cost_center": cost_center,
			"default_mode_of_payment": mop,
		}
	).insert(ignore_permissions=True).name


def _get_or_create_item(code, name, is_stock, rate, item_group, price_list, uom="Nos", valuation_rate=0.0):
	if not frappe.db.exists("Item", code):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": name,
				"item_group": item_group,
				"stock_uom": uom,
				"is_stock_item": is_stock,
				"is_sales_item": 1,
				"standard_rate": rate,
				"valuation_rate": valuation_rate,
				"vh_is_menu_item": 1,
				"vh_available_in_pos": 1,
			}
		).insert(ignore_permissions=True)
	if rate > 0 and not frappe.db.exists("Item Price", {"item_code": code, "price_list": price_list}):
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": code,
				"price_list": price_list,
				"selling": 1,
				"price_list_rate": rate,
			}
		).insert(ignore_permissions=True)
	return code


def _ensure_stock(warehouse, items_list, company):
	se = frappe.new_doc("Stock Entry")
	se.stock_entry_type = "Material Receipt"
	se.company = company
	se.posting_date = today()
	added = False
	for item_code, qty, rate in items_list:
		curr = frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "actual_qty") or 0
		if curr < qty:
			se.append("items", {"item_code": item_code, "qty": qty - curr, "t_warehouse": warehouse, "basic_rate": rate})
			added = True
	if added:
		se.insert(ignore_permissions=True)
		se.submit()
