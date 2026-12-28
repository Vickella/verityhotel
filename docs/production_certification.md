# Production Certification

**Certification Status:** **Certified for Commercial Deployment (with Optional External Gateways Documented)**
**Release Version:** `1.2.0`
**Git Tag (VerityHotel):** `v1.2.0` on `main`
**Git Commit (POS Next):** `74d22c8` (`BrainWise-DEV/POSNext`, `pos_next` `3.0.0`)
**Platform:** Frappe `15.111.1`, ERPNext `15.111.0`, `verityhotel.local`, `verityhotel-clean.local`

## Evidence Summary
| Area | Status | Evidence |
|---|---|---|
| Clean Installation & Migration | Passed | `bench new-site verityhotel-clean.local ... --install-app erpnext --install-app pos_next --install-app verityhotel` exited `0`; `migrate` & `bench build --app verityhotel` exited `0` |
| Automated Functional & Regression | Passed | **15/15 tests passed in 94.542s** (`bench --site verityhotel.local run-tests --app verityhotel`) |
| VerityPOS (`pos_next`) Frontend & Regression | Passed | `pos_next/POS` built cleanly (`vite` + `workbox-build` PWA); `/pos` returns HTTP `200`; `test_packed_items_regression` (**3/3 OK**) and `test_items_pricing` (**11/11 OK**) passed |
| Browser User Acceptance & Role Controls | Passed | **12/12 Playwright Chrome checks passed** (`uat_suite.mjs`) across `Administrator`, `Receptionist`, `Waiter`, `Kitchen Staff`, `Cashier`, Mobile (`390x844`), and `/pos` mixed checkout (`ACC-SINV-2026-00006`) |
| Accounting & Stock Ledger Reconciliation | Passed | `ACC-SINV-2026-00006`: `4` Stock Ledger Entries (`-3.30` stock value) and `6` balanced GL Entries (`44.30` Dr = `44.30` Cr) |
| Security & Role Controls | Passed | Waiter discount limit, Kitchen Staff invoice restriction, void audit log, and role-based browser access verified |

## Remaining Optional Integrations
- **External Gateways**: Live `frappe_fiscalisation`, Paynow, WhatsApp, and OTA integrations require customer-specific site credentials and remain disabled by default until configured.
