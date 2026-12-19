import base64
import hashlib
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.authentication.models import AuthToken, User
from common.codes import hash_code, verify_code
from common.phone import InvalidPhoneNumber, normalize_phone_number
from common.signatures import signed_string, verify_signature


FIXTURE_PATH = (
    Path(__file__).resolve().parents[4]
    / "docs"
    / "fixtures"
    / "signature-vectors.json"
)


class SharedFoundationTests(TestCase):
    databases = {"default", "platform", "migrator"}

    def test_phone_normalization_accepts_local_and_e164(self):
        self.assertEqual(normalize_phone_number("0801 234 5678"), "+2348012345678")
        self.assertEqual(normalize_phone_number("+2348012345678"), "+2348012345678")
        with self.assertRaises(InvalidPhoneNumber):
            normalize_phone_number("080123")

    def test_code_hash_is_keyed_and_compared(self):
        digest = hash_code("123456")
        self.assertTrue(verify_code("123456", digest))
        self.assertFalse(verify_code("123457", digest))

    def test_signature_fixture_matches_canonical_message(self):
        fixture = json.loads(FIXTURE_PATH.read_text())
        request = fixture["request"]
        canonical = signed_string(
            request["method"],
            request["path"],
            request["body"].encode(),
            request["request_time"],
            request["request_id"],
        )
        self.assertEqual(canonical, fixture["signed_string"])
        public_key = fixture["android"]["spki_der_base64"]
        self.assertTrue(
            verify_signature(
                public_key,
                canonical,
                fixture["valid_signature_der_base64"],
            )
        )
        self.assertFalse(
            verify_signature(
                public_key,
                canonical,
                fixture["invalid_signature_der_base64"],
            )
        )

    def test_account_schema_has_no_forbidden_time_fields(self):
        field_names = {field.name for field in User._meta.get_fields()}
        self.assertTrue(
            {"created_at", "updated_at", "date_joined", "last_login"}.isdisjoint(
                field_names
            )
        )
        self.assertEqual(User._meta.db_table, "account")

    def test_m3_routes_require_authentication_and_omit_retired_flows(self):
        client = APIClient()
        response = client.get("/api/v1/account/ec-status/")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "invalid_signature")

        for path in (
            "/api/v1/auth/otp/request/",
            "/api/v1/auth/forgot-password/",
            "/api/v1/registrations/",
            "/api/v1/cases/",
        ):
            with self.subTest(path=path):
                self.assertEqual(client.post(path, {}, format="json").status_code, 404)

    def test_production_rejects_insecure_cookies(self):
        environment = os.environ.copy()
        environment.update(
            {
                "COOKIE_SECURE": "false",
                "DB_ENGINE": "sqlite",
                "DJANGO_ENV": "production",
                "DJANGO_SECRET_KEY": "test-secret",
                "HMAC_CODE_SECRET": "test-code-secret",
            }
        )
        backend_dir = Path(__file__).resolve().parents[3]
        result = subprocess.run(
            [sys.executable, "-c", "import config.settings"],
            cwd=backend_dir,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "COOKIE_SECURE=false is not allowed in production",
            result.stderr,
        )

    def test_t12_wrong_device_is_only_reported_after_correct_password(self):
        fixture = json.loads(FIXTURE_PATH.read_text())
        public_key = fixture["android"]["spki_der_base64"]
        account = User.objects.create_user(
            "student01",
            "correct-password",
            using="platform",
            type=User.AccountType.STUDENT,
            device_key_public=public_key,
            approval_key_public=public_key,
        )
        client = APIClient()
        wrong_password = client.post(
            reverse("login"),
            {"username": "student01", "password": "wrong-password"},
            format="json",
        )
        unknown_user = client.post(
            reverse("login"),
            {"username": "nobody", "password": "wrong-password"},
            format="json",
        )
        self.assertEqual(wrong_password.status_code, 401)
        self.assertEqual(wrong_password.json(), unknown_user.json())

        private_der = base64.b64decode(fixture["private_key_pkcs8_der_base64"])
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec

        private_key = serialization.load_der_private_key(private_der, password=None)
        request_body = json.dumps(
            {"username": "student01", "password": "correct-password"},
            separators=(",", ":"),
        ).encode()
        request_time = str(int(time.time()))
        request_id = str(uuid.uuid4())
        canonical = signed_string(
            "POST",
            "/api/v1/auth/login/",
            request_body,
            request_time,
            request_id,
        )
        signature = private_key.sign(canonical.encode(), ec.ECDSA(hashes.SHA256()))
        response = client.post(
            "/api/v1/auth/login/",
            request_body,
            content_type="application/json",
            HTTP_X_REQUEST_TIME=request_time,
            HTTP_X_REQUEST_ID=request_id,
            HTTP_X_SIGNATURE=base64.b64encode(signature).decode(),
        )
        self.assertEqual(response.status_code, 200)
        raw_token = response.json()["access_token"]
        self.assertTrue(
            AuthToken.objects.using("platform").filter(
                token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
                account_id=account.id,
            ).exists()
        )
        tokens_before_wrong_device = AuthToken.objects.using("platform").filter(
            account_id=account.id,
        ).count()

        other_key = ec.generate_private_key(ec.SECP256R1())
        request_time = str(int(time.time()))
        request_id = str(uuid.uuid4())
        canonical = signed_string(
            "POST",
            "/api/v1/auth/login/",
            request_body,
            request_time,
            request_id,
        )
        wrong_signature = other_key.sign(
            canonical.encode(),
            ec.ECDSA(hashes.SHA256()),
        )
        response = client.post(
            "/api/v1/auth/login/",
            request_body,
            content_type="application/json",
            HTTP_X_REQUEST_TIME=request_time,
            HTTP_X_REQUEST_ID=request_id,
            HTTP_X_SIGNATURE=base64.b64encode(wrong_signature).decode(),
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.json()["error"]["message"],
            "This account is registered on another phone. Visit the office to move it.",
        )
        self.assertEqual(
            AuthToken.objects.using("platform").filter(account_id=account.id).count(),
            tokens_before_wrong_device,
        )
