"""The small tasks of ``test_calculation_pool.py``: each one is a JSON object, and its answer says which process did it.

Run in the server, in the chief and in its helpers. The module imports numpy on purpose, as the real calculations do: the
library opens one thread per CPU unless the process limited it first, and a chief with threads never forks.
"""

from __future__ import annotations

import contextlib
import gc
import json
import logging
import os
import signal
import stat
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from fcntl import F_GETFL, fcntl
from pathlib import Path

import numpy
import psutil

from backend.app.logging_config import get_logger
from backend.app.services.platform import calculation_chief

WORK = f"{__name__}:work"
#: No task waits longer, whatever became of its test.
PATIENCE_SECONDS = 25.0
_parked = threading.Event()
#: An answer nothing can pack.
STAYS = threading.Lock()


class TooMuch(ValueError):
    """An error of the calculation, with a class of its own."""


@dataclass(frozen=True)
class Told:
    """An answer that knows whether it was packed, to come from another process."""

    name: str
    pid: int
    packed: bool = False

    def __reduce__(self) -> tuple[type[Told], tuple[str, int, bool]]:
        return Told, (self.name, self.pid, True)


def _no_room(_: bytes) -> None:
    raise MemoryError


@dataclass(frozen=True)
class TooBig:
    """An answer that travels, and that nobody has the memory to open."""

    megabytes: int

    def __reduce__(self) -> tuple[Callable[[bytes], None], tuple[bytes]]:
        return _no_room, (bytes(self.megabytes * 1024 * 1024),)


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


def _begin_an_answer() -> None:
    """Send the first byte of an answer, and no more: this helper's own pipe is the only one it can write on."""
    for number in map(int, os.listdir("/proc/self/fd")):
        with contextlib.suppress(OSError):
            if number > 2 and stat.S_ISFIFO(os.fstat(number).st_mode) and fcntl(number, F_GETFL) & os.O_ACCMODE == os.O_WRONLY:
                os.write(number, b"\x00")


def _read_from(folder: Path, reading: str) -> None:
    """From now on this process finds one of its memory readings in the test's folder: a number, or nothing for «unknown».
    What it read is written beside, once for each time it looked; ``taken-back`` says that no more tasks are handed out."""

    def read(*_: object) -> int | None:
        found = (folder / reading).read_text(encoding="utf-8")
        with (folder / f"{reading}-read").open("a", encoding="utf-8") as told:
            told.write(f"{found or 'unknown'}\n")
        return int(found) if found else None

    takes_back = calculation_chief._Round._take_back

    def take_back(*crew_and_turns: object) -> None:
        takes_back(*crew_and_turns)
        (folder / "taken-back").touch()

    setattr(calculation_chief, reading, read)
    calculation_chief._Round._take_back = take_back


def _write(name: str, *, fail: bool) -> None:
    get_logger("a.calculation").warning("A line of a task", about=name)
    logging.getLogger("a.library").warning("a plain line of %s", name)
    if fail:
        raise MemoryError(name)


def _answer(order: dict) -> object:
    if order["action"] == "stay":
        return STAYS
    if order.get("whole"):
        return Told(order["name"], os.getpid())
    return json.dumps({"name": order["name"], "pid": os.getpid(), "parent": os.getppid(), "sum": int(numpy.arange(10).sum()), "cleanup": gc.get_threshold()}).encode()


def work(raw: bytes) -> object:
    order = json.loads(raw)
    action, away = order["action"], os.getpid() != order["server"]
    if action == "fail":
        raise TooMuch(order["name"])
    if action in ("write", "write-and-fail"):
        _write(order["name"], fail=action == "write-and-fail" and away)
    time.sleep(order.get("seconds", 0))
    if action == "die" and away:
        os.kill(os.getpid(), signal.SIGKILL)
    if action == "read-from" and away:
        _read_from(Path(order["folder"]), order["reading"])
    if action == "thread":
        threading.Thread(target=_parked.wait, daemon=True).start()
    if action in ("meet", "hold", "half") and away:
        folder = Path(order["folder"])
        if action == "half":
            _begin_an_answer()
        _sign(folder)
        if action == "meet":
            _until(lambda: len(list(folder.glob("*.json"))) >= order["count"])
        else:
            _until((folder / "go").exists)
    return TooBig(order["megabytes"]) if action == "too-big" and away else _answer(order)
