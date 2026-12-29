"""The server of ``test_calculation_shutdown.py``: a shared calculation behind a request, under the uvicorn CLI.

Never collected by pytest and never imported by the test process: it configures logging at import. The shutdown is the
app's own pieces, as ``app_lifespan`` wires them: the watchdog, the deadline, the pool's step, the child processes' step.
"""

from __future__ import annotations

import json
import os
import signal
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from backend.app.logging_config import configure_logging
from backend.app.services.platform import calculation_pool
from backend.app.services.platform.lifecycle import Step, run_shutdown_steps, run_startup_steps
from backend.app.services.platform.shutdown_budget import child_processes_step, install_shutdown_watchdog, shutdown_deadline
from backend.test_scripts.test_services._calculation_jobs import WORK, task

configure_logging("INFO", enable_file_logging=False)
# Whoever started the tests may ignore them: the readings must not depend on it
signal.signal(signal.SIGTERM, signal.SIG_DFL)

calculation_pool.cpu_count_usable, calculation_pool.one_core_only = lambda: 4, lambda: False
calculation_pool.memory_free_bytes = lambda: 1 << 34
calculation_pool.RESERVE_BYTES, calculation_pool.CHIEF_BYTES, calculation_pool.HELPER_BYTES = 0, 0, 1 << 20


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    await run_startup_steps((Step("shutdown-watchdog", lambda: install_shutdown_watchdog()),))
    try:
        yield
    finally:
        await run_shutdown_steps((Step("calculation-pool", lambda: calculation_pool.shutdown_calculation_pool()), child_processes_step()), shutdown_deadline())


app = FastAPI(lifespan=lifespan)


@app.get("/ping")
async def ping() -> dict:
    return {"pid": os.getpid(), "chief": list(calculation_pool._pool.process_ids) if calculation_pool._pool else []}


@app.post("/calculate")
async def calculate(request: Request) -> list[dict]:
    """``{"processes": n, "tasks": [[name, action, details], …]}``: the tasks are made here, so the server knows itself."""
    order = await request.json()
    answers = await calculation_pool.run_tasks(WORK, [task(name, action, **details) for name, action, details in order["tasks"]], max_processes=order["processes"])
    return [json.loads(answer) for answer in answers]
