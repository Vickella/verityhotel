# Accounting Integration & Financial Integrity

ERPNext remains the single authoritative General Ledger.

## Key Controls
1. **No Premature Revenue on Booking**: Creating or confirming a `Hotel Reservation` or `Event Booking` posts zero GL entries.
2. **Customer Advances**: Advance deposits create native `Payment Entry` (`Receive`) documents linked to `vh_reservation` / `vh_guest_folio` / `vh_event_booking`, which are allocated to `Sales Invoice` at final billing (`allocate_advances_automatically = 1`).
3. **Single Financial Posting**: `Guest Folio Entry` tracks `invoiced` and `sales_invoice` per row. Charges already billed via VerityPOS (`pos_next`) are recorded with `invoiced = 1` so check-out never duplicates revenue.
4. **Balanced GL & Dimension Allocation**: `Property`, `Outlet`, `Branch`, and `Cost Center` are validated against `Company` and propagated to `Sales Invoice` and `Payment Entry`.
