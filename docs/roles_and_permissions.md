# Roles & Permissions

VerityHotel creates 16 industry-specific roles idempotently on install/migrate:
- `Hospitality Administrator`
- `Hotel Manager`
- `Receptionist`
- `Reservations Officer`
- `Housekeeping Supervisor`
- `Housekeeping Staff`
- `Restaurant Manager`
- `Waiter`
- `Cashier`
- `Kitchen Supervisor`
- `Kitchen Staff`
- `Bar Staff`
- `Catering Manager`
- `Event Coordinator`
- `Stores Officer`
- `Maintenance Officer`

## Segregation of Duties & Audit Trail
- Sensitive actions (order item voids, discounts above `max_waiter_discount_percent`, room transfers, booking cancellations, folio transfers) are enforced server-side and logged in **Hospitality Audit Log** with user, timestamp, original value, new value, approving user, and reason.
