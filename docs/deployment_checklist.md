# Deployment Checklist

1. Verify Frappe v15 and ERPNext v15 versions (`>=15.0.0,<16.0.0`).
2. Install `pos_next` (VerityPOS) and `verityhotel` on the target bench.
3. Run `bench --site <site> install-app verityhotel`, `bench --site <site> migrate`, and `bench build --app verityhotel`.
4. Configure **VerityHotel Settings**, **Hospitality Property**, and **Hospitality Outlet**.
5. Verify **VerityHotel** Workspace visibility and Number Cards.
6. Run `bench --site <site> run-tests --app verityhotel` on staging before production go-live.
