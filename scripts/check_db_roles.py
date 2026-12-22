#!/usr/bin/env python3
import os
import sys

import django
import psycopg
from django.conf import settings


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()


def connect(alias):
    database = settings.DATABASES[alias]
    return psycopg.connect(
        dbname=database["NAME"],
        user=database["USER"],
        password=database["PASSWORD"],
        host=database["HOST"],
        port=database["PORT"],
        autocommit=True,
    )


def expect_allowed(connection, label, query):
    try:
        connection.execute(query)
    except psycopg.Error as error:
        raise AssertionError(f"{label} should be allowed: {error}") from error


def expect_denied(connection, label, query):
    try:
        connection.execute(query)
    except psycopg.errors.InsufficientPrivilege:
        return
    raise AssertionError(f"{label} should be denied.")


def check_role(alias, expected_role, allowed, denied):
    with connect(alias) as connection:
        actual_role = connection.execute("SELECT current_user").fetchone()[0]
        if actual_role != expected_role:
            raise AssertionError(
                f"Alias {alias!r} connected as {actual_role!r}, expected {expected_role!r}."
            )
        for label, query in allowed:
            expect_allowed(connection, label, query)
        for label, query in denied:
            expect_denied(connection, label, query)
    print(f"{alias}: privilege checks passed.")


def main():
    if settings.DATABASES["migrator"]["ENGINE"] != "django.db.backends.postgresql":
        print("Database role checks require PostgreSQL.", file=sys.stderr)
        return 2

    check_role(
        "officer",
        "officer_app",
        [
            ("read registry", "SELECT * FROM public.registry_person LIMIT 0"),
            (
                "insert claim",
                "EXPLAIN INSERT INTO public.claim "
                "(id, type, phone_number, expires_at) "
                "VALUES ('00000000-0000-0000-0000-000000000001', "
                "'registration', '+2348000000000', now())",
            ),
        ],
        [
            ("read claim", "SELECT * FROM public.claim LIMIT 0"),
            ("delete claim", "EXPLAIN DELETE FROM public.claim WHERE false"),
            ("update claim name", "UPDATE public.claim SET name = NULL WHERE false"),
            ("read platform account", "SELECT * FROM public.account LIMIT 0"),
        ],
    )
    check_role(
        "claims",
        "claim_step",
        [
            ("read claim", "SELECT * FROM public.claim LIMIT 0"),
            ("delete claim", "EXPLAIN DELETE FROM public.claim WHERE false"),
            ("read account", "SELECT * FROM public.account LIMIT 0"),
            ("lock claim row", "SELECT * FROM public.claim WHERE false FOR UPDATE"),
            ("update unused claim name", "UPDATE public.claim SET name = NULL WHERE false"),
        ],
        [
            ("read registry", "SELECT * FROM public.registry_person LIMIT 0"),
            ("update claim phone", "UPDATE public.claim SET phone_number = '+2348000000001' WHERE false"),
        ],
    )
    check_role(
        "platform",
        "counseling_app",
        [
            ("read account", "SELECT * FROM public.account LIMIT 0"),
            ("read audit", "SELECT * FROM public.audit_event LIMIT 0"),
        ],
        [
            ("read claim", "SELECT * FROM public.claim LIMIT 0"),
            ("read registry", "SELECT * FROM public.registry_person LIMIT 0"),
        ],
    )
    check_role(
        "migrator",
        "migrator",
        [
            ("read platform", "SELECT * FROM public.account LIMIT 0"),
            ("read claim", "SELECT * FROM public.claim LIMIT 0"),
            ("read registry", "SELECT * FROM public.registry_person LIMIT 0"),
        ],
        [],
    )
    print("All database role checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
