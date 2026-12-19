from django.db import models


class Claim(models.Model):
    class ClaimType(models.TextChoices):
        REGISTRATION = "registration", "Registration"
        EMERGENCY_CONTACT = "emergency_contact", "Emergency contact"
        UPDATE = "update", "Update"
        DEVICE_CHANGE = "device_change", "Device change"
        RENEWAL = "renewal", "Renewal"
        POOL_MEMBER = "pool_member", "Pool member"

    id = models.UUIDField(primary_key=True)
    type = models.CharField(max_length=32, choices=ClaimType.choices)
    phone_number = models.CharField(max_length=16)
    ec_phone_number = models.CharField(max_length=16, null=True, blank=True)
    account_expiry_date = models.DateField(null=True, blank=True)
    pairing_value = models.CharField(max_length=32, null=True, blank=True)
    expires_at = models.DateTimeField()
    name = models.CharField(max_length=255, null=True, blank=True)
    role = models.CharField(max_length=64, null=True, blank=True)

    class Meta:
        db_table = "claim"
        constraints = [
            models.UniqueConstraint(
                fields=("type", "phone_number"),
                name="claim_type_phone_uniq",
            )
        ]


class SmsChallenge(models.Model):
    id = models.UUIDField(primary_key=True)
    phone_number = models.CharField(max_length=16)
    claim_type = models.CharField(max_length=32)
    code_hash = models.CharField(max_length=64)
    attempts = models.PositiveSmallIntegerField(default=0)
    confirmed = models.BooleanField(default=False)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "sms_challenge"
