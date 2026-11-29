import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.registrations.models import StudentRegistration

User = get_user_model()


def _create_authenticated_client(matric_number, phone_number, username, is_staff=False):
    reg = StudentRegistration.objects.create(
        first_name="Amina",
        last_name="Bello",
        matric_number=matric_number,
        phone_number=phone_number,
    )
    user = User.objects.create_user(
        username=username,
        password="StrongPassword123!",
        registration=reg,
        is_staff=is_staff,
    )
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


@pytest.mark.django_db
def test_student_can_create_list_and_chat_on_own_case():
    client, _ = _create_authenticated_client("U25CO0101", "+2348031234101", "student_a")

    created = client.post(
        "/api/v1/cases/",
        {
            "pseudonym": "Pink Flame",
            "category": "Academic Stress",
            "description": "Struggling with workload in [LOCATION].",
            "encrypted_identity": {
                "ciphertext": "abc",
                "nonce": "def",
                "mac": "ghi",
            },
            "wrapped_key_a": "wrapA",
            "wrapped_key_b": "wrapB",
            "shard_a": "shardA",
            "committee_role_shares": [
                {"role": "family", "ciphertext": "c1", "ephemeral_public_key": "k1"},
                {"role": "counsellor", "ciphertext": "c2", "ephemeral_public_key": "k2"},
                {"role": "committee", "ciphertext": "c3", "ephemeral_public_key": "k3"},
            ],
        },
        format="json",
    )
    assert created.status_code == 201
    case_id = created.data["id"]
    assert created.data["pseudonym"] == "Pink Flame"
    assert created.data["status"] == "open"

    listed = client.get("/api/v1/cases/")
    assert listed.status_code == 200
    assert len(listed.data) == 1
    assert listed.data[0]["id"] == case_id

    sent = client.post(
        f"/api/v1/cases/{case_id}/messages/",
        {"body": "Hello, I need someone to talk to."},
        format="json",
    )
    assert sent.status_code == 201
    assert sent.data["sender_role"] == "student"
    assert sent.data["body"] == "Hello, I need someone to talk to."

    counselor_client, _ = _create_authenticated_client(
        "U25CO0102", "+2348031234102", "counselor_1", is_staff=True
    )
    reply = counselor_client.post(
        f"/api/v1/cases/{case_id}/messages/",
        {"body": "Hello Pink Flame, I am here to support you."},
        format="json",
    )
    assert reply.status_code == 201
    assert reply.data["sender_role"] == "counselor"

    messages = client.get(f"/api/v1/cases/{case_id}/messages/")
    assert messages.status_code == 200
    assert [m["sender_role"] for m in messages.data] == ["student", "counselor"]


@pytest.mark.django_db
def test_other_student_cannot_access_another_students_case_or_messages():
    student_a, _ = _create_authenticated_client("U25CO0201", "+2348031234201", "student_one")
    student_b, _ = _create_authenticated_client("U25CO0202", "+2348031234202", "student_two")

    created = student_a.post(
        "/api/v1/cases/",
        {
            "pseudonym": "Silver River",
            "category": "Mental Health",
            "description": "Confidential note",
        },
        format="json",
    )
    assert created.status_code == 201
    case_id = created.data["id"]

    assert student_b.get("/api/v1/cases/").data == []
    assert student_b.get(f"/api/v1/cases/{case_id}/messages/").status_code == 404
    assert (
        student_b.post(
            f"/api/v1/cases/{case_id}/messages/",
            {"body": "Unauthorized message"},
            format="json",
        ).status_code
        == 404
    )
