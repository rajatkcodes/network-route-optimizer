from django.db import models


class EdgeQuerySet(models.QuerySet):
    def with_nodes(self):
        return self.select_related("source", "destination")

    def between(self, source, destination):
        return self.filter(source=source, destination=destination)

    def adjacency_rows(self):
        """``(source_name, destination_name, latency)`` tuples: one cheap query."""
        return self.values_list("source__name", "destination__name", "latency")


class EdgeManager(models.Manager.from_queryset(EdgeQuerySet)):
    pass
