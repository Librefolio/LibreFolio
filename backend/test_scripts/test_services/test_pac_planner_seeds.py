"""Lot SEEDS of project 67 (specification §16.11, §16.16; the consultant's definitions of 17/11): the Rebalancer's seeded
runs.

* ``seed_runs.run_seeds`` runs one task per seed, in processes (forked) or in the caller's process. A run that fails,
  dies or overruns is a run with no result.
* ``proof.merge_seeded_runs`` reads what the runs found, as a table: the lowest plan, «proven» only when two closed runs
  are equal to it, a prudent plan before a wide one, «impossible» only when two runs say so. It may only downgrade.
* ``planner.plan_exact_scenario`` with ``seeds`` plans three times in processes and publishes the chosen run, its seed on
  record. The other planner tests run once (``conftest.single_planner_run``).
"""

from __future__ import annotations

import dataclasses
import json
import multiprocessing
import os
import signal
import time
from contextlib import nullcontext
from dataclasses import dataclass
from fractions import Fraction

import psutil
import pytest

from backend.app.config import planner as planner_config
from backend.app.config.planner import planner_fixed_seeds  # the real reader: the autouse fixture replaces the module's
from backend.app.schemas.pac_allocator.exact import money_fraction
from backend.app.services.pac_allocator import planner, seed_runs
from backend.app.services.pac_allocator.proof import PROOF_NOT_CONFIRMED_REASON, SeededRunVote, merge_seeded_runs, seeded_margin, seeded_runs_agree
from backend.app.services.tool_plugins.pac_allocator import plugin as pac_plugin
from backend.app.services.tools.base import ToolEngineWindow, ToolExecutionContext, ToolExecutionError
from backend.test_scripts.test_services import _reb_small_cases as cases

# ---------------------------------------------------------------------------- the runs


@pytest.fixture(autouse=True)
def three_usable_cpus(monkeypatch):
    """The runs side by side, whatever machine runs the tests: the tests of SEEDS-c's scheduling set 1 or 2 themselves."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 3)


def _echo(seed: int, progress, budget=None) -> int:
    if progress is not None:
        progress("search", step=1, total=2)
        progress("search", step=2, total=2)
    return seed * 10


def test_fresh_seeds_are_distinct_and_new_at_every_call() -> None:
    first, second = seed_runs.fresh_seeds(), seed_runs.fresh_seeds()
    assert len(first) == len(set(first)) == seed_runs.RUN_COUNT == 3
    assert first != second, "three fresh random seeds per request (the developer's decision of 17/11)"
    assert all(0 <= seed < 2**31 - 1 for seed in (*first, *second))


@pytest.mark.parametrize("mode", ["in_process", "processes"])
def test_each_seed_runs_the_task_and_comes_back_in_order(mode: str) -> None:
    runs = seed_runs.run_seeds(_echo, seeds=(7, 3, 11), time_budget_seconds=5, mode=mode)
    assert [(run.seed, run.result, run.failure) for run in runs] == [(7, 70, None), (3, 30, None), (11, 110, None)]


def test_processes_report_each_search_stage_once() -> None:
    """The search advances as with one run: the furthest stage any run has started, each once."""
    heard: list[tuple] = []
    seed_runs.run_seeds(_echo, seeds=(1, 2, 3), time_budget_seconds=5, progress=lambda phase, step=None, total=None: heard.append((phase, step, total)))
    assert heard == [("search", 1, 2), ("search", 2, 2)]


def test_a_run_that_raises_or_dies_is_a_run_with_no_result() -> None:
    def unreliable(seed: int, progress, budget=None) -> int:
        if seed == 2:
            raise RuntimeError("a run that fails")
        if seed == 3:
            os._exit(1)
        return seed

    runs = seed_runs.run_seeds(unreliable, seeds=(1, 2, 3), time_budget_seconds=5)
    assert [(run.seed, run.result, run.failure) for run in runs] == [(1, 1, None), (2, None, "RuntimeError"), (3, None, "RunProcessEnded")]


# A figure out of every source line of this file and of ``seed_runs.py``: found in the log, it can only be the message.
_PRIVATE_FIGURE = "8642.13"


def _refuses_an_amount(seed: int, progress, budget=None) -> int:
    raise ValueError(f"PRIVATE-{_PRIVATE_FIGURE}: a run refused an amount")


@pytest.mark.parametrize("path", ["here", "child"])
def test_a_failed_run_is_logged_by_class_and_code_site_never_its_message(path: str) -> None:
    """R1-B2 of project 67 (the LOGS rule, the coordinator's ruling of 20/11): a run that fails is logged by its class and
    where it was raised (``code_site``), never with ``exc_info``: a rendered traceback ends with the message, which can carry
    the user's amounts. Both places that log it: a run in the caller's process (``_run_here``) and a run in its own
    process (``_child``, called here in this process, so that its line is captured)."""
    from structlog.testing import capture_logs  # noqa: PLC0415 — beside its only use

    with capture_logs() as lines:
        if path == "here":
            run = seed_runs._run_here(_refuses_an_amount, 7, None, None, 5.0)
            assert (run.result, run.failure) == (None, "ValueError")
        else:
            receiver, sender = multiprocessing.Pipe(duplex=False)
            seed_runs._child(_refuses_an_amount, 7, sender, 5.0)
            assert receiver.recv()[:2] == ("failure", "ValueError")
            receiver.close()

    (line,) = [line for line in lines if line["event"] == "Planner run failed"]
    assert (line["seed"], line["error_type"]) == (7, "ValueError"), line
    assert "exc_info" not in line and "exception" not in line, f"a traceback would render the message: {line}"
    assert line["where"].endswith(":_refuses_an_amount"), line
    assert _PRIVATE_FIGURE not in repr(line), f"the message reached the log: {line}"


def test_a_run_past_the_deadline_is_stopped_and_has_no_result(monkeypatch) -> None:
    """No wait is unbounded: past the budget and the grace, a run still out is stopped."""
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 0.5)

    def slow(seed: int, progress, budget=None) -> int:
        if seed == 2:
            time.sleep(60)
        return seed

    started = time.monotonic()
    runs = seed_runs.run_seeds(slow, seeds=(1, 2), time_budget_seconds=0.5)
    assert time.monotonic() - started < 10
    assert [(run.seed, run.result, run.failure) for run in runs] == [(1, 1, None), (2, None, "RunPastDeadline")]


def test_a_cancellation_while_runs_are_out_stops_them_all_and_reaches_the_caller() -> None:
    """The caller's checkpoint raises between waits (a cancellation, the request's own deadline): the exception is the
    caller's, and no run survives it."""

    class Cancelled(Exception):
        pass

    calls = 0

    def cancel_on_the_third_wait() -> None:
        nonlocal calls
        calls += 1
        if calls >= 3:
            raise Cancelled

    def endless(seed: int, progress, budget=None) -> int:
        time.sleep(60)
        return seed

    started = time.monotonic()
    with pytest.raises(Cancelled):
        seed_runs.run_seeds(endless, seeds=(1, 2, 3), time_budget_seconds=60, checkpoint=cancel_on_the_third_wait)
    assert time.monotonic() - started < 10
    assert [process.name for process in multiprocessing.active_children() if process.name.startswith("planner-seed-")] == []


def _niceness(seed: int, progress, budget=None) -> int:
    return os.nice(0)


@pytest.mark.skipif(not hasattr(os, "nice"), reason="no priority to read")
def test_the_three_runs_run_at_the_caller_s_priority() -> None:
    """The three runs are equally important (the developer's decision of 17/11): none lowers its priority, whether they
    run side by side or in turn. SEEDS-b's lower priority for the second and third is gone with SEEDS-c's CPU count."""
    base = os.nice(0)
    assert [run.result for run in seed_runs.run_seeds(_niceness, seeds=(5, 6, 7), time_budget_seconds=5)] == [base, base, base]


def test_once_the_first_run_has_answered_the_others_are_stopped_soon_after_the_limit(monkeypatch) -> None:
    """The others are not waited for through the whole grace: once the first has a result, they have the limit and a short
    settle, then they are stopped and count as runs with no result."""
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 30.0)

    def second_never_ends(seed: int, progress, budget=None) -> int:
        if seed == 2:
            time.sleep(60)
        return seed

    started = time.monotonic()
    runs = seed_runs.run_seeds(second_never_ends, seeds=(1, 2), time_budget_seconds=0.5)
    assert time.monotonic() - started < 0.5 + seed_runs._SETTLE_SECONDS + 2.0
    assert [(run.seed, run.result, run.failure) for run in runs] == [(1, 1, None), (2, None, "RunPastDeadline")]


def test_a_run_answering_just_past_the_limit_still_votes(monkeypatch) -> None:
    """An unclosed run answers a little after its limit (0.05–0.17 s measured on free CPUs): inside the settle, it votes."""
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 30.0)
    # A wide settle, so a loaded machine does not decide the test: the late run answers 0.1 s past the limit.
    monkeypatch.setattr(seed_runs, "_SETTLE_SECONDS", 2.0)

    def second_just_late(seed: int, progress, budget=None) -> int:
        if seed == 2:
            time.sleep(0.6)
        return seed

    runs = seed_runs.run_seeds(second_just_late, seeds=(1, 2), time_budget_seconds=0.5)
    assert [(run.seed, run.result, run.failure) for run in runs] == [(1, 1, None), (2, 2, None)]


@pytest.mark.parametrize(("settle", "answered"), [({}, "RunPastDeadline"), ({"settle_seconds": 6.0}, None)], ids=["default", "asked-for-longer"])
def test_a_task_that_works_on_after_its_limit_asks_for_a_longer_settle(monkeypatch, settle: dict, answered: str | None) -> None:
    """Plan §9.16 of release 1.5: a run may finish its plan past its limit. Without the argument nothing changes."""
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 30.0)

    def second_works_on(seed: int, progress, budget=None) -> int:
        if seed == 2:
            time.sleep(0.5 + seed_runs._SETTLE_SECONDS + 1.0)
        return seed

    runs = seed_runs.run_seeds(second_works_on, seeds=(1, 2), time_budget_seconds=0.5, **settle)
    assert [run.failure for run in runs] == [None, answered]


def _works_on(finish):
    """A task whose second seed answers 20 and works on."""
    return lambda seed, progress, budget=None: seed_runs.AnsweredRun(seed * 10, finish) if seed == 2 else seed * 10


@pytest.mark.parametrize("mode", ["in_process", "processes"])
def test_a_run_that_works_on_its_answer_has_the_last_word(mode: str) -> None:
    runs = seed_runs.run_seeds(_works_on(lambda: 21), seeds=(1, 2, 3), time_budget_seconds=5, mode=mode)
    assert [(run.seed, run.result, run.failure) for run in runs] == [(1, 10, None), (2, 21, None), (3, 30, None)]


@pytest.mark.parametrize("how", ["raises", "dies", "never ends"])
def test_a_run_lost_while_it_works_on_its_answer_has_answered(monkeypatch, how: str) -> None:
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 0.5)

    def lost():
        if how == "raises":
            raise RuntimeError("a run that fails")
        if how == "dies":
            os._exit(1)
        time.sleep(60)

    runs = seed_runs.run_seeds(_works_on(lost), seeds=(1, 2, 3), time_budget_seconds=1)
    assert [(run.seed, run.result, run.failure, run.paused) for run in runs] == [(1, 10, None, False), (2, 20, None, False), (3, 30, None, False)]
    assert [process.name for process in multiprocessing.active_children() if process.name.startswith("planner-seed-")] == []


def test_an_answer_sent_in_time_and_not_read_yet_is_read_before_the_run_is_stopped(monkeypatch) -> None:
    """The caller may be busy when the deadline passes: what the run sent before it still counts."""
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 0.2)
    late = iter([1.5])

    def talkative(seed: int, progress, budget=None):
        for stage in range(1, 4):  # messages in front of the answer
            progress("search", step=stage, total=3)
        return seed_runs.AnsweredRun(seed, lambda: time.sleep(60))

    runs = seed_runs.run_seeds(talkative, seeds=(1,), time_budget_seconds=0.5, checkpoint=lambda: time.sleep(next(late, 0)))
    assert [(run.result, run.failure) for run in runs] == [(1, None)]


