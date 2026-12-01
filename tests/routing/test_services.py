from decimal import Decimal

import pytest

from network.exceptions import NodeNotFound
from routing.algorithms import Route
from routing.exceptions import NoPath
from routing.services import RouteService

pytestmark = pytest.mark.django_db


class FakeHistoryService:
    def __init__(self):
        self.recorded = []

    def record(self, source, destination, route):
        self.recorded.append((source, destination, route))


@pytest.fixture
def history():
    return FakeHistoryService()


@pytest.fixture
def service(history):
    return RouteService(history_service=history)


def test_finds_route_and_records_it(service, history, sample_graph):
    route = service.find_shortest("ServerA", "ServerD")
    assert route == Route(Decimal("23.400"), ("ServerA", "ServerB", "ServerD"))
    assert history.recorded == [("ServerA", "ServerD", route)]


def test_names_resolve_case_insensitively_to_canonical(service, history, sample_graph):
    service.find_shortest(" servera ", "SERVERD")
    assert history.recorded[0][:2] == ("ServerA", "ServerD")


def test_no_path_is_recorded_then_raised(service, history, sample_graph):
    with pytest.raises(NoPath, match="No path exists between ServerD and ServerA"):
        service.find_shortest("ServerD", "ServerA")
    assert history.recorded == [("ServerD", "ServerA", None)]


@pytest.mark.parametrize("source, destination", [("ServerZ", "ServerA"), ("ServerA", "ServerZ")])
def test_unknown_node_is_not_recorded(service, history, sample_graph, source, destination):
    with pytest.raises(NodeNotFound, match="ServerZ"):
        service.find_shortest(source, destination)
    assert history.recorded == []
