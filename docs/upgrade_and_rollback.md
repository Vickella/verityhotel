# Upgrade and Rollback Guide

## Upgrade
1. Take a full site database and files backup: `bench --site <site> backup --with-files`.
2. Pull the latest release tag in `apps/verityhotel`.
3. Run `bench --site <site> migrate` and `bench build --app verityhotel`.
4. Clear cache and restart bench processes (`bench --site <site> clear-cache`).

## Rollback
1. Restore the pre-upgrade database backup: `bench --site <site> restore <sql-backup-path>`.
2. Check out the previous release commit in `apps/verityhotel` and run `bench build --app verityhotel`.
