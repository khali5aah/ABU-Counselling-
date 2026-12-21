import base64
import ast
import hashlib
import json
import os
import subprocess
import sys
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from unittest import skipUnless
from unittest.mock import patch

import urllib.request
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.test import RequestFactory, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.authentication.models import (
    AuditEvent,
    AuthToken,
    EcLink,
    KeyListEntry,
    PendingPairing,
    User,
)
from claims.models import Claim, SmsChallenge
from claims.rate_limits import reset_rate_limits
from claims.views import last_code
from messaging import get_alert_sender, get_sms_sender
from messaging.senders import MailboxSmsSender
from common.protocols import SmsDeliveryError


BACKEND_ROOT = Path(__file__).resolve().parents[2]
ROOT = BACKEND_ROOT.parent
STUDENT_PHONE = "+2348000000001"
CONTACT_PHONE = "+2348000000002"
TEST_PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())
DEVICE_KEY = base64.b64encode(
    TEST_PRIVATE_KEY.public_key().public_bytes(
        Encoding.DER,
        PublicFormat.SubjectPublicKeyInfo,
    )
).decode("ascii")
APPROVAL_KEY = DEVICE_KEY
SHARE_KEY = "age1" + ("a" * 30)


def signed_post(client, path, body, *, bearer=None):
    body_bytes = json.dumps(body, separators=(",", ":")).encode("utf-8")
    request_time = str(int(timezone.now().timestamp()))
    request_id = str(uuid.uuid4())
    from common.signatures import signed_string

    canonical = signed_string("POST", path, body_bytes, request_time, request_id)
    signature = TEST_PRIVATE_KEY.sign(
        canonical.encode("utf-8"),
        ec.ECDSA(hashes.SHA256()),
    )
    headers = {
        "HTTP_X_REQUEST_TIME": request_time,
        "HTTP_X_REQUEST_ID": request_id,
        "HTTP_X_SIGNATURE": base64.b64encode(signature).decode("ascii"),
    }
    if bearer is not None:
        headers["HTTP_AUTHORIZATION"] = f"Bearer {bearer}"
    return client.post(
        path,
        data=body_bytes,
        content_type="application/json",
        **headers,
    )


