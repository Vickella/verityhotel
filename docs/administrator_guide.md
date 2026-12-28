# Administrator Guide

## Initial Setup
1. Open **VerityHotel Settings** for each Company.
2. Enable only the business modules required (Accommodation, Restaurant, Catering & Events, and optional features).
3. Configure **Hospitality Property** and **Hospitality Outlet** records with Company-matched Warehouses, Cost Centers, POS Profiles, Price Lists, and Income Accounts.
4. Assign the appropriate Hospitality Roles to staff users.

## Daily Close
- For hotels, run **Night Audit** (`NA-<Property>-<Date>`) at end of day to verify arrivals, departures, no-shows, open folios, and daily revenue before advancing `hospitality_business_date`.
