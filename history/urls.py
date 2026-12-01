from django.urls import include, path

urlpatterns = [
    path("", include("history.api.urls")),
]
