from django.conf import settings
from rest_framework import serializers

from utils.constants import NODE_NAME_MAX_LENGTH


class HistoryQuerySerializer(serializers.Serializer):  # pylint: disable=abstract-method
    source = serializers.CharField(required=False, max_length=NODE_NAME_MAX_LENGTH)
    destination = serializers.CharField(required=False, max_length=NODE_NAME_MAX_LENGTH)
    date_from = serializers.DateTimeField(required=False)
    date_to = serializers.DateTimeField(required=False)
    limit = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=settings.HISTORY_MAX_LIMIT,
        default=settings.HISTORY_DEFAULT_LIMIT,
    )
    offset = serializers.IntegerField(required=False, min_value=0, default=0)

    def validate(self, attrs):
        start, end = attrs.get("date_from"), attrs.get("date_to")
        if start and end and start > end:
            raise serializers.ValidationError({"date_from": "Must be on or before date_to."})
        return attrs


class RouteHistorySerializer(serializers.Serializer):  # pylint: disable=abstract-method
    id = serializers.IntegerField()
    source = serializers.CharField()
    destination = serializers.CharField()
    total_latency = serializers.FloatField(allow_null=True)
    path = serializers.ListField(child=serializers.CharField())
    created_at = serializers.DateTimeField(format="%Y-%m-%dT%H:%M:%SZ")
