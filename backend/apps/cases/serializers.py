import uuid

from rest_framework import serializers

from apps.cases.models import CaseMessage, CounsellingCase


class CounsellingCaseSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(required=False, default=uuid.uuid4)

    class Meta:
        model = CounsellingCase
        fields = [
            "id",
            "pseudonym",
            "category",
            "description",
            "encrypted_identity",
            "wrapped_key_a",
            "wrapped_key_b",
            "shard_a",
            "committee_role_shares",
            "status",
            "created_at",
        ]
        read_only_fields = ["status", "created_at"]

    def validate_pseudonym(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Pseudonym is required.")
        return cleaned

    def validate_category(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Category is required.")
        return cleaned

    def validate_description(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Description is required.")
        return cleaned


class CaseMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CaseMessage
        fields = [
            "id",
            "case_id",
            "sender_role",
            "body",
            "created_at",
        ]
        read_only_fields = ["id", "case_id", "sender_role", "created_at"]

    def validate_body(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Message body cannot be empty.")
        return cleaned
