"""A Tool's worker ended with its helpers, on a server that runs in a container: its place comes back.

The Rebalancer and the PAC fork three searches. When their worker is ended first (the page is closed, the worker dies), the
searches lose their parent and become children of process 1, which in the container is the server itself. Until somebody
collects them they stay as ended processes and keep the number of their group in use, so the clean-up never saw the group
end: it gave up, and the calculation kept its place. After two of them no Tool answered until the server was restarted.

``test_tools_executor.py`` holds the same clean-up on an ordinary server. PURE: no database, no server, no port; every
process is started here. Each of the Rebalancer's two cases makes three real plans, about 7 s on a free machine.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import psutil
import pytest

from backend.app.services.tools import process_tree as tree_module
from backend.test_scripts.test_server_helper import TEST_SERVER_PLANNER_SEEDS
from backend.test_scripts.test_services._process_one import as_in_a_container

REPO_ROOT = Path(__file__).resolve().parents[3]
#: What a slow machine may need; reached only when the test fails.
PATIENCE_SECONDS = 120.0
#: Of the 5 s a plan has for its clean-up: a place that comes back by giving up on the clean-up would take them all.
AT_ONCE_SECONDS = 3.0

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="a process takes the duties of process 1 through prctl")


def _say(script: str, process_one: str, *arguments: str) -> dict:
    """Run ``script`` as the server of a container and return the JSON line it says."""
    ended = subprocess.run([sys.executable, "-c", *as_in_a_container(script, process_one=process_one), *arguments], cwd=REPO_ROOT, capture_output=True, text=True, timeout=PATIENCE_SECONDS)
    assert ended.returncode == 0, ended.stderr
    return json.loads(next(line for line in ended.stdout.splitlines() if line.startswith("{")))


CLEAN_UP = """
import json, multiprocessing, os, signal, sys, time
import psutil
from backend.app.services.tools.process_tree import OwnedProcessTree

def worker(ready):
    os.setsid()
    helpers = []
    for _ in range(2):
        helper = os.fork()
        if helper == 0:
            time.sleep(60)
            os._exit(0)
        helpers.append(helper)
    ready.send(helpers)
    time.sleep(60)

spawn = multiprocessing.get_context("fork")
mine, theirs = spawn.Pipe(duplex=False)
process = spawn.Process(target=worker, args=(theirs,))
process.start()
helpers = mine.recv()
tree = OwnedProcessTree(process)
tree.bind_started_process()
tree.confirm_session(pid=process.pid, group_id=process.pid, created_at=psutil.Process(process.pid).create_time())
if sys.argv[1] == "dies-first":
    tree.running_members()
    os.kill(process.pid, signal.SIGKILL)
asked = time.monotonic()
cleaned = tree.cleanup(asked + 5)
took = time.monotonic() - asked
left = [psutil.Process(pid).status() for pid in helpers if psutil.pid_exists(pid)]
print(json.dumps({"cleaned": cleaned, "took": took, "left": left}), flush=True)
"""


@pytest.mark.parametrize("worker", ["is-ended", "dies-first"])
@pytest.mark.parametrize("process_one", ["the-server", "another"])
def test_a_worker_ended_with_its_helpers_is_cleaned_up_whoever_is_process_1(process_one: str, worker: str) -> None:
    """The server collects the helpers when they are its own. When they belong to a process 1 that never does, they stay
    ended: they hold no memory and run nothing, so the clean-up is done."""
    said = _say(CLEAN_UP, process_one, worker)
    assert (said["cleaned"], said["left"]) == (True, [] if process_one == "the-server" else [psutil.STATUS_ZOMBIE] * 2)
    assert said["took"] < AT_ONCE_SECONDS


PLANS = """
import asyncio, json
import psutil
from backend.app.schemas.tools import ToolComputeBatchRequest, ToolComputeItem
from backend.app.services.tools.executor import ToolExecutor
from backend.app.services.tools.registry import ToolPluginRegistry
from backend.test_scripts.diagnostics.rebalancer_sales_probe import grid_request

