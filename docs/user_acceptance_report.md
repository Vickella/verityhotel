# Browser User Acceptance Report

## Phase V — Operational Usability & Release Closure (`v1.5.0`, 2026-12-30)

**Tool:** Playwright (`playwright-core` + Google Chrome `chrome.exe`) against `https://verityhotel.veritypack.cloud` (commit `99bbfe4`).
**Result:** **6 / 6 Live Staging UAT Scenarios PASSED (0 errors)**

| Scenario | Target | Result | Verified Behaviour |
|---|---|---|---|
| Workspace & Navigation | `/app/verityhotel` | PASS | Streamlined activity cards, `VerityPOS` sidebar branding, integer Number Cards (`5`, `1`, `4`, `3`, `6`, `4`) |
| VerityHotel Dashboard | `/app/dashboard-view/VerityHotel%20Dashboard` | PASS | All 4 `Bar` charts render integer counts (`hasCurrencyBugInText=false`), readable labels, zero horizontal overflow |
| Room Type & Amenities | `/app/room-type/Standard%20Room` | PASS | Balanced 2-column sections, `Currency: USD`, `Base Nightly Rate: 90.00`, structured `Table MultiSelect` Amenities, full-width `Advanced Rate Rules (Optional)` (`rate_rules_full_width=true`) |
| Group Booking (3 Rooms, 6 Adults, 31 Nights) | `RES-2026-00011` | PASS | `statusReadOnly=true`, **Allocate Rooms** generated 3 rows with physical rooms (`01`, `101`, `102`), 6 guests (`Alice Moyo (Primary), Bob Ncube`, `Carol Dube, Dan Sithole`, `Eve Phiri, Frank Banda`), `num_nights=31`, `accommodation_amount=8370` persisted across save & reload |
| Full Reservation Lifecycle | `RES-2026-00012` | PASS | **Confirm Reservation → Receive Payment → Check In → Check Out** -> `Checked Out`, `Paid`, `FOLIO-2026-00007`, `ACC-PAY-2026-00012` (`90.00`), `ACC-SINV-2026-00006` (`90.00`, `outstanding_amount=0.0`), `HK-2026-00006` (`Checkout Cleaning`) |

---

## Phase IV — Role-Based Browser UAT (`v1.3.0`, 2026-12-28)

**Tool:** Playwright (`playwright-core` + Google Chrome `chrome.exe`) via `verityhotel/verityhotel/tests/browser/uat_suite.mjs` against `bench --site verityhotel.local serve --port 8007 --noreload`.
**Result:** **15 / 15 Browser Checks PASSED**

| Check | Role / User | Result | Notes |
|---|---|---|---|
| Login | `Administrator` | PASS | Logged in via `/login` and redirected to `/app` |
| VerityHotel Workspace & Link Cards | `Administrator` | PASS | Verified `Overview`, `Quick Actions`, and Link Cards |
| Front Desk Room Board & KPIs | `Administrator` | PASS | Verified `.vh-front-desk` Room Board cards and KPIs |
| Hotel Reservation & Guest Folio Lists | `Administrator` | PASS | Verified list view load with human-readable titles |
| Kitchen Display System | `Administrator` | PASS | Verified `/app/kitchen-display` render |
| Event Booking & Reports | `Administrator` | PASS | Verified `/app/query-report/Occupancy and Revenue Analysis` |
| Mobile Responsiveness (`390x844`) | `Administrator` | PASS | Zero horizontal overflow (`scrollWidth <= innerWidth + 2`) |
| VerityPOS (`/pos`) SPA Load | `Administrator` | PASS | Verified `/pos` HTTP 200 and Vue SPA render |
| Role Receptionist | `vh_receptionist@test.local` | PASS | Login & access `/app/front-desk` |
| Role Waiter | `vh_waiter@test.local` | PASS | Login & access `/app/restaurant-order` |
| Role Kitchen Staff | `vh_kitchen@test.local` | PASS | Login & access `/app/kitchen-display` |
| Role Housekeeping Staff | `vh_housekeeping@test.local` | PASS | Login & access `/app/housekeeping-task` |
| Role Event Coordinator | `vh_event@test.local` | PASS | Login & access `/app/event-booking` |
| Role Accountant | `vh_accountant@test.local` | PASS | Login & access `/app/query-report/Hospitality Revenue by Stream` |
| Role Cashier: VerityPOS Mixed Checkout | `vh_cashier@test.local` | PASS | Opened shift on `VH POS - VH`, added Stock (`VH-SODA-330`), Product Bundle (`VH-MEAL-CHICK-CHIPS`), and Service (`VH-LAUNDRY`), completed cash checkout (`submit_invoice` HTTP 200) |
