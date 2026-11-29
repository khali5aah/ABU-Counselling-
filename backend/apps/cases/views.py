from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cases.models import CaseMessage, CounsellingCase
from apps.cases.serializers import CaseMessageSerializer, CounsellingCaseSerializer


def _get_accessible_case(request, case_id):
    queryset = CounsellingCase.objects.all()
    if not request.user.is_staff:
        queryset = queryset.filter(student=request.user)
    return get_object_or_404(queryset, id=case_id)


class CaseListCreateView(APIView):
    @extend_schema(responses={200: CounsellingCaseSerializer(many=True)}, summary="List cases")
    def get(self, request):
        queryset = CounsellingCase.objects.all()
        if not request.user.is_staff:
            queryset = queryset.filter(student=request.user)
        return Response(
            CounsellingCaseSerializer(queryset, many=True).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        request=CounsellingCaseSerializer,
        responses={201: CounsellingCaseSerializer},
        summary="Create counselling case",
    )
    def post(self, request):
        serializer = CounsellingCaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        case = serializer.save(student=request.user)
        return Response(
            CounsellingCaseSerializer(case).data,
            status=status.HTTP_201_CREATED,
        )


class CaseMessageListCreateView(APIView):
    @extend_schema(responses={200: CaseMessageSerializer(many=True)}, summary="List case messages")
    def get(self, request, case_id):
        case = _get_accessible_case(request, case_id)
        messages = CaseMessage.objects.filter(case=case)
        return Response(
            CaseMessageSerializer(messages, many=True).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        request=CaseMessageSerializer,
        responses={201: CaseMessageSerializer},
        summary="Send case message",
    )
    def post(self, request, case_id):
        case = _get_accessible_case(request, case_id)
        serializer = CaseMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sender_role = (
            CaseMessage.SenderRole.COUNSELOR
            if request.user.is_staff and case.student_id != request.user.id
            else CaseMessage.SenderRole.STUDENT
        )
        message = serializer.save(
            case=case,
            sender=request.user,
            sender_role=sender_role,
        )
        return Response(
            CaseMessageSerializer(message).data,
            status=status.HTTP_201_CREATED,
        )
