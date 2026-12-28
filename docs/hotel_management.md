# Hotel & Accommodation Management

## Master Setup
- **Hospitality Property**: Company, Branch, Warehouses, Cost Center, Default Price List, Default POS Profile, Income Accounts.
- **Room Type**: Linked to a non-stock service `Item`, base rate, and adult/child capacity.
- **Hotel Room**: Individual room with separate `operational_status` (`Available`, `Occupied`, `Reserved`, `Out of Service`, `Maintenance Block`) and `housekeeping_status` (`Clean`, `Dirty`, `Cleaning in Progress`, `Inspection Required`, `Inspected`, `Ready for Occupancy`).
- **Rate Plan**: Supports Standard, Weekend, Seasonal, Corporate, Group, Promotional, Long Stay, and Day Use rules, plus `Item Price` fallback.

## Reservation & Front Desk Lifecycle
1. **Hotel Reservation**: `Inquiry` -> `Quotation` -> `Provisional Reservation` -> `Confirmed Reservation` -> `Checked In` -> `Checked Out` -> `Closed`.
2. **Concurrency-Safe Availability**: `FOR UPDATE` locking prevents double bookings while supporting same-day turnover and unallocated room-type pools.
3. **Front Desk Page** (`/app/front-desk`): Visual room board, KPIs, today's arrivals/departures, one-click Check-In and Check-Out.
4. **Guest Folio**: Consolidates accommodation, room service, laundry, and deposits; generates native `Sales Invoice` with advance allocation.
5. **Housekeeping & Laundry**: Automatic `Checkout Cleaning` tasks on check-out/transfer, stayover scheduling, `Lost and Found`, and `Laundry Request`.
