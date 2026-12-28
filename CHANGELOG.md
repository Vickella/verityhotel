# Changelog

All notable changes to **VerityHotel** are documented in this file.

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