@override_settings(
    SMS_BACKEND="memory",
    DJANGO_ENV="test",
    SIGNED_PATH_PREFIXES=(
        "/api/v1/claims/activate/",
        "/api/v1/claims/link-existing/",
    ),
)
class ClaimFlowTests(TransactionTestCase):
    databases = {"default", "claims", "officer", "platform", "migrator"}

    def setUp(self):
        reset_rate_limits()
        get_sms_sender().messages.clear()
        self.client = APIClient()

    def make_claim(
        self,
        phone_number=STUDENT_PHONE,
        *,
        claim_type=Claim.ClaimType.REGISTRATION,
        pairing_value=None,
        ec_phone_number=None,
        expires_at=None,
    ):
        return Claim.objects.using("officer").create(
            id=uuid.uuid4(),
            type=claim_type,
            phone_number=phone_number,
            ec_phone_number=ec_phone_number,
            account_expiry_date=timezone.localdate() + timedelta(days=180),
            pairing_value=pairing_value,
            expires_at=expires_at or timezone.now() + timedelta(days=7),
        )

    def start_and_confirm(self, phone_number):
        start = self.client.post(
            "/api/v1/claims/start/",
            {"phone_number": phone_number},
            format="json",
        )
        self.assertEqual(start.status_code, 200, start.content)
        sender_message = get_sms_sender().messages[-1]
        self.assertEqual(sender_message.to_e164, phone_number)
        challenge_id = start.json()["challenge_id"]
        code_response = self.client.get(
            "/api/v1/_test/last-code/",
            {"phone": phone_number},
        )
        self.assertEqual(code_response.status_code, 200)
        code = code_response.data["code"]
        stored_challenge = SmsChallenge.objects.using("claims").get(pk=challenge_id)
        self.assertEqual(len(stored_challenge.code_hash), 64)
        self.assertNotIn(code, stored_challenge.code_hash)
        confirmed = self.client.post(
            "/api/v1/claims/confirm/",
            {"challenge_id": challenge_id, "code": code},
            format="json",
        )
        self.assertEqual(confirmed.status_code, 200, confirmed.content)
        return challenge_id

    def activate(self, challenge_id, username, *, share_public_key=None):
        body = {
            "challenge_id": challenge_id,
            "username": username,
            "password": "StrongPassword!42",
            "device_key_public": DEVICE_KEY,
            "approval_key_public": APPROVAL_KEY,
        }
        if share_public_key is not None:
            body["share_public_key"] = share_public_key
        return signed_post(self.client, "/api/v1/claims/activate/", body)

    def test_t1_student_activation_creates_account_and_shreds_claim(self):
        claim = self.make_claim()
        challenge_id = self.start_and_confirm(STUDENT_PHONE)
        response = self.activate(challenge_id, "student_01")

        self.assertEqual(response.status_code, 201, response.content)
        self.assertFalse(Claim.objects.using("claims").filter(pk=claim.pk).exists())
        self.assertFalse(
            SmsChallenge.objects.using("claims").filter(pk=challenge_id).exists()
        )
        account = User.objects.using("claims").get(username="student_01")
        self.assertNotEqual(account.id, claim.id)
        self.assertEqual(account.type, User.AccountType.STUDENT)
        self.assertTrue(
            {"created_at", "updated_at", "date_joined", "last_login"}.isdisjoint(
                {field.name for field in User._meta.get_fields()}
            )
        )
        self.assertTrue(
            {"phone_number", "claim_id"}.isdisjoint(
                {field.name for field in User._meta.get_fields()}
            )
        )

    def _paired_claims(self, pairing):
        self.make_claim(
            STUDENT_PHONE,
            pairing_value=pairing,
            ec_phone_number=CONTACT_PHONE,
        )
        self.make_claim(
            CONTACT_PHONE,
            claim_type=Claim.ClaimType.EMERGENCY_CONTACT,
            pairing_value=pairing,
        )

    def _activate_contact(self):
        challenge_id = self.start_and_confirm(CONTACT_PHONE)
        response = self.activate(
            challenge_id,
            "contact_01",
            share_public_key=SHARE_KEY,
        )
        self.assertEqual(response.status_code, 201, response.content)

    def _activate_student(self):
        challenge_id = self.start_and_confirm(STUDENT_PHONE)
        response = self.activate(challenge_id, "student_02")
        self.assertEqual(response.status_code, 201, response.content)

    def _assert_linked(self):
        student = User.objects.using("claims").get(username="student_02")
        contact = User.objects.using("claims").get(username="contact_01")
        self.assertTrue(
            EcLink.objects.using("claims").filter(
                student_account_id=student.id,
                ec_account_id=contact.id,
            ).exists()
        )
        self.assertFalse(
            PendingPairing.objects.using("claims")
            .filter(account_id__in=(student.id, contact.id))
            .exists()
        )

    def test_t2_contact_then_student_link(self):
        self._paired_claims("0123456789abcdef0123456789abcdef")
        self._activate_contact()
        self._activate_student()
        self._assert_linked()

    def test_t3_student_then_contact_link(self):
        self._paired_claims("fedcba9876543210fedcba9876543210")
        self._activate_student()
        self._activate_contact()
        self._assert_linked()

    def test_t4_expired_contact_claim_marks_student_setup_failed(self):
        pairing = "11111111111111111111111111111111"
        student = User.objects.using("claims").create(
            id=uuid.uuid4(),
            username="student_03",
            password="!",
            type=User.AccountType.STUDENT,
        )
        PendingPairing.objects.using("claims").create(
            account_id=student.id,
            pairing_value=pairing,
        )
        claim = self.make_claim(
            CONTACT_PHONE,
            claim_type=Claim.ClaimType.EMERGENCY_CONTACT,
            pairing_value=pairing,
            expires_at=timezone.now() - timedelta(seconds=1),
        )

        call_command("expire_claims")

        student.refresh_from_db(using="claims")
        self.assertTrue(student.ec_setup_failed)
        self.assertFalse(Claim.objects.using("claims").filter(pk=claim.pk).exists())
        self.assertFalse(
            PendingPairing.objects.using("claims").filter(account_id=student.id).exists()
        )

    def test_t5_expired_student_claim_removes_unlinked_contact_key(self):
        pairing = "22222222222222222222222222222222"
        contact = User.objects.using("claims").create(
            id=uuid.uuid4(),
            username="contact_02",
            password="!",
            type=User.AccountType.EMERGENCY_CONTACT,
        )
        KeyListEntry.objects.using("claims").create(
            account_id=contact.id,
            public_key=SHARE_KEY,
            active=True,
        )
        PendingPairing.objects.using("claims").create(
            account_id=contact.id,
            pairing_value=pairing,
        )
        claim = self.make_claim(
            STUDENT_PHONE,
            pairing_value=pairing,
            expires_at=timezone.now() - timedelta(seconds=1),
        )

        with patch("claims.services.get_alert_sender") as alert_factory:
            call_command("expire_claims")

        self.assertFalse(Claim.objects.using("claims").filter(pk=claim.pk).exists())
        self.assertFalse(User.objects.using("claims").filter(pk=contact.id).exists())
        self.assertFalse(
            KeyListEntry.objects.using("claims").filter(account_id=contact.id).exists()
        )
        self.assertTrue(
            AuditEvent.objects.using("platform").filter(
                account_id=contact.id,
                kind=AuditEvent.Kind.KEY_LIST_REMOVED,
            ).exists()
        )
        alert_factory.return_value.send.assert_called_once()
        alert_body = alert_factory.return_value.send.call_args.args[1]
        self.assertNotIn(str(contact.id), alert_body)
        self.assertNotIn(CONTACT_PHONE, alert_body)

    def test_expiry_preserves_contact_with_another_pending_pairing(self):
        expired_pairing = "44444444444444444444444444444444"
        pending_pairing = "55555555555555555555555555555555"
        contact = User.objects.using("claims").create(
            id=uuid.uuid4(),
            username="contact_04",
            password="!",
            type=User.AccountType.EMERGENCY_CONTACT,
        )
        KeyListEntry.objects.using("claims").create(
            account_id=contact.id,
            public_key=SHARE_KEY,
            active=True,
        )
        PendingPairing.objects.using("claims").bulk_create(
            [
                PendingPairing(
                    account_id=contact.id,
                    pairing_value=expired_pairing,
                ),
                PendingPairing(
                    account_id=contact.id,
                    pairing_value=pending_pairing,
                ),
            ],
        )
        self.make_claim(
            STUDENT_PHONE,
            pairing_value=expired_pairing,
            expires_at=timezone.now() - timedelta(seconds=1),
        )

        call_command("expire_claims")

        self.assertTrue(User.objects.using("claims").filter(pk=contact.id).exists())
        self.assertTrue(
            KeyListEntry.objects.using("claims")
            .filter(account_id=contact.id)
            .exists()
        )
        self.assertTrue(
            PendingPairing.objects.using("claims").filter(
                account_id=contact.id,
                pairing_value=pending_pairing,
            ).exists()
        )
        self.assertFalse(
            PendingPairing.objects.using("claims").filter(
                account_id=contact.id,
                pairing_value=expired_pairing,
            ).exists()
        )

    def test_t6_link_existing_reuses_contact_account_and_key(self):
        pairing = "33333333333333333333333333333333"
        contact = User.objects.using("claims").create(
            id=uuid.uuid4(),
            username="contact_03",
            password="!",
            type=User.AccountType.EMERGENCY_CONTACT,
            device_key_public=DEVICE_KEY,
        )
        KeyListEntry.objects.using("claims").create(
            account_id=contact.id,
            public_key=SHARE_KEY,
            active=True,
        )
        student = User.objects.using("claims").create(
            id=uuid.uuid4(),
            username="student_04",
            password="!",
            type=User.AccountType.STUDENT,
        )
        PendingPairing.objects.using("claims").create(
            account_id=student.id,
            pairing_value=pairing,
        )
        claim = self.make_claim(
            CONTACT_PHONE,
            claim_type=Claim.ClaimType.EMERGENCY_CONTACT,
            pairing_value=pairing,
        )
        challenge_id = self.start_and_confirm(CONTACT_PHONE)
        token = "test-bearer-token-" + ("0" * 32)
        AuthToken.objects.using("platform").create(
            token_hash=hashlib.sha256(token.encode("ascii")).hexdigest(),
            account_id=contact.id,
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = signed_post(
            self.client,
            "/api/v1/claims/link-existing/",
            {"challenge_id": challenge_id},
            bearer=token,
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(User.objects.using("claims").count(), 2)
        self.assertEqual(KeyListEntry.objects.using("claims").count(), 1)
        self.assertFalse(Claim.objects.using("claims").filter(pk=claim.pk).exists())
        self.assertEqual(
            EcLink.objects.using("claims").filter(ec_account_id=contact.id).count(),
            1,
        )

    def test_t7_unknown_and_expired_claims_have_neutral_response(self):
        unknown = self.client.post(
            "/api/v1/claims/start/",
            {"phone_number": STUDENT_PHONE},
            format="json",
        )
        self.make_claim(expires_at=timezone.now() - timedelta(seconds=1))
        expired = self.client.post(
            "/api/v1/claims/start/",
            {"phone_number": STUDENT_PHONE},
            format="json",
        )

        self.assertEqual(unknown.status_code, 404)
        self.assertEqual(unknown.json(), expired.json())
        self.assertEqual(
            unknown.json()["error"]["message"],
            "No registration found for this number. Please visit the counseling office.",
        )

    def test_t8_fifth_wrong_code_blocks_challenge_in_memory(self):
        self.make_claim()
        start = self.client.post(
            "/api/v1/claims/start/",
            {"phone_number": STUDENT_PHONE},
            format="json",
        )
        challenge_id = start.json()["challenge_id"]
        correct_code = last_code(
            RequestFactory().get(
                "/api/v1/_test/last-code/",
                {"phone": STUDENT_PHONE},
            )
        ).data["code"]
        wrong_code = "999999" if correct_code != "999999" else "888888"

        for attempt in range(5):
            response = self.client.post(
                "/api/v1/claims/confirm/",
                {"challenge_id": challenge_id, "code": wrong_code},
                format="json",
            )
            expected = 423 if attempt == 4 else 400
            self.assertEqual(response.status_code, expected)

        challenge = SmsChallenge.objects.using("claims").get(pk=challenge_id)
        self.assertEqual(challenge.attempts, 0)
        self.assertEqual(
            response.json()["error"]["code"],
            "challenge_blocked",
        )
        blocked_correct_attempt = self.client.post(
            "/api/v1/claims/confirm/",
            {"challenge_id": challenge_id, "code": correct_code},
            format="json",
        )
        self.assertEqual(blocked_correct_attempt.status_code, 423)

    def test_share_public_key_is_contact_only(self):
        student_claim = self.make_claim()
        student_challenge = self.start_and_confirm(STUDENT_PHONE)
        student_response = self.activate(
            student_challenge,
            "student_05",
            share_public_key=SHARE_KEY,
        )
        self.assertEqual(student_response.status_code, 400)
        self.assertTrue(
            Claim.objects.using("claims").filter(pk=student_claim.pk).exists()
        )

        self.make_claim(
            CONTACT_PHONE,
            claim_type=Claim.ClaimType.EMERGENCY_CONTACT,
        )
        contact_challenge = self.start_and_confirm(CONTACT_PHONE)
        contact_response = self.activate(contact_challenge, "contact_05")
        self.assertEqual(contact_response.status_code, 400)

    def test_duplicate_username_returns_username_taken(self):
        self.make_claim()
        User.objects.using("claims").create(
            id=uuid.uuid4(),
            username="taken_user",
            password="!",
        )
        challenge_id = self.start_and_confirm(STUDENT_PHONE)

        response = self.activate(challenge_id, "taken_user")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "username_taken")

    def test_per_number_start_limit_is_three_per_hour(self):
        for _ in range(3):
            response = self.client.post(
                "/api/v1/claims/start/",
                {"phone_number": STUDENT_PHONE},
                format="json",
            )
            self.assertEqual(response.status_code, 404)

        limited = self.client.post(
            "/api/v1/claims/start/",
            {"phone_number": STUDENT_PHONE},
            format="json",
        )
        self.assertEqual(limited.status_code, 429)
        self.assertEqual(limited.json()["error"]["code"], "rate_limited")

    def test_sms_delivery_failure_removes_challenge(self):
        self.make_claim()
        with patch("claims.views.get_sms_sender") as sender_factory:
            sender_factory.return_value.send.side_effect = SmsDeliveryError(
                "delivery failed",
            )
            response = self.client.post(
                "/api/v1/claims/start/",
                {"phone_number": STUDENT_PHONE},
                format="json",
            )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["error"]["code"], "server_error")
        self.assertFalse(SmsChallenge.objects.using("claims").exists())

    def test_expired_but_undeleted_claim_is_not_found(self):
        self.make_claim(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.client.post(
            "/api/v1/claims/start/",
            {"phone_number": STUDENT_PHONE},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "no_registration")

    def test_test_only_last_code_returns_latest_memory_message(self):
        self.make_claim()
        start = self.client.post(
            "/api/v1/claims/start/",
            {"phone_number": STUDENT_PHONE},
            format="json",
        )
        response = self.client.get(
            "/api/v1/_test/last-code/",
            {"phone": STUDENT_PHONE},
        )

        self.assertEqual(response.status_code, 200)
        self.assertRegex(response.data["code"], r"^[0-9]{6}$")
        self.assertEqual(start.status_code, 200)

    @skipUnless(
        os.environ.get("MAILPIT_API_URL"),
        "Set MAILPIT_API_URL for Mailpit integration.",
    )
    def test_claim_start_sms_appears_in_mailpit(self):
        self.make_claim()
        api_base = os.environ["MAILPIT_API_URL"].rstrip("/")
        smtp_host = os.environ.get("MAILPIT_SMTP_HOST", "127.0.0.1")

        with override_settings(
            SMS_BACKEND="mailbox",
            ALERT_BACKEND="smtp",
            EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
            EMAIL_HOST=smtp_host,
            EMAIL_PORT=int(os.environ.get("MAILPIT_SMTP_PORT", "1025")),
            EMAIL_USE_TLS=False,
        ):
            self.assertIsInstance(get_sms_sender(), MailboxSmsSender)
            self.assertIn("smtp", settings.EMAIL_BACKEND.lower())
            self.assertEqual(settings.EMAIL_HOST, smtp_host)
            start = self.client.post(
                "/api/v1/claims/start/",
                {"phone_number": STUDENT_PHONE},
                format="json",
            )
            get_alert_sender().send(
                "Emergency-contact key list changed",
                "An emergency-contact public key was added.",
            )

        self.assertEqual(start.status_code, 200, start.content)
        with urllib.request.urlopen(
            f"{api_base}/api/v1/messages",
            timeout=5,
        ) as messages_response:
            messages = json.load(messages_response)["messages"]
        self.assertTrue(
            any(
                message.get("Subject") == "SMS to +2348000000001"
                and any(
                    recipient.get("Address") == "2348000000001@sms.test"
                    for recipient in message.get("To", [])
                )
                for message in messages
            )
        )
        self.assertTrue(
            any(
                message.get("Subject") == "Emergency-contact key list changed"
                and any(
                    recipient.get("Address") == "admin@platform.test"
                    for recipient in message.get("To", [])
                )
                for message in messages
            )
        )

    def test_mailbox_backend_is_rejected_in_production(self):
        environment = {
            "DB_ENGINE": "sqlite",
            "DJANGO_ENV": "production",
            "DJANGO_SECRET_KEY": "test-secret",
            "HMAC_CODE_SECRET": "test-code-secret",
            "SMS_BACKEND": "mailbox",
            "COOKIE_SECURE": "true",
        }
        process_environment = os.environ.copy()
        process_environment.update(environment)
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import config.settings",
            ],
            cwd=BACKEND_ROOT,
            env=process_environment,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SMS_BACKEND=mailbox is not allowed in production", result.stderr)

    def test_claim_code_has_no_variable_logger_calls_and_aliases_are_explicit(self):
        claims_root = BACKEND_ROOT / "claims"
        for path in claims_root.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            self.assertNotRegex(
                source,
                r"\b(?:logger|chdc_logger)\.(?:debug|info|warning|error|exception|critical|log)\s*\(",
                str(path),
            )

        alias_script = ROOT / "scripts" / "check_db_aliases.py"
        if alias_script.exists():
            result = subprocess.run(
                [sys.executable, str(alias_script)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            query_methods = {
                "all",
                "create",
                "delete",
                "exists",
                "filter",
                "first",
                "get",
                "select_for_update",
                "update",
            }
            for path in claims_root.rglob("*.py"):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                for node in ast.walk(tree):
                    if not isinstance(node, ast.Call):
                        continue
                    if not isinstance(node.func, ast.Attribute):
                        continue
                    if node.func.attr not in query_methods:
                        continue
                    chain = []
                    current = node.func
                    while isinstance(current, ast.Attribute):
                        chain.append(current.attr)
                        current = current.value
                    if "objects" not in chain:
                        continue
                    using_calls = [
                        call
                        for call in ast.walk(node.func)
                        if isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Attribute)
                        and call.func.attr == "using"
                    ]
                    self.assertTrue(using_calls, f"{path}:{node.lineno}")
                    self.assertEqual(
                        ast.literal_eval(using_calls[0].args[0]),
                        "claims",
                        f"{path}:{node.lineno}",
                    )


@skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locks.")
class ClaimRaceTests(TransactionTestCase):
    databases = {"default", "claims", "officer", "platform", "migrator"}

    def test_activation_race_creates_only_one_account(self):
        claim = Claim.objects.using("officer").create(
            id=uuid.uuid4(),
            type=Claim.ClaimType.REGISTRATION,
            phone_number=STUDENT_PHONE,
            expires_at=timezone.now() + timedelta(days=1),
        )
        challenge_id = uuid.uuid4()
        SmsChallenge.objects.using("claims").create(
            id=challenge_id,
            phone_number=STUDENT_PHONE,
            claim_type=claim.type,
            code_hash="unused",
            confirmed=True,
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        barrier = threading.Barrier(2)

        def activate():
            from django.db import connections

            connections["claims"].close()
            client = APIClient()
            body = {
                "challenge_id": str(challenge_id),
                "username": "race_user",
                "password": "StrongPassword!42",
                "device_key_public": DEVICE_KEY,
                "approval_key_public": APPROVAL_KEY,
            }
            barrier.wait()
            response = signed_post(client, "/api/v1/claims/activate/", body)
            connections["claims"].close()
            return response.status_code

        with ThreadPoolExecutor(max_workers=2) as executor:
            statuses = list(executor.map(lambda _: activate(), range(2)))

        self.assertCountEqual(statuses, [201, 400])
        self.assertEqual(User.objects.using("claims").filter(username="race_user").count(), 1)
