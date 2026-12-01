import heapq
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

Adjacency = Mapping[str, Sequence[tuple[str, Decimal]]]


@dataclass(frozen=True)
class Route:
    total_latency: Decimal
    path: tuple[str, ...]


def shortest_path(adjacency: Adjacency, source: str, destination: str) -> Route | None:
    """Dijkstra over directed, positive-weight edges; None if unreachable.

    Ties are broken by fewer hops, then by the alphabetically smaller predecessor,
    so the same graph always yields the same path.
    """
    if source == destination:
        return Route(Decimal(0), (source,))

    best = {source: (Decimal(0), 0)}
    previous: dict[str, str] = {}
    settled: set[str] = set()
    heap = [(Decimal(0), 0, source)]

    while heap:
        cost, hops, node = heapq.heappop(heap)
        if node in settled:
            continue
        settled.add(node)
        if node == destination:
            break

        for neighbour, weight in adjacency.get(node, ()):
            if neighbour in settled:
                continue
            candidate = (cost + weight, hops + 1)
            current = best.get(neighbour)
            if current is None or candidate < current:
                best[neighbour] = candidate
                previous[neighbour] = node
                heapq.heappush(heap, (*candidate, neighbour))
            elif candidate == current and node < previous[neighbour]:
                previous[neighbour] = node

    if destination not in settled:
        return None

    path = [destination]
    while path[-1] != source:
        path.append(previous[path[-1]])
    return Route(best[destination][0], tuple(reversed(path)))
