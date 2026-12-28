# Restaurant, Kitchen Display & VerityPOS Integration

## Menu Management
- Menu items use native `Item` with `vh_is_menu_item = 1`, `vh_menu_category`, `vh_preparation_station`, and `vh_available_in_pos = 1`.
- Make-to-order meals use native **Product Bundle** (`verityhotel.restaurant.menu.create_or_update_meal`).

## Table & Order Workflow
- **Dining Area** & **Restaurant Table**: Real-time table status (`Available`, `Reserved`, `Occupied`, `Order in Progress`, `Awaiting Payment`, `Cleaning`, `Unavailable`).
- **Restaurant Order**: Supports Dine-In, Takeaway, Delivery, Room Service, Bar, Canteen, and Corporate Meal Orders; table transfer, order splitting, server-side void/discount controls with `Hospitality Audit Log`.
- **Kitchen Order Ticket (KOT)** & **Kitchen Display** (`/app/kitchen-display`): Idempotent station routing (`send_to_kitchen()`), status progression (`New` -> `Accepted` -> `Preparing` -> `Ready` -> `Served`).

## VerityPOS (`pos_next`) Integration
- `get_restaurant_order_for_pos(order_name)` retrieves order items without re-entry.
- `settle_order_via_pos(order_name)` creates a `pos_next`-compatible `Sales Invoice` (`is_pos=1`, `update_stock=1`), preventing duplicate invoices.
- `charge_to_room()` posts room service orders to the active `Guest Folio` without creating fake cash receipts.
- `Meal Plan` & `Meal Subscription` support institutional and canteen meal entitlements with consolidated periodic invoicing.
