from django.urls import include, path

from apps.common import views
from apps.authentication.m3_views import EcStatusAckView, EcStatusView

urlpatterns = [
    path("", views.frontend, name="frontend"),
    path("download-app/", views.download_app, name="download-app"),
    path("api/v1/health/", views.health),
    path("api/v1/auth/", include("apps.authentication.urls")),
    path("api/v1/account/ec-status/", EcStatusView.as_view(), name="ec-status"),
    path("api/v1/account/ec-status/ack/", EcStatusAckView.as_view(), name="ec-status-ack"),
    path("api/v1/claims/", include("claims.urls")),
    path("officer/api/v1/", include("officer.urls")),
]

handler404 = "apps.common.views.not_found"
handler500 = "apps.common.views.server_error"
