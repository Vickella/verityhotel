# Production Certification

**Certification Status:** **Conditionally Certified (with Documented Limitations)**
**Release Version:** `1.0.0`
**Target Platform:** Frappe `15.111.1`, ERPNext `15.111.0`, POS Next (`pos_next`) `3.0.0`

## Evidence Summary
| Area | Status | Evidence |
|---|---|---|
| Clean Installation & Migration | Passed | `bench new-site verityhotel.local`, `install-app verityhotel`, `migrate`, `bench build --app verityhotel` exited 0 |
| Automated Functional & Integration | Passed | 10/10 tests passed in 37.145s (`bench --site verityhotel.local run-tests --app verityhotel`) |
| VerityPOS (`pos_next`) & Product Bundles | Passed | `get_items`, `settle_order_via_pos`, mixed bundle/stock/service sale, and exact-once stock deduction verified |
| Accounting & Stock Reconciliation | Passed | Balanced GL entries (`SUM(debit) - SUM(credit) == 0`) and exact `Bin.actual_qty` deductions verified |
| Security & Feature Isolation | Passed | Server-side `PermissionError` on disabled features, void reason & audit log verified |
| Interactive Browser UI/UX | Pending | Chrome DevTools MCP could not connect (`DevToolsActivePort` unavailable in current session) |

## Outstanding Limitations
1. **Interactive Browser UI/UX Verification**: Automated backend/API tests and asset builds succeeded, but live Chrome DevTools / Playwright UI walkthroughs across operational roles must be executed on a browser-enabled workstation prior to production go-live.
2. **External Integrations**: Third-party OTAs, WhatsApp notifications, and `frappe_fiscalisation` / Paynow live gateway calls require site-specific credentials and remain disabled by default until configured.
