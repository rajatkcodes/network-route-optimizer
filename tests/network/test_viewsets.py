import pytest

from tests.helpers import error_code, post_json

pytestmark = pytest.mark.django_db


@pytest.fixture
def make_node(api_client):
    def _make(name):
        res = post_json(api_client, "/nodes", {"name": name})
        assert res.status_code == 201, res.content
        return res.json()

    return _make


class TestNodeViewSet:
    def test_create(self, api_client):
        res = post_json(api_client, "/nodes", {"name": "ServerA"})
        assert res.status_code == 201
        body = res.json()
        assert body["name"] == "ServerA"
        assert isinstance(body["id"], int)

    def test_name_is_trimmed(self, api_client):
        assert post_json(api_client, "/nodes", {"name": "  ServerA  "}).json()["name"] == "ServerA"

    @pytest.mark.parametrize("payload", [{}, {"name": ""}, {"name": "   "}, {"name": None}])
    def test_missing_or_blank_name(self, api_client, payload):
        res = post_json(api_client, "/nodes", payload)
        assert res.status_code == 400
        assert error_code(res) == "VALIDATION_ERROR"
        assert "name" in res.json()["details"]

    def test_name_too_long(self, api_client):
        res = post_json(api_client, "/nodes", {"name": "x" * 101})
        assert res.status_code == 400
        assert error_code(res) == "VALIDATION_ERROR"

    @pytest.mark.parametrize("duplicate", ["ServerA", "servera", " SERVERA "])
    def test_duplicate_is_case_insensitive(self, api_client, make_node, duplicate):
        make_node("ServerA")
        res = post_json(api_client, "/nodes", {"name": duplicate})
        assert res.status_code == 400
        assert error_code(res) == "DUPLICATE_NODE"

    def test_list_in_creation_order(self, api_client, make_node):
        make_node("ServerB")
        make_node("ServerA")
        res = api_client.get("/nodes")
        assert res.status_code == 200
        assert [n["name"] for n in res.json()] == ["ServerB", "ServerA"]

    def test_delete_cascades_its_edges(self, api_client, make_node):
        a = make_node("ServerA")
        make_node("ServerB")
        post_json(api_client, "/edges", {"source": "ServerA", "destination": "ServerB", "latency": 1})

        assert api_client.delete(f"/nodes/{a['id']}").status_code == 204
        assert [n["name"] for n in api_client.get("/nodes").json()] == ["ServerB"]
        assert api_client.get("/edges").json() == []

    def test_delete_missing(self, api_client):
        res = api_client.delete("/nodes/999")
        assert res.status_code == 404
        assert error_code(res) == "NOT_FOUND"

    def test_non_numeric_id_is_404(self, api_client):
        assert api_client.delete("/nodes/abc").status_code == 404


class TestEdgeViewSet:
    @pytest.fixture(autouse=True)
    def nodes(self, make_node):
        make_node("ServerA")
        make_node("ServerB")

    @staticmethod
    def post_edge(client, **overrides):
        payload = {"source": "ServerA", "destination": "ServerB", "latency": 12.5, **overrides}
        return post_json(client, "/edges", {k: v for k, v in payload.items() if v is not ...})

    def test_create(self, api_client):
        res = self.post_edge(api_client)
        assert res.status_code == 201
        body = res.json()
        assert (body["source"], body["destination"], body["latency"]) == ("ServerA", "ServerB", 12.5)
        assert isinstance(body["id"], int)

    def test_node_names_matched_case_insensitively(self, api_client):
        res = self.post_edge(api_client, source="servera", destination="SERVERB")
        assert res.status_code == 201
        assert res.json()["source"] == "ServerA"

    def test_latency_accepts_three_decimal_places(self, api_client):
        assert self.post_edge(api_client, latency="1.234").json()["latency"] == 1.234

    def test_latency_with_more_precision_is_rejected(self, api_client):
        res = self.post_edge(api_client, latency="1.23456")
        assert res.status_code == 400
        assert "latency" in res.json()["details"]

    @pytest.mark.parametrize("field", ["source", "destination", "latency"])
    def test_missing_field(self, api_client, field):
        res = self.post_edge(api_client, **{field: ...})
        assert res.status_code == 400
        assert error_code(res) == "VALIDATION_ERROR"

    @pytest.mark.parametrize("latency", [0, -1, -0.001, "abc", "NaN", "Infinity", None, True])
    def test_invalid_latency(self, api_client, latency):
        res = self.post_edge(api_client, latency=latency)
        assert res.status_code == 400
        assert error_code(res) == "VALIDATION_ERROR"

    def test_unknown_node(self, api_client):
        res = self.post_edge(api_client, destination="ServerZ")
        assert res.status_code == 400
        assert error_code(res) == "NODE_NOT_FOUND"
        assert res.json() == {
            "error": "Node 'ServerZ' does not exist",
            "code": "NODE_NOT_FOUND",
            "details": {"name": "ServerZ"},
        }

    def test_duplicate(self, api_client):
        self.post_edge(api_client)
        res = self.post_edge(api_client, latency=99)
        assert res.status_code == 400
        assert error_code(res) == "DUPLICATE_EDGE"

    def test_reverse_direction_is_a_different_edge(self, api_client):
        self.post_edge(api_client)
        assert self.post_edge(api_client, source="ServerB", destination="ServerA").status_code == 201

    def test_self_loop_rejected(self, api_client):
        res = self.post_edge(api_client, destination="ServerA")
        assert res.status_code == 400
        assert error_code(res) == "VALIDATION_ERROR"

    def test_list_and_delete(self, api_client):
        edge = self.post_edge(api_client).json()
        assert api_client.get("/edges").json() == [edge]
        assert api_client.delete(f"/edges/{edge['id']}").status_code == 204
        assert api_client.get("/edges").json() == []
        assert error_code(api_client.delete(f"/edges/{edge['id']}")) == "NOT_FOUND"
