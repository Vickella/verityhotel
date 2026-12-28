# Automated Testing Report

**Site:** `verityhotel.local` (Frappe `15.111.1`, ERPNext `15.111.0`, POS Next `3.0.0`, VerityHotel `1.0.0`)
**Command:** `bench --site verityhotel.local run-tests --app verityhotel`
**Result:** **10 tests ran in 37.145s — OK (0 failures, 0 errors)**

## Covered Test Cases
1. `TestSecurityAndConfig.test_01_feature_dependency_and_server_guard` — Verified `enable_room_service` requires `enable_accommodation` and `enable_restaurant`.
2. `TestSecurityAndConfig.test_02_disabled_feature_blocks_document_creation` — Verified disabled `enable_meal_plans` raises `frappe.PermissionError` on `Meal Plan` creation.
3. `TestSecurityAndConfig.test_03_void_and_discount_audit_controls` — Verified item void requires a reason and writes to `Hospitality Audit Log`.
4. `TestVerityHotelE2E.test_01_meal_costing_and_product_bundle` — Verified `Product Bundle` meal costing (`Chicken and Chips`: ingredient cost 2.30, selling price 8.00, gross profit 5.70).
5. `TestVerityHotelE2E.test_02_pos_product_bundle_and_mixed_sale_stock_deduction` — Verified mixed VerityPOS `Sales Invoice` (`is_pos=1, update_stock=1`) with 5 Product Bundle meals, 2 stock sodas, and 1 non-stock laundry service; confirmed exact-once ingredient deduction (1.25 Kg raw chicken) and balanced GL entries.
6. `TestVerityHotelE2E.test_03_accommodation_reservation_folio_deposit_and_checkout` — Verified 4-night reservation, double-booking rejection, advance deposit `Payment Entry` (120.00), check-in, `Guest Folio` creation with advance pull-in, room-service KOT + `charge_to_room`, check-out, `Dirty` housekeeping status, and single `Sales Invoice` (248.00).
7. `TestVerityHotelE2E.test_04_restaurant_order_to_veritypos_and_duplicate_prevention` — Verified `get_restaurant_order_for_pos`, `settle_order_via_pos`, and duplicate billing rejection.
8. `TestVerityHotelE2E.test_05_wastage_event_and_night_audit` — Verified Product Bundle `Material Issue` wastage `Stock Entry`, `Event Venue` conflict rejection, and idempotent `Night Audit` completion.
9. `TestVerityHotelE2E.test_06_pos_next_item_visibility_and_bundle_availability` — Verified `pos_next.api.items.get_items` returns Product Bundle items (`is_bundle=True`, `actual_qty > 0`), non-stock service items, and stock items.
10. `TestVerityHotelE2E.test_07_front_desk_and_reports_execution` — Verified `get_front_desk_dashboard` and all 5 Script Reports execute cleanly.
