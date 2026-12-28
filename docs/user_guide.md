# User Guide

## Front Desk Staff
1. Open **Front Desk** (`/app/front-desk`) to view available/occupied/dirty rooms and today's arrivals/departures.
2. Create a **Hotel Reservation**, collect an advance deposit if required (`create_deposit_payment_entry`), and click **Check In**.
3. At departure, review **Guest Folio**, settle any balance, and click **Check Out** to generate the final `Sales Invoice` and trigger a `Housekeeping Task`.

## Restaurant & Kitchen Staff
1. Create a **Restaurant Order** for a table or channel, add menu items, and send to kitchen (`send_to_kitchen`).
2. Kitchen staff view tickets on **Kitchen Display** (`/app/kitchen-display`) and advance status (`Preparing` -> `Ready` -> `Served`).
3. Cashiers settle the order in **VerityPOS** (`settle_order_via_pos`) or Receptionists/Waiters charge eligible in-house orders to the room (`charge_to_room`).

## Catering & Events
1. Create an **Event Booking** with a **Event Venue**, date, times, and items.
2. Generate a `Quotation`, record deposit `Payment Entry`, confirm the event, and generate the final `Sales Invoice` on completion.
