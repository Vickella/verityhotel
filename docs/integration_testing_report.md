# Integration Testing Report

- **VerityPOS (`pos_next` `3.0.0`, commit `74d22c8`)**:
  - Frontend Vue SPA (`pos_next/POS`) built cleanly with `vite` (`v6.4.6`) and `workbox-build` PWA (`67` precache entries), served at `/pos` (HTTP `200`).
  - Browser checkout verified end-to-end as `vh_cashier@test.local` on `VH POS - VH` for mixed cart (`VH-SODA-330` Stock + `VH-MEAL-CHICK-CHIPS` Product Bundle + `VH-LAUNDRY` Service) producing `ACC-SINV-2026-00006` (`$20.50` paid) with `4` Stock Ledger Entries (`-3.30` stock value) and `6` balanced GL Entries (`44.30` Dr = `44.30` Cr).
  - `pos_next` regression suites passed: `test_packed_items_regression` (`3/3` OK) and `test_items_pricing` (`11/11` OK).
  - `verityhotel.integrations.veritypos.settle_order_via_pos` verified creating and submitting `pos_next`-compatible `Sales Invoice` (`is_pos=1, update_stock=1`) with duplicate billing prevention.
- **Optional Integrations (`frappe_fiscalisation`, Paynow, OTAs)**:
  - `VerityHotel Settings.enable_fiscalisation` validates that `frappe_fiscalisation` is installed before activation; external gateway calls remain disabled until site credentials are configured.
