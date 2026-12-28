# Production Certification

**Certification Status:** **Certified for Commercial Deployment (with Optional External Gateways Documented)**
**Release Version:** `1.3.0`
**Git Tag (VerityHotel):** `v1.3.0` on `main`
**Git Commit (POS Next):** `74d22c8` (`BrainWise-DEV/POSNext`, `pos_next` `3.0.0`)
**Platform:** Frappe `15.111.1`, ERPNext `15.111.0`, `verityhotel.local`, `verityhotel-p4-clean.local`

## Evidence Summary
| Area | Status | Evidence |
|---|---|---|
| Clean Installation & Migration | Passed | `bench new-site verityhotel-p4-clean.local ... --install-app erpnext --install-app pos_next --install-app verityhotel` (without `--force`) exited `0`; `migrate` & `bench build --app verityhotel` exited `0` |
| Automated Functional & Regression | Passed | **19/19 tests passed in 149.953s** (`bench --site verityhotel.local run-tests --app verityhotel`) covering Accommodation, Restaurant, KDS, VerityPOS, Canteen, Events, Housekeeping Maintenance, Multi-Branch, and Non-Hospitality ERPNext isolation |
| VerityPOS (`pos_next`) Frontend & Regression | Passed | `pos_next/POS` built cleanly (`vite` + `workbox-build` PWA); `/pos` returns HTTP `200`; `test_packed_items_regression` (**3/3 OK**) and `test_items_pricing` (**11/11 OK**) passed |
| Browser User Acceptance & Role Controls | Passed | **15/15 Playwright Chrome checks passed** (`uat_suite.mjs`) across `Administrator`, `Receptionist`, `Waiter`, `Kitchen Staff`, `Housekeeping Staff`, `Event Coordinator`, `Accountant`, `Cashier`, Mobile (`390x844`), and `/pos` mixed checkout |
| Accounting & Stock Ledger Reconciliation | Passed | `ACC-SINV-2026-00006`: `4` Stock Ledger Entries (`-3.30` stock value) and `6` balanced GL Entries (`44.30` Dr = `44.30` Cr); Canteen, Event, and Accommodation invoices reconciled |
| Security & Role Controls | Passed | Waiter discount limit, Kitchen Staff invoice restriction, void/maintenance audit logs, and role-based browser access verified |

## Remaining Optional Integrations
- **External Gateways**: Live `frappe_fiscalisation`, Paynow, WhatsApp, and OTA integrations require customer-specific site credentials and remain disabled by default until configured.
