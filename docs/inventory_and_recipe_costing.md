# Inventory & Recipe Costing

## Product Bundle vs BOM
- **Make-to-Order Meals**: Defined as non-stock `Item` + native `Product Bundle`. On VerityPOS `Sales Invoice` submission (`update_stock=1`), ERPNext expands `Packed Item` and deducts ingredient stock from the outlet's warehouse exactly once.
- **Batch / Central Kitchen Production**: Uses native ERPNext `BOM` and `Stock Entry` (`Manufacture`) to stock finished items, which are then sold as normal stock items without double-deducting raw ingredients.

## Meal Costing & Wastage
- `calculate_meal_cost(item_code, warehouse, price_list)` computes ingredient cost using UOM conversions and `Bin.valuation_rate` / `Item.valuation_rate`, returning Gross Profit, Margin %, and Food Cost %.
- `record_meal_wastage(company, warehouse, item_code, qty, reason_type)` creates a native `Material Issue` `Stock Entry`, expanding `Product Bundle` components when a prepared meal is spoiled or wasted.
