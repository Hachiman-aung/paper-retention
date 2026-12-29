#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS:-0}" = "1" ]; then
  python manage.py migrate --noinput
  python manage.py seed_master_data
fi

if [ "${SEED_DEV_ACCOUNTS:-0}" = "1" ]; then
  python manage.py seed_dev_accounts
fi

if [ "${COLLECTSTATIC:-0}" = "1" ]; then
  python manage.py collectstatic --noinput
fi

exec "$@"
