# VerityHotel Architecture

VerityHotel is built as an industry-specific extension of **Frappe Framework v15** and **ERPNext v15**, integrated with **VerityPOS (`pos_next`)**.

## Design Principles
- **Native ERPNext First**: Reuses `Customer`, `Contact`, `Address`, `Item`, `Item Price`, `Price List`, `Product Bundle`, `Packed Item`, `Quotation`, `Sales Order`, `Sales Invoice`, `Payment Entry`, `POS Profile`, `Stock Entry`, `Stock Ledger Entry`, `General Ledger`, `Cost Center`, `Warehouse`, `Task`, and `Asset`.
- **No Core Modifications**: Uses `hooks.py` (`doc_events`, `scheduler_events`, `doctype_js`), Custom Fields, Desk Pages, Script Reports, and Print Formats.
- **Multi-Company & Multi-Branch Isolation**: Every property, outlet, reservation, folio, order, and event validates company, branch, warehouse, cost center, and account ownership on the server (`verityhotel/utils/feature_guard.py`).
- **Financial & Inventory Integrity**:
  - Reservations and advance deposits never post premature revenue; deposits use `Payment Entry` advances allocated at `Sales Invoice` submission.
  - `Guest Folio` is an operational ledger view tracking `invoiced` flags per row so charges are posted to GL exactly once.
  - Restaurant meals use native `Product Bundle` so VerityPOS (`pos_next`) deducts component ingredients once via `Packed Item` on `Sales Invoice` submission (`update_stock=1`).
