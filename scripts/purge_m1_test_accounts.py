#!/usr/bin/env python3
import argparse
import os
import sys

import django


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def main():
    parser = argparse.ArgumentParser(
        description="Remove explicitly named M1 test accounts and legacy OTP rows."
    )
    parser.add_argument(
        "--username",
        action="append",
        required=True,
        help="Exact M1 test username to remove; repeat for additional accounts.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Perform the purge. Without this flag, print counts only.",
    )
    args = parser.parse_args()

    django.setup()
    from django.conf import settings
    from django.db import connections, transaction

    if settings.DJANGO_ENV != "staging":
        print("M1 purge is restricted to DJANGO_ENV=staging.", file=sys.stderr)
        return 2

    from apps.authentication.models import AuthToken, User

    usernames = sorted({username.strip().lower() for username in args.username if username.strip()})
    if not usernames:
        parser.error("At least one non-empty --username is required.")

    accounts = list(
        User.objects.using("platform")
        .filter(username__in=usernames)
        .values_list("id", flat=True)
    )
    old_otp_tables = {"phone_verifications", "password_resets"}
    existing_tables = set(connections["migrator"].introspection.table_names())
    old_otp_tables &= existing_tables
    otp_counts = {}
    with connections["migrator"].cursor() as cursor:
        for table in sorted(old_otp_tables):
            cursor.execute(
                f"SELECT COUNT(*) FROM {connections['migrator'].ops.quote_name(table)}"
            )
            otp_counts[table] = cursor.fetchone()[0]

    print(f"Matched {len(accounts)} of {len(usernames)} requested M1 test accounts.")
    for table, count in sorted(otp_counts.items()):
        print(f"Found {count} legacy OTP rows in {table}.")

    if not args.apply:
        print("Dry run only. Re-run with --apply to delete these exact accounts and legacy OTP rows.")
        return 0

    with transaction.atomic(using="platform"):
        AuthToken.objects.using("platform").filter(account_id__in=accounts).delete()
        User.objects.using("platform").filter(id__in=accounts).delete()

    with transaction.atomic(using="migrator"):
        with connections["migrator"].cursor() as cursor:
            for table in sorted(old_otp_tables):
                cursor.execute(
                    f"DELETE FROM {connections['migrator'].ops.quote_name(table)}"
                )

    print("M1 test account and legacy OTP purge completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
