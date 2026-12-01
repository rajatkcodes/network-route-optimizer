import threading
from dataclasses import dataclass, field

from network.models import Edge, GraphState, Node


@dataclass(frozen=True)
class GraphSnapshot:
    revision: str
    adjacency: dict = field(default_factory=dict)  # name -> [(neighbour, latency)]
    names: dict = field(default_factory=dict)  # name_key -> canonical name


class GraphCache:
    """Per-process adjacency list, rebuilt only when the graph revision changes.

    The revision is read *before* the rows, so the snapshot is never older than
    its label; at worst it is newer, which only causes one extra rebuild.
    """

    def __init__(self):
        self._snapshot: GraphSnapshot | None = None
        self._lock = threading.Lock()

    def get(self) -> GraphSnapshot:
        revision = GraphState.objects.current_revision()
        snapshot = self._snapshot
        if snapshot is not None and snapshot.revision == revision:
            return snapshot

        with self._lock:
            if self._snapshot is None or self._snapshot.revision != revision:
                self._snapshot = self._build(revision)
            return self._snapshot

    def clear(self) -> None:
        with self._lock:
            self._snapshot = None

    @staticmethod
    def _build(revision: str) -> GraphSnapshot:
        names = Node.objects.name_index()
        adjacency = {name: [] for name in names.values()}
        for source, destination, latency in Edge.objects.adjacency_rows():
            adjacency[source].append((destination, latency))
        return GraphSnapshot(revision=revision, adjacency=adjacency, names=names)


graph_cache = GraphCache()
