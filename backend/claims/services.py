import hashlib
import hmac

from django.conf import settings
from django.db import connections, transaction

from apps.authentication.models import EcLink, PendingPairing, User
from messaging import get_alert_sender


def lock_pairing(pairing_value):
    if connections["claims"].vendor != "postgresql":
        return
    digest = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        pairing_value.encode("ascii"),
        hashlib.sha256,
    ).digest()
    lock_id = int.from_bytes(digest[:8], byteorder="big", signed=True)
    with connections["claims"].cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [lock_id])


def matching_pairing_rows(pairing_value):
    return [
        row
        for row in PendingPairing.objects.using("claims").all()
        if hmac.compare_digest(row.pairing_value, pairing_value)
    ]


def resolve_pairing(account, pairing_value):
    lock_pairing(pairing_value)
    matches = matching_pairing_rows(pairing_value)
    other_accounts = {
        row.account_id: row
        for row in matches
        if row.account_id != account.id
    }
    if len(other_accounts) != 1:
        return

    other_id = next(iter(other_accounts))
    other_account = User.objects.using("claims").filter(pk=other_id).first()
    if other_account is None:
        return

    if account.type == User.AccountType.STUDENT:
        student, contact = account, other_account
    elif other_account.type == User.AccountType.STUDENT:
        student, contact = other_account, account
    else:
        return

    if contact.type != User.AccountType.EMERGENCY_CONTACT:
        return

    EcLink.objects.using("claims").get_or_create(
        student_account_id=student.id,
        ec_account_id=contact.id,
    )
    PendingPairing.objects.using("claims").filter(
        account_id__in=(account.id, other_account.id),
        pairing_value=pairing_value,
    ).delete()


def queue_key_alert(action):
    subject = "Emergency-contact key list changed"
    body = f"An emergency-contact public key was {action}."
    transaction.on_commit(
        lambda: get_alert_sender().send(subject, body),
        using="claims",
    )
