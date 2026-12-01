from django.urls import include, path

urlpatterns = [
    path("", include("routing.api.urls")),
]
