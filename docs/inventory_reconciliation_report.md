# Inventory Reconciliation Report

Verified on `verityhotel.local` via `tabStock Ledger Entry` and `tabBin`:
- **Product Bundle Component Deduction**: Selling 5 `Chicken and Chips` meals deducted `1.250 Kg` of `VH-ING-CHICK` (`5 * 0.25 Kg`) and `2.000` units of `VH-SODA-330` from `VH Kitchen Store - VH` exactly once.
- **UOM Conversion Normalization**: Selling 4 `Conference Lunch Package` meals (`250 Gram` raw chicken configured -> normalized to `0.250 Kg` on `Product Bundle Item`) deducted `-1.000 Kg` of `VH-ING-CHICK` and `-1.200 Kg` of `VH-ING-POTATO` in `tabStock Ledger Entry`.
- **Non-Stock Service Items**: Selling `VH-LAUNDRY` produced zero `Stock Ledger Entry` rows.
- **Wastage**: `record_meal_wastage()` created submitted `Material Issue` `Stock Entry` records deducting bundle components accurately.
