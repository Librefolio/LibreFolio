"""The frontend jobs of dev.py get Node's heap raised (01/12/2026).

svelte-check on the whole project no longer fits Node's default heap (about 4 GB): `dev.py server --rebuild` died
with «Ineffective mark-compacts near heap limit». dev.py's build and check, and the test runner, take one limit from
`scripts.cli_base.NODE_HEAP_MB`; a limit the caller already wrote in NODE_OPTIONS wins.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts import cli_base  # noqa: E402


@pytest.fixture
def no_node_options(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NODE_OPTIONS", raising=False)


def test_the_heap_is_raised_when_nothing_sets_it(no_node_options: None) -> None:
    assert cli_base.node_heap_env() == {"NODE_OPTIONS": f"--max-old-space-size={cli_base.NODE_HEAP_MB}"}


def test_other_node_options_are_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NODE_OPTIONS", "--trace-warnings")
    assert cli_base.node_heap_env() == {"NODE_OPTIONS": f"--trace-warnings --max-old-space-size={cli_base.NODE_HEAP_MB}"}


def test_a_limit_the_caller_chose_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NODE_OPTIONS", "--max-old-space-size=6144")
    assert cli_base.node_heap_env() == {}
    assert cli_base.node_heap_env({"OTHER": "1"}) == {"OTHER": "1"}


def test_the_limit_is_bigger_than_nodes_default() -> None:
    # Node's default old space on a 64-bit machine is about 4 GB: anything at or below it changes nothing.
    assert cli_base.NODE_HEAP_MB > 4096


def _load_dev() -> object:
    spec = importlib.util.spec_from_file_location("dev_cli_for_heap", PROJECT_ROOT / "dev.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_svelte_check_and_the_builds_get_the_heap(no_node_options: None, monkeypatch: pytest.MonkeyPatch) -> None:
    dev = _load_dev()
    calls: list[tuple[list, dict | None]] = []

    def fake_live(cmd: list, cwd=None, env=None) -> int:
        calls.append((cmd, env))
        return 0

    monkeypatch.setattr(dev, "run_command_live", fake_live)
    monkeypatch.setattr(dev, "require_frontend_dependencies", lambda *a, **k: 0)
    monkeypatch.setattr(dev, "update_js_cache", lambda *a, **k: 0)
    monkeypatch.setattr(dev, "tool_contract_fingerprint", lambda *a, **k: None)
    monkeypatch.setattr(dev, "cmd_api_sync", lambda *a, **k: 0)
    monkeypatch.setattr(dev.i18n_catalog, "build", lambda *a, **k: 0)
    monkeypatch.setattr(dev, "generate_favicon", lambda *a, **k: None)
    monkeypatch.setattr(dev, "stamp_service_worker", lambda *a, **k: None)
    monkeypatch.setattr(dev, "_write_frontend_build_mode_marker", lambda *a, **k: None)
    monkeypatch.setattr(dev, "record_tool_contract_inputs", lambda *a, **k: None)

    class Args:
        debug = False

    assert dev.cmd_fe_build(Args()) == 0
    assert dev.cmd_fe_check(Args()) == 0

    expected = f"--max-old-space-size={cli_base.NODE_HEAP_MB}"
    node_jobs = [(cmd, env) for cmd, env in calls if cmd[:2] in (["npx", "svelte-check"], ["npm", "run"])]
    assert [cmd[-1] if cmd[0] == "npm" else cmd[1] for cmd, _ in node_jobs] == ["svelte-check", "build", "check", "check:e2e"]
    for cmd, env in node_jobs:
        assert env is not None and expected in env.get("NODE_OPTIONS", ""), cmd
