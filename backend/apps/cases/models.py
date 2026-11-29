import uuid

from django.conf import settings
from django.db import models


class CounsellingCase(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In Progress"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cases",
    )
    pseudonym = models.CharField(max_length=64)
    category = models.CharField(max_length=64)
    description = models.TextField()
    encrypted_identity = models.JSONField(null=True, blank=True)
    wrapped_key_a = models.TextField(blank=True, default="")
    wrapped_key_b = models.TextField(blank=True, default="")
    shard_a = models.TextField(blank=True, default="")
    committee_role_shares = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "counselling_cases"
        ordering = ["-created_at"]


class CaseMessage(models.Model):
    class SenderRole(models.TextChoices):
        STUDENT = "student", "Student"
        COUNSELOR = "counselor", "Counselor"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    case = models.ForeignKey(
        CounsellingCase,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="case_messages",
    )
    sender_role = models.CharField(
        max_length=16,
        choices=SenderRole.choices,
        default=SenderRole.STUDENT,
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "case_messages"
        ordering = ["created_at"]
