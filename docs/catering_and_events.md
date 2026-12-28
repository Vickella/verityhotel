# Catering, Conferences & Events Management

Catering and Events operate independently of Accommodation when `enable_accommodation` is disabled.

## DocTypes
- **Event Venue**: Venue capacity, hourly/daily rates, included equipment, property & branch links.
- **Event Booking**: Captures event type, customer, venue, date, start/end times, expected/actual attendees, seating arrangement, billing method, and line items.

## Key Controls
- **Venue Conflict Prevention**: `FOR UPDATE` overlap check prevents double-booking the same venue on overlapping times.
- **Commercial Integration**: Direct actions to create `Quotation`, record deposit `Payment Entry`, and generate final `Sales Invoice` with automatic advance allocation.
