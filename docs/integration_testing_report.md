# Integration Testing Report

- **VerityPOS (`pos_next` `3.0.0`)**:
  - `pos_next.api.items.get_items` verified returning `Product Bundle` meals (`is_bundle=True`, component `actual_qty > 0`), non-stock service items (`VH-LAUNDRY`), and stock items (`VH-SODA-330`).
  - `verityhotel.integrations.veritypos.settle_order_via_pos` verified creating and submitting `pos_next`-compatible `Sales Invoice` (`is_pos=1, update_stock=1`) with duplicate billing prevention.
- **Optional Integrations (`frappe_fiscalisation`, Paynow, OTAs)**:
  - `VerityHotel Settings.enable_fiscalisation` validates that `frappe_fiscalisation` is installed before activation; external gateway calls remain disabled until site credentials are configured.
