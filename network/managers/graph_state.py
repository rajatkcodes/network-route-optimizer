import uuid

from django.db import models

from utils.constants import GRAPH_STATE_PK


class GraphStateManager(models.Manager):
    def bump(self) -> str:
        """Issue a new revision. Call inside the same transaction as the write it describes."""
        revision = uuid.uuid4().hex
        if not self.filter(pk=GRAPH_STATE_PK).update(revision=revision):
            self.create(pk=GRAPH_STATE_PK, revision=revision)
        return revision

    def current_revision(self) -> str:
        return (
            self.filter(pk=GRAPH_STATE_PK).values_list("revision", flat=True).first() or ""
        )