def test_when_the_first_run_fails_the_others_keep_the_whole_grace(monkeypatch) -> None:
    """With no first answer, the others are what the request has: they are waited for up to the limit and the grace."""
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 30.0)

    def first_fails(seed: int, progress, budget=None) -> int:
        if seed == 1:
            raise RuntimeError("a run that fails")
        time.sleep(0.5 + seed_runs._SETTLE_SECONDS + 0.5)
        return seed

    runs = seed_runs.run_seeds(first_fails, seeds=(1, 2), time_budget_seconds=0.5)
    assert [(run.seed, run.result, run.failure) for run in runs] == [(1, None, "RuntimeError"), (2, 2, None)]


# ---------------------------------------------------------------------------- SEEDS-c: never more runs than usable CPUs


def _cgroup_tree(tmp_path, proc: str, files: dict[str, str]):
    """A fake `/proc/self/cgroup` and `/sys/fs/cgroup`: `files` maps a path under the root to its text."""
    (tmp_path / "proc").write_text(proc)
    root = tmp_path / "cgroup"
    for path, text in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    return tmp_path / "proc", root


@pytest.mark.parametrize(
    ("proc", "files", "affinity", "usable"),
    [
        pytest.param("0::/a/b\n", {"a/b/cpu.max": "max 100000\n", "a/cpu.max": "150000 100000\n"}, 16, 1, id="v2-ancestor-1.5-rounds-down"),
        pytest.param("0::/a/b\n", {"a/b/cpu.max": "200000 100000\n"}, 16, 2, id="v2-quota-2"),
        pytest.param("0::/a/b\n", {"a/b/cpu.max": "200000 100000\n"}, 1, 1, id="v2-affinity-smaller"),
        pytest.param("0::/a\n", {"a/cpu.max": "50000 100000\n"}, 16, 1, id="v2-half-a-cpu-is-one"),
        pytest.param("0::/a\n", {"a/cpu.max": "max 100000\n"}, 16, 16, id="v2-no-quota"),
        pytest.param("0::/\n", {"cpu.max": "300000 100000\n"}, 16, 3, id="v2-container-root"),
        pytest.param("0::/a\n", {}, 4, 4, id="no-file"),
        pytest.param("0::/a\n", {"a/cpu.max": "unreadable\n"}, 4, 4, id="garbage"),
        pytest.param("4:cpu,cpuacct:/docker/x\n", {"cpu,cpuacct/docker/x/cpu.cfs_quota_us": "300000\n", "cpu,cpuacct/docker/x/cpu.cfs_period_us": "100000\n"}, 16, 3, id="v1-quota-3"),
        pytest.param("4:cpu,cpuacct:/docker/x\n", {"cpu,cpuacct/docker/x/cpu.cfs_quota_us": "-1\n", "cpu,cpuacct/docker/x/cpu.cfs_period_us": "100000\n"}, 16, 16, id="v1-no-quota"),
    ],
)
def test_usable_cpus_are_the_affinity_or_the_quota_s_whole_cpus(tmp_path, proc: str, files: dict, affinity: int, usable: int) -> None:
    """Lot SEEDS-c (the consultant's rule of 17/11): the smaller of the affinity's CPUs and the quota's whole CPUs
    (rounded down), never below 1; every ancestor of the process's cgroup counts; cgroup v2 `cpu.max` and v1
    `cpu.cfs_quota_us` over `cpu.cfs_period_us`; a file that cannot be read means no quota."""
    proc_file, root = _cgroup_tree(tmp_path, proc, files)
    assert seed_runs.cpu_count_usable(proc_cgroup=proc_file, cgroup_root=root, affinity=affinity) == usable


def _stamps(seed: int, progress, budget=None):
    started = time.monotonic()
    time.sleep(0.3)
    return (started, time.monotonic(), budget)


def _time_left_bounds(*, before: float, opened: float, handover: float, started: float, limit: float, window: float) -> tuple[float, float]:
    """The bounds of a later run's budget, the smaller of its limit and the time left in the window, read from the stamps.

    The scheduler gives it ``min(limit, opening + window - now)``: its own clock, which a test cannot read. The stamps
    bracket both instants on any machine, however slow: the opening falls between ``before`` (read just before
    ``run_seeds``) and ``opened`` (the first wave's earliest start, stamped in the child); the launch between ``handover``
    (the end of the run whose place it takes: the parent hears of it after) and ``started`` (its own start, stamped in the
    child after the fork). Fork, start and a child's exit (coverage saves its data there) move the stamps, never the rule.
    """
    tolerance = 1e-9
    return min(limit, before + window - started) - tolerance, min(limit, opened + window - handover) + tolerance


def _started_results(runs, *, before: float, after: float, window: float) -> list:
    """Each run's result, or None for a run not started, which is legitimate only once the window was spent.

    A run is not started when its turn comes at or past the opening plus the window: the opening is no earlier than
    ``before``, the turn no later than ``after`` (read just after ``run_seeds``). So a run not started while ``after`` is
    short of ``before + window`` is a defect, on any machine; past it, a slow machine has spent the window, and the runs
    not started are the last ones.
    """
    results = [None if run.failure == "RunNotStarted" else run.result for run in runs]
    # A run stopped at its deadline is not one of these cases: the tasks here never overrun a whole limit, so it means a
    # later run started with less time than its own sleep (a machine some eight times slower than a loaded coverage run).
    assert all(run.failure in (None, "RunNotStarted") for run in runs), ("a run failed or was stopped", [(run.failure, run.seconds) for run in runs])
    started = [result is not None for result in results]
    assert started == sorted(started, reverse=True), ("only the last runs may be left unstarted", started)
    assert all(started) or after >= before + window, ("a run was not started with time left in the window", after - before, window)
    return results


def test_one_usable_cpu_runs_one_at_a_time_each_with_the_time_left(monkeypatch) -> None:
    """One usable CPU: the runs go in turn. The first has the whole limit; each later one starts when the previous ends,
    with the time left."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)
    before = time.monotonic()
    runs = seed_runs.run_seeds(_stamps, seeds=(1, 2, 3), time_budget_seconds=5)
    results = _started_results(runs, before=before, after=time.monotonic(), window=5)
    s1, e1, b1 = previous = results[0]
    assert b1 == 5, "the first has the whole limit"
    for result in filter(None, results[1:]):
        started, _end, budget = result
        assert started >= previous[1], "never two runs at once"
        low, high = _time_left_bounds(before=before, opened=s1, handover=previous[1], started=started, limit=5, window=5)
        assert low <= budget <= high and budget < previous[2], ("a later run has the time left when it starts", low, budget, high)
        previous = result


def test_two_usable_cpus_run_two_at_once_the_third_when_one_ends(monkeypatch) -> None:
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 2)
    runs = seed_runs.run_seeds(_stamps, seeds=(1, 2, 3), time_budget_seconds=5)
    (s1, e1, _b1), (s2, e2, _b2), (s3, _e3, b3) = (run.result for run in runs)
    assert s2 < e1 and s1 < e2, "the first two side by side"
    assert s3 >= min(e1, e2) and b3 < 5


def test_with_no_time_left_the_later_runs_do_not_start(monkeypatch) -> None:
    """Three runs in all only while time is left: a run not started counts as a run with no result."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)

    def first_takes_it_all(seed: int, progress, budget=None):
        time.sleep(0.6)
        return seed

    runs = seed_runs.run_seeds(first_takes_it_all, seeds=(1, 2, 3), time_budget_seconds=0.5)
    assert [(run.seed, run.result, run.failure) for run in runs] == [(1, 1, None), (2, None, "RunNotStarted"), (3, None, "RunNotStarted")]


def test_after_an_impossible_the_next_run_always_starts_with_a_bounded_wait(monkeypatch) -> None:
    """«Impossible» needs two runs (the consultant's rule of 17/11): once a run has answered it, the next one starts
    however little time is left, with a short budget of its own and a bounded wait. Once two have said it, no more."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)

    def late_impossible(seed: int, progress, budget=None):
        if seed == 1:
            time.sleep(0.6)
            return ("impossible", budget)
        return ("none", budget)

    runs = seed_runs.run_seeds(late_impossible, seeds=(1, 2, 3), time_budget_seconds=0.5, start_next_after=lambda result: result[0] == "impossible")
    assert runs[0].result == ("impossible", 0.5)
    assert runs[1].result == ("none", seed_runs._FORCED_RUN_SECONDS), "started with no time left, its own short budget"
    assert runs[2].failure == "RunNotStarted", "not forced: the second did not answer «impossible»"

    def all_impossible(seed: int, progress, budget=None):
        time.sleep(0.6)
        return ("impossible", budget)

    runs = seed_runs.run_seeds(all_impossible, seeds=(1, 2, 3), time_budget_seconds=0.5, start_next_after=lambda result: result[0] == "impossible")
    assert [run.failure for run in runs] == [None, None, "RunNotStarted"], "two «impossible» agree: the third is not forced"

    def forced_never_ends(seed: int, progress, budget=None):
        if seed == 1:
            time.sleep(0.6)
            return ("impossible", budget)
        time.sleep(60)
        return ("none", budget)

    started = time.monotonic()
    runs = seed_runs.run_seeds(forced_never_ends, seeds=(1, 2, 3), time_budget_seconds=0.5, start_next_after=lambda result: result[0] == "impossible")
    # A forced run that overruns confirms nothing: the lone «impossible» still needs a second, so the third is forced too.
    assert time.monotonic() - started < 0.6 + 2 * (seed_runs._FORCED_RUN_SECONDS + seed_runs._SETTLE_SECONDS) + 2.0
    assert runs[1].failure == "RunPastDeadline"
    assert runs[2].failure == "RunPastDeadline", "forced in its turn, and stopped at its own bound"


# ---------------------------------------------------------------------------- TURNI step 1: a limit per run, a whole window
#
# The developer's decision of 19/11 (specification §16.22): each run has its whole limit, and a run that starts later starts
# with that limit, not with the time left. ``run_seeds`` takes both numbers: ``time_budget_seconds``, the limit of one run,
# and ``window_seconds``, the whole window the turns live in. A later run starts with the smaller of its limit and the time
# left in the window. Without a window it is the limit itself: today's rule, unchanged until the Tool passes one (step 4).


@pytest.mark.parametrize("cpus", [1, 2, 16])
def test_without_a_window_the_runs_keep_today_s_budgets(monkeypatch, cpus: int) -> None:
    """Step 1 changes nothing by itself: no window is the limit, so the first wave has the whole limit and a later run the
    time left, at 1, 2 and 16 usable CPUs alike."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: cpus)
    # Each run's own limit, as the scheduler records it (``_Entry.limit``), beside the first wave's (``_Runs.limit``).
    entries, limits = [], []
    real_entry, real_init = seed_runs._Entry, seed_runs._Runs.__init__

    def entry(**fields):
        entries.append(fields)
        return real_entry(**fields)

    def init(self, *args, **kwargs):
        real_init(self, *args, **kwargs)
        limits.append(self.limit)

    monkeypatch.setattr(seed_runs, "_Entry", entry)
    monkeypatch.setattr(seed_runs._Runs, "__init__", init)
    before = time.monotonic()
    runs = seed_runs.run_seeds(_stamps, seeds=(1, 2, 3), time_budget_seconds=5)
    results = [result for result in _started_results(runs, before=before, after=time.monotonic(), window=5) if result is not None]
    starts, ends, budgets = (list(column) for column in zip(*results, strict=True))
    first_wave = min(cpus, 3)
    assert budgets[:first_wave] == [5] * first_wave, "the first wave has the whole limit"
    for index in range(first_wave, len(results)):
        # A later run takes the place of a run that ended: the earliest end among those out, once the earlier ones are counted.
        handover = sorted(ends[:index])[index - first_wave]
        low, high = _time_left_bounds(before=before, opened=min(starts[:first_wave]), handover=handover, started=starts[index], limit=5, window=5)
        assert low <= budgets[index] <= high and budgets[index] < 5, ("a later run has the time left", index, low, budgets[index], high)
    # And the stop time is today's: every run's limit is the first wave's, the later ones to the float's rounding.
    assert all(abs(fields["limit"] - limits[0]) < 1e-6 for fields in entries), [fields["limit"] - limits[0] for fields in entries]


