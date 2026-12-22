#!/usr/bin/env python3
import re
import os
import sys

import django
from django.conf import settings
from django.db import connections

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


REGISTRY_TABLES = {"registry_person", "officer_user", "officer_session"}
CLAIM_TABLES = {"claim"}
PLATFORM_TABLES = {
    "account",
    "key_list_entry",
    "ec_link",
    "pending_pairing",
    "sms_challenge",
    "audit_event",
    "auth_token",
}
FORBIDDEN_PLATFORM_COLUMNS = re.compile(
    r"^(?:created_at|updated_at|date_joined|last_login|student_id|registry_person_id)$",
    re.IGNORECASE,
)


def main():
    django.setup()
    connection = connections["migrator"]
    if connection.vendor != "postgresql":
        print("Schema audit requires PostgreSQL.", file=sys.stderr)
        return 2

    errors = []
    groups = {
        **{table: "registry" for table in REGISTRY_TABLES},
        **{table: "claim" for table in CLAIM_TABLES},
        **{table: "platform" for table in PLATFORM_TABLES},
    }

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT tc.table_name, ccu.table_name
            FROM information_schema.table_constraints AS tc
            JOIN information_schema.constraint_column_usage AS ccu
              ON tc.constraint_name = ccu.constraint_name
             AND tc.constraint_schema = ccu.constraint_schema
            WHERE tc.constraint_type = 'FOREIGN KEY'
              AND tc.constraint_schema = current_schema()
            """
        )
        for source, target in cursor.fetchall():
            if source in groups and target in groups and groups[source] != groups[target]:
                errors.append(f"Cross-group foreign key: {source} -> {target}")

        cursor.execute(
            """
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = current_schema()
            """
        )
        for table_name, column_name in cursor.fetchall():
            if table_name in PLATFORM_TABLES and FORBIDDEN_PLATFORM_COLUMNS.fullmatch(column_name):
                errors.append(f"Forbidden platform column: {table_name}.{column_name}")
            if (
                table_name in PLATFORM_TABLES
                and column_name.casefold() == "phone_number"
                and table_name != "sms_challenge"
            ):
                errors.append(f"Forbidden platform column: {table_name}.{column_name}")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Schema audit passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
