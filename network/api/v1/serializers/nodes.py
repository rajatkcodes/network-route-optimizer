from rest_framework import serializers

from network.models import Node
from utils.constants import NODE_NAME_MAX_LENGTH


class NodeSerializer(serializers.ModelSerializer):
    # Declared explicitly: the model field's unique validator would hit the DB and
    # bypass the service layer's case-insensitive duplicate check.
    name = serializers.CharField(max_length=NODE_NAME_MAX_LENGTH)

    class Meta:
        model = Node
        fields = ["id", "name"]
