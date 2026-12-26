"""The runner's parallel pass: how it cuts the units into groups, and what it does with a group the system killed.

Subject: ``scripts/test_runner/_scheduler.py`` (``group_count``, ``plan``) and ``_executor.py`` (``run_groups``).

Two release coverage runs were lost in one day (25/12/2026) to the same event: the memory was fragmented and the kernel
killed the largest process, one of three pytest processes, each holding a third of the services and 0.9 GB. A run of four hours cannot be
resumed, so the pass now cuts the units into smaller groups, which give their memory back, and runs a killed group once
more. A red group never runs again: that would hide a flaky test.

Every group here is a real process running a few lines of Python instead of pytest. No database, no server.
"""

import sys
from types import SimpleNamespace

import pytest

from scripts.test_runner import _cli, _common, _executor, _scheduler
from scripts.test_runner._inventory import PURE

#: Notes its start, and how many processes were alive with it.
ALIVE = """
import os, sys, time, pathlib
name, folder, junit = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
with open(folder / f"runs.{name}", "a") as runs:
    runs.write("x")
live = folder / f"live.{name}"
live.touch()
(folder / f"seen.{name}").write_text(str(len(list(folder.glob("live.*")))))
"""
GREEN = ALIVE + "time.sleep(0.2); live.unlink(); junit.write_text('<testsuites/>'); print('1 passed')"
RED = ALIVE + "live.unlink(); junit.write_text('<testsuites/>'); print('FAILED unit.py::test_a - no'); print('1 failed'); sys.exit(1)"
KILLED = ALIVE + "live.unlink(); print('half way', flush=True); os.kill(os.getpid(), 9)"
KILLED_ONCE = ALIVE + "live.unlink()\nif len((folder / f'runs.{name}').read_text()) == 1: os.kill(os.getpid(), 9)\njunit.write_text('<testsuites/>'); print('1 passed')"


@pytest.fixture
def groups(monkeypatch, tmp_path):
    """Runs one group per script given: ``groups([GREEN, RED], workers=2)``; ``groups.runs(0)`` counts the starts of the first."""
    monkeypatch.setattr(_executor, "PARTS_DIR", tmp_path / "parts")
    logged = []
    monkeypatch.setattr(_executor, "_write_worker_logs", lambda results: logged.append([r["index"] for r in results]))

    def run(scripts, workers):
        names = [f"unit{i}.py" for i in range(len(scripts))]

        def command(paths, coverage, junit=None):
            name = paths[0].rsplit("/", 1)[1]
            return [sys.executable, "-c", scripts[names.index(name)], name, str(tmp_path), junit]

        monkeypatch.setattr(_executor, "_pytest_cmd", command)
        return _executor.run_groups([[name] for name in names], workers=workers)

    run.logged = logged
    run.runs = lambda i: len((tmp_path / f"runs.unit{i}.py").read_text())
    run.alive_together = lambda: max(int(seen.read_text()) for seen in tmp_path.glob("seen.*"))
    return run


class TestGroups:
    def test_many_groups_never_run_more_than_the_workers_at_a_time(self, groups):
        outcome = groups([GREEN] * 5, workers=2)
        assert outcome["ok"] is True
        assert [r["index"] for r in outcome["results"]] == [0, 1, 2, 3, 4]
        assert [groups.runs(i) for i in range(5)] == [1] * 5
        assert groups.alive_together() <= 2

    def test_a_group_the_system_killed_runs_once_more(self, groups):
        outcome = groups([KILLED_ONCE, GREEN], workers=2)
        assert outcome["ok"] is True
        assert (groups.runs(0), groups.runs(1)) == (2, 1)
        assert [r["kills"] for r in outcome["results"]] == [1, 0]

    def test_killed_twice_it_is_red_and_its_units_are_named(self, groups):
        outcome = groups([KILLED, GREEN], workers=2)
        assert outcome["ok"] is False
        assert groups.runs(0) == 2
        assert outcome["results"][0]["returncode"] in _executor.KILLED
        assert outcome["unreported"] == {"unit0.py"}

    def test_a_red_group_never_runs_again_and_stops_nothing(self, groups):
        outcome = groups([RED, GREEN, GREEN], workers=1)
        assert outcome["ok"] is False
        assert [groups.runs(i) for i in range(3)] == [1, 1, 1]
        # Its junit report names what failed: nothing to add.
        assert outcome["unreported"] == set()

    def test_a_group_is_logged_and_its_reds_are_named_as_soon_as_it_ends(self, groups, capsys):
        groups([RED, GREEN], workers=1)
        assert groups.logged == [[0], [1]]
        printed = capsys.readouterr().out
        assert printed.index("FAILED unit.py::test_a - no") < printed.index("group 1:")


class TestGroupCount:
    @pytest.mark.parametrize(
        ("units", "workers", "expected"),
        [
            (474, 1, 1),  # serial: one group, nothing in parallel
            (474, 3, 12),  # the services: four each
            (130, 3, 6),  # two each, of about twenty units
            (83, 3, 3),  # too few to cut further
            (2, 3, 3),
        ],
    )
    def test_the_groups_follow_the_units_and_the_workers(self, units, workers, expected):
        assert _scheduler.group_count(units, workers) == expected

    def test_the_plan_cuts_a_large_category_into_more_groups_than_workers_and_loses_no_unit(self):
        plan = _scheduler.plan("services", 3)
        assert len(plan["groups"]) == _scheduler.group_count(len(plan["parallel_paths"]), 3) > 3
        assert sorted(path for group in plan["groups"] for path in group) == plan["parallel_paths"]


def test_a_dead_group_fails_its_actions_also_when_another_group_is_red(monkeypatch):
    """The red group has a name to blame, from its junit report. The dead one had none, and its actions stayed green."""
    actions = {("services", "red"): ["red.py"], ("services", "dead"): ["dead.py"], ("services", "green"): ["green.py"]}
    plan = {"errors": [], "groups": [["red.py"], ["dead.py"], ["green.py"]], "parallel_paths": ["red.py", "dead.py", "green.py"], "covered_actions": set(actions), "by_action": actions}
    monkeypatch.setattr(_cli, "_parallel_classes", lambda *a, **k: (PURE,))
    monkeypatch.setattr(_scheduler, "plan", lambda *a, **k: plan)
    monkeypatch.setattr(_executor, "run_groups", lambda *a, **k: {"ok": False, "results": [], "wall": 0.0, "unreported": {"dead.py"}})
    monkeypatch.setattr(_executor, "read_unit_durations", lambda *a, **k: {})
    monkeypatch.setattr(_executor, "read_failed_units", lambda *a, **k: {"red.py"})
    monkeypatch.setattr(_common, "_COVERAGE_PY", False)
    monkeypatch.setattr(_common, "_FAILED_ACTIONS", set())

    ok, covered = _cli._parallel_for_scope(SimpleNamespace(assume_scoped=False), "services", 3, False)

    assert ok is False
    assert covered == set(actions)
    assert _common._FAILED_ACTIONS == {("services", "red"), ("services", "dead")}
