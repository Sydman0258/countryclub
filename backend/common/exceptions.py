from rest_framework import status
from rest_framework.exceptions import APIException


class Conflict(APIException):
    """HTTP 409: the request is valid but conflicts with current state."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "The request conflicts with the current state."
    default_code = "conflict"
