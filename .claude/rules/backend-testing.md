---
paths:
  - "backend/test_scripts/**"
---

# Backend Testing Reference

## Structure

```text
backend/test_scripts/
├── test_api/               # REST endpoints via httpx
│   ├── test_transactions_api.py   # TX CRUD, linked pairs, partner_broker_id
│   ├── test_broker_access_api.py  # Broker access/sharing, role hierarchy
│   ├── test_brokers_api.py        # Broker CRUD
│   ├── test_fx_api.py             # FX pairs
│   ├── test_assets_events.py      # Asset events
│   └── ...
├── test_db/                # Database layer + populate_mock_data.py
├── test_services/          # Business logic
├── test_e2e/               # End-to-end backend flows
├── test_external/          # Provider + network tests
├── test_schemas/           # Pydantic validation
├── test_utilities/         # Utility functions
├── test_server_helper.py   # _TestingServerManager (server-in-thread)
└── test_utils.py           # print_section(), print_success(), unique_id()
```

## Run Commands

> **Scope of a run (developer decisions, 11/11 and 02/12/2026, restated 16/12/2026).** A lane delivers light
> checkpoints: red-then-green on single files (one pytest file without the server, one Vitest file with
> `--maxWorkers=1`) and the light checks, outside any lock, while the 1-minute load is below 50. The coordinator's
> train runs everything wider (categories, API and E2E suites, `front check`, the gates, the gallery) on its own
> integration branch. The heavy lock (`~/.cache/librefolio-test-tmp/heavy.sh`, never a bare `flock`) is for trains,
> plus one server-backed red-then-green file, one spec being debugged (`--workers 1`), mockup photos, or a run the
> coordinator named; Vitest under it `--maxWorkers=4`, E2E and gallery `--workers 3` at most. Docs runs take their own
> lock through `~/.cache/librefolio-test-tmp/docs.sh`. Full rule: agent `coordinated-workstream`, «Your checkpoint is
> light».


```bash
./dev.py test api all              # REST endpoint tests
./dev.py test db all               # Database tests
./dev.py test services all         # Service layer
./dev.py test external all         # Provider tests (needs network)
./dev.py test e2e all              # Backend end-to-end
./dev.py test all-backend          # All backend categories
./dev.py test --coverage api all   # With coverage tracking
```

**Global flags come BEFORE the category**: `./dev.py test -q --coverage services all`.
Extra positional args after `<category> <action>` are consumed as a pytest `-k` filter.

### Parallel worktree lanes

Each concurrent worktree runs with its own port **and** data root
(`./dev.py test --test-port 6151 --data-dir /tmp/librefolio-<lane> api all`); the rules are in skill `devpy-server`,
«Independent worktree runtimes». Inside one lane the database and backend are still shared: all normal isolation rules
remain mandatory. Never point `--data-dir` at production data.

## ⚠️ Coverage: partial runs report falsely LOW

A coverage number from a subset of categories reads far lower than the real one (the unit categories alone read
75.65 % against 90.48 %). The number to quote comes from `./dev.py test --quotable all` alone, with the categories
declared next to it. Rationale, the summary file and the wiring of spawn children: skill `testing-backend`, «Coverage».

## Resume Interrupted Runs

When a test fails mid-suite, fix the issue and resume from where it stopped:

```bash
./dev.py test --resume all-backend       # Skip already-passed, restart from failure
./dev.py test --resume api all           # Same for a single category's "all"

./dev.py test --run-status               # Show current cache (what passed, where stopped)
./dev.py test --fresh-run all-backend    # Clear cache + run from scratch
./dev.py test --fresh-run                # Just clear cache (no run)
```

**How it works**:
- Cache: `scripts/test_runner/.run_cache.json` (gitignored)
- Each suite tracks passed test names; on `--resume` skips them
- When entire suite passes: cache auto-clears (cycle complete)
- `--fresh-run`: explicitly clears all cached state

See skill `testing-backend` for full details on patterns, fixtures, coverage, and provider filtering.

## API Test Pattern

```python
import httpx, pytest
from backend.app.config import get_settings
from backend.test_scripts.test_server_helper import _TestingServerManager
from backend.test_scripts.test_utils import print_section, print_success, unique_id

settings = get_settings()
API_BASE = f"http://localhost:{settings.TEST_PORT}/api/v1"
TIMEOUT = 30

@pytest.fixture(scope="module")
def test_server():
    with _TestingServerManager() as server_manager:
        if not server_manager.start_server():
            pytest.fail("Failed to start test server")
        yield server_manager

@pytest.mark.asyncio
class TestFeatureX:
    async def test_something(self, test_server):
        async with httpx.AsyncClient() as client:
            # create_user_and_login(client) → then test
            ...
```

## Conventions

- **Naming**: `test_*.py` files, `test_*` functions, `Test*` classes
- **Isolation**: each test creates its own temporary user (`unique_id`)
- **No side effects**: tests must not depend on execution order
- **Formatted output**: use `print_section()`, `print_success()` from `test_utils.py`
- **Timeout**: `TIMEOUT = 30` for API calls

## ⛔ The rules — normative

