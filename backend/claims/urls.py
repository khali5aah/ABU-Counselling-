from django.urls import path

from .views import (
    ActivateClaimView,
    ConfirmClaimView,
    LinkExistingClaimView,
    StartClaimView,
)

urlpatterns = []
urlpatterns = [
    path("start/", StartClaimView.as_view(), name="claim-start"),
    path("confirm/", ConfirmClaimView.as_view(), name="claim-confirm"),
    path("activate/", ActivateClaimView.as_view(), name="claim-activate"),
    path(
        "link-existing/",
        LinkExistingClaimView.as_view(),
        name="claim-link-existing",
    ),
]

