from django.db import models

from utils.strings import name_key


class NodeQuerySet(models.QuerySet):
    def by_name(self, name: str):
        """Case-insensitive, whitespace-tolerant lookup by name."""
        return self.filter(name_key=name_key(name))


class NodeManager(models.Manager.from_queryset(NodeQuerySet)):
    def create_with_name(self, name: str):
        name = name.strip()
        return self.create(name=name, name_key=name_key(name))

    def get_by_name(self, name: str):
        """Raises ``Node.DoesNotExist`` when absent."""
        return self.get(name_key=name_key(name))

    def name_index(self) -> dict[str, str]:
        """``{name_key: name}`` for every node."""
        return dict(self.values_list("name_key", "name"))
