from rest_framework import serializers

from utils.constants import NODE_NAME_MAX_LENGTH


class RouteQuerySerializer(serializers.Serializer):  # pylint: disable=abstract-method
    source = serializers.CharField(max_length=NODE_NAME_MAX_LENGTH)
    destination = serializers.CharField(max_length=NODE_NAME_MAX_LENGTH)


class RouteSerializer(serializers.Serializer):  # pylint: disable=abstract-method
    total_latency = serializers.FloatField()
    path = serializers.ListField(child=serializers.CharField())