def test_one_usable_cpu_gives_each_run_its_whole_limit(monkeypatch) -> None:
    """One usable CPU and a window of three turns: the runs go one after the other, each with the whole limit."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)
    runs = seed_runs.run_seeds(_stamps, seeds=(1, 2, 3), time_budget_seconds=5, window_seconds=15)
    (s1, e1, b1), (s2, e2, b2), (s3, _e3, b3) = (run.result for run in runs)
    assert s2 >= e1 and s3 >= e2, "never two runs at once"
    assert (b1, b2, b3) == (5, 5, 5), "each run its whole limit, not the time left"


def test_two_usable_cpus_give_the_third_run_its_whole_limit(monkeypatch) -> None:
    """Two usable CPUs and a window of two turns: the third starts when one of the first two ends, with the whole limit."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 2)
    runs = seed_runs.run_seeds(_stamps, seeds=(1, 2, 3), time_budget_seconds=5, window_seconds=10)
    (s1, e1, b1), (s2, e2, b2), (s3, _e3, b3) = (run.result for run in runs)
    assert s2 < e1 and s1 < e2, "the first two side by side"
    assert s3 >= min(e1, e2)
    assert (b1, b2, b3) == (5, 5, 5)


def test_a_run_never_starts_past_the_whole_window(monkeypatch) -> None:
    """A window shorter than the turns (the calculation sees fewer CPUs than the server counted): a later run has the time
    left in the window, never more, and none starts once the window is spent."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)

    def one_second(seed: int, progress, budget=None):
        started = time.monotonic()
        time.sleep(1.0)
        return (started, time.monotonic(), budget)

    before = time.monotonic()
    # Each run takes at least 1 s. On a free machine the second starts with about 5.5 s left in the window (its whole 5 s
    # fit) and the third with about 4.5 s; a loaded one starts them later, with less, or not at all once the window is
    # spent. The bounds read from the stamps hold either way; a third that starts is cut on any machine, since two runs
    # have slept 2 s before it and only 1.5 s were spare. A run that keeps its whole limit is the neighbours' case.
    runs = seed_runs.run_seeds(one_second, seeds=(1, 2, 3), time_budget_seconds=5, window_seconds=6.5)
    results = _started_results(runs, before=before, after=time.monotonic(), window=6.5)
    s1, _e1, b1 = previous = results[0]
    assert b1 == 5, "the first has its whole limit"
    for result in filter(None, results[1:]):
        started, _end, budget = result
        # The upper bound is the rule itself: launched no earlier than the previous end, a run's limit ends inside the window.
        low, high = _time_left_bounds(before=before, opened=s1, handover=previous[1], started=started, limit=5, window=6.5)
        assert low <= budget <= high, ("a later run has the smaller of its limit and the time left in the window", low, budget, high)
        previous = result
    assert results[2] is None or results[2][2] < 5, "the third has the time left in the window, not its whole limit"

    def first_takes_the_window(seed: int, progress, budget=None):
        time.sleep(0.6)
        return seed

    runs = seed_runs.run_seeds(first_takes_the_window, seeds=(1, 2, 3), time_budget_seconds=0.5, window_seconds=0.5)
    assert [run.failure for run in runs] == [None, "RunNotStarted", "RunNotStarted"]


def test_a_later_run_is_stopped_at_its_own_limit_not_the_first_wave_s(monkeypatch) -> None:
    """Once the first run has answered, the others stop at their limit and a settle. With turns a later run's limit runs
    from its own start: the first wave's limit must not cut it short."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 30.0)

    def first_quick_second_long(seed: int, progress, budget=None):
        time.sleep(0.8 if seed == 1 else 0.95 if seed == 2 else 0.0)
        return seed

    # The first answers at 0.8 s; the second starts then, with 1.0 s of its own, and answers at about 1.75 s: past the first
    # wave's limit and settle (1.0 + 0.5 s), inside its own (1.8 + 0.5 s).
    runs = seed_runs.run_seeds(first_quick_second_long, seeds=(1, 2, 3), time_budget_seconds=1.0, window_seconds=3.0)
    assert [(run.result, run.failure) for run in runs[:2]] == [(1, None), (2, None)]


# ---------------------------------------------------------------------------- the merge, as a table

V = Fraction(77600, 100)  # 776 €, about G5's score
TOLERANCE = 2 * Fraction(1, 10**6) * V  # the agreement rule at that value, with no band: 0.00155 €
BAND = Fraction(1, 10**5)  # the first stage's band of «Balanced», one quadratic row per target (`seeds_band.log`)


def _prudent(seed: int, value: Fraction, *, closed: bool = True, band: Fraction = Fraction(0)) -> SeededRunVote:
    return SeededRunVote(seed=seed, origin="prudent", closed=closed, value=value, band=band)


def test_two_values_agree_within_twice_the_engine_s_whole_band() -> None:
    """Lot SEEDS-b (the consultant's answer of 17/11): |a − b| ≤ 2 × (1e-6 × max(1, |lowest|) + band). Two plans, each
    within one band of the same closure, are at most two bands apart; the band is the bound check's relative tolerance plus
    the first stage's own band."""
    limit = 2 * (Fraction(1, 10**6) * V + BAND)
    assert seeded_runs_agree(V + limit, V, V, band=BAND)
    assert not seeded_runs_agree(V + limit + Fraction(1, 10**9), V, V, band=BAND)
    assert seeded_runs_agree(V + TOLERANCE, V, V)
    assert not seeded_runs_agree(V + TOLERANCE + Fraction(1, 10**9), V, V), "the factor is 2, no longer 5"
    assert seeded_runs_agree(Fraction(2, 10**6), Fraction(0), Fraction(0)), "below one, the rule reads one"
    assert not seeded_runs_agree(Fraction(2, 10**6) + Fraction(1, 10**12), Fraction(0), Fraction(0))


@pytest.mark.parametrize(
    ("value", "lowest", "band", "agree"),
    [
        pytest.param("46075417.2259534", "46075413.8988546", "0.594", True, id="targetfirst s3 and s1, both closed: 7.2e-8"),
        pytest.param("1125.7829371", "1125.7813537", "0.00001", True, id="cashmax, closed runs over a lower unclosed one: 1.4e-6"),
        pytest.param("775.8402125", "775.8364441", "0.00001", False, id="G5 seed 3, a different plan: 4.86e-6"),
    ],
)
def test_the_three_measured_gaps_fall_where_the_consultant_put_them(value: str, lowest: str, band: str, agree: bool) -> None:
    """The lane's exact figures (`seeds_measure2.log`, `seeds_band.log`), with their real bands: the two gaps between runs
    that closed on the same optimum agree, the different plan 0.0038 € above G5's optimum does not."""
    assert seeded_runs_agree(Fraction(value), Fraction(lowest), Fraction(lowest), band=Fraction(band)) is agree


def test_near_the_target_the_band_widens_the_rule() -> None:
    """A portfolio already near its target: the first stage is worth 1 €, so the relative part is 1e-6 € and the stage's
    band (1e-5 €) decides. Two runs closed within twice the whole band agree."""
    one = Fraction(1)
    limit = 2 * (Fraction(1, 10**6) + BAND)
    assert seeded_runs_agree(one + limit, one, one, band=BAND)
    assert not seeded_runs_agree(one + limit + Fraction(1, 10**9), one, one, band=BAND)
    assert not seeded_runs_agree(one + limit, one, one), "without the band, the relative rule alone"
    verdict = merge_seeded_runs([_prudent(1, one + limit, band=BAND), _prudent(2, one, band=BAND), SeededRunVote(seed=3, failed=True)])
    assert (verdict.index, verdict.downgrade) == (1, False)


@pytest.mark.parametrize(
    ("votes", "index", "downgrade", "state"),
    [
        pytest.param([_prudent(1, V), _prudent(2, V), _prudent(3, V)], 0, False, "plan", id="three-closed-equal: proven, the lowest seed"),
        pytest.param([_prudent(1, V + Fraction(9, 10)), _prudent(2, V), _prudent(3, V + TOLERANCE / 2)], 1, False, "plan", id="two-closed-on-the-lowest: proven, the lowest of them"),
        pytest.param([_prudent(1, V), _prudent(2, V), _prudent(3, V - 1, closed=False)], 2, False, "plan", id="two-equal-the-third-lower: the third, its own verdict (§16.11)"),
        pytest.param([_prudent(1, V), _prudent(2, V + 1), _prudent(3, V + 2)], 0, True, "plan", id="all-different: the lowest, its proof not confirmed"),
        pytest.param([_prudent(1, V, closed=False), _prudent(2, V, closed=False), _prudent(3, V + 1)], 0, False, "plan", id="lowest-unclosed: published as it is, never upgraded"),
        pytest.param([_prudent(1, V), SeededRunVote(seed=2, failed=True), SeededRunVote(seed=3, failed=True)], 0, True, "plan", id="one-plan-two-failures: not confirmed"),
        pytest.param([SeededRunVote(seed=1, origin="wide", value=V - 5), _prudent(2, V, closed=False), SeededRunVote(seed=3, infeasible=True)], 1, False, "plan", id="a-prudent-plan-beats-a-wide-one-and-an-impossible"),
        pytest.param([SeededRunVote(seed=1, origin="wide", value=V + 1), SeededRunVote(seed=2, origin="wide", value=V), SeededRunVote(seed=3, infeasible=True)], 1, False, "plan", id="wide-plans: the lowest, never proven"),
        pytest.param([SeededRunVote(seed=1, infeasible=True), SeededRunVote(seed=2, infeasible=True), SeededRunVote(seed=3)], 0, False, "infeasible", id="two-impossible: impossible, proven"),
        pytest.param([SeededRunVote(seed=1, infeasible=True), SeededRunVote(seed=2), SeededRunVote(seed=3)], 1, False, "no_plan", id="one-impossible: no plan found"),
        pytest.param([SeededRunVote(seed=1, infeasible=True), SeededRunVote(seed=2, failed=True), SeededRunVote(seed=3, failed=True)], None, False, "inconclusive", id="one-impossible-alone: inconclusive"),
        pytest.param([SeededRunVote(seed=1, failed=True), SeededRunVote(seed=2, failed=True), SeededRunVote(seed=3, failed=True)], None, False, "failed", id="three-failures"),
    ],
)
def test_the_merge_of_three_runs(votes, index, downgrade, state) -> None:
    verdict = merge_seeded_runs(votes)
    assert (verdict.index, verdict.downgrade, verdict.state) == (index, downgrade, state)


# ---------------------------------------------------------------------------- MG: the margin of a plan not proven


def _run(seed: int, value: Fraction, bound: Fraction | None, *, closed: bool = False, origin: str = "prudent") -> SeededRunVote:
    return SeededRunVote(seed=seed, origin=origin, closed=closed, value=value, band=BAND, bound=bound)


@pytest.mark.parametrize(
    ("votes", "margin"),
    [
        pytest.param([_run(1, V, V, closed=True), _run(2, V, V, closed=True), _run(3, V, V - 1, closed=True)], None, id="proven: no margin"),
        pytest.param([_run(1, V, V, closed=True), _run(2, V + 1, V - Fraction(1, 2)), _run(3, V + 2, V - Fraction(1, 5))], Fraction(1, 5), id="one closed, two unfinished: the second-highest bound"),
        pytest.param([_run(1, V, V - Fraction(3, 10)), _run(2, V + 1, V + Fraction(1, 2)), _run(3, V + 2, V - Fraction(2, 5))], Fraction(2, 5), id="a bound above the plan beyond the band is refuted and dropped"),
        pytest.param([_run(1, V, V - Fraction(3, 10)), _run(2, V + 1, V + Fraction(1, 2)), _run(3, V + 2, None)], None, id="fewer than two usable bounds: no margin"),
        pytest.param([_run(1, V, V - Fraction(3, 10)), SeededRunVote(seed=2, failed=True), SeededRunVote(seed=3, failed=True)], None, id="two runs with no answer: one bound, no margin"),
        pytest.param([_run(1, V, V - 1, origin="wide"), _run(2, V + 1, V - 2, origin="wide"), SeededRunVote(seed=3, infeasible=True)], None, id="a plan of the wide model: no margin"),
        pytest.param([_run(1, V, V + TOLERANCE / 4), _run(2, V + 1, V + TOLERANCE / 8), _run(3, V + 2, None)], -(TOLERANCE / 8), id="bounds above the plan inside the band: a margin at most zero, one minor unit once posted"),
    ],
)
def test_the_margin_is_the_plan_less_the_second_highest_usable_bound(votes, margin) -> None:
    """Lot MG (the developer's «ottimo locale (entro X)», the consultant's rule of 17/11): the margin of a plan not proven
    is how far below it the best plan can still be, V − L. L is the second-highest of the runs' first-stage bounds that
    are usable: not above V beyond the agreement band. A bound counts when two searches say it, as the proof does. Fewer
    than two usable bounds, a proven plan, or a plan of the wide model: no margin."""
    assert seeded_margin(votes, merge_seeded_runs(votes)) == margin


