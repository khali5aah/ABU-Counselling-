import uuid

from django.contrib.auth.hashers import make_password
from django.db import models


class RegistryPerson(models.Model):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=255)
    student_id = models.CharField(max_length=64, unique=True)
    phone_number = models.CharField(max_length=16)
    ec_name = models.CharField(max_length=255, null=True, blank=True)
    ec_phone_number = models.CharField(max_length=16, null=True, blank=True)
    role = models.CharField(max_length=32, choices=Role.choices, default=Role.STUDENT)
    account_expiry_date = models.DateField()
    registered_on = models.DateField()

    class Meta:
        db_table = "registry_person"


class OfficerUserManager(models.Manager):
    def create_user(self, username, password, *, using):
        username = (username or "").strip().lower()
        if not username:
            raise ValueError("The username must be set.")
        if not using:
            raise ValueError("A database alias is required.")
        return self.using(using).create(
            username=username,
            password_hash=make_password(password),
        )


class OfficerUser(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=64, unique=True)
    password_hash = models.CharField(max_length=256)
    is_active = models.BooleanField(default=True)

    objects = OfficerUserManager()

    class Meta:
        db_table = "officer_user"


class OfficerSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    token_hash = models.CharField(max_length=64, unique=True)
    officer_user = models.ForeignKey(
        OfficerUser,
        on_delete=models.CASCADE,
        db_column="officer_user_id",
        related_name="sessions",
    )
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "officer_session"


class ClaimInsert(models.Model):
    class ClaimType(models.TextChoices):
        REGISTRATION = "registration", "Registration"
        EMERGENCY_CONTACT = "emergency_contact", "Emergency contact"
        UPDATE = "update", "Update"
        DEVICE_CHANGE = "device_change", "Device change"
        RENEWAL = "renewal", "Renewal"
        POOL_MEMBER = "pool_member", "Pool member"

    id = models.UUIDField(primary_key=True, editable=False)
    type = models.CharField(max_length=32, choices=ClaimType.choices)
    phone_number = models.CharField(max_length=16)
    ec_phone_number = models.CharField(max_length=16, null=True, blank=True)
    account_expiry_date = models.DateField(null=True, blank=True)
    pairing_value = models.CharField(max_length=32, null=True, blank=True)
    expires_at = models.DateTimeField()
    name = models.CharField(max_length=255, null=True, blank=True)
    role = models.CharField(max_length=64, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "claim"
