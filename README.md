# Network Route Optimization Service

A Django REST service that stores a network of servers (nodes) and directed,
latency-weighted links (edges), answers shortest-route queries, and keeps a
queryable history of every route lookup.

**Stack:** Python 3.12 · Django 5.1 + DRF · MySQL 8.4 (graph) · MongoDB 7 (history) ·
Docker · GitHub Actions · AWS (ECR + ECS Fargate, RDS MySQL, DocumentDB/Atlas, Secrets Manager)

---

## Quick start

Everything runs in Docker. There is no local virtualenv and no SQLite fallback, so
every environment (laptop, CI, ECS) runs the same image against the same databases.

```bash
make start          # API + MySQL + MongoDB, migrations run first -> http://localhost:8010
make test           # full suite against real MySQL + MongoDB (+ migration drift check, coverage >= 90%)
make lint           # pylint (+ pylint-django)
make security       # bandit
make check          # lint + security + test, exactly what CI runs
make makemigrations | make migrate | make shell | make logs | make down
```

```bash
curl -XPOST localhost:8010/nodes -H 'content-type: application/json' -d '{"name":"ServerA"}'
curl -XPOST localhost:8010/edges -H 'content-type: application/json' \
     -d '{"source":"ServerA","destination":"ServerB","latency":12.5}'
curl -XPOST localhost:8010/routes/shortest -H 'content-type: application/json' \
     -d '{"source":"ServerA","destination":"ServerB"}'
curl 'localhost:8010/routes/history?source=ServerA&limit=10'
```

---

## API

