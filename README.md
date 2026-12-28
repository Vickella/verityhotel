# VerityHotel

**Enterprise Hospitality and Food Service Management System** built on **Frappe Framework v15** and **ERPNext v15**, with native **VerityPOS (`pos_next`)** and **Product Bundle** integration.

Developed by **VerityCore Consultancy (Private) Limited** (`devs@veritycore.co.zw`).

## Key Capabilities
- **Modular Configuration**: Per-company `VerityHotel Settings` with server-side feature guarding for Accommodation, Restaurant, Catering & Events, Bar, KDS, Room Service, Housekeeping, Laundry, Meal Plans, and Night Audit.
- **Multi-Company, Branch & Outlet**: `Hospitality Property` and `Hospitality Outlet` with strict company, branch, warehouse, cost center, and account validation.
- **Accommodation & Front Desk**: `Room Type`, `Hotel Room`, `Rate Plan`, concurrency-safe `Hotel Reservation`, `Guest Profile`, `Guest Folio`, `Front Desk` page (`/app/front-desk`), `Housekeeping Task`, `Lost and Found`, and `Laundry Request`.
- **Restaurant, KDS & VerityPOS**: `Menu Category`, `Preparation Station`, `Dining Area`, `Restaurant Table`, `Table Reservation`, `Restaurant Order`, `Kitchen Order Ticket` & `Kitchen Display` (`/app/kitchen-display`), `Product Bundle` meal costing & wastage, and `pos_next` integration.
- **Catering & Events**: `Event Venue` conflict prevention and `Event Booking` lifecycle.
- **Reporting & Print Formats**: Occupancy/ADR/RevPAR, Daily Restaurant Sales, Meal Cost & Profitability, Event Profitability, Hospitality Revenue by Stream, and A4/80mm Print Formats.

## Installation
```bash
bench get-app https://github.com/Vickella/verityhotel.git
bench --site <site-name> install-app verityhotel
bench --site <site-name> migrate
bench build --app verityhotel
```

## Documentation
See the [docs/](docs/) directory for full architecture, installation, configuration, user/administrator guides, testing report, and production certification.
