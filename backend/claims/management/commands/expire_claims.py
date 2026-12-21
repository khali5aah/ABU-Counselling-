from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.authentication.models import AuditEvent, EcLink, KeyListEntry, PendingPairing, User
from claims.models import Claim, SmsChallenge
from claims.services import lock_pairing, matching_pairing_rows, queue_key_alert


class Command(BaseCommand):
    help = "Delete expired claims and their pending challenges."

    def handle(self, *args, **options):
        now = timezone.now()
        expired_ids = list(
            Claim.objects.using("claims")
            .filter(expires_at__lte=now)
            .values_list("id", flat=True)
        )

        for claim_id in expired_ids:
            with transaction.atomic(using="claims"):
                claim = (
                    Claim.objects.using("claims")
                    .select_for_update(skip_locked=True)
                    .filter(pk=claim_id, expires_at__lte=timezone.now())
                    .first()
                )
                if claim is None:
                    continue
                if claim.pairing_value:
                    self._expire_pairing(claim)
                claim.delete(using="claims")

        SmsChallenge.objects.using("claims").filter(
            expires_at__lte=timezone.now(),
        ).delete()

    def _expire_pairing(self, claim):
        pairing_value = claim.pairing_value
        lock_pairing(pairing_value)
        for pairing in matching_pairing_rows(pairing_value):
            account = (
                User.objects.using("claims")
                .select_for_update()
                .filter(pk=pairing.account_id)
                .first()
            )
            if account is None:
                pairing.delete(using="claims")
                continue

            if (
                claim.type == Claim.ClaimType.EMERGENCY_CONTACT
                and account.type == User.AccountType.STUDENT
            ):
                pairing.delete(using="claims")
                User.objects.using("claims").filter(pk=account.pk).update(
                    ec_setup_failed=True,
                )
                continue

            if (
                claim.type == Claim.ClaimType.REGISTRATION
                and account.type == User.AccountType.EMERGENCY_CONTACT
            ):
                pairing.delete(using="claims")
                has_links = EcLink.objects.using("claims").filter(
                    ec_account_id=account.pk,
                ).exists()
                if has_links:
                    continue

                PendingPairing.objects.using("claims").filter(
                    account_id=account.pk,
                ).delete()
                deleted_count, _ = KeyListEntry.objects.using("claims").filter(
                    account_id=account.pk,
                ).delete()
                if deleted_count:
                    AuditEvent.objects.using("claims").create(
                        kind=AuditEvent.Kind.KEY_LIST_REMOVED,
                        account_id=account.pk,
                    )
                    queue_key_alert("removed")
                account.delete(using="claims")
