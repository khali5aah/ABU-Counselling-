from django.urls import path

from officer.views import (
    RegistrationCreateView,
    RegistrationSearchView,
    RegistryDetailView,
    StaffLoginView,
    StaffLogoutView,
)

urlpatterns = []
urlpatterns += [
    path("auth/login/", StaffLoginView.as_view(), name="officer-login"),
    path("auth/logout/", StaffLogoutView.as_view(), name="officer-logout"),
    path("registrations/search/", RegistrationSearchView.as_view(), name="registration-search"),
    path("registrations/", RegistrationCreateView.as_view(), name="registration-create"),
    path(
        "registrations/<uuid:registry_id>/",
        RegistryDetailView.as_view(),
        name="registry-detail",
    ),
]

