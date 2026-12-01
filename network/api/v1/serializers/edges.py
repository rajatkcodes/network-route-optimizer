from rest_framework import serializers

from network.models import Edge
from utils.constants import LATENCY_DECIMAL_PLACES, LATENCY_MAX_DIGITS, NODE_NAME_MAX_LENGTH


class EdgeInputSerializer(serializers.Serializer):  # pylint: disable=abstract-method
    source = serializers.CharField(max_length=NODE_NAME_MAX_LENGTH)
    destination = serializers.CharField(max_length=NODE_NAME_MAX_LENGTH)
    # More than 3 decimal places is rejected rather than silently rounded.
    latency = serializers.DecimalField(
        max_digits=LATENCY_MAX_DIGITS, decimal_places=LATENCY_DECIMAL_PLACES
    )

    def validate_latency(self, value):
        if value <= 0:
            raise serializers.ValidationError("Latency must be greater than 0.")
        return value


class EdgeSerializer(serializers.ModelSerializer):
    source = serializers.CharField(source="source.name")
    destination = serializers.CharField(source="destination.name")
    latency = serializers.FloatField()

    class Meta:
        model = Edge
        fields = ["id", "source", "destination", "latency"]
