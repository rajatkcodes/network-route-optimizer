from rest_framework import status

from route_optimizer_service.exceptions import APIException


class DuplicateNode(APIException):
    # The spec asks for 400; 409 Conflict would be the more precise status.
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "DUPLICATE_NODE"
    default_detail = "Node already exists."


class DuplicateEdge(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "DUPLICATE_EDGE"
    default_detail = "Edge already exists."


class NodeNotFound(APIException):
    # The spec asks for 400; 422 would be the more precise status.
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "NODE_NOT_FOUND"

    def __init__(self, name):
        super().__init__(f"Node '{name}' does not exist", details={"name": name})


class InvalidEdge(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "VALIDATION_ERROR"
    default_detail = "Invalid edge."