@pytest.mark.parametrize(
    ("raw", "scale", "posted"),
    [
        pytest.param(Fraction(3, 1000), Fraction(1), Fraction(1, 100), id="0.003 EUR reads 0.01"),
        pytest.param(Fraction(1, 5), Fraction(1), Fraction(20, 100), id="0.20 stays 0.20"),
        pytest.param(Fraction(2001, 10000), Fraction(1), Fraction(21, 100), id="rounded up"),
        pytest.param(Fraction(-1, 10**6), Fraction(1), Fraction(1, 100), id="at most zero reads one minor unit, never 0.00"),
        pytest.param(Fraction(5000), Fraction(1, 10000), Fraction(50, 100), id="Target first: the distance over F, in euros"),
    ],
)
def test_the_margin_is_posted_up_to_the_minor_unit_never_zero(raw: Fraction, scale: Fraction, posted: Fraction) -> None:
    assert planner._margin_money(raw, scale, Fraction(1, 100)) == posted


@pytest.mark.parametrize(
    ("base", "minor_unit", "end"),
    [
        pytest.param(40_000, Fraction(1, 100), Fraction(10), id="40 000 EUR end at 10.00"),
        pytest.param(1_000, Fraction(1, 100), Fraction(1, 4), id="1 000 EUR end at 0.25"),
        pytest.param(1_020, Fraction(1, 100), Fraction(26, 100), id="0.255 reads 0.26"),
        pytest.param(6_500_000, Fraction(1), Fraction(1_625), id="a currency without decimals"),
        pytest.param(5_000, Fraction(1), Fraction(1), id="without decimals, 1.25 reads 1"),
        pytest.param(10, Fraction(1, 100), Fraction(1, 100), id="a tiny plan ends at one minor unit"),
    ],
)
def test_the_scale_of_the_margin_ends_at_a_share_of_the_plan(base: int, minor_unit: Fraction, end: Fraction) -> None:
    """Release 1.5, plan §9.61: the page draws the margin on a scale whose end the engine publishes, 0.00025 of the base."""
    assert planner._margin_scale_end(Fraction(base), minor_unit) == end


def _two_unfinished(monkeypatch) -> None:
    """Seed 1 closes; seeds 2 and 3 are made unfinished, with lower bounds of their own."""
    real = planner._single_run

    def run(scenario, view, issues, checkpoint, budget, product, progress, *, seed=None):
        outcome = real(scenario, view, issues, checkpoint, budget, product, progress, seed=seed)
        if seed == 1:
            return outcome
        offset = {2: Fraction(1, 2), 3: Fraction(1, 5)}[seed]
        return dataclasses.replace(outcome, closed=False, bound=outcome.value - offset)

    monkeypatch.setattr(planner, "_single_run", run)


def test_the_scale_of_the_rebalancer_s_margin_reads_the_whole_wealth(monkeypatch) -> None:
    """10 000 € of T4 and 5 000 at a second Broker where nothing is bought and from which no money moves: the end is a share of
    the 15 000, not of the money that reaches a purchase."""
    base = cases.t4()
    (broker,), (cash,) = base.brokers, base.existing_cash
    apart = cases.money(cases.R(5_000))
    scenario = dataclasses.replace(
        base,
        brokers=(broker, dataclasses.replace(broker, broker_id=cases.BROKER_Y, name=cases.BROKER_Y)),
        existing_cash=(cash, dataclasses.replace(cash, cash_id="cash:y:eur", broker_id=cases.BROKER_Y, available=apart, selected=apart)),
    )
    _two_unfinished(monkeypatch)
    result = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=5, seeds=(1, 2, 3)).result
    assert money_fraction(result.primary_solution.accounting.fixed_reference) == 10_000, "PREMISE: the 5 000 reach no purchase"
    assert Fraction(result.proof.margin.scale_end) == Fraction(15_000) * Fraction(25, 100_000)


def test_a_plan_not_confirmed_publishes_its_margin(monkeypatch) -> None:
    """Through the planner, three runs of T4 in processes: seed 1 closes; seeds 2 and 3 are made unfinished, with lower
    bounds of their own. The plan is seed 1's, «not confirmed», and its margin is V − the second-highest bound, in euros."""
    _two_unfinished(monkeypatch)
    result = planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5, seeds=(1, 2, 3)).result
    assert (result.result_state, result.proof.kind, result.proof.reason_code) == ("ready_incumbent", "not_proven", PROOF_NOT_CONFIRMED_REASON)
    assert (Fraction(result.proof.margin.amount), result.proof.margin.currency) == (Fraction(20, 100), "EUR")
    assert result.proof.margin.scale_end == "2.5", "T4 is worth 10 000 EUR"


def test_the_pac_publishes_no_margin_even_with_a_gap() -> None:
    """Lot MG, the consultant's ruling of 17/11: one run has one bound, never the second the margin needs, so no margin.
    A PAC plan of one run stopped at its limit with a positive first-stage gap is «not proven», with no margin; its own gap
    stays in the stage evidence (EUR², `fixed_l2`). The test asks for that one run itself (``seeds=()``): with three seeds,
    as the product plans, the runs can bound each other and publish a margin.

    Such a stop is searched for, never assumed at a given budget: only a narrow range of budgets falls after the first plan
    and before the proof, and it moves with the CPU's speed and load. A climb raises the budget by small steps until the
    optimum is proven, which a larger budget could only prove again. A climb that stepped over the range is followed by
    another, shifted by a fraction of a step so that it tries the budgets in between."""
    from backend.app.schemas.pac_allocator.results import PAC_PLAN_INPUT_ADAPTER  # noqa: PLC0415
    from backend.app.services.pac_allocator.normalize import normalize_pac_plan  # noqa: PLC0415
    from backend.test_scripts.test_services import _pac_reference_values as reference  # noqa: PLC0415

    scenario = normalize_pac_plan(PAC_PLAN_INPUT_ADAPTER.validate_python(reference.CASES["m-1x2"]())).normalized
    first_budget, step, climbs = 0.002, 1.15, 5
    safety_bound = 5.0  # seconds: far past any proof of this case, so that a solver that never proves cannot loop on
    stopped, seen = [], []
    for climb in range(climbs):
        budget, outcomes = first_budget * step ** (climb / climbs), []
        while not stopped and budget <= safety_bound:
            result = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=budget, seeds=()).result
            first = result.solver_evidence.stages[0]
            if result.result_state == "ready_incumbent" and result.proof.kind == "not_proven" and first.absolute_gap not in (None, "0"):
                stopped.append(result)
            outcomes.append(f"{budget:.4f}s {result.result_state.removeprefix('ready_')} {result.proof.kind} gap={first.absolute_gap}")
            if result.proof.kind == "optimal_proven":
                break
            budget *= step
        seen.append("; ".join(outcomes))
        if stopped or result.proof.kind != "optimal_proven":
            break
    assert stopped, "PREMISE: no budget stopped the PAC with a plan and a first-stage gap; seen, one line per climb:\n" + "\n".join(seen)
    assert all(result.proof.margin is None for result in stopped)


def test_a_proven_plan_carries_no_margin() -> None:
    proven = planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5, seeds=(1, 2, 3)).result
    assert (proven.proof.kind, getattr(proven.proof, "margin", None)) == ("optimal_proven", None)


def test_the_seeded_runs_line_carries_no_amount() -> None:
    """Lot LOGS of project 67 (the coordinator's ruling on the log rule): the «Rebalancer seeded runs» line names each run's
    seed, origin, state, seconds and failure, never an amount of the plan. A run's value and bound, and the margin, are
    money of the user's portfolio, which the UI masks as personal. ``refused`` (R1-A): the run held only a plan the exact
    replay refuses, answered «no plan»."""
    from structlog.testing import capture_logs  # noqa: PLC0415 — beside its only use

    with capture_logs() as lines:
        planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5, seeds=(1, 2, 3))

    (line,) = [line for line in lines if line["event"] == "Rebalancer seeded runs"]
    assert set(line) == {"event", "log_level", "runs", "state", "chosen", "downgrade"}
    assert [set(run) for run in line["runs"]] == [{"seed", "origin", "closed", "infeasible", "refused", "seconds", "failure"}] * 3
    assert [run["seed"] for run in line["runs"]] == [1, 2, 3]
    assert [run["refused"] for run in line["runs"]] == [False] * 3


def test_three_runs_holding_only_a_refused_plan_answer_no_plan(monkeypatch) -> None:
    """R1-A of project 67 (the consultant's answer 2): a run whose search ended holding only a plan the exact replay
    refuses votes «no plan», never «failed», and passes no lower bound. Three such runs: «no plan» (before: no run could
    be published, ``SeededRunsFailedError``, «execution_failed»); the merge's line carries each run as ``refused``."""
    from structlog.testing import capture_logs  # noqa: PLC0415 — beside its only use

    from backend.test_scripts.test_services.test_pac_planner_cash_rule import _held_refused_search, _short_case  # noqa: PLC0415

    scenario, _product, quanta = _short_case("rebalancer")
    _held_refused_search(monkeypatch, stage_one="unfinished", quanta=quanta)
    with capture_logs() as lines:
        result = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=5, seeds=(1, 2, 3)).result
    assert (result.result_state, result.proof.kind) == ("ready_no_incumbent", "not_proven")
    (line,) = [line for line in lines if line["event"] == "Rebalancer seeded runs"]
    assert [(run["refused"], run["failure"], run["origin"]) for run in line["runs"]] == [(True, None, "none")] * 3


# ---------------------------------------------------------------------------- the planner, three runs in processes


def _settings(result) -> list[dict]:
    return [{setting.name: setting.value for setting in stage.settings} for stage in result.solver_evidence.stages]


def test_three_seeded_runs_of_t4_are_proven_with_the_chosen_seed_on_record() -> None:
    """T4 closes in milliseconds on every seed: three closed runs agree, the plan is proven, and every stage of its
    evidence records the seed of the run published (the lowest, on a tie)."""
    result = planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5, seeds=(31, 17, 23)).result
    assert (result.result_state, result.proof.kind) == ("ready_incumbent", "optimal_proven")
    assert {settings.get("randomization/randomseedshift") for settings in _settings(result)} == {"17"}


#: How long a stage of the stream test waits for its own line. The line is a pipe message, read in milliseconds: only a line
#: that never comes takes this long, however loaded the machine.
_LINE_WAIT_SECONDS = 10.0


