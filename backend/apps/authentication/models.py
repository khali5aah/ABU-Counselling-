import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, username, password=None, *, using, **extra_fields):
        username = (username or "").strip().lower()
        if not username:
            raise ValueError("The username must be set.")
        if not using:
            raise ValueError("A database alias is required.")
        user = self.model(username=username, **extra_fields)
        if password is not None:
            user.set_password(password)
        user.save(using=using)
        return user


class User(AbstractBaseUser):
    class AccountType(models.TextChoices):
        STUDENT = "student", "Student"
        EMERGENCY_CONTACT = "emergency_contact", "Emergency contact"
        POOL_MEMBER = "pool_member", "Pool member"

    last_login = None

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=64, unique=True)
    type = models.CharField(
        max_length=32,
        choices=AccountType.choices,
        default=AccountType.STUDENT,
    )
    account_expiry_date = models.DateField(null=True, blank=True)
    device_key_public = models.TextField(default="")
    approval_key_public = models.TextField(default="")
    ec_setup_failed = models.BooleanField(default=False)
    name = models.CharField(max_length=255, null=True, blank=True)
    role = models.CharField(max_length=64, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = []
    objects = UserManager()

    class Meta:
        db_table = "account"


class KeyListEntry(models.Model):
    pk = models.CompositePrimaryKey("account_id", "public_key")
    account_id = models.UUIDField()
    public_key = models.TextField()
    active = models.BooleanField(default=True)

    class Meta:
        db_table = "key_list_entry"


class EcLink(models.Model):
    pk = models.CompositePrimaryKey("student_account_id", "ec_account_id")
    student_account_id = models.UUIDField()
    ec_account_id = models.UUIDField()

    class Meta:
        db_table = "ec_link"


class PendingPairing(models.Model):
    pk = models.CompositePrimaryKey("account_id", "pairing_value")
    account_id = models.UUIDField()
    pairing_value = models.CharField(max_length=32)

    class Meta:
        db_table = "pending_pairing"


class AuditEvent(models.Model):
    class Kind(models.TextChoices):
        KEY_LIST_ADDED = "key_list_added", "Key-list entry added"
        KEY_LIST_REMOVED = "key_list_removed", "Key-list entry removed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=32, choices=Kind.choices)
    account_id = models.UUIDField()
    occurred_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "audit_event"


class AuthToken(models.Model):
    token_hash = models.CharField(max_length=64, primary_key=True)
    account_id = models.UUIDField()
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "auth_token"
