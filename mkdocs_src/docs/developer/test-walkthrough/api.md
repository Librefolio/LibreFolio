# 📡 API Endpoint Tests (`api`)

These integration tests run against a live backend server: each one goes through the full request–response cycle
and checks the status code and the JSON an endpoint returns.

## ✅ Prerequisites {: #prerequisites }

**Do not start a server.** The runner starts one, once, and every module talks to it over `API_BASE`. A module that
started its own uvicorn would take the test port from everyone else and make the whole category serial.

The only thing to check is that the run's test port is free: with the default port, `lsof -ti:6041` must come back
empty.

One shared backend is what lets the category run concurrently, and it also tests **whether the application holds
up under concurrent requests**. That kind of run finds product defects, not only test ones: a cache that silently
stops caching, a SQLite `busy_timeout` of zero that makes a second writer fail instead of waiting.

### 🗄️ The test database

The test database needs no preparation. Several units (`brim`, `uploads`, …) sign in as the fixture users
`e2e_test_admin` and `e2e_test_user`, which `db populate` seeds.

- A whole `api` run reseeds the database of its [lane](lanes.md#isolated-runtime-lanes) first.
- One action run on its own (`./dev.py test api brim`) reseeds only when those users are missing, and says so in
  one line (`_api_fixture_users_missing` in `scripts/test_runner/_backend_api.py`).

So after a run that recreated the database empty (`services`, `db create`), there is no `db populate --force` to
remember.

## ⛔ The semantics: verify, never assume

Modules share one database, at the same time. Three rules follow; their normative form is in
`.github/instructions/backend-testing.instructions.md`.

- **Never identify data by position.** `response.json()[0]` is a claim about everybody else's rows. Search the
  response for the id you created.
- **Never assert a count you did not create.** `len(items) == 4` breaks the moment a neighbour adds one;
  `len([i for i in items if i["id"] == mine]) == 1` says what you mean.
- **Never reach a third party over the network.** A test that calls the real ECB is testing today's weather.
  `MOCKFX` and `MOCKFX_FAIL` return fixed values, so the assertion can be exact instead of "some number arrived".

A unit that cannot share the database declares `exclusive_because=` with the surface it mutates. About a dozen
backend units do: global settings, backups, plugin settings, cache admin, and a few service suites that truncate
shared tables. Each has its reason written in the catalogue; see `runner_architecture.md`
for what justifies one.

## 🔑 Key tests

| Area | What is tested |
|------|----------------|
| Auth | Login, token refresh, protected routes |
| Assets CRUD | Create, read, update, delete assets (35 tests) |
| Assets metadata | Classification, sector and geographic distributions (3 tests) |
| Assets patch | Partial field updates, identifiers included (19 tests) |
| Assets provider | Provider assignment, probe with valid and invalid params, scheduled investment (30 tests) |
| Assets prices | Bulk upsert, query with backward fill, sync idempotency, events in the response, multi-asset sync (33 tests) |
| FX | Currency pair CRUD, conversion, sync, delete (68 tests across `test_fx_api.py` and `test_fx_api_unit.py`) |
| Brokers | CRUD, sharing, multi-user access control |
| Transactions | Import and management |
| Uploads | File upload and media management |
| Settings | Global and user settings |
| Utilities | Country codes, currency utilities |
| AI Export | Runtime catalogue, versioned snapshots, authorization, applicability, typed problems, cross-domain request contracts |

`./dev.py test api --help` lists every action of the category.

## 🧠 AI Export test stack

AI Export spans API, service, probe, frontend unit and live Playwright layers:

```bash
# Catalog, snapshots, authorization, typed API problems
./dev.py test api ai-export

# Backend components, datasets, analyses, sampling, runtime, and composition
./dev.py test services ai-export

# Strict request/response/catalog schemas
./dev.py test schemas ai-export

# Fast unit tests for probe helpers; does not run a real prompt probe
./dev.py test utils ai-export-probe-helpers

# Frontend runtime, renderer, clipboard, memory, and Signal unit tests
./dev.py test front-ai-export unit

# Focused live UI concerns
./dev.py test front-ai-export panel
./dev.py test front-ai-export catalog
./dev.py test front-ai-export memory
./dev.py test front-ai-export contract
./dev.py test front-ai-export acceptance

# Alias for all five Playwright concerns (panel, catalog, memory, contract, acceptance)
./dev.py test front-ai-export cutover

# The whole frontend AI Export gate: unit + Playwright
./dev.py test front-ai-export all

# Ensure every remaining test file is registered
./dev.py test check-orphans

# Accumulate backend AI Export coverage
./dev.py test --cov-clean-backend --coverage services ai-export
./dev.py test --coverage schemas ai-export
./dev.py test --coverage api ai-export
./dev.py test --coverage utils ai-export-probe-helpers
```

## 🚀 Running

```bash
# All API tests
./dev.py test api all

# AI Export API only
./dev.py test api ai-export
```
