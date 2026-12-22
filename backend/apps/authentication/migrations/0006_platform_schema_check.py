from django.db import migrations


PLATFORM_TABLES = {
    "account",
    "key_list_entry",
    "ec_link",
    "pending_pairing",
    "sms_challenge",
    "audit_event",
    "auth_token",
}
FORBIDDEN_COLUMNS = {"created_at", "updated_at", "date_joined", "last_login"}


def reject_forbidden_platform_columns(apps, schema_editor):
    connection = schema_editor.connection
    existing_tables = set(connection.introspection.table_names())
    with connection.cursor() as cursor:
        for table in sorted(PLATFORM_TABLES & existing_tables):
            columns = {
                column.name
                for column in connection.introspection.get_table_description(cursor, table)
            }
            forbidden = columns & FORBIDDEN_COLUMNS
            if forbidden:
                raise RuntimeError(
                    f"Forbidden time columns on platform table {table}: "
                    f"{', '.join(sorted(forbidden))}"
                )


class Migration(migrations.Migration):
    dependencies = [
        ("authentication", "0005_auditevent_authtoken_eclink_keylistentry_and_more"),
        ("claims", "0001_initial"),
        ("officer", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            reject_forbidden_platform_columns,
            migrations.RunPython.noop,
        ),
    ]
