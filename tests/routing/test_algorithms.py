"""Unit + property tests for the pure shortest-path function (no Django, no DB)."""

from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import settings as hypothesis_settings
from hypothesis import strategies as st

from routing.algorithms import Route, shortest_path


def graph(*edges):
    adjacency = {}
    for source, destination, weight in edges:
        adjacency.setdefault(source, []).append((destination, Decimal(str(weight))))
        adjacency.setdefault(destination, [])
    return adjacency


def route(total, *path):
    return Route(Decimal(str(total)), tuple(path))


def test_direct_edge():
    assert shortest_path(graph(("A", "B", 5)), "A", "B") == route(5, "A", "B")


def test_multi_hop_beats_expensive_direct_edge():
    g = graph(("A", "D", 30), ("A", "B", 12.5), ("B", "D", 10.9))
    assert shortest_path(g, "A", "D") == route("23.4", "A", "B", "D")


def test_unreachable_returns_none():
    assert shortest_path(graph(("A", "B", 1), ("C", "D", 1)), "A", "D") is None


def test_edges_are_directed():
    assert shortest_path(graph(("A", "B", 1)), "B", "A") is None


def test_source_equals_destination():
    assert shortest_path(graph(("A", "B", 1)), "A", "A") == route(0, "A")


def test_isolated_source():
    assert shortest_path({"A": [], "B": []}, "A", "B") is None


def test_cycles_do_not_loop_forever():
    g = graph(("A", "B", 1), ("B", "C", 1), ("C", "A", 1), ("C", "D", 1))
    assert shortest_path(g, "A", "D") == route(3, "A", "B", "C", "D")


def test_decimal_precision_has_no_float_drift():
    assert shortest_path(graph(("A", "B", 0.1), ("B", "C", 0.2)), "A", "C").total_latency == Decimal("0.3")


def test_tie_prefers_fewer_hops():
    g = graph(("A", "B", 5), ("B", "D", 5), ("A", "D", 10))
    assert shortest_path(g, "A", "D") == route(10, "A", "D")


def test_tie_with_equal_hops_prefers_smaller_predecessor():
    g = graph(("A", "C", 1), ("C", "D", 1), ("A", "B", 1), ("B", "D", 1))
    assert shortest_path(g, "A", "D") == route(2, "A", "B", "D")


# --- Property test: must agree with brute force ---------------


def brute_force(adjacency, source, destination):
    best = None

    def dfs(node, cost, seen):
        nonlocal best
        if node == destination:
            best = cost if best is None else min(best, cost)
            return
        for nxt, weight in adjacency.get(node, []):
            if nxt not in seen:
                dfs(nxt, cost + weight, seen | {nxt})

    dfs(source, Decimal(0), {source})
    return best


NODES = st.sampled_from(list("ABCDEF"))
EDGE_LISTS = st.lists(st.tuples(NODES, NODES, st.integers(1, 20)), max_size=15)


@hypothesis_settings(max_examples=300)
@given(edges=EDGE_LISTS, source=NODES, destination=NODES)
def test_matches_brute_force(edges, source, destination):
    adjacency = {n: [] for n in "ABCDEF"}
    seen = set()
    for a, b, weight in edges:
        if a != b and (a, b) not in seen:
            seen.add((a, b))
            adjacency[a].append((b, Decimal(weight)))

    expected = brute_force(adjacency, source, destination)
    dijkstra = shortest_path(adjacency, source, destination)
    if expected is None:
        assert dijkstra is None
        return
    assert dijkstra.total_latency == expected
    assert dijkstra.path[0] == source and dijkstra.path[-1] == destination
    weights = {(a, b): w for a in adjacency for b, w in adjacency[a]}
    assert sum(weights[hop] for hop in zip(dijkstra.path, dijkstra.path[1:])) == expected
