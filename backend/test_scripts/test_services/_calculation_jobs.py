"""The small tasks of ``test_calculation_pool.py``: each one is a JSON object, and its answer says which process did it.

Run in the server, in the chief and in its helpers. The module imports numpy on purpose, as the real calculations do: the
library opens one thread per CPU unless the process limited it first, and a chief with threads never forks.
"""

from __future__ import annotations

import json
import os
import signal
import threading
import time
from pathlib import Path

import numpy
import psutil

WORK = f"{__name__}:work"
#: No task waits longer, whatever became of its test.
PATIENCE_SECONDS = 25.0
_parked = threading.Event()


class TooMuch(ValueError):
    """An error of the calculation, with a class of its own."""


def task(name: str, action: str = "tell", **details: object) -> bytes:
    """One task. ``server`` is the process that asks: what must happen in a process of its own never happens there."""
    return json.dumps({"name": name, "action": action, "server": os.getpid(), **details}).encode()


def _until(condition) -> None:
    deadline = time.monotonic() + PATIENCE_SECONDS
    while not condition():
        if time.monotonic() >= deadline:
            raise TimeoutError("the task waited for something that never happened")
        time.sleep(0.01)


def _sign(folder: Path) -> None:
    """Leave this process's number, and when it was born: a test must never take another one for it."""
    draft = folder / f".{os.getpid()}"
    draft.write_text(json.dumps({"pid": os.getpid(), "born": psutil.Process().create_time(), "parent": os.getppid()}), encoding="utf-8")
    draft.replace(folder / f"{os.getpid()}.json")


def work(raw: bytes) -> bytes:
    order = json.loads(raw)
    action, away = order["action"], os.getpid() != order["server"]
    if action == "text":
        return "not bytes"  # type: ignore[return-value]
    if action == "fail":
        raise TooMuch(order["name"])
    if action == "sleep":
        time.sleep(order["seconds"])
    if action == "die" and away:
        os.kill(os.getpid(), signal.SIGKILL)
    if action == "thread":
        threading.Thread(target=_parked.wait, daemon=True).start()
    if action in ("meet", "hold") and away:
        folder = Path(order["folder"])
        _sign(folder)
        if action == "meet":
            _until(lambda: len(list(folder.glob("*.json"))) >= order["count"])
        else:
            _until((folder / "go").exists)
    return json.dumps({"name": order["name"], "pid": os.getpid(), "parent": os.getppid(), "sum": int(numpy.arange(10).sum())}).encode()