@pytest.mark.parametrize("cpus", [1, 2, 3])
def test_every_turn_reports_its_search_so_the_stream_is_never_silent_long(monkeypatch, cpus: int) -> None:
    """TURNI step 4d (the coordinator's merge condition, 21/11): the Tool's stream forwards a progress line only when it is
    new, so later turns repeating stages already reported were silent, for minutes on one CPU, which a reverse proxy can cut
    (Nginx: 60 s). Each turn now reports its stages as steps of the whole: turn × stages + stage, of turns × stages. Every
    line is new, the steps only go up, and no silence is longer than one stage of a search. With one turn (three CPUs) the
    steps are today's.

    The silence is proven by order, not by a clock: a stage goes on only once the stream has said its line, so a line kept
    back until the run ends, or never said, leaves the run with no result. (A bound of 0.9 s between two lines measured the
    machine: 1.00 s in the coverage run of 25/12.)"""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: cpus)
    seeds, stages = (1, 2, 3), 2
    turns = -(-len(seeds) // cpus)
    said = [multiprocessing.get_context("fork").Event() for _ in range(turns * stages)]
    heard: list[tuple[int, int]] = []

    def listen(phase: str, step: int | None = None, total: int | None = None) -> None:
        assert phase == "search"
        heard.append((step, total))
        said[step - 1].set()

    def staged(seed: int, progress, budget=None) -> int:
        """A search of two named stages, each going on only when its line is out."""
        turn = seeds.index(seed) // cpus
        for stage in range(stages):
            progress("search", step=stage + 1, total=stages)
            if not said[turn * stages + stage].wait(_LINE_WAIT_SECONDS):
                raise TimeoutError(f"turn {turn}, stage {stage}: no line in the stream")
        return seed

    # A run's limit is past the two waits of a silent run: it then fails with its own name, never as overdue.
    limit = stages * _LINE_WAIT_SECONDS + 5
    runs = seed_runs.run_seeds(staged, seeds=seeds, time_budget_seconds=limit, window_seconds=limit * turns, progress=listen)
    assert [(run.seed, run.result, run.failure) for run in runs] == [(seed, seed, None) for seed in seeds], "a stage went on with no line in the stream"
    assert heard == [(step, stages * turns) for step in range(1, stages * turns + 1)]


def test_searches_that_close_early_wait_no_longer_with_turns(monkeypatch) -> None:
    """TURNI «done when» 3: a request whose searches close early lasts as today. The window of three turns only lets a
    search use its whole limit; it never makes the others wait for it."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)
    started = time.monotonic()
    runs = seed_runs.run_seeds(_echo, seeds=(1, 2, 3), time_budget_seconds=30, window_seconds=100)
    assert [run.result for run in runs] == [10, 20, 30]
    assert time.monotonic() - started < 5, "three quick searches, one CPU: done in moments, not in their limits"


def test_soft_deadline_does_not_stop_the_last_turn(monkeypatch) -> None:
    """TURNI step 4 (the plan's test): on one usable CPU, the three searches go in three turns inside the Tool's soft
    deadline, as the rule of limits sets it. The rule takes its numbers as arguments, so the turns are short here: searches
    of 1 s that each answer 0.25 s late (inside the runs' own grace), a grace of 1 s between turns, 1 s past the window.
    The third search starts at about 2.5 s with 2.5 s of the 5 s window left, so it keeps its whole limit; the last turn
    ends at about 3.75 s, and the soft deadline is at 6 s. The planner's checkpoint stops nothing.

    The settle is widened to the runs' own grace: it is not what this test is about, and its 0.5 s left a search 0.25 s
    to spare, which a loaded machine misses (the coverage run of 25/12)."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)
    policy = pac_plugin.plan_policy(3, run_limit_ms=1_000, grace_ms=1_000, past_window_ms=1_000)
    started = time.monotonic()
    context = ToolExecutionContext(execution_id="turns", soft_deadline=started + policy.soft_timeout_ms / 1000, hard_deadline=started + policy.job_timeout_ms / 1000, cancelled=lambda: False)

    def a_little_late(seed: int, progress, budget=None):
        time.sleep(1.25)
        return (seed, budget)

    runs = seed_runs.run_seeds(a_little_late, seeds=(1, 2, 3), time_budget_seconds=1.0, window_seconds=policy.engine_timeout_ms / 1000, checkpoint=context.checkpoint, settle_seconds=seed_runs.RUN_GRACE_SECONDS)
    assert [run.result for run in runs] == [(1, 1.0), (2, 1.0), (3, 1.0)], "every turn ran, each search with its whole limit"


@pytest.mark.parametrize(("window", "expected"), [(None, None), (15.0, 15.0)])
def test_the_planner_hands_the_runs_their_limit_and_the_whole_window(monkeypatch, window, expected) -> None:
    """TURNI step 1: the planner passes both numbers to the runs, the window as the caller gives it (None until the Tool
    passes one, step 4), and still publishes a proven T4."""
    seen = []
    real = planner.run_seeds

    def spy(task, **kwargs):
        seen.append((kwargs["time_budget_seconds"], kwargs["window_seconds"]))
        return real(task, **kwargs)

    monkeypatch.setattr(planner, "run_seeds", spy)
    result = planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5, solver_window_seconds=window, seeds=(31, 17, 23)).result
    assert seen == [(5, expected)]
    assert (result.result_state, result.proof.kind) == ("ready_incumbent", "optimal_proven")


@pytest.mark.parametrize(("window", "whole"), [(15.0, True), (None, False)], ids=["a-window-of-three-turns", "no-window"])
def test_the_published_time_budget_is_the_time_the_run_was_given(monkeypatch, window, whole) -> None:
    """TURNI step 2, check 7 (the coordinator's rule of 21/11): the evidence publishes the time the run was really given.
    On one usable CPU the published run of T4 is the one started last (the lowest seed, 17, chosen on a tie). With a window
    of three turns it was given its whole limit, and every stage says 5 s; with no window it had the time left, a little
    less, and every stage says that."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)
    # The budget the scheduler gave each run, as it records it (``_Entry.budget``).
    given: dict[int, float] = {}
    real_entry = seed_runs._Entry

    def entry(**fields):
        given[fields["seed"]] = fields["budget"]
        return real_entry(**fields)

    monkeypatch.setattr(seed_runs, "_Entry", entry)
    result = planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5, solver_window_seconds=window, seeds=(31, 23, 17)).result
    assert (result.result_state, result.proof.kind) == ("ready_incumbent", "optimal_proven")
    assert {settings.get("randomization/randomseedshift") for settings in _settings(result)} == {"17"}, "the run started last is published"
    # Every stage of the published run says exactly the time that run was given, formatted as the solver writes it.
    assert {settings.get("time_budget") for settings in _settings(result)} == {f"{given[17]:g}"}
    assert given[17] == 5 if whole else given[17] < 5


def test_a_run_carries_its_first_stage_band_in_the_unit_of_its_value() -> None:
    """«Target first»: SCIP minimizes D/F in thousandths, the run's value is D, so the stage's band is divided by its scale (1000/F) before
    the merge compares it with the value."""
    from backend.app.services.pac_allocator import models as pac_models  # noqa: PLC0415
    from backend.app.services.pac_allocator.compiler import compile_policy_program  # noqa: PLC0415
    from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view  # noqa: PLC0415

    scenario = cases.t4(target_fidelity=pac_models.ExactTargetFidelity(kind="target_first", distance_weight=None))
    view = build_exact_policy_view(scenario, purpose="primary")
    stage = compile_policy_program(scenario, view).objective_stages[0]
    assert (stage.code, stage.scale < 1, stage.band > 0) == ("target_distance", True, True)
    outcome = planner._single_run(scenario, view, (), None, 5, planner._rebalancer_product(None), None, seed=1)
    assert (outcome.origin, outcome.band) == ("prudent", Fraction(stage.band) / stage.scale)


def test_the_units_of_the_distance_change_nothing_the_user_reads(monkeypatch) -> None:
    """«Target first» counts its distance in thousandths for SCIP's tolerances alone (release 1.5): the same plan, value, proof,
    published evidence and band with and without them, and the same money for a margin."""
    from backend.app.services.pac_allocator import models as pac_models  # noqa: PLC0415
    from backend.app.services.pac_allocator import objectives  # noqa: PLC0415
    from backend.app.services.pac_allocator.evaluation.evaluator import build_exact_policy_view  # noqa: PLC0415

    scenario = cases.t4(target_fidelity=pac_models.ExactTargetFidelity(kind="target_first", distance_weight=None))
    view = build_exact_policy_view(scenario, purpose="primary")

    def outcome():
        return planner._single_run(scenario, view, (), None, 5, planner._rebalancer_product(None), None, seed=1)

    assert objectives._DISTANCE_UNITS == 1000
    now = outcome()
    monkeypatch.setattr(objectives, "_DISTANCE_UNITS", 1)
    plain = outcome()
    assert now.closed and plain.closed, "PREMISE"
    published = [run.report.result.model_dump(mode="json", exclude={"solver_evidence"}) for run in (now, plain)]
    assert published[0] == published[1]
    assert (now.value, now.scale) == (plain.value, plain.scale)
    assert float(now.band) == pytest.approx(float(plain.band))
    wealth = float(1 / plain.scale)
    assert float(now.bound) == pytest.approx(float(plain.bound), abs=1e-5 * wealth)
    distance, before = (next(stage for stage in run.report.result.solver_evidence.stages if stage.objective_code == "target_distance") for run in (now, plain))
    assert float(distance.primal) == pytest.approx(float(before.primal), abs=1e-5 * wealth)


def test_a_proof_no_second_run_confirms_is_downgraded_with_its_reason(monkeypatch) -> None:
    """Two of the three runs fail (forked children inherit the patch): the third proved T4 by itself, which no second run
    confirms. Published, ``not_proven``, with the new reason; the plan is the run's own."""
    real = planner._single_run

    def two_fail(scenario, view, issues, checkpoint, budget, product, progress, *, seed=None):
        if seed in (2, 3):
            raise RuntimeError("a run that fails")
        return real(scenario, view, issues, checkpoint, budget, product, progress, seed=seed)

    monkeypatch.setattr(planner, "_single_run", two_fail)
    result = planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5, seeds=(1, 2, 3)).result
    assert (result.result_state, result.proof.kind, result.proof.reason_code) == ("ready_incumbent", "not_proven", PROOF_NOT_CONFIRMED_REASON)


def _impossible_y():
    """Case Y with its cash held between 0.01 and 0.01 EUR: no plan ends there (the ZB-c grid's «min=max=0.01»)."""
    from backend.app.services.pac_allocator import models as pac_models  # noqa: PLC0415

    R = cases.R
    entry = pac_models.ExactCashEntry(broker_id=cases.BROKER, currency="EUR", minimum=pac_models.ExactLimit(kind="amount", value=R(1, 100)), maximum=pac_models.ExactLimit(kind="amount", value=R(1, 100)), weight=R(0))
    return cases.scenario("around-y", holdings={"asset:b": R(480), "asset:c": R(480)}, cash=R(2999, 100), weights={"asset:b": cases.HALF, "asset:c": cases.HALF}, prices={"asset:b": R(1999, 200), "asset:c": R(1999, 200)}, whole_units=frozenset({"asset:b", "asset:c"}), cash_entries=(entry,))


@pytest.mark.parametrize("second", ["real", "no-time"])
def test_one_cpu_a_late_impossible_and_a_second_run_with_almost_no_time_is_never_a_failure(monkeypatch, second: str) -> None:
    """Lot SEEDS-c, the consultant's test: one usable CPU, the first run answers «impossible» after the limit, so the
    second starts with almost no time. It confirms («impossible, proven») or stops at its limit («no plan found»): either
    way the request answers. With a second run given no time at all, exactly «no plan found», from that run."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)
    real = planner._single_run

    def late_first(scenario, view, issues, checkpoint, budget, product, progress, *, seed=None):
        if seed == 1:
            outcome = real(scenario, view, issues, checkpoint, budget, product, progress, seed=seed)
            time.sleep(budget + 0.1)
            return outcome
        return real(scenario, view, issues, checkpoint, 0.0 if second == "no-time" else budget, product, progress, seed=seed)

    monkeypatch.setattr(planner, "_single_run", late_first)
    result = planner.plan_exact_scenario(_impossible_y(), solver_time_budget_seconds=0.5, seeds=(1, 2, 3)).result
    if second == "no-time":
        assert (result.result_state, result.proof.kind) == ("ready_no_incumbent", "not_proven")
    else:
        assert result.result_state in {"ready_infeasible", "ready_no_incumbent"}


def test_three_failed_runs_fail_the_request(monkeypatch) -> None:
    def failing(*args, **kwargs):
        raise RuntimeError("a run that fails")

    monkeypatch.setattr(planner, "_single_run", failing)
    with pytest.raises(planner.SeededRunsFailedError):
        planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5, seeds=(1, 2, 3))


@pytest.mark.parametrize(
    ("raw", "seeds"),
    [
        pytest.param("11,22,33", (11, 22, 33), id="a-list"),
        pytest.param(" 7 ", (7,), id="one-seed"),
        pytest.param("single", (), id="single: SCIP's own seed"),
        pytest.param("", None, id="blank"),
        pytest.param("1,1,2", None, id="repeated"),
        pytest.param("1,x", None, id="not-a-number"),
        pytest.param("-1", None, id="below-zero"),
        pytest.param(str(2**31 - 1), None, id="above-scip-s-range"),
    ],
)
def test_the_test_configuration_fixes_the_seeds_in_test_mode_only(monkeypatch, raw: str, seeds) -> None:
    monkeypatch.setenv("LIBREFOLIO_PLANNER_SEEDS", raw)
    monkeypatch.setattr(planner_config, "is_test_mode", lambda: True)
    assert planner_fixed_seeds() == seeds
    monkeypatch.setattr(planner_config, "is_test_mode", lambda: False)
    assert planner_fixed_seeds() is None, "outside test mode the seeds are always random"


def test_without_a_test_configuration_each_request_draws_three_fresh_seeds_and_runs_them(monkeypatch) -> None:
    """The production path: no fixed seeds, so three fresh random ones per request, run in three processes; the published
    plan records one of them."""
    monkeypatch.setattr(planner_config, "planner_fixed_seeds", lambda: None)
    heard: list[tuple[int, ...]] = []
    real = planner.run_seeds

    def spy(task, *, seeds, **kwargs):
        heard.append(seeds)
        return real(task, seeds=seeds, **kwargs)

    monkeypatch.setattr(planner, "run_seeds", spy)
    first = planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5).result
    planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5)
    assert [len(set(seeds)) for seeds in heard] == [3, 3] and heard[0] != heard[1]
    assert (first.result_state, first.proof.kind) == ("ready_incumbent", "optimal_proven")
    assert {int(settings["randomization/randomseedshift"]) for settings in _settings(first)} <= set(heard[0])


def test_the_pac_plans_three_runs_as_the_rebalancer() -> None:
    """SLIP of project 67 (S4, SLIP-0 §6.5): T7, «the PAC stays one search», is retired. Both Tools take the caller's seeds,
    three runs and the merge of ``proof.merge_seeded_runs``."""
    assert planner._seeds_for(cases.t4(), (1, 2, 3)) == (1, 2, 3)
    from backend.app.schemas.pac_allocator.results import PAC_PLAN_INPUT_ADAPTER  # noqa: PLC0415
    from backend.app.services.pac_allocator.normalize import normalize_pac_plan  # noqa: PLC0415
    from backend.test_scripts.test_services import _pac_reference_values as reference  # noqa: PLC0415

    scenario = normalize_pac_plan(PAC_PLAN_INPUT_ADAPTER.validate_python(reference.CASES["r-3x3"]())).normalized
    assert planner._seeds_for(scenario, (1, 2, 3)) == (1, 2, 3)


# ---------------------------------------------------------------------------- through the Tool


def _through_the_tool(request: dict) -> dict:
    """The worker's own execution of a Rebalancer request, in this process, with the real registry definition: the frame
    the platform sends back."""
    import json  # noqa: PLC0415

    from backend.app.services.tools import worker as worker_module  # noqa: PLC0415
    from backend.app.services.tools.registry import ToolPluginRegistry  # noqa: PLC0415

    descriptor = ToolPluginRegistry.get_definition("portfolio_rebalancer").descriptor
    now = time.monotonic()
    job = worker_module.ToolWorkerJob(
        execution_id="seeds-b-" + "0" * 24,
        tool_code="portfolio_rebalancer",
        contract_version=descriptor.contract_version,
        implementation_version=descriptor.implementation_version,
        schema_fingerprint=descriptor.schema_fingerprint,
        parameters=json.dumps(request).encode(),
        soft_deadline=now + 30,
        hard_deadline=now + 40,
        max_parameter_bytes=1_000_000,
        max_result_bytes=10_000_000,
        max_json_depth=64,
        engine_timeout_ms=5_000,
    )

    class NeverCancelled:
        def is_set(self) -> bool:
            return False

    return worker_module._execute(job, NeverCancelled(), ToolPluginRegistry)


def test_three_failed_runs_reach_the_user_as_a_failure_they_may_retry(monkeypatch) -> None:
    """Lot SEEDS-b: no run answered (three crashes or three runs past the deadline). Through the Tool's worker, the request
    ends `execution_failed`, retryable (three processes failing at once is the platform's trouble, not the request's: the
    user sees «Retry» beside «Edit configuration»), and the failure is logged once with its class, never its amounts."""
    from backend.test_scripts.test_services import _reb_small_requests as requests  # noqa: PLC0415

    def failing(*args, **kwargs):
        raise RuntimeError("a run that fails")

    monkeypatch.setattr(planner, "_single_run", failing)
    monkeypatch.setattr(planner_config, "planner_fixed_seeds", lambda: (1, 2, 3))
    frame = _through_the_tool(requests.t4())
    assert (frame["status"], frame["error"]["code"], frame["error"]["retryable"]) == ("error", "execution_failed", True)


def test_a_lone_impossible_with_two_failed_runs_is_a_failure_they_may_retry(monkeypatch) -> None:
    """Lot SEEDS-b, the consultant's corner: one run proves the request impossible and the other two fail. «Impossible,
    proven» needs two runs, and the contract refuses «no plan» built from an infeasible run
    (`results._validate_solver_status_proof`), so the request fails, retryable, through the Tool."""
    from copy import deepcopy  # noqa: PLC0415

    from backend.test_scripts.test_services import _reb_small_requests as requests  # noqa: PLC0415

    # Case Y with its cash held between 0.01 and 0.01 EUR: no plan ends there (the ZB-c grid's «min=max=0.01»).
    request = requests.y_top_up()
    entry = request["target_weights"][-1]
    cent = deepcopy(entry["maximum"])
    cent["amount"]["amount"] = "0.01"
    entry["minimum"], entry["maximum"] = cent, deepcopy(cent)
    real = planner._single_run

    def one_answers(scenario, view, issues, checkpoint, budget, product, progress, *, seed=None):
        if seed != 1:
            raise RuntimeError("a run that fails")
        return real(scenario, view, issues, checkpoint, budget, product, progress, seed=seed)

    monkeypatch.setattr(planner, "_single_run", one_answers)
    monkeypatch.setattr(planner_config, "planner_fixed_seeds", lambda: (1, 2, 3))
    # The runs are forked: what seed 1 finds is read here, by planning with it alone once.
    from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER  # noqa: PLC0415

    alone = planner.plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(request), solver_time_budget_seconds=5, seeds=(1,))
    assert alone.result_state == "ready_infeasible", "PREMISE: the request is proven impossible by one run"
    frame = _through_the_tool(request)
    assert (frame["status"], frame["error"]["code"], frame["error"]["retryable"]) == ("error", "execution_failed", True)


# ---------------------------------------------------------------------------- what the catalogue declares


def test_the_plan_is_declared_not_deterministic_the_preview_is() -> None:
    """Every plan draws fresh seeds, and among plans that reach the same score, when the tie-breaks do not settle on one,
    the seed picks it, so the same parameters may publish another plan (the developer's decision of 04/12/2026, question 5 of project 67): «plan» declares
    ``deterministic=False`` on every row of usable CPUs. «preview» runs no search and draws no seed: it stays ``True``."""
    rows = (pac_plugin._OPERATION_POLICIES, *(operations for _, operations in pac_plugin._PLANNER_OPERATIONS_BY_CPUS))
    for operations in rows:
        by_name = {policy.operation: policy for policy in operations}
        assert by_name["plan"].deterministic is False
        assert by_name["preview"].deterministic is True


# ---------------------------------------------------------------------------- PN-P1 of release 1.5: the runs, a round at a time
#
# ``SeedRounds`` keeps a run that can go on alive in its process between two rounds. The tasks here are fakes: what they
# return names the process that worked, so every test speaks of its own processes, never of how many there are.


@dataclass(frozen=True)
class _Worked:
    """What a fake run answers: the process that worked, the round it was, and the limit it was given."""

    pid: int
    born: float
    round: int
    budget: float


def _me() -> tuple[int, float]:
    return os.getpid(), psutil.Process().create_time()


def _alive(pid: int, born: float) -> bool:
    """Whether that very process is still there, one that ended and was not reaped included."""
    try:
        return psutil.Process(pid).create_time() == born
    except psutil.NoSuchProcess:
        return False


def _pausing(closes: dict[int, int], work=None):
    """A task that pauses until the round ``closes`` names for its seed. ``work(seed, round, budget)`` runs inside each round."""

    def step(seed: int, number: int, progress, budget: float):
        for stage in (1, 2):
            progress("search", step=stage, total=2)
        if work is not None:
            work(seed, number, budget)
        answer = _Worked(*_me(), number, budget)
        if number >= closes[seed]:
            return answer
        return seed_runs.PausedRun(answer, lambda progress, budget: step(seed, number + 1, progress, budget))

    return lambda seed, progress, budget: step(seed, 1, progress, budget)


def test_a_paused_run_goes_on_in_its_own_process() -> None:
    """Three rounds: the same three processes, each round with the limit of that round, the answers in the order of the
    seeds. The last round leaves nothing to go on with, and no process."""
    with seed_runs.SeedRounds(_pausing({7: 3, 3: 3, 11: 3}), seeds=(7, 3, 11)) as rounds:
        answers = [rounds.run_round(time_budget_seconds=limit, window_seconds=30) for limit in (5, 6)]
        assert rounds.open
        assert all(_alive(run.result.pid, run.result.born) for run in answers[1]), "a paused run waits in its process"
        answers.append(rounds.run_round(time_budget_seconds=7, window_seconds=30))
        assert not rounds.open
        assert not any(_alive(run.result.pid, run.result.born) for run in answers[2]), "a run that closed leaves"
    assert [[(run.seed, run.result.round, run.result.budget, run.failure, run.paused) for run in runs] for runs in answers] == [[(seed, number, limit, None, number < 3) for seed in (7, 3, 11)] for number, limit in ((1, 5), (2, 6), (3, 7))]
    pids = [[run.result.pid for run in runs] for runs in answers]
    assert pids[0] == pids[1] == pids[2] and len(set(pids[0])) == 3, pids


def test_a_closed_run_repeats_its_answer_and_its_process_is_gone() -> None:
    """A run that closed is not run again: its answer is repeated as it was, and its memory is free while the others go on."""
    with seed_runs.SeedRounds(_pausing({1: 1, 2: 2, 3: 3}), seeds=(1, 2, 3)) as rounds:
        first = rounds.run_round(time_budget_seconds=5, window_seconds=30)
        assert [run.paused for run in first] == [False, True, True]
        assert [_alive(run.result.pid, run.result.born) for run in first] == [False, True, True]
        second = rounds.run_round(time_budget_seconds=5, window_seconds=30)
        assert second[0] == first[0], "the closed run's answer, untouched"
        assert [(run.result.round, run.paused) for run in second[1:]] == [(2, False), (2, True)]
        assert rounds.open


def test_a_task_that_never_pauses_has_no_second_round() -> None:
    with seed_runs.SeedRounds(_echo, seeds=(7, 3, 11)) as rounds:
        runs = rounds.run_round(time_budget_seconds=5)
        assert [(run.seed, run.result, run.failure, run.paused) for run in runs] == [(7, 70, None, False), (3, 30, None, False), (11, 110, None, False)]
        assert not rounds.open


@pytest.mark.parametrize("cpus", [1, 2])
def test_a_round_never_works_more_searches_than_the_usable_cpus(monkeypatch, tmp_path, cpus: int) -> None:
    """The turns hold in every round, and a run that waits takes no turn: on one CPU all three start in the first round, and
    in the second they go on one at a time, each with its whole limit. A run at work leaves a mark and counts the marks."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: cpus)

    def count_the_others(seed: int, number: int, budget: float) -> None:
        mark = tmp_path / f"{seed}.working"
        mark.touch()
        time.sleep(0.15)  # the work: long enough for a second run to meet this one, were it let in
        together = len(list(tmp_path.glob("*.working")))
        mark.unlink()
        (tmp_path / f"{seed}.{number}.together").write_text(str(together))

    with seed_runs.SeedRounds(_pausing(dict.fromkeys((1, 2, 3), 2), count_the_others), seeds=(1, 2, 3)) as rounds:
        answers = [rounds.run_round(time_budget_seconds=5, window_seconds=60) for _round in range(2)]
    assert [[(run.failure, run.result.round, run.result.budget) for run in runs] for runs in answers] == [[(None, number, 5)] * 3 for number in (1, 2)]
    for number in (1, 2):
        together = [int((tmp_path / f"{seed}.{number}.together").read_text()) for seed in (1, 2, 3)]
        assert max(together) <= cpus, f"round {number}: {together} searches at work on {cpus} usable CPUs"


def test_a_run_with_no_time_left_starts_in_the_next_round(monkeypatch) -> None:
    """One usable CPU and a window the first run spends whole: the others never started, so there is still something to
    search, even with the first closed. The next round starts them."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: 1)

    def the_first_takes_it_all(seed: int, _number: int, budget: float) -> None:
        if seed == 1:
            time.sleep(budget + 0.1)

    with seed_runs.SeedRounds(_pausing(dict.fromkeys((1, 2, 3), 1), the_first_takes_it_all), seeds=(1, 2, 3)) as rounds:
        first = rounds.run_round(time_budget_seconds=0.5)
        assert [run.failure for run in first] == [None, "RunNotStarted", "RunNotStarted"]
        assert rounds.open
        second = rounds.run_round(time_budget_seconds=5, window_seconds=30)
        assert second[0] == first[0]
        assert [(run.failure, run.result.round) for run in second[1:]] == [(None, 1), (None, 1)]
        assert not rounds.open


@pytest.mark.parametrize(("answers", "stands"), [(True, "2 found"), (False, "1 finished")], ids=["after-its-answer", "before-any-answer"])
def test_a_later_round_that_is_lost_leaves_the_last_thing_said(monkeypatch, answers: bool, stands: str) -> None:
    """A round lost while it works on its answer keeps that one; a round with no answer keeps the last word of the round
    before, never what that round had improved on."""
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 0.5)

    def second():
        return seed_runs.AnsweredRun("2 found", lambda: time.sleep(60)) if answers else time.sleep(60)

    def first():
        return seed_runs.PausedRun("1 finished", lambda progress, budget: second())

    with seed_runs.SeedRounds(lambda seed, progress, budget: seed_runs.AnsweredRun("1 found", first), seeds=(1,)) as rounds:
        said = [rounds.run_round(time_budget_seconds=1)[0] for _round in range(2)]
        assert [(run.result, run.failure, run.paused) for run in said] == [("1 finished", None, True), (stands, None, False)]
        assert not rounds.open


@pytest.mark.parametrize("how", ["raises", "dies", "never answers", "died while it waited"])
def test_a_run_lost_in_a_later_round_keeps_its_last_vote(monkeypatch, how: str) -> None:
    """A run that does not come back from a second round had answered the first: that answer still votes, as a run that
    closed. It is not asked again, and the others go on."""
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 3.0)

    def lose_the_second(seed: int, number: int, _budget: float) -> None:
        if (seed, number) != (2, 2):
            return
        if how == "raises":
            raise RuntimeError("a run that fails")
        if how == "dies":
            os._exit(1)
        if how == "never answers":
            time.sleep(60)

    with seed_runs.SeedRounds(_pausing(dict.fromkeys((1, 2, 3), 4), lose_the_second), seeds=(1, 2, 3)) as rounds:
        first = rounds.run_round(time_budget_seconds=5, window_seconds=30)
        if how == "died while it waited":
            os.kill(first[1].result.pid, signal.SIGKILL)
        later = [rounds.run_round(time_budget_seconds=1, window_seconds=30) for _round in range(2)]
        assert not _alive(first[1].result.pid, first[1].result.born)
        assert rounds.open
    for number, runs in enumerate(later, start=2):
        assert (runs[1].result, runs[1].failure, runs[1].paused) == (first[1].result, None, False), runs[1]
        assert [(run.result.round, run.failure, run.paused) for run in (runs[0], runs[2])] == [(number, None, True)] * 2


def test_a_slow_run_is_waited_for_so_that_its_search_is_not_lost(monkeypatch) -> None:
    """In rounds the first run's answer, even its last, does not cut the others short: past the limit and the settle, a run still answers inside
    the grace and stays able to go on. Stopped there, its search would be lost for every later round."""
    monkeypatch.setattr(seed_runs, "_GRACE_SECONDS", 30.0)

    def the_second_is_late(seed: int, _number: int, budget: float) -> None:
        if seed == 2:
            time.sleep(budget + seed_runs._SETTLE_SECONDS + 0.5)

    with seed_runs.SeedRounds(_pausing({1: 1, 2: 9}, the_second_is_late), seeds=(1, 2)) as rounds:
        runs = rounds.run_round(time_budget_seconds=0.5)
    assert [(run.failure, run.paused) for run in runs] == [(None, False), (None, True)]


@pytest.mark.parametrize("cpus", [1, 3])
def test_every_round_reports_its_search_from_the_start(monkeypatch, cpus: int) -> None:
    """Each round reports its steps anew, as steps of that round's turns: a stream silent for a whole round could be cut."""
    monkeypatch.setattr(seed_runs, "usable_cpus", lambda: cpus)
    turns = 3 // cpus
    with seed_runs.SeedRounds(_pausing(dict.fromkeys((1, 2, 3), 9)), seeds=(1, 2, 3)) as rounds:
        for _round in range(3):
            heard: list[tuple] = []
            rounds.run_round(time_budget_seconds=5, window_seconds=30, progress=lambda phase, step=None, total=None, heard=heard: heard.append((phase, step, total)))
            assert heard == [("search", step, 2 * turns) for step in range(1, 2 * turns + 1)]


class _Stopped(Exception):
    """What the caller raises to end the rounds: a cancellation, a deadline, a page closed."""


@pytest.mark.parametrize("way", ["close", "leave", "the caller raises", "cancelled in the first round", "cancelled in the second round"])
def test_every_way_out_of_the_rounds_leaves_no_process(tmp_path, way: str) -> None:
    """A run waiting for an answer, or at work, never outlives its rounds, whichever way they end; an exception of the
    caller's reaches the caller. Each run writes down its process as it starts."""
    endless = {"cancelled in the first round": 1, "cancelled in the second round": 2}.get(way)

    def sign_in(seed: int, number: int, _budget: float) -> None:
        pid, born = _me()
        (tmp_path / f"{seed}.{number}.part").write_text(json.dumps([pid, born]))
        (tmp_path / f"{seed}.{number}.part").rename(tmp_path / f"{seed}.{number}")
        if number == endless:
            time.sleep(60)

    def signed(number: int) -> list[tuple[int, float]]:
        return [tuple(json.loads(path.read_text())) for path in sorted(tmp_path.glob(f"?.{number}"))]

    def cancel_once_all_work() -> None:
        if endless is not None and len(signed(endless)) == 3:
            raise _Stopped

    with pytest.raises(_Stopped) if way not in ("close", "leave") else nullcontext():
        with seed_runs.SeedRounds(_pausing(dict.fromkeys((1, 2, 3), 9), sign_in), seeds=(1, 2, 3)) as rounds:
            rounds.run_round(time_budget_seconds=30, checkpoint=cancel_once_all_work)
            assert [_alive(*process) for process in signed(1)] == [True] * 3, "PREMISE: three runs wait"
            if way == "close":
                rounds.close()
                assert not any(_alive(*process) for process in signed(1)), "closed at once, not on the way out"
                assert not rounds.open
                rounds.close()
            elif way == "the caller raises":
                raise _Stopped
            elif endless == 2:
                rounds.run_round(time_budget_seconds=30, checkpoint=cancel_once_all_work)
    processes = signed(1)
    assert len(processes) == 3, "PREMISE: every run signed in"
    assert not any(_alive(*process) for process in processes)


@pytest.mark.skipif("fork" not in multiprocessing.get_all_start_methods(), reason="the vanished parent is forked")
def test_waiting_runs_leave_when_their_parent_vanishes(tmp_path) -> None:
    """The parent can be killed with no time to close anything (the Tool's worker past its hard deadline). The runs that
    wait for its answer notice, and leave by themselves."""
    release, vanish = multiprocessing.get_context("fork").Pipe(duplex=False)

    def parent() -> None:
        rounds = seed_runs.SeedRounds(_pausing(dict.fromkeys((1, 2, 3), 9)), seeds=(1, 2, 3))
        runs = rounds.run_round(time_budget_seconds=5, window_seconds=30)
        (tmp_path / "waiting.part").write_text(json.dumps([[run.result.pid, run.result.born] for run in runs if run.paused]))
        (tmp_path / "waiting.part").rename(tmp_path / "waiting")
        release.recv()
        os._exit(0)  # as a kill: no ``close``, no exit handler

    def left(process: psutil.Process) -> bool:
        # Nobody of ours reaps an orphan: one that ended and waits for the system to collect it has left.
        try:
            return not process.is_running() or process.status() == psutil.STATUS_ZOMBIE
        except psutil.NoSuchProcess:
            return True

    def until(condition, seconds: float) -> bool:
        end = time.monotonic() + seconds
        while not (met := condition()) and time.monotonic() < end:
            time.sleep(0.02)
        return met

    middle = multiprocessing.get_context("fork").Process(target=parent)
    middle.start()
    waiting: list[psutil.Process] = []
    try:
        assert until((tmp_path / "waiting").exists, 30), "PREMISE: the first round ended"
        listed = json.loads((tmp_path / "waiting").read_text())
        waiting = [psutil.Process(pid) for pid, born in listed if _alive(pid, born)]
        assert len(waiting) == 3, "PREMISE: three runs wait for an answer"
        vanish.send("now")
        middle.join(timeout=30)
        assert middle.exitcode == 0, "PREMISE: the parent is gone"
        assert until(lambda: all(left(process) for process in waiting), 15), "a run still waits for a parent that is gone"
    finally:
        for process in waiting:
            if not left(process):
                process.kill()
        if middle.is_alive():
            middle.kill()
        middle.join(timeout=5)
        release.close()
        vanish.close()


# ---------------------------------------------------------------------------- PN-P1: the planner, a round at a time


def _grid(name: str):
    """A PAC of the synthetic grid: ``2x2`` closes in its second round, ``5x2`` stays open for several."""
    from backend.test_scripts.test_services._pac_synthetic_requests import V, make, scenario_of  # noqa: PLC0415 — beside its only use

    return scenario_of(make(**V[name]))[0]


def _pace(monkeypatch, *nodes: int, log=None) -> None:
    """Make every round stop on its nodes, never on the clock: ``nodes`` round by round, the last for all the later ones.
    The runs are forked, so they inherit it. With ``log``, a folder, each run writes down its process there."""
    real = planner.PausableSearch

    class Paced(real):
        def __init__(self, program, **options) -> None:
            super().__init__(program, **(options | {"node_limit": nodes[0]}))
            self.rounds_done = 0
            if log is not None:
                pid, born = _me()
                (log / str(pid)).write_text(json.dumps([pid, born]))

        def run_round(self, *args, **options):
            self.node_limit = nodes[min(self.rounds_done, len(nodes) - 1)]
            self.rounds_done += 1
            return super().run_round(*args, **options)

    monkeypatch.setattr(planner, "PausableSearch", Paced)


def _never_asked(result):
    raise AssertionError(f"asked about a final result: {result.result_state}, {result.proof.kind}")


def test_a_second_round_can_prove_what_the_first_did_not(monkeypatch) -> None:
    """The plan of the first round, not proven, goes to whoever answers; «go on» gives a second round, with its own limit,
    where the same searches close, and the plan comes back proven. Only then do the settings name the rounds."""
    _pace(monkeypatch, 1, 10_000)
    shown = []

    def go_on(result):
        shown.append(result)
        return planner.RoundBudget(time_budget_seconds=7, window_seconds=30)

    last = planner.plan_exact_scenario(_grid("2x2"), solver_time_budget_seconds=5, solver_window_seconds=30, seeds=(1, 2, 3), between_rounds=go_on).result
    assert [(result.result_state, result.proof.kind) for result in shown] == [("ready_incumbent", "not_proven")], "asked once"
    assert (last.result_state, last.proof.kind) == ("ready_incumbent", "optimal_proven")
    assert {(settings["time_budget"], settings.get("rounds")) for settings in _settings(shown[0])} == {("5", None)}
    assert {(settings["time_budget"], settings.get("rounds")) for settings in _settings(last)} == {("7", "2")}


def test_a_rebalancer_stopped_and_resumed_proves_the_plan_of_a_search_never_stopped(monkeypatch) -> None:
    """The Rebalancer with positions, as the PAC: four Assets held and bought in whole units, stopped at one node and then
    let go on. The answer is the one without rounds, down to the proof."""
    held = {"asset:a": 20, "asset:b": 27, "asset:c": 22, "asset:d": 31}
    scenario = cases.scenario(
        "held-whole-units",
        holdings={asset: cases.R(units) for asset, units in held.items()},
        cash=cases.R(2000),
        weights=dict.fromkeys(held, cases.R(1, 4)),
        prices={asset: cases.R(37 + 23 * rank) for rank, asset in enumerate(held)},
        whole_units=frozenset(held),
    )
    assert scenario.product == "rebalancer"
    never_stopped = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=10, solver_window_seconds=30, seeds=(1, 2, 3)).result
    assert never_stopped.proof.kind == "optimal_proven", "PREMISE: the search closes"

    _pace(monkeypatch, 1, 10_000)
    shown = []

    def go_on(result):
        shown.append(result)
        return planner.RoundBudget(time_budget_seconds=10, window_seconds=30)

    last = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=10, solver_window_seconds=30, seeds=(1, 2, 3), between_rounds=go_on).result
    assert [result.proof.kind for result in shown] == ["not_proven"], "PREMISE: stopped once"
    assert last.model_dump(exclude={"solver_evidence"}) == never_stopped.model_dump(exclude={"solver_evidence"})


