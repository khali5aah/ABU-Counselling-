from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Claim",
            fields=[
                ("id", models.UUIDField(primary_key=True, serialize=False)),
                (
                    "type",
                    models.CharField(
                        choices=[
                            ("registration", "Registration"),
                            ("emergency_contact", "Emergency contact"),
                            ("update", "Update"),
                            ("device_change", "Device change"),
                            ("renewal", "Renewal"),
                            ("pool_member", "Pool member"),
                        ],
                        max_length=32,
                    ),
                ),
                ("phone_number", models.CharField(max_length=16)),
                ("ec_phone_number", models.CharField(blank=True, max_length=16, null=True)),
                ("account_expiry_date", models.DateField(blank=True, null=True)),
                ("pairing_value", models.CharField(blank=True, max_length=32, null=True)),
                ("expires_at", models.DateTimeField()),
                ("name", models.CharField(blank=True, max_length=255, null=True)),
                ("role", models.CharField(blank=True, max_length=64, null=True)),
            ],
            options={"db_table": "claim"},
        ),
        migrations.AddConstraint(
            model_name="claim",
            constraint=models.UniqueConstraint(
                fields=("type", "phone_number"),
                name="claim_type_phone_uniq",
            ),
        ),
        migrations.CreateModel(
            name="SmsChallenge",
            fields=[
                ("id", models.UUIDField(primary_key=True, serialize=False)),
                ("phone_number", models.CharField(max_length=16)),
                ("claim_type", models.CharField(max_length=32)),
                ("code_hash", models.CharField(max_length=64)),
                ("attempts", models.PositiveSmallIntegerField(default=0)),
                ("confirmed", models.BooleanField(default=False)),
                ("expires_at", models.DateTimeField()),
            ],
            options={"db_table": "sms_challenge"},
        ),
    ]
