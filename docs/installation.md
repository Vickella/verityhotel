# Installation Guide

## Prerequisites
- Frappe Framework `>= 15.0.0, < 16.0.0`
- ERPNext `>= 15.0.0, < 16.0.0`
- VerityPOS (`pos_next`) for Point of Sale integration

## Standard Bench Installation
```bash
bench get-app https://github.com/Vickella/verityhotel.git
bench --site <site-name> install-app verityhotel
bench --site <site-name> migrate
bench build --app verityhotel
```

## Post-Installation
1. Open **VerityHotel Settings** for your Company and select enabled business setups (Accommodation, Restaurant, Catering & Events) and optional features.
2. Or call `verityhotel.setup.guided_setup.run_guided_setup` to configure settings, property, warehouses, and default accounts in one step.
3. All roles, custom fields, workspace shortcuts, and number cards are created idempotently on install and migrate.