def test_the_margin_never_grows_from_a_round_to_the_next(monkeypatch) -> None:
    """«Within X euros» only shrinks while the searches go on: the bounds never fall and the plan never gets worse."""
    _pace(monkeypatch, 1, 20)
    shown = []

    def three_times(result):
        shown.append(result)
        return planner.RoundBudget(time_budget_seconds=20, window_seconds=60) if len(shown) < 4 else None

    last = planner.plan_exact_scenario(_grid("5x2"), solver_time_budget_seconds=20, solver_window_seconds=60, seeds=(1, 2, 3), between_rounds=three_times).result
    assert len(shown) == 4, "PREMISE: the searches stay open for four rounds"
    assert last == shown[-1], "«this is fine» keeps the plan shown"
    margins = [None if result.proof.margin is None else Fraction(result.proof.margin.amount) for result in shown]
    assert None not in margins, f"PREMISE: every round bounds its plan: {margins}"
    assert margins == sorted(margins, reverse=True), [float(margin) for margin in margins]
    assert margins[-1] < margins[0], "and going on did shrink it"


@pytest.mark.parametrize("answer", ["fine", "raises"])
def test_stopping_after_a_round_keeps_its_plan_and_no_process(monkeypatch, tmp_path, answer: str) -> None:
    """«This is fine» publishes the very result that was shown. While the question is open the three searches wait in memory;
    once it is answered, or whoever answers fails, none is left."""
    _pace(monkeypatch, 1, log=tmp_path)
    shown = []

    def searches() -> list[bool]:
        return [_alive(*json.loads(path.read_text())) for path in tmp_path.iterdir()]

    def stop(result) -> None:
        shown.append(result)
        assert searches() == [True] * 3, "PREMISE: the searches wait for the answer"
        if answer == "raises":
            raise _Stopped

    with pytest.raises(_Stopped) if answer == "raises" else nullcontext():
        result = planner.plan_exact_scenario(_grid("2x2"), solver_time_budget_seconds=5, solver_window_seconds=30, seeds=(1, 2, 3), between_rounds=stop).result
        assert result == shown[0]
    assert len(shown) == 1
    assert searches() == [False] * 3


