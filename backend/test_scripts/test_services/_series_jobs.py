"""The stand-ins ``test_ai_export_processes.py`` shares out in place of an asset's real calculation.

Each imports the real job first, as the chief does before it forks: what a helper finds in memory is what the export's
helpers find.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import NoReturn

from backend.app.services.assets import asset_series_job
from backend.app.services.signals import execution
from backend.app.services.signals.annotations import SignalAnnotationService
from backend.app.services.signals.registry import SignalPluginRegistry

WHAT_IS_LOADED = f"{__name__}:what_is_loaded"
HOLD = f"{__name__}:hold"
#: Where ``hold`` signs and waits: every process of the job inherits the variable from the server.
FOLDER = "LF_SERIES_JOBS_FOLDER"
PATIENCE_SECONDS = 25.0
FAULTY = f"{__name__}:faulty"
#: Which part ``faulty`` breaks, and in which process it never does.
FAULT = "LF_SERIES_JOBS_FAULT"
#: The parts of an asset's calculation whose errors, of any class, become a piece of its answer.
PARTS = {
    "an indicator": (SignalPluginRegistry.get_plugin("EMA"), "compute"),
    "an indicator's plan": (SignalPluginRegistry.get_plugin("EMA"), "warmup_requirement"),
    "an indicator's inputs": (execution, "prepared_signal_inputs"),
    "the annotations": (SignalAnnotationService, "compute"),
}


def what_is_loaded(_task: bytes) -> bytes:
    """What this process has in memory before it computes anything."""
    return json.dumps({"pid": os.getpid(), "talib": "talib" in sys.modules, "plugins": len(SignalPluginRegistry._plugins)}).encode()


def hold(task: bytes) -> bytes:
    """Sign, wait for the test, then compute the real answer."""
    folder = Path(os.environ[FOLDER])
    (folder / f"{os.getpid()}.at-work").touch()
    deadline = time.monotonic() + PATIENCE_SECONDS
    while not (folder / "go").exists():
        if time.monotonic() >= deadline:
            raise TimeoutError("the task waited for something that never happened")
        time.sleep(0.01)
    return asset_series_job.compute(task)


def fails(*_: object, **__: object) -> NoReturn:
    """An error of the calculation, the same in every process."""
    raise RuntimeError("an invented fault of an indicator")


def _no_room(*_: object, **__: object) -> NoReturn:
    raise MemoryError("no room in this process")


def faulty(task: bytes) -> bytes:
    """The real calculation, one part of it broken in every process but the server, for lack of memory or as ``fails``."""
    fault = json.loads(os.environ[FAULT])
    if os.getpid() != fault["server"]:
        owner, name = PARTS[fault["part"]]
        setattr(owner, name, staticmethod(_no_room if fault["memory"] else fails))
    return asset_series_job.compute(task)
