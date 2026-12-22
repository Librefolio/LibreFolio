"""`./dev.py front build --demo` builds the static demo and leaves the normal build alone (project 32, lot SD-2).

The demo's switch is the environment variable ``LF_DEMO``, read by ``frontend/vite.config.ts`` and
``frontend/svelte.config.js``. dev.py says it on every build, so one left in the shell cannot turn a normal build into a
demo. A demo build writes ``frontend/build-demo/`` and none of the marks that describe ``frontend/build/``.

dev.py is loaded in-process with its steps stood in for: no build, no Node, no network.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def dev(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """dev.py's module, the environment of each npm job it would run and the marks it would write on ``frontend/build/``."""
    spec = importlib.util.spec_from_file_location("dev_cli_for_demo_build", PROJECT_ROOT / "dev.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    npm_jobs: list[tuple[str, dict]] = []
    marks: list[str] = []

    def run_command_live(cmd: list, cwd=None, env=None) -> int:
        if cmd[0] == "npm":
            npm_jobs.append((cmd[-1], env or {}))
        return 0

    monkeypatch.setattr(module, "run_command_live", run_command_live)
    for step in ("require_frontend_dependencies", "update_js_cache", "cmd_api_sync", "generate_favicon", "stamp_service_worker", "tool_contract_fingerprint"):
        monkeypatch.setattr(module, step, lambda *_args, **_kwargs: 0)
    monkeypatch.setattr(module.i18n_catalog, "build", lambda *_args, **_kwargs: 0)
    for mark in ("_write_frontend_build_mode_marker", "record_tool_contract_inputs"):
        monkeypatch.setattr(module, mark, lambda *_args, _mark=mark, **_kwargs: marks.append(_mark))
    return SimpleNamespace(module=module, npm_jobs=npm_jobs, marks=marks)


def test_the_demo_build_turns_the_switch_on_and_marks_nothing(dev: SimpleNamespace) -> None:
    assert dev.module.cmd_fe_build(SimpleNamespace(debug=False, demo=True)) == 0
    assert [(job, env.get("LF_DEMO")) for job, env in dev.npm_jobs] == [("build", "1")]
    assert dev.marks == []


@pytest.mark.parametrize(("args", "job"), [({"debug": False}, "build"), ({"debug": False, "demo": False}, "build"), ({"debug": True, "demo": False}, "build:debug")])
def test_any_other_build_turns_it_off_even_when_the_shell_has_it_on(dev: SimpleNamespace, monkeypatch: pytest.MonkeyPatch, args: dict, job: str) -> None:
    monkeypatch.setenv("LF_DEMO", "1")
    assert dev.module.cmd_fe_build(SimpleNamespace(**args)) == 0
    assert [(name, env.get("LF_DEMO")) for name, env in dev.npm_jobs] == [(job, "0")]
    assert sorted(dev.marks) == ["_write_frontend_build_mode_marker", "record_tool_contract_inputs"]


def test_the_folder_of_the_demo_is_its_own_and_not_tracked() -> None:
    config = (PROJECT_ROOT / "frontend" / "svelte.config.js").read_text()
    assert re.search(r"demo \? 'build-demo' : 'build'", config)
    assert "frontend/build-demo/" in (PROJECT_ROOT / ".gitignore").read_text().splitlines()
    assert "frontend/build-demo/" in (PROJECT_ROOT / ".dockerignore").read_text().splitlines()
