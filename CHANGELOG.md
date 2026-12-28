# Changelog

All notable changes to **VerityHotel** are documented in this file.

## [1.4.0] - 2026-12-29
### Added
- **Intelligent Receive Payment**: Added `HotelReservation.receive_payment()` and `GuestFolio.receive_payment()` (allocates directly to unpaid submitted `Sales Invoice`s or creates linked Customer Advance `Payment Entry` records, enforces overpayment guards, and syncs `payment_status`, `deposit_received`, `total_invoiced`, and `outstanding_balance`).
- **Live Rate Plan & Default Automation**: Added client-side automatic rate calculation on `Hotel Reservation` (`property`, `rate_plan`, `arrival_date`, `departure_date`, `customer`, and `rooms` row changes), `Restaurant Order` table → outlet/property defaults, and `Event Booking` venue → property/capacity defaults.
- **Balanced Form Layouts & Financial Summary**: Reorganized `Hotel Reservation` into balanced two-column `Booking Details`, `Stay Details`, `Financial Summary` (`accommodation_amount`, `additional_charges`, `total_amount`, `payment_status`, `deposit_required`, `deposit_received`, `total_invoiced`, `outstanding_balance`), and `Linked Documents & Notes` sections.
- **Rate Plan Rule Grid**: Reordered and sized `Rate Plan Rule` columns (`room_type`, `rate_category`, `rate` (`Nightly Rate`), `from_date`, `to_date`, `day_of_week`) so nightly rates are prominently visible in the grid.
- **Meaningful Link Titles & List Views**: Enabled `show_title_field_in_link` and `title_field` across `Guest Profile`, `Hotel Room`, `Hospitality Property`, `Hospitality Outlet`, `Room Type`, `Event Venue`, `Meal Plan`, `Restaurant Table`, `Rate Plan`, `Hotel Reservation`, and `Event Booking`.
- **VerityPOS Universal Branding**: Added idempotent `ensure_veritypos_branding()` in `verityhotel.setup.branding` (`after_install` / `after_migrate`) and updated `VerityHotel Settings` label to `VerityPOS Integration`.

## [1.3.0] - 2026-12-28
### Added
- **Institutional & Canteen Catering (`MealSubscription`)**: Added `invoiced_meals` and `last_invoice` tracking, double-billing prevention, `update_stock=1` Product Bundle ingredient deduction on consolidated invoicing, contextual `meal_subscription.js` form actions (`Record Meal`, `Generate Consolidated Invoice`, `Last Invoice`), and standalone `Canteen & Meal Plans` Workspace visibility when `enable_restaurant=0`.
- **Conferences, Events & Outside Catering (`EventBooking`)**: Added `complete_event()`, `cancel_event()`, `update_stock=1` with `Catering`/`Restaurant` warehouse preference for food bundles on `generate_final_invoice()`, and contextual `event_booking.js` actions (`Complete Event`, `Cancel Event`, `View Sales Invoice`, `View Quotation`).
- **Housekeeping & Maintenance (`HousekeepingTask`)**: Added `report_maintenance_issue(issue_description, block_room)` with `Hospitality Audit Log` recording and `Maintenance Block` room availability enforcement, plus `housekeeping_task.js` UI action.
- **Workspace Operations**: Added `Operations & Stock` Link Card (`Stock Entry`, `Purchase Invoice`, `Asset`, `Asset Maintenance`) to `VerityHotel` Workspace.
- **Phase IV Automated & Browser Regression**: Added `test_phase4_scenarios.py` (`19` total automated tests) and expanded `uat_suite.mjs` to `15` checks adding `Housekeeping Staff`, `Event Coordinator`, and `Accountant` roles.

### Fixed
- Fixed `TimestampMismatchError` in `EventBooking.create_quotation()` and double-counted `deposit_received` in `EventBooking.create_deposit_payment_entry()`.

## [1.2.0] - 2026-12-28
### Added
- Built and verified the VerityPOS (`pos_next` `3.0.0`, commit `74d22c8`) Vue SPA (`/pos`) with `vite` + `workbox-build` PWA generation.
- Completed end-to-end browser checkout in `/pos` as `vh_cashier@test.local` (opening POS shift on `VH POS - VH`, adding Stock Item `VH-SODA-330`, Product Bundle `VH-MEAL-CHICK-CHIPS`, and Non-stock Service `VH-LAUNDRY`, completing cash checkout -> `ACC-SINV-2026-00006`, reconciled `4` SLEs and `6` balanced GL entries).
- Added `"Open in VerityPOS"` (`/pos?restaurant_order=...`) action button on `Restaurant Order` and synchronized KDS `Kitchen Order Ticket` status transitions (`Preparing` -> `In Progress`, `Ready` -> `Ready`, `Served` -> `Served`) back to `Restaurant Order`.
- Set `title_field` on `Hotel Reservation` (`customer`) and `Event Booking` (`event_name`) for human-readable list/link display.
- Added reusable Playwright browser UAT suite (`verityhotel/verityhotel/tests/browser/uat_suite.mjs`) covering **12/12 checks** across Administrator, `Receptionist`, `Waiter`, `Kitchen Staff`, and `Cashier` roles, Mobile responsiveness (`390x844`), and `/pos` mixed checkout.
- Verified clean site installation on `verityhotel-clean.local` (`erpnext`, `pos_next`, `verityhotel`).

### Fixed
- Fixed `pos_next` regression test fixture (`pos_next/test_packed_items_regression.py`) to align transaction currency with company default currency; all 3 `test_packed_items_regression` tests and all 11 `test_items_pricing` tests pass.

## [1.1.0] - 2026-12-28
### Added
- Structured Workspace **Link Cards** (`Accommodation`, `Restaurant & Food Service`, `Catering & Events`, `Reports & Analytics`, `Setup & Controls`) with dynamic visibility per `VerityHotel Settings`.
- Form JS contextual action buttons on `Hotel Reservation`, `Guest Folio`, `Restaurant Order`, `Event Booking`, `Night Audit`, and `Housekeeping Task`.
- 3 additional Script Reports: `Guest Ledger and Folio Summary`, `Room Availability and Housekeeping Status`, and `Ingredient Consumption and Wastage` (8 Script Reports total).
- Expanded `TestAdvancedUAT` regression suite (`15` tests total) covering all 8 business configurations, 5+ `Product Bundle` meals, UOM conversions, Stock Ledger & GL value reconciliation, 3-room corporate integrated stay, and role-based security negative tests.
- Playwright Chrome browser UAT verification across Workspace, Front Desk, Reservations, KDS, Restaurant Orders, Reports, and Mobile responsiveness (`390x844`).

### Fixed
- Normalized `Product Bundle Item` quantities to `stock_uom` via `UOM Conversion Detail` in `verityhotel.restaurant.menu.create_or_update_meal` so ERPNext `Packed Item` deducts accurate stock quantities.
- Pulled pre-check-in advance deposit `Payment Entry` records into `Guest Folio` during `HotelReservation._ensure_guest_folio()`.

## [1.0.0] - 2026-12-28
### Added
- Initial commercial release of VerityHotel on Frappe v15 and ERPNext v15 with VerityPOS (`pos_next`) integration.
