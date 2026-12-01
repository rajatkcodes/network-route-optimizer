from django.urls import include, path

urlpatterns = [
    path("", include("network.urls")),
    path("", include("routing.urls")),
    path("", include("history.urls")),
]

handler404 = "route_optimizer_service.exceptions.not_found_view"
handler500 = "route_optimizer_service.exceptions.server_error_view"
