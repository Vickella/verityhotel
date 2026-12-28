# Modular Business Configuration

VerityHotel is configured per Company via **VerityHotel Settings**.

## Core Business Setups
- **Enable Hotel and Accommodation Management**
- **Enable Restaurant and Food Service Management**
- **Enable Catering, Conferences and Events Management**

## Feature Dependencies Enforced Server-Side
- `enable_room_service` requires `enable_accommodation` and `enable_restaurant`
- `enable_housekeeping` and `enable_night_audit` require `enable_accommodation`
- `enable_table_reservations`, `enable_kitchen_display`, `enable_food_delivery`, and `enable_bar_management` require `enable_restaurant`

## Safe Deactivation & Enforcement
- Disabling a core module is blocked on the server if open reservations, open restaurant orders, or active event bookings exist.
- All DocType controllers and `@frappe.whitelist()` endpoints enforce `require_feature(...)` on the server so disabled features cannot be bypassed via API calls.
- Saving **VerityHotel Settings** dynamically updates the **VerityHotel** Workspace visibility.
