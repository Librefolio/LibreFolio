"""What a Tool worker loads before it can answer (lot PN-AVVIO of release 1.5).

Every Tool request runs in a new process, so whatever the process loads and builds before the calculation is paid again
each time. Two things it does not need:

* the database: the planner calculates on the request alone, yet one import (``financial_math/fx_rates.py`` reading a
  rounding function from ``db/precision.py``) brought in SQLAlchemy, SQLModel and every model;
* the other Tools: the worker runs one, yet it built the schema and the fingerprint of all of them.

Contract: the worker reads its Tool through ``ToolPluginRegistry.load_definition(code)``, which builds that one and
publishes no snapshot, and no database module is loaded by the end of the job. The definition is the one the server
publishes, byte for byte, or the job would end ``version_mismatch``.

Each job runs in a fresh interpreter, through the worker's own ``_execute``, on the shipped registry: in this process
the sibling tests have loaded and published everything already. The identity a job carries comes from the snapshot of
another process, as the server's does. The probes only report; what is right is said here, one test per property.
Nothing is measured in time: the deadlines below only stop a stuck run. No server, no database, no network.
"""

from __future__ import annotations

import functools
import json
import os
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pytest

from backend.app.schemas.pac_allocator.preview import PAC_TOOL_INPUT_ADAPTER, REBALANCER_TOOL_INPUT_ADAPTER
from backend.test_scripts.test_schemas.test_pac_planner_schemas import _pac_request
from backend.test_scripts.test_services import _reb_small_requests as reb

JsonObject = dict[str, Any]
REPO_ROOT = Path(__file__).resolve().parents[3]

#: A stuck probe ends here; no assertion reads it.
_STUCK_AFTER_S = 300

#: The database libraries, and the app's own database package.
DATABASE_PACKAGES = ("sqlalchemy", "sqlmodel", "aiosqlite", "backend.app.db")

#: A small valid request of each shipped Tool, and the model that accepts it.
_SMALL_REQUESTS = {
    "pac_allocator": (_pac_request, PAC_TOOL_INPUT_ADAPTER),
    "portfolio_rebalancer": (reb.t4, REBALANCER_TOOL_INPUT_ADAPTER),
}
_OPERATIONS = ("preview", "plan")

_SNAPSHOT_PROBE = """
import json
from backend.app.services.tools.registry import ToolPluginRegistry

definitions = ToolPluginRegistry.get_snapshot().definitions
print(json.dumps({code: definition.descriptor.model_dump(mode="json") for code, definition in definitions.items()}))
"""

_JOB_PROBE = """
import json
import sys
import time
from types import SimpleNamespace

from backend.app.services.tools import registry, worker

fields = json.load(sys.stdin)
built = []
build = registry.build_tool_definition


def recorded_build(plugin_class, service):
    built.append(service.tool_code)
    return build(plugin_class, service)


registry.build_tool_definition = recorded_build
now = time.monotonic()
job = worker.ToolWorkerJob(**{**fields, "parameters": fields["parameters"].encode()}, soft_deadline=now + 200, hard_deadline=now + 220)
frame = worker._execute(job, SimpleNamespace(is_set=lambda: False), registry.ToolPluginRegistry)
published = registry.ToolPluginRegistry._snapshot is not None
print(json.dumps({"frame": frame, "built": built, "published": published, "modules": list(sys.modules)}))
"""

_LOAD_THEN_PUBLISH_PROBE = """
import json
import sys
from backend.app.services.tools.registry import ToolPluginRegistry

loaded = {}
for code in json.load(sys.stdin):
    definition = ToolPluginRegistry.load_definition(code)
    loaded[code] = None if definition is None else definition.descriptor.model_dump_json()
published_early = ToolPluginRegistry._snapshot is not None
snapshot = ToolPluginRegistry.get_snapshot()
published = {code: definition.descriptor.model_dump_json() for code, definition in snapshot.definitions.items()}
print(json.dumps({"loaded": loaded, "published_early": published_early, "published": published, "failures": len(snapshot.failures)}))
"""

_DATABASE_PROBE = """
import json
import sys
import backend.app.db.precision

print(json.dumps(list(sys.modules)))
"""


def _database_modules(modules: Iterable[str]) -> list[str]:
    """The database modules among ``modules``, in their order: that of their import, when they are ``sys.modules``."""
    return [module for module in modules if any(module == package or module.startswith(package + ".") for package in DATABASE_PACKAGES)]


def _run_probe(source: str, sent: object = None) -> Any:
    """The JSON the probe prints last, from a fresh interpreter on this checkout."""
    completed = subprocess.run(
        [sys.executable, "-c", source],
        cwd=REPO_ROOT,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT)},
        input=json.dumps(sent),
        capture_output=True,
        text=True,
        timeout=_STUCK_AFTER_S,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr[-2_000:]
    return json.loads(completed.stdout.splitlines()[-1])


