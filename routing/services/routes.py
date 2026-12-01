from history.services import HistoryService
from network.exceptions import NodeNotFound
from routing.algorithms import Route, shortest_path
from routing.exceptions import NoPath
from routing.services.graph_cache import graph_cache
from utils.strings import name_key


class RouteService:
    def __init__(self, history_service: HistoryService | None = None):
        self.history_service = history_service or HistoryService()

    def find_shortest(self, source: str, destination: str) -> Route:
        graph = graph_cache.get()

        src = graph.names.get(name_key(source))
        dst = graph.names.get(name_key(destination))
        for given, resolved in ((source, src), (destination, dst)):
            if resolved is None:  # invalid requests are not recorded in history
                raise NodeNotFound(given.strip())

        route = shortest_path(graph.adjacency, src, dst)
        self.history_service.record(src, dst, route)
        if route is None:
            raise NoPath(src, dst)
        return route
