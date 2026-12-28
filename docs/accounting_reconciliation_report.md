# Accounting Reconciliation Report

Verified on `verityhotel.local` across `test_verityhotel_e2e.py` and `test_advanced_uat.py`:
- **GL Balance**: Every submitted `Sales Invoice` and `Payment Entry` reconciles `SUM(debit) == SUM(credit)` in `tabGL Entry` (`is_cancelled = 0`).
- **Advance Deposits**: `HotelReservation.create_deposit_payment_entry()` posts customer advances without premature revenue recognition; `GuestFolio.generate_sales_invoice()` allocates advances automatically (`allocate_advances_automatically = 1`).
- **No Double Revenue**: Room-service orders charged to `Guest Folio` are invoiced once at check-out; immediate VerityPOS `Sales Invoice` transactions are never re-billed on the guest folio.
- **Cost of Sales & Inventory**: `Product Bundle` sales with `update_stock = 1` post `Cost of Goods Sold` and `Stock In Hand` GL entries matching `Stock Ledger Entry` valuation.