@functools.cache
def _shipped() -> dict[str, JsonObject]:
    """The descriptor of every Tool the app ships, by code: what the server publishes, read in a process of its own."""
    shipped = _run_probe(_SNAPSHOT_PROBE)
    assert set(_SMALL_REQUESTS) <= set(shipped), "barrier: the two planner Tools are published"
    return shipped


def _parameters(tool_code: str, operation: str) -> str:
    if tool_code not in _SMALL_REQUESTS:
        pytest.fail(f"the shipped Tool {tool_code} has no small request here: add one to _SMALL_REQUESTS, or its worker's start is not checked")
    build_request, adapter = _SMALL_REQUESTS[tool_code]
    parameters = json.dumps({**build_request(), "operation": operation})
    adapter.validate_json(parameters)
    return parameters


@functools.cache
def _jobs() -> dict[str, JsonObject]:
    """«tool operation» → what its job left behind: every shipped Tool, a preview and a plan, each in a worker of its own."""
    reports: dict[str, JsonObject] = {}
    for tool_code, descriptor in _shipped().items():
        for operation in _OPERATIONS:
            fields = {
                "execution_id": f"{tool_code}-{operation}",
                **{name: descriptor[name] for name in ("tool_code", "contract_version", "implementation_version", "schema_fingerprint")},
                "parameters": _parameters(tool_code, operation),
                "max_parameter_bytes": 1_048_576,
                "max_result_bytes": 1_048_576,
                "max_json_depth": 64,
                "engine_timeout_ms": 60_000,
            }
            reports[f"{tool_code} {operation}"] = {"tool_code": tool_code, "operation": operation, **_run_probe(_JOB_PROBE, fields)}
    return reports


def test_the_database_matcher_sees_the_database_and_nothing_else() -> None:
    """The barrier of the absence below: a process that loads the database is recognised, package by package."""
    assert _database_modules(["json", "sqlalchemy", "sqlalchemy.orm", "sqlmodel.main", "aiosqlite", "backend.app.db", "backend.app.db.models.enums"]) == ["sqlalchemy", "sqlalchemy.orm", "sqlmodel.main", "aiosqlite", "backend.app.db", "backend.app.db.models.enums"]
    assert _database_modules(["sqlite3", "sqlalchemy_utils", "backend.app", "backend.app.db_tools", "backend.app.services.tools.worker"]) == []

    found = _database_modules(_run_probe(_DATABASE_PROBE))

    assert {"sqlalchemy", "sqlmodel", "backend.app.db", "backend.app.db.precision"} <= set(found)


def test_every_shipped_tool_answers_from_a_fresh_worker() -> None:
    """The definition the worker builds alone is the server's (a differing fingerprint would answer ``version_mismatch``), and
    the calculation runs to its end: a refusal on the way would load less and prove nothing below."""
    problems = []
    for name, job in _jobs().items():
        frame = job["frame"]
        if frame["status"] != "success":
            problems.append(f"{name}: {frame['error']}")
            continue
        result = frame["result"]
        if job["operation"] == "preview":
            reached = result["result_state"] == "preview_ready"
        else:
            reached = result["result_state"] in ("ready_incumbent", "ready_no_op") and result["proof"]["kind"] == "optimal_proven" and "pyscipopt" in job["modules"]
        if not reached:
            problems.append(f"{name}: ended {result['result_state']}")
    assert not problems, "\n".join(problems)


def test_a_worker_loads_no_database_module() -> None:
    """Red before PN-AVVIO: ``financial_math/fx_rates.py`` imported ``db/precision.py``, and with it the whole database."""
    problems = []
    for name, job in _jobs().items():
        assert "backend.app.services.pac_allocator.preview" in job["modules"], f"barrier: {name} loaded the planner"
        found = _database_modules(job["modules"])
        if found:
            problems.append(f"{name}: {len(found)} database modules, the first loaded {', '.join(found[:5])}")
    assert not problems, "a Tool worker calculates on its request alone and must not load the database:\n" + "\n".join(problems)


def test_a_worker_builds_its_own_tool_once_and_no_other() -> None:
    """Red before PN-AVVIO: the worker published the snapshot, which builds every Tool."""
    problems = [f"{name}: built {job['built']}" for name, job in _jobs().items() if job["built"] != [job["tool_code"]]]
    assert not problems, "a Tool worker must build the schema and the fingerprint of the Tool it runs, once:\n" + "\n".join(problems)


def test_a_worker_publishes_no_snapshot() -> None:
    published = [name for name, job in _jobs().items() if job["published"]]
    assert not published, f"these workers published the snapshot of every Tool: {published}"


def test_a_tool_loaded_alone_is_the_one_the_snapshot_publishes() -> None:
    """In one process, each Tool alone first and the snapshot after: every Tool is in it, its descriptor byte for byte the same."""
    codes = list(_shipped())

    report = _run_probe(_LOAD_THEN_PUBLISH_PROBE, codes)

    assert not report["published_early"], "load_definition published a snapshot"
    assert set(report["published"]) == set(codes) and report["failures"] == 0
    differing = [code for code in codes if report["loaded"][code] != report["published"][code]]
    assert not differing, f"loaded alone, these Tools are not the published ones: {differing}"
