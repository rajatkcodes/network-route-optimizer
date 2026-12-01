from django.urls import include, path

# v1 is mounted at the root because the published contract is ``/nodes``, ``/edges``.
# A breaking v2 would be added here as ``path("v2/", include("network.api.v2.urls"))``.
urlpatterns = [
    path("", include("network.api.v1.urls")),
]