async def main():
    executor = ToolExecutor(usable_cpus=3)
    tool = ToolPluginRegistry.get_definition("portfolio_rebalancer").descriptor
    identity = {key: getattr(tool, key) for key in ("tool_code", "contract_version", "implementation_version", "schema_fingerprint")}

    def plan(user, body):
        item = ToolComputeItem(correlation_id="plan", parameters=body, **identity)
        return asyncio.create_task(executor.compute(ToolComputeBatchRequest(request_id=user, items=[item]), principal_key=user))

    async def searches_at_work(work):
        while not work.done():
            for job in list(executor._jobs.values()):
                if not job.quarantined and job.tree is not None and len(job.tree.known) >= 4:  # the server has seen all of them
                    return psutil.Process(job.tree.root.pid)
            await asyncio.sleep(0.02)
        raise AssertionError(f"the plan ended before its searches: {work.exception() or work.result()}")

    lost = []
    for user, how in (("closes-the-page", "cancel"), ("loses-the-worker", "kill")):
        work = plan(user, grid_request(8, 2, 2, "is"))
        root = await searches_at_work(work)
        work.cancel() if how == "cancel" else root.kill()
        await asyncio.wait({work})
        while any(not job.quarantined for job in executor._jobs.values()):
            await asyncio.sleep(0.02)
        lost.append(executor.snapshot().degraded_lanes)
    answer = await asyncio.gather(plan("comes-after", grid_request(3, 2, 1, "io")), return_exceptions=True)
    after = getattr(answer[0], "results", None)
    print(json.dumps({"lost": lost, "after": after[0].status if after else repr(answer[0]), "pending": executor.snapshot().pending}), flush=True)
    await executor.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
"""


@pytest.mark.parametrize("process_one", ["the-server", "another"])
def test_plans_of_the_rebalancer_that_end_halfway_give_their_places_back(monkeypatch: pytest.MonkeyPatch, process_one: str) -> None:
    """Two places, two plans interrupted: without them the third user reads that the Tools are not available."""
    monkeypatch.setenv("LIBREFOLIO_PLANNER_SEEDS", ",".join(map(str, TEST_SERVER_PLANNER_SEEDS)))  # as the app: conftest asks for one
    assert _say(PLANS, process_one) == {"lost": [0, 0], "after": "success", "pending": 0}


def test_a_process_that_still_runs_in_the_group_is_never_taken_for_an_ended_one(monkeypatch: pytest.MonkeyPatch) -> None:
    """The worker is gone, one helper has ended, and another that nobody had seen still runs: the clean-up is not done."""
    ended, unseen = (SimpleNamespace(pid=pid, status=lambda status=status: status) for pid, status in ((102, psutil.STATUS_ZOMBIE), (103, psutil.STATUS_RUNNING)))
    listed = [ended, unseen]
    monkeypatch.setattr(tree_module.psutil, "process_iter", lambda *_: iter(listed))
    monkeypatch.setattr(tree_module.os, "getpgid", lambda pid: 101)
    tree = tree_module.OwnedProcessTree(SimpleNamespace(pid=101, exitcode=0))
    tree.group_id = 101
    assert tree._only_ended_left() is False
    listed.remove(unseen)
    assert tree._only_ended_left() is True
    listed.clear()
    assert tree._only_ended_left() is False, "nobody in the list proves nothing"
    listed.extend((ended, unseen))
    monkeypatch.setattr(tree_module.os, "getpgid", Mock(side_effect=(101, PermissionError)))
    assert tree._only_ended_left() is False, "a process whose group is hidden may be one of them"


@pytest.mark.parametrize(("killed_seconds_ago", "cleaned"), [(None, False), (0.0, False), (tree_module._COLLECT_SECONDS, True)], ids=["not-killed", "just-killed", "killed-a-while-ago"])
def test_process_1_has_its_time_to_collect_before_ended_processes_count_as_gone(monkeypatch: pytest.MonkeyPatch, killed_seconds_ago: float | None, cleaned: bool) -> None:
    """On an ordinary server the system collects them at once, and the clean-up waits for it, as it always did."""
    tree = tree_module.OwnedProcessTree(SimpleNamespace(pid=101, exitcode=0))
    monkeypatch.setattr(tree, "_group_exists", lambda: True)
    monkeypatch.setattr(tree, "_collect_orphans", lambda: None)
    monkeypatch.setattr(tree, "_only_ended_left", lambda: True)
    now = time.monotonic()
    tree.killed_at = None if killed_seconds_ago is None else now - killed_seconds_ago
    assert tree._wait_empty(now + 0.05) is cleaned
