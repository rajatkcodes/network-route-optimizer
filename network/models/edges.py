from django.db import models
from django.db.models import F, Q

from network.managers.edges import EdgeManager
from network.models.nodes import Node
from utils.constants import LATENCY_DECIMAL_PLACES, LATENCY_MAX_DIGITS
from utils.models import BaseModel


class Edge(BaseModel):
    """A directed, latency-weighted link. A two-way link is two edges."""

    source = models.ForeignKey(Node, on_delete=models.CASCADE, related_name="outgoing_edges")
    destination = models.ForeignKey(Node, on_delete=models.CASCADE, related_name="incoming_edges")
    latency = models.DecimalField(
        max_digits=LATENCY_MAX_DIGITS, decimal_places=LATENCY_DECIMAL_PLACES
    )

    objects = EdgeManager()

    class Meta:
        verbose_name = "Edge"
        verbose_name_plural = "Edges"
        ordering = ["id"]
        # Enforced by the database as well, so two concurrent requests cannot both
        # slip past the service layer's checks.
        constraints = [
            models.UniqueConstraint(fields=["source", "destination"], name="uniq_edge_direction"),
            models.CheckConstraint(condition=~Q(source=F("destination")), name="edge_no_self_loop"),
            models.CheckConstraint(condition=Q(latency__gt=0), name="edge_latency_positive"),
        ]

    def __str__(self):
        return f"{self.source_id} -> {self.destination_id} ({self.latency})"
