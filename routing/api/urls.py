from django.urls import include, path

# v1 is mounted at the root because the published contract is ``/routes/shortest``.
urlpatterns = [
    path("", include("routing.api.v1.urls")),
]
