# Production Certification

**Certification Status:** **Conditionally Certified (with Documented Limitations)**
**Release Version:** `1.1.0`
**Git Commit (VerityHotel):** `v1.1.0` on `main`
**Git Commit (POS Next):** `BrainWise-DEV/POSNext` (`pos_next` `3.0.0`)
**Platform:** Frappe `15.111.1`, ERPNext `15.111.0`, `verityhotel.local`

## Evidence Summary
| Area | Status | Evidence |
|---|---|---|
| Clean Installation & Migration | Passed | `install-app`, `migrate`, `bench build --app verityhotel` exited 0 |
| Automated Functional & Regression | Passed | **15/15 tests passed in 38.626s** (`bench --site verityhotel.local run-tests --app verityhotel`) |
| VerityPOS (`pos_next`) API & Bundle Integration | Passed | `get_items`, `settle_order_via_pos`, mixed bundle/stock/service sale, UOM normalization verified |
| Accounting & Stock Ledger Reconciliation | Passed | `tabGL Entry` balanced and `tabStock Ledger Entry` qty/value reconciled |
| Security & Role Controls | Passed | Waiter discount limit, Kitchen Staff invoice restriction, void audit log verified |
| Browser UI/UX Verification | Passed (Desk) | **8/8 Playwright Chrome checks passed** across Workspace, Front Desk, KDS, Lists, Reports, Mobile |

## Remaining Limitations
1. **VerityPOS (`/pos`) Vue SPA Build**: `yarn install` in `pos_next/POS` stalled on external `registry.yarnpkg.com` network retries in WSL, so `/pos` SPA browser checkout was not visually exercised (backend `pos_next` APIs and `Sales Invoice` POS flows are fully verified).
2. **External Integrations**: Live `frappe_fiscalisation`, Paynow, WhatsApp, and OTA integrations require site credentials and remain disabled by default.
