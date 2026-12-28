# Security Review

## Controls Implemented
- **Server-Side Feature Guarding**: `require_feature()` enforces `VerityHotel Settings` on all DocTypes and `@frappe.whitelist()` endpoints.
- **Multi-Company & Branch Isolation**: `validate_company_dimensions()` prevents cross-company Property, Outlet, Warehouse, Cost Center, and Account linkage.
- **Segregation of Duties**: Waiter discount limits, mandatory void reasons, and manager-only overrides are enforced server-side and recorded in `Hospitality Audit Log`.
- **Idempotency & Concurrency**: `FOR UPDATE` locks prevent room and venue double-bookings; KOT generation uses `idempotency_key`; Sales Invoice hooks prevent duplicate billing of `Restaurant Order` and `Guest Folio Entry`.
