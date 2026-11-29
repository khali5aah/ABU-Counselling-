from django.urls import path

from apps.cases.views import CaseListCreateView, CaseMessageListCreateView

urlpatterns = [
    path("", CaseListCreateView.as_view(), name="case-list-create"),
    path(
        "<uuid:case_id>/messages/",
        CaseMessageListCreateView.as_view(),
        name="case-message-list-create",
    ),
]
