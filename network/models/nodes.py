from django.db import models

from network.managers.nodes import NodeManager
from utils.constants import NODE_NAME_MAX_LENGTH
from utils.models import BaseModel


class Node(BaseModel):
    """A server in the network."""

    name = models.CharField(max_length=NODE_NAME_MAX_LENGTH)
    # Case-folded copy of ``name``. The unique index lives here, so "ServerA" and
    # "servera" cannot both exist while the original casing is kept for display.
    name_key = models.CharField(max_length=NODE_NAME_MAX_LENGTH, unique=True)

    objects = NodeManager()

    class Meta:
        verbose_name = "Node"
        verbose_name_plural = "Nodes"
        ordering = ["id"]

    def __str__(self):
        return str(self.name)