| Method | Path | Success | Errors |
|---|---|---|---|
| POST | `/nodes` | 201 `{id, name}` | 400 `VALIDATION_ERROR`, `DUPLICATE_NODE` |
| GET | `/nodes` | 200 `[{id, name}]` | |
| DELETE | `/nodes/{id}` | 204 (also deletes the node's edges) | 404 `NOT_FOUND` |
| POST | `/edges` | 201 `{id, source, destination, latency}` | 400 `VALIDATION_ERROR`, `NODE_NOT_FOUND`, `DUPLICATE_EDGE` |
| GET | `/edges` | 200 | |
| DELETE | `/edges/{id}` | 204 | 404 `NOT_FOUND` |
| POST | `/routes/shortest` | 200 `{total_latency, path}` | 400 `VALIDATION_ERROR`, `NODE_NOT_FOUND`; 404 `NO_PATH` |
| GET | `/routes/history` | 200 `[{id, source, destination, total_latency, path, created_at}]` | 400 `VALIDATION_ERROR`; 503 `HISTORY_UNAVAILABLE` |
| GET | `/health/live`, `/health/ready` | 200 / 503 | |

* History query params: `source`, `destination`, `date_from`, `date_to` (ISO-8601),
  `limit` (default 50, max 500), `offset`.

Every error has the same shape (`error` is the message, `code` is stable, `details` only on validation errors):

```json
{"error": "Node 'ServerZ' does not exist", "code": "NODE_NOT_FOUND", "details": {"name": "ServerZ"}}
```

---

## Project layout

The layout follows the same conventions as the company's Django services: one app
per bounded context, packages for `models/`, `managers/` and `services/`, and a
versioned `api/v1/` with `serializers/` and `viewsets/` registered on a DRF router.

```
route_optimizer_service/       project package
  settings.py                  env-driven (12-factor)
  urls.py                      includes each app's urls
  exceptions.py                APIException base + the single error format
  middleware/
    healthcheck.py             /health/live, /health/ready (short-circuits the stack)
    request_logging.py         X-Request-ID propagation + one access-log line per request
database/
  handler.py                   DatabaseHandler: process-wide MongoDB client
utils/
  models.py                    BaseModel (created_at / updated_at)
  constants.py, strings.py

network/                       nodes, edges, graph revision (MySQL)
  models/                      Node, Edge, GraphState (+ DB constraints)
  managers/                    custom QuerySets / Managers (by_name, adjacency_rows, bump ...)
  services/                    NodeService, EdgeService: business rules, transactions
  exceptions.py                DuplicateNode, DuplicateEdge, NodeNotFound, InvalidEdge
  api/v1/serializers|viewsets  NodeViewSet, EdgeViewSet
  migrations/
routing/                       shortest-path queries
  algorithms/                  shortest_path(): Dijkstra, pure function
  services/                    GraphCache, RouteService
  exceptions.py                NoPath
  api/v1/serializers|viewsets  RouteViewSet (POST /routes/shortest)
history/                       route-query history (MongoDB)
  repositories/                MongoHistoryRepository
  services/                    HistoryService (best-effort writes, 503 on read failure)
  api/v1/serializers|viewsets  RouteHistoryViewSet (GET /routes/history)

tests/<app>/                   factories.py (factory_boy) + test_models / test_managers /
                               test_services / test_viewsets ... per app
```

Dependencies point one way: `routing -> network, history`. `network` and `history`
know nothing about each other.

The `api/v1` modules are mounted at the root because the published contract is
`/nodes`, `/edges`, ... A breaking v2 would be added as `path("v2/", ...)` next to it.

---

## Design patterns

| Pattern | Where | Why |
|---|---|---|
| **Repository** | `history.repositories.MongoHistoryRepository` | The service layer doesn't touch pymongo. Driver errors are wrapped in `HistoryStoreError`. |
| **Service layer + DI** | `NodeService`, `EdgeService`, `RouteService`, `HistoryService` | Views stay thin (validate → call service → serialise). Collaborators are constructor-injected with production defaults, so tests pass fakes instead of patching. |
| **Custom Manager / QuerySet** | `network/managers/` | Query logic (`by_name`, `adjacency_rows`, `GraphState.objects.bump()`) lives next to the model, not in views. |

---

## Design decisions & assumptions

| Decision | Why |
|---|---|
| **Edges are directed** | The spec uses `source`/`destination`. A two-way link is two edges. |
| **Node names are unique, case-insensitive, trimmed** | Prevents `ServerA` / `servera` duplicates. Original casing is kept for display (`name_key` holds the unique case-folded form). |
| **Self-loop edges rejected; route from A to A returns `0, [A]`** | A self-loop never helps a shortest path. Querying a node to itself is a valid question. |
| **Latency is `DECIMAL(12,3)`, must be > 0, more than 3 decimals rejected** | No float drift (`23.4`, not `23.400000000000002`). Positive weights are what make Dijkstra correct. |
| **Rules enforced in the DB as well** (unique, check, FK constraints) | Two concurrent duplicate requests can both pass an application `exists()` check. The constraint is the real guard, and the `IntegrityError` maps back to a clean 400 (tested). |
| **Deleting a node cascades to its edges** | Leaves no dangling edges. |
| **`POST /routes/shortest`** (not GET) | The call has a side effect: it writes to history. |
| **Status codes follow the spec** (400 for duplicates / unknown nodes) | I'd prefer 409 / 422. Each status lives on its exception class, so switching is one line. The `code` field already distinguishes them. |
| **No-path queries are recorded** (`total_latency: null, path: []`) | "Nobody could reach D from A at 14:32" is useful operational data. Invalid requests (unknown nodes) are not recorded. |
| **History is newest-first; rows are snapshots** (names, not FKs) | `limit=10` means "the 10 most recent". Entries stay meaningful after the graph changes. |

### Why MySQL for the graph and MongoDB for history

* **Nodes and edges** are relational, need referential integrity (FKs, cascades), uniqueness
  and check constraints, and transactional writes.
* **Route history** is an append-only, high-write, schema-light log queried by filter + time
  range, with no joins. A document store with compound indexes
  (`source_key, destination_key, created_at`) suits it, and it can be scaled, TTL-expired
  or moved to its own service without touching the graph database.

### Shortest path

* **Dijkstra**: binary heap, **O((V + E) log V)**, stops once the destination is settled.
  Valid because the API only accepts latency > 0.
* Ties are broken deterministically (lower latency, then fewer hops, then the
  alphabetically smaller predecessor). A property test checks the result against brute force on 300 random graphs.
* For very large, mostly static graphs the next step would be A* (with a heuristic),
  contraction hierarchies, or precomputed all-pairs, each one a replacement for `shortest_path`.

### Caching & consistency

Every node/edge write changes a **revision token** (`GraphState`) **in the same
transaction**. `GraphCache` keeps the adjacency list in memory per worker and rebuilds it
only when the revision changes, so a route query normally costs **one primary-key read**
plus in-memory search (asserted in `tests/routing/test_graph_cache.py`). The token is
random rather than a counter, so a DB restore or rollback can never make a stale cache
look current. At larger scale: a shared Redis cache of `(revision, src, dst) -> result`
plus pub/sub invalidation.

### Resilience

History writes are **best-effort**: if MongoDB is down, routing still answers and the
failure is logged. History reads return **503 `HISTORY_UNAVAILABLE`** instead of a 500.
`/health/ready` reports each store separately (`{"mysql": "ok", "history": "down"}`).

---

## Tests

All tests run inside the Docker image against **real MySQL 8.4 and MongoDB 7**: no
SQLite and no mongomock. Database constraints, the `IntegrityError` race paths and Mongo's
atomic counters are all exercised for real.

| Layer | Where | What it proves |
|---|---|---|
| Algorithms | `tests/routing/test_algorithms.py` | direct, multi-hop, unreachable, directed, cycles, ties, decimal precision, **Hypothesis property test** vs brute force. |
| Models & managers | `tests/network/test_models.py`, `test_managers.py` | DB-level unique / check / cascade constraints, custom querysets, revision bumps |
| Services | `tests/*/test_services.py` | business rules, race handling, best-effort history, DI with fakes |
| API contract | `tests/*/test_viewsets.py` | every success shape and error path in the spec, cache invalidation, Mongo outage |
| Ops | `tests/route_optimizer_service/` | health checks, request-ID propagation, error format for 404/405/415/500 |

170 tests, ~99% line coverage (the build fails under 90%). Test data is built with
**factory_boy** factories (`tests/<app>/factories.py`) or through the service layer.

---

## CI/CD (`.github/workflows/ci.yml`)

```
PR / push ->  check: make build -> make lint -> make security -> make test
main only ->  deploy: OIDC -> AWS role -> push to ECR -> one-off ECS migrate task -> rolling ECS deploy
```

* CI runs the **same `make` targets** developers run, in the same image.
* **No long-lived AWS keys**: GitHub OIDC assumes an IAM role.
* Migrations run as a **separate one-off task** before the rollout, not on container boot,
  so N replicas never race to migrate.
* `wait-for-service-stability` means a deploy only succeeds once new tasks pass health checks.
* The deploy job is skipped until the `AWS_ROLE_ARN`, `AWS_REGION`, `ECS_CLUSTER` and
  `ECS_NETWORK_CONFIG` repository variables are set.

## AWS architecture

```
Route 53 -> ALB (/health/ready) -> ECS Fargate service "route-service" (N tasks, autoscaling)
                                     |-- RDS MySQL (Multi-AZ)         nodes, edges, graph revision
                                     |-- DocumentDB / Mongo Atlas     route history
                                     \-- Secrets Manager -> env vars  (deploy/ecs-task-definition.json)
Logs -> CloudWatch (one structured line per request, carrying X-Request-ID)
```

## Configuration

| Variable | Default | |
|---|---|---|
| `SQL_DATABASE_HOST` / `_PORT` / `_NAME` / `_USER` / `_PASSWORD` | `db` / `3306` / `routes` / `routes` / – | MySQL |
| `MONGO_URI`, `MONGO_DB_NAME`, `MONGO_TIMEOUT_MS` | `mongodb://mongo:27017`, `routes`, `2000` | MongoDB |
| `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `LOG_LEVEL` | | |
| `GUNICORN_WORKERS`, `GUNICORN_TIMEOUT` | `2·CPU+1`, `30` | `gunicorn_config.py` |

## Microservices

This is deliberately **one deployable service with clean internal boundaries**. Splitting
before there's a reason only adds network hops and failure modes. The seams are in place:

* **Graph service** (`network` + `routing`): owns MySQL and route computation.
* **History service** (`history`): `HistoryService` is the single seam. Publishing a
  `RouteQueried` event instead of writing to MongoDB would only change that class.
* Cross-service concerns are already present: `X-Request-ID` propagation, liveness and readiness
  endpoints, 12-factor config, stateless containers, per-service datastores.
