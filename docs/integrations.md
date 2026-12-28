# External & Ecosystem Integrations

## VerityPOS (`pos_next`)
- Primary POS interface for restaurant, bar, takeaway, and walk-in hospitality service sales.
- Supports Stock Items, Product Bundle meals (with component availability calculation), and Non-Stock Service Items.
- `verityhotel.integrations.veritypos` provides order retrieval (`get_restaurant_order_for_pos`) and settlement (`settle_order_via_pos`).

## Optional Ecosystem Integrations
- **Fiscalisation (`frappe_fiscalisation`)**: Optional toggle in `VerityHotel Settings` (`enable_fiscalisation`), blocked if `frappe_fiscalisation` is not installed; never mandatory.
- **Paynow (`frappe_paynow` / `paynow_gateway`)**: Compatible via standard ERPNext `Mode of Payment` and `Payment Entry` workflows.
- **Third-Party OTAs / Channel Managers / WhatsApp**: Disabled by default until credentials and endpoints are configured for the target deployment.
