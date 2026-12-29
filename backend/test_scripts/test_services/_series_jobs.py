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

from backend.app.services.assets import asset_series_job
from backend.app.services.signals.registry import SignalPluginRegistry

WHAT_IS_LOADED = f"{__name__}:what_is_loaded"
HOLD = f"{__name__}:hold"
#: Where ``hold`` signs and waits: every process of the job inherits the variable from the server.
FOLDER = "LF_SERIES_JOBS_FOLDER"
PATIENCE_SECONDS = 25.0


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