Every backend test runs against **one shared database** and **one shared backend
within its lane**, concurrently with its neighbours. A test that assumes it is
alone is not "simpler": it is broken, and serialisation was only hiding it.

### 1. Never identify data by position

`[0]`, `[-1]`, "the first page", a fixed index into a list. Another test creates a
row, the order shifts, and the assertion fails somewhere unrelated to its cause.

```python
# ✘ passes only while nothing else writes
resp = await client.get(f"{API_BASE}/assets", headers=h)
asset = resp.json()["items"][0]
assert asset["display_name"] == name

# ✔ write-safe by construction: identified by what this test created
name = f"MyTest {unique_id()}"
created = (await client.post(f"{API_BASE}/assets", json={"display_name": name}, headers=h)).json()
asset = next(a for a in resp.json()["items"] if a["id"] == created["id"])
```

If the endpoint pages, **walk the pages** until the id is found, and fail with
"not found in N pages". Do not assert on page 1 and hope.

### 2. Never assert a count you did not create

```python
# ✘ a neighbour adding one asset breaks this
assert len(resp.json()["items"]) == 3

# ✔ says what it means: my three are there
ids = {a["id"] for a in resp.json()["items"]}
assert {a1, a2, a3} <= ids
```

`len(x) == N` is legitimate only when the count **is** the thing under test — a
paginated `page_size`, a bulk operation's result cardinality — and then it is
asserted on a collection the test owns entirely.

### 3. Never wait on the clock

`time.sleep()` is not a synchronisation primitive. Poll the condition that
actually matters, with a deadline:

```python
# ✘
await asyncio.sleep(2)
resp = await client.get(f"{API_BASE}/jobs/{job_id}", headers=h)
assert resp.json()["status"] == "done"

# ✔
deadline = time.monotonic() + 30
while time.monotonic() < deadline:
    resp = await client.get(f"{API_BASE}/jobs/{job_id}", headers=h)
    if resp.json()["status"] != "pending":
        break
    await asyncio.sleep(0.1)
assert resp.json()["status"] == "done"
```

### 4. Tests do not start servers

The backend is an **environment resource**, started once by the runner. A module
that starts its own uvicorn takes the port from everyone else and makes the
category serial by construction. `_TestingServerManager` attaches to the shared
backend when `LIBREFOLIO_TEST_SHARED_SERVER` is set — do not bypass it.

### 5. Needing an exclusive resource requires a written reason

A unit that cannot share the database stays `WRITE_GLOBAL`, but the catalogue
requires one line saying **what** it mutates that cannot be scoped. "It's easier"
is not a reason; "it rewrites `global_settings`, a single row shared by every
user" is.

Declare it where it is true — on the unit, or as `default_isolation=` on the
category when it holds for the whole category:

```python
add_test(
    "auth", ...,
    exclusive_because="rewrites global_settings.registration_mode; while it is not "
                      "open every concurrent user creation fails",
)
```

`exclusive_because` **is** the `WRITE_GLOBAL` declaration, not a comment beside a
flag — a category default cannot silently promote a unit somebody explained must
not be promoted.

### 6. Never reach a third party over the network

A test that calls the real ECB is not testing the ECB — it is testing today's
weather. It fails when the provider is slow, and it makes the whole category
exclusive to protect a timeout. Use the mock providers that already exist
(`MOCKFX`, `MOCKFX_FAIL`, and their asset-source equivalents): they return fixed
values, which lets the assertion be **exact** instead of "some number arrived".

### 7. Close every aiosqlite connection you open

Every backend test runs under the shared conftest's aiosqlite leak guard
(`_aiosqlite_leak_guard`): a test that leaves open an aiosqlite connection it
created gets an ERROR at its own teardown, with the connection's creation stack.
Close the session and dispose the engine (`async with`, or a fixture with
`finally: await engine.dispose()`). An exception goes in
`AIOSQLITE_LEAK_EXCEPTIONS` (`backend/test_scripts/test_aiosqlite_guard.py`) with
a one-line reason; its self-tests are `utils gate-aiosqlite-leak`.

> When a test fails and the cause is not obvious, use the **`test-triage`**
> skill: it gives the ordered hypotheses, starting with *"was it the shape of the
> response?"* — which in this codebase is the most common cause and the easiest to
> misdiagnose as flakiness. **`flaky` is not a verdict.**

## Key Tests by Feature Area

| Feature | Test File | Key Tests |
|---------|-----------|-----------|
| Transaction CRUD | `test_transactions_api.py` | `test_post_transactions_*`, `test_patch_*`, `test_delete_*` |
| Linked pairs | `test_transactions_api.py` | `test_delete_linked_without_pair`, `test_get_transactions_partner_broker_id` |
| Broker access | `test_broker_access_api.py` | Role hierarchy, multi-user isolation |
| Transaction types | `test_transactions_api.py` | `test_get_transaction_types` |

## Test Runner Architecture (`scripts/test_runner/`)

`./dev.py test` runs a modular runner, `scripts/test_runner/`, described module by module in the developer guide
(`mkdocs_src/docs/developer/test-walkthrough/runner_architecture/`). Its catalogue is the single source of truth: what
is not registered does not run. Where a test goes and how it is registered: agent `test-author`, «Where a test goes»;
then `./dev.py test check-orphans`.
