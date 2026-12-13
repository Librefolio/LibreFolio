"""The type check of a frontend build leaves the tests out, unless the build is a debug one or runs in CI (SC-1, 01/12/2026).

svelte-check on the whole frontend peaks at about 5.2 GB, and about a quarter of that is the tests: without them the app's code
alone peaks at about 4.0 GB, 26 s sooner (measures: journal 86, `notes/svelte-check-memoria.md`). So a plain
`./dev.py front build` checks the app's code only (`frontend/tsconfig.app.json`), while `--debug` (the test runner's and the
gallery's builds), CI and `./dev.py front check` keep the whole project (`frontend/tsconfig.json`). One function of dev.py
decides, and the list of what is a test lives in `tsconfig.app.json` alone.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
FRONTEND = PROJECT_ROOT / "frontend"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

CI_VARIABLES = ("CI", "GITHUB_ACTIONS")


def _load_dev() -> object:
    spec = importlib.util.spec_from_file_location("dev_cli_for_typecheck", PROJECT_ROOT / "dev.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _read_tsconfig(name: str) -> dict:
    """A tsconfig as TypeScript reads it: whole-line `//` comments allowed (tsconfig.json has them)."""
    text = (FRONTEND / name).read_text(encoding="utf-8")
    return json.loads("\n".join(line for line in text.splitlines() if not re.match(r"\s*//", line)))


@pytest.fixture
def outside_ci(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in CI_VARIABLES:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def svelte_check_calls(monkeypatch: pytest.MonkeyPatch) -> tuple[object, list[list]]:
    """dev.py with every step of the build stood in for; the commands it would run are recorded."""
    dev = _load_dev()
    calls: list[list] = []

    def fake_live(cmd: list, cwd=None, env=None) -> int:
        calls.append(cmd)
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
    return dev, calls


def _tsconfig_of_svelte_check(dev: object, calls: list[list], debug: bool) -> str:
    class Args:
        pass

    Args.debug = debug
    assert dev.cmd_fe_build(Args()) == 0
    checks = [cmd for cmd in calls if "svelte-check" in cmd]
    assert len(checks) == 1, calls
    return checks[0][checks[0].index("--tsconfig") + 1]


def test_a_plain_build_checks_the_app_code_only(outside_ci: None, svelte_check_calls: tuple[object, list[list]]) -> None:
    dev, calls = svelte_check_calls
    assert _tsconfig_of_svelte_check(dev, calls, debug=False) == "./tsconfig.app.json"


def test_a_debug_build_checks_the_whole_project(outside_ci: None, svelte_check_calls: tuple[object, list[list]]) -> None:
    dev, calls = svelte_check_calls
    assert _tsconfig_of_svelte_check(dev, calls, debug=True) == "./tsconfig.json"


@pytest.mark.parametrize("variable", CI_VARIABLES)
def test_a_build_in_ci_checks_the_whole_project(variable: str, outside_ci: None, monkeypatch: pytest.MonkeyPatch, svelte_check_calls: tuple[object, list[list]]) -> None:
    monkeypatch.setenv(variable, "true")
    dev, calls = svelte_check_calls
    assert _tsconfig_of_svelte_check(dev, calls, debug=False) == "./tsconfig.json"


@pytest.mark.parametrize("value", ["", "false", "0"])
def test_a_ci_variable_set_to_no_is_not_ci(value: str, outside_ci: None, monkeypatch: pytest.MonkeyPatch, svelte_check_calls: tuple[object, list[list]]) -> None:
    monkeypatch.setenv("CI", value)
    dev, calls = svelte_check_calls
    assert _tsconfig_of_svelte_check(dev, calls, debug=False) == "./tsconfig.app.json"


def test_front_check_keeps_the_whole_project() -> None:
    scripts = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))["scripts"]
    assert "--tsconfig ./tsconfig.json" in scripts["check"], scripts["check"]


def test_the_app_config_is_the_project_less_the_tests() -> None:
    app = _read_tsconfig("tsconfig.app.json")
    project = _read_tsconfig("tsconfig.json")
    assert app["extends"] == "./tsconfig.json"
    assert set(app) == {"extends", "exclude"}, "the app's check differs from the project's by what it leaves out, nothing else"
    # `exclude` replaces the parent's: what tsconfig.json leaves out must be left out here too.
    assert set(project["exclude"]) <= set(app["exclude"]), set(project["exclude"]) - set(app["exclude"])
    # Vitest's own pattern for a test (frontend/vitest.config.ts) is among the files left out.
    assert "src/**/*.test.ts" in app["exclude"]
    for pattern in set(app["exclude"]) - set(project["exclude"]):
        assert pattern.startswith("src/") and re.search(r"test|fixture", pattern), f"{pattern} is not a test file pattern"