def test_a_plan_proven_at_once_is_never_put_to_the_question(monkeypatch) -> None:
    """The first round closes: the answer is the one without rounds, seed by seed, and nobody is asked."""
    scenario = _grid("5x1")
    # Nodes to spare: the round is ended by the proof.
    plain, asked = (planner.plan_exact_scenario(scenario, solver_time_budget_seconds=5, solver_window_seconds=30, seeds=(1, 2, 3), between_rounds=between).result for between in (None, _never_asked))
    assert (asked.result_state, asked.proof.kind) == ("ready_incumbent", "optimal_proven")
    assert asked.model_dump(exclude={"solver_evidence"}) == plain.model_dump(exclude={"solver_evidence"})
    assert _settings(asked) == _settings(plain)


@pytest.mark.parametrize("case", ["no plan", "impossible"])
def test_with_no_plan_to_show_nobody_is_asked(monkeypatch, case: str) -> None:
    """The question is about a plan. With none found, even with the searches still open, or with the request proven
    impossible, the answer is final, as without rounds."""
    if case == "no plan":
        scenario, state = _grid("2x2"), "ready_no_incumbent"
        _pace(monkeypatch, 1)
        paced = planner.PausableSearch

        class FindsNothing(paced):
            def run_round(self, *args, **options):
                run = super().run_round(*args, **options)
                assert self.open, "PREMISE: the search could go on"
                first = dataclasses.replace(run.stages[0], primal=None, absolute_gap=None, relative_gap=None)
                rest = [dataclasses.replace(stage, scip_status="not_reached", primal=None, dual=None, absolute_gap=None, relative_gap=None, solving_seconds=0.0, nodes=0) for stage in run.stages[1:]]
                return dataclasses.replace(run, outcome="no_incumbent", candidate=None, stages=(first, *rest))

        monkeypatch.setattr(planner, "PausableSearch", FindsNothing)
    else:
        scenario, state = _impossible_y(), "ready_infeasible"
    result = planner.plan_exact_scenario(scenario, solver_time_budget_seconds=5, solver_window_seconds=30, seeds=(1, 2, 3), between_rounds=_never_asked).result
    assert result.result_state == state


