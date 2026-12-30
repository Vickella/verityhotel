# Production Certification

**Certification Status:** **Certified for Controlled Commercial Operation**
**Release Version:** `1.5.0`
**Git Branch / Commit:** `main` (verified at `99bbfe4` + release documentation closure)
**Git Commit (POS Next):** `74d22c8` (`BrainWise-DEV/POSNext`, `pos_next` `3.0.0`)
**Platform:** Frappe `15.111.1`, ERPNext `15.111.0`, `verityhotel.veritypack.cloud`, `veritymine.veritypack.cloud`

## Evidence Summary (v1.5.0 Release Closure — 2026-12-30)
| Area | Status | Evidence |
|---|---|---|
| Clean Installation & Isolated Regression | Passed | Created isolated `verityhotel-ci.local` (`erpnext`, `pos_next`, `verityhotel`); **29/29 automated tests passed in 23.220s** (`bench --site verityhotel-ci.local run-tests --app verityhotel`) covering Accommodation, Group Bookings, Status Guard, Structured Amenities, Dashboard, Restaurant, KDS, VerityPOS, Canteen, Events, Housekeeping, and Security |
| Live Staging Browser UAT | Passed | **6/6 Playwright Chrome scenarios passed** on `https://verityhotel.veritypack.cloud` (`0` errors): Workspace, Dashboard integer charts, `Room Type` layout & full-width Rate Rules, 3-Room/6-Adult/31-Night Group Booking (`RES-2026-00011`, `$8,370.00`), and full Reservation Lifecycle (`RES-2026-00012`) |
| Accounting, Advance & Housekeeping Reconciliation | Passed | `RES-2026-00012`: `ACC-PAY-2026-00012` (`Cash - VGH` Dr `90.0` / `Debtors - VGH` Cr `90.0`), `ACC-SINV-2026-00006` (`Debtors - VGH` Dr `90.0` / `Service - VGH` Cr `90.0`, `outstanding_amount: 0.0`, `status: Paid`), and `HK-2026-00006` (`Checkout Cleaning`) verified; temporary UAT records safely cancelled |
| Deployment Parity | Passed | Both `verityhotel.veritypack.cloud` and `veritymine.veritypack.cloud` migrated to `99bbfe4`, assets built (`bench build --app verityhotel`), and Zenze Mine records preserved |
| VerityPOS (`pos_next`) Frontend & Regression | Passed | `pos_next/POS` built cleanly (`vite` + `workbox-build` PWA); `/pos` returns HTTP `200`; `test_packed_items_regression` (**3/3 OK**) and `test_items_pricing` (**11/11 OK**) passed |

## Remaining Optional Integrations & Limitations
- **External Gateways**: Live `frappe_fiscalisation`, Paynow, WhatsApp, and OTA integrations require customer-specific site credentials and remain disabled by default until configured.
- **Local Workstation WSL**: Local WSL `bench` hung on the developer workstation; full regression testing was executed instead on an isolated clean site (`verityhotel-ci.local`) on the staging server with identical Frappe/ERPNext/POS Next versions.
