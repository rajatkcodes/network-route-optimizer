from django.urls import include, path

# v1 is mounted at the root because the published contract is ``/routes/history``.
urlpatterns = [
    path("", include("history.api.v1.urls")),
]
