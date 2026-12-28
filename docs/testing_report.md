# Automated Testing Report

**Site:** `verityhotel.local` (Frappe `15.111.1`, ERPNext `15.111.0`, POS Next `3.0.0` (`74d22c8`), VerityHotel `1.2.0`)
**Command:** `bench --site verityhotel.local run-tests --app verityhotel`
**Result:** **15 tests ran in 94.542s — OK (0 failures, 0 errors)**

## Test Suites
- `verityhotel.verityhotel.tests.test_security_and_config` (3 tests): feature dependencies, server-side `PermissionError` on disabled modules, mandatory void reasons & `Hospitality Audit Log`.
- `verityhotel.verityhotel.tests.test_verityhotel_e2e` (7 tests): Product Bundle costing, mixed VerityPOS `Sales Invoice` (Bundle + Stock + Service), accommodation reservation/deposit/folio/room-service/checkout, `settle_order_via_pos` & duplicate billing prevention, wastage `Stock Entry`, `Event Venue` conflict & `Night Audit`, `pos_next.api.items.get_items`, Front Desk & Script Reports.
- `verityhotel.verityhotel.tests.test_advanced_uat` (5 tests): all 8 business configurations & Workspace visibility, UOM conversion (`250 Gram` -> `0.25 Kg`) & `Stock Ledger Entry` / `GL Entry` reconciliation, 3-room 4-night corporate integrated scenario with stay extension & split POS/folio billing, role-based security negative tests (`Waiter`, `Kitchen Staff`), and all 8 Script Reports.

## VerityPOS (`pos_next`) Regression Suites
- `bench --site verityhotel.local run-tests --app pos_next --module pos_next.test_packed_items_regression`: **Ran 3 tests in 27.317s — OK** (fixed currency fixture in `_sales_invoice_bundle_context()` to align with company default currency).
- `bench --site verityhotel.local run-tests --app pos_next --module pos_next.api.test_items_pricing`: **Ran 11 tests in 95.772s — OK**.
