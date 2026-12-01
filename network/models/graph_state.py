from django.db import models

from network.managers.graph_state import GraphStateManager
from utils.constants import GRAPH_STATE_PK


class GraphState(models.Model):
    """Single row whose ``revision`` changes on every node/edge write.

    Route queries compare it with the cached graph's revision, so each worker
    rebuilds its in-memory graph only after a real change. The token is random
    rather than a counter, so a DB restore or rollback can never make a stale
    cache look current.
    """

    id = models.PositiveSmallIntegerField(primary_key=True, default=GRAPH_STATE_PK)
    revision = models.CharField(max_length=32)

    objects = GraphStateManager()

    class Meta:
        verbose_name = "Graph state"
        verbose_name_plural = "Graph state"

    def __str__(self):
        return str(self.revision)
