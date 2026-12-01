from rest_framework import status

from route_optimizer_service.exceptions import APIException


class NoPath(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_code = "NO_PATH"

    def __init__(self, source, destination):
        super().__init__(f"No path exists between {source} and {destination}")
