#!/usr/bin/env sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
if [ -n "${DB_ENGINE:-}" ]; then
    configured_db_engine=$DB_ENGINE
elif [ -f .env ]; then
    configured_db_engine=$(sed -n 's/^DB_ENGINE=//p' .env | tail -n 1)
else
    configured_db_engine=sqlite
fi
configured_db_engine=${configured_db_engine:-sqlite}

export DJANGO_SECRET_KEY=check-all-only
export HMAC_CODE_SECRET=check-all-code-only
export DJANGO_ENV=test
export DB_ENGINE=sqlite
export SQLITE_PATH=/tmp/chdc-m3-check-all.sqlite3

(cd backend && python3 manage.py check)
(python3 scripts/check_db_aliases.py)
(cd backend && python3 manage.py test apps.authentication.tests.test_m3_foundation officer.tests.test_officer_api)
if [ "$configured_db_engine" = postgres ]; then
    (cd backend && PYTHONPATH=. python3 ../scripts/check_postgres.py)
else
    echo "Skipped PostgreSQL schema and role audits under SQLite."
fi

if [ -f web/package.json ] && command -v npm >/dev/null 2>&1; then
    (cd web && npm test -- --run)
elif [ -f web/package.json ]; then
    echo "Skipped web tests because npm is unavailable."
fi
if [ -f mobile/pubspec.yaml ] && command -v flutter >/dev/null 2>&1; then
    (cd mobile && flutter test)
elif [ -f mobile/pubspec.yaml ]; then
    echo "Skipped Flutter tests because Flutter is unavailable."
fi

