import uuid
from datetime import date, timedelta
from unittest.mock import patch

from django.db import connections
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from claims.models import Claim
from common.protocols import SmsDeliveryError
from officer.models import ClaimInsert, OfficerUser, RegistryPerson


@override_settings(COOKIE_SECURE=False)
class OfficerApiTests(TransactionTestCase):
    databases = {"default", "claims", "officer", "migrator"}

    def setUp(self):
        with connections["migrator"].cursor() as cursor:
            cursor.execute("DELETE FROM claim")
        OfficerUser.objects.create_user(
            "officer01",
            "officer-test-password",
            using="officer",
        )
        self.client = APIClient()
        response = self.client.post(
            "/officer/api/v1/auth/login/",
            {"username": "officer01", "password": "officer-test-password"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.csrf_token = response.json()["csrf_token"]

    def _register(self, *, phone_number, student_id, emergency_contact=None):
        body = {
            "full_name": "Test Student",
            "student_id": student_id,
            "phone_number": phone_number,
            "account_expiry_date": (date.today() + timedelta(days=30)).isoformat(),
            "emergency_contact": emergency_contact,
        }
        return self.client.post(
            "/officer/api/v1/registrations/",
            body,
            format="json",
            HTTP_X_CSRF_TOKEN=self.csrf_token,
        )

    def test_staff_session_cookie_and_csrf_protect_registration_and_logout(self):
        session_cookie = self.client.cookies["officer_session"]
        self.assertTrue(session_cookie["httponly"])
        self.assertEqual(session_cookie["samesite"], "Strict")
        self.assertEqual(session_cookie["path"], "/officer/api/v1/")
        self.assertFalse(session_cookie["secure"])

        payload = {
            "full_name": "Test Student",
            "student_id": "CSRF001",
            "phone_number": "08012345678",
            "account_expiry_date": (date.today() + timedelta(days=30)).isoformat(),
        }
        response = self.client.post(
            "/officer/api/v1/registrations/",
            payload,
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(RegistryPerson.objects.using("officer").count(), 0)

        response = self.client.post(
            "/officer/api/v1/auth/logout/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        response = self.client.post(
            "/officer/api/v1/auth/logout/",
            {},
            format="json",
            HTTP_X_CSRF_TOKEN=self.csrf_token,
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.cookies["officer_session"]["max-age"], 0)
        self.assertEqual(response.cookies["officer_csrf"]["max-age"], 0)
        self.assertEqual(
            self._register(phone_number="08012345678", student_id="CSRF002").status_code,
            401,
        )

    def test_t15_duplicate_claim_returns_neutral_conflict(self):
        first = self._register(phone_number="08012345678", student_id="TEST001")
        second = self._register(phone_number="08012345678", student_id="TEST002")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 409)
        self.assertEqual(
            second.json(),
            {
                "error": {
                    "code": "claim_already_waiting",
                    "message": "a claim of this type is already waiting for this number",
                }
            },
        )
        self.assertEqual(RegistryPerson.objects.using("officer").count(), 1)

    def test_expired_claim_is_replaced_before_officer_registration(self):
        ClaimInsert.objects.using("officer").create(
            id=uuid.uuid4(),
            type=ClaimInsert.ClaimType.REGISTRATION,
            phone_number="+2348000000005",
            expires_at=timezone.now() - timedelta(seconds=1),
        )

        response = self._register(phone_number="+2348000000005", student_id="TEST016")

        self.assertEqual(response.status_code, 201, response.content)
        claim = Claim.objects.using("claims").get(
            type=Claim.ClaimType.REGISTRATION,
            phone_number="+2348000000005",
        )
        self.assertGreater(claim.expires_at, timezone.now())

    def test_registration_with_contact_creates_paired_claims(self):
        with patch("messaging.get_sms_sender") as sender_factory:
            sender_factory.return_value.send.side_effect = SmsDeliveryError(
                "delivery failed"
            )
            response = self._register(
                phone_number="+2348000000003",
                student_id="TEST003",
                emergency_contact={
                    "name": "Test Contact",
                    "phone_number": "+2348000000004",
                    "explained_to_student": True,
                },
            )
        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.json()["welcome_message_sent"])
        self.assertNotIn("claim_id", response.json())
        self.assertNotIn("claim_count", response.json())
        self.assertEqual(Claim.objects.using("claims").count(), 2)
        claims = list(
            Claim.objects.using("claims").order_by("type")
        )
        self.assertEqual(
            {claim.type for claim in claims},
            {"registration", "emergency_contact"},
        )
        self.assertEqual(len({claim.pairing_value for claim in claims}), 1)

    def test_registration_with_contact_creates_paired_officer_claim_inserts(self):
        response = self._register(
            phone_number="08012345678",
            student_id="TEST003",
            emergency_contact={
                "name": "Test Contact",
                "phone_number": "08087654321",
                "explained_to_student": True,
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(ClaimInsert.objects.using("officer").count(), 2)
        claims = list(ClaimInsert.objects.using("officer").order_by("type"))
        self.assertEqual(
            {claim.type for claim in claims},
            {"registration", "emergency_contact"},
        )
        self.assertEqual(len({claim.pairing_value for claim in claims}), 1)

    def test_student_self_registration_endpoint_is_removed(self):
        response = self.client.post(
            "/api/v1/registrations/",
            {"full_name": "Test Student"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