def _refuse_rounds(monkeypatch) -> None:
    """Fail a plan that builds a search that can go on, or runs that wait."""

    def refuse(*_args, **_options):
        raise AssertionError("a search that can go on, where one round is all there is")

    monkeypatch.setattr(planner, "PausableSearch", refuse)
    monkeypatch.setattr(planner, "SeedRounds", refuse)


def test_a_plan_of_the_wide_model_is_final_with_searches_still_open(monkeypatch) -> None:
    """Nothing can prove a plan of the wide model the best, so the question would come back for ever: it is final."""
    _pace(monkeypatch, 1)
    real = planner._merged_outcome
    monkeypatch.setattr(planner, "_merged_outcome", lambda runs, scenario: dataclasses.replace(real(runs, scenario), origin="wide"))
    result = planner.plan_exact_scenario(_grid("2x2"), solver_time_budget_seconds=5, solver_window_seconds=30, seeds=(1, 2, 3), between_rounds=_never_asked).result
    assert (result.result_state, result.proof.kind) == ("ready_incumbent", "not_proven"), "PREMISE: a prudent plan like this one would be asked about"


def test_without_an_answerer_the_search_is_todays(monkeypatch) -> None:
    """Nobody to ask between two rounds: no search that can go on is ever built, and the plan is today's."""
    _refuse_rounds(monkeypatch)
    result = planner.plan_exact_scenario(cases.t4(), solver_time_budget_seconds=5, seeds=(1, 2, 3)).result
    assert (result.result_state, result.proof.kind) == ("ready_incumbent", "optimal_proven")


@pytest.mark.parametrize("seeds", [(), (3,)], ids=["no seed", "one seed"])
def test_with_fewer_than_two_seeds_there_is_no_pause(monkeypatch, seeds: tuple) -> None:
    """One search alone is one round, even when it ends on a plan not proven with somebody to ask."""
    _refuse_rounds(monkeypatch)
    real = planner.solve_policy_program
    monkeypatch.setattr(planner, "solve_policy_program", lambda program, **options: real(program, **(options | {"node_limit": 1})))
    result = planner.plan_exact_scenario(_grid("2x2"), solver_time_budget_seconds=5, seeds=seeds, between_rounds=_never_asked).result
    assert (result.result_state, result.proof.kind) == ("ready_incumbent", "not_proven"), "PREMISE: a plan worth asking about"


@pytest.mark.parametrize("tool", ["pac", "rebalancer"])
def test_both_tools_pass_the_question_on(monkeypatch, tool: str) -> None:
    from types import SimpleNamespace  # noqa: PLC0415 — beside its only use

    from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER  # noqa: PLC0415
    from backend.app.schemas.pac_allocator.request import PacPlannerRequest  # noqa: PLC0415
    from backend.test_scripts.test_services import _reb_small_requests as requests  # noqa: PLC0415
    from backend.test_scripts.test_services._pac_synthetic_requests import V, make  # noqa: PLC0415

    seen = {}
    monkeypatch.setattr(planner, "plan_exact_scenario", lambda _scenario, **options: SimpleNamespace(result=seen.update(options)))
    if tool == "pac":
        planner.plan_pac_allocation(PacPlannerRequest.model_validate(make(**V["2x2"])), between_rounds=_never_asked)
    else:
        planner.plan_rebalancing(REBALANCER_TOOL_INPUT_ADAPTER.validate_python(requests.t4()), between_rounds=_never_asked)
    assert seen["between_rounds"] is _never_asked


# ---------------------------------------------------------------------------- PN-P2 of release 1.5: the plugin between two rounds


class _RoundsContext(ToolExecutionContext):
    """The job's context, with the engine windows it gave on record."""

    __slots__ = ("windows",)

    def claim_engine_window(self, *, post_engine_reserve_ms: int) -> ToolEngineWindow:
        window = super().claim_engine_window(post_engine_reserve_ms=post_engine_reserve_ms)
        self.windows.append(window.deadline)
        return window


class _Answerer:
    """Who answers the rounds: it keeps what it was shown, and gives each next round ``seconds`` until its soft deadline; with
    none left, the platform's «the calculation ends here»."""

    def __init__(self, *seconds: float) -> None:
        self.seconds = list(seconds)
        self.shown: list[object] = []

    def deliver(self, result):
        self.shown.append(result)
        if not self.seconds:
            raise ToolExecutionError("execution_limit", retryable=True)
        soft = time.monotonic() + self.seconds.pop(0)
        return soft, soft + 10


def _plan_with_rounds(monkeypatch, tool_code: str, rounds: _Answerer | None, engine):
    """The Tool's own ``compute`` of a plan, with ``engine`` in place of both Tools' planner."""
    from backend.app.schemas.pac_allocator.preview import REBALANCER_TOOL_INPUT_ADAPTER  # noqa: PLC0415
    from backend.app.schemas.pac_allocator.request import PacPlannerRequest  # noqa: PLC0415
    from backend.test_scripts.test_services import _reb_small_requests as requests  # noqa: PLC0415
    from backend.test_scripts.test_services._pac_synthetic_requests import V, make  # noqa: PLC0415

    monkeypatch.setattr(pac_plugin, "plan_pac_allocation", engine)
    monkeypatch.setattr(pac_plugin, "plan_rebalancing", engine)
    parameters = PacPlannerRequest.model_validate(make(**V["2x2"])) if tool_code == "pac_allocator" else REBALANCER_TOOL_INPUT_ADAPTER.validate_python(requests.t4())
    now = time.monotonic()
    context = _RoundsContext(execution_id="rounds", soft_deadline=now + 600, hard_deadline=now + 700, cancelled=lambda: False, engine_timeout_ms=65_000, rounds=rounds)
    context.windows = []
    return pac_plugin.PacAllocatorTool().compute(tool_code, parameters, context), context


@pytest.mark.parametrize("tool_code", ["pac_allocator", "portfolio_rebalancer"])
def test_the_plugin_asks_between_rounds_only_where_somebody_answers(monkeypatch, tool_code: str) -> None:
    """Without an answerer the engine gets none, and searches as today; with one, each round goes to the platform and comes
    back with a window claimed then, on the round's own deadlines."""
    seen: list[dict] = []

    def engine(_parameters, **options):
        seen.append(options)
        ask = options["between_rounds"]
        return "one round" if ask is None else [ask("the first plan"), ask("the second plan")]

    result, context = _plan_with_rounds(monkeypatch, tool_code, None, engine)
    assert (result, seen[-1]["between_rounds"], len(context.windows)) == ("one round", None, 1)

    answerer = _Answerer(600, 600)
    budgets, context = _plan_with_rounds(monkeypatch, tool_code, answerer, engine)
    assert answerer.shown == ["the first plan", "the second plan"]
    assert budgets == [planner.RoundBudget(time_budget_seconds=30.0, window_seconds=65.0)] * 2
    assert (seen[-1]["solver_time_budget_seconds"], seen[-1]["solver_window_seconds"]) == (30.0, 65.0), "the first round has the same limits"
    assert len(context.windows) == 3 and context.windows == sorted(context.windows), "one window a round, each from its own start"


@pytest.mark.parametrize("seconds", [(), (30.0,)], ids=["the platform ends it", "no whole window left"])
def test_a_pause_that_does_not_go_on_leaves_the_engine_as_a_platform_code(monkeypatch, seconds: tuple) -> None:
    """The platform closes the pause, or gives the round less than the engine's window: the engine sees the platform's own
    error, which leaves the Tool as it is, and nobody writes an engine failure in the log."""
    from structlog.testing import capture_logs  # noqa: PLC0415 — beside its only use

    ended: list[str] = []

    def engine(_parameters, **options):
        try:
            return options["between_rounds"]("a plan")
        finally:
            ended.append("the searches are freed")

    with capture_logs() as logs, pytest.raises(ToolExecutionError) as caught:
        _plan_with_rounds(monkeypatch, "pac_allocator", _Answerer(*seconds), engine)
    assert (caught.value.code, caught.value.retryable, ended) == ("execution_limit", True, ["the searches are freed"])
    assert [entry["event"] for entry in logs if entry["event"] == "PAC planner engine failure"] == []
