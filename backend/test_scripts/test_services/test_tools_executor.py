"""Tool lifecycle contracts: owned POSIX workers, pipes and deterministic gates.

This entire file requires a dedicated lifecycle lease, not a schemas/PURE slot.
It never starts the application or accesses a database. State-machine doubles
make cancellation/deadline races reproducible; separate cases use the real spawn
worker and process-tree supervisor. Emergency fixture cleanup is deliberately
after the assertions about production cleanup.
"""

from __future__ import annotations

import ast
import asyncio
import errno
import inspect
import logging
import os
import re
import signal
import struct
import threading
import time
from collections import deque
from collections.abc import Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import SimpleNamespace
from typing import Literal
from uuid import uuid4

import psutil
import pytest
import pytest_asyncio
import structlog
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field
from structlog.testing import capture_logs

from backend.app.api.v1 import tools as tools_api
from backend.app.api.v1.auth import get_current_user
from backend.app.logging_config import get_logger
from backend.app.schemas.tools import (
    ToolComputeBatchRequest,
    ToolComputeFailure,
    ToolComputeItem,
    ToolError,
    ToolItemMetrics,
    ToolMemoryMetrics,
    ToolOperationPolicy,
    ToolPlatformPolicy,
    ToolResourceMetrics,
)
from backend.app.services.tools import base as base_module
from backend.app.services.tools import executor as executor_module
from backend.app.services.tools import process_tree as tree_module
from backend.app.services.tools import resources as resources_module
from backend.app.services.tools import worker as worker_module
from backend.app.services.tools.base import ToolExecutionContext, ToolExecutionError, ToolPlugin
from backend.app.services.tools.executor import ToolExecutor
from backend.app.services.tools.registry import build_tool_definition
from backend.app.services.tools.rounds import JobRounds, RoundLimits, ToolRoundsChannel
from backend.app.services.tools.wire import LOG_FRAME_MAX_BYTES, decode_continue, decode_json, encode_continue, encode_json
from backend.app.services.tools.worker import PipeCancellation, ToolWorkerJob
from backend.test_scripts.test_services._tools_executor_fixtures import (
    FIXTURE_LOG_FLOOD_LINES,
    FIXTURE_PROGRESS_PHASES,
    FIXTURE_TOOL_CODE,
    FixtureOutput,
    FixturePlugin,
    FixtureRegistry,
    SpawnHandle,
    SpawnHarness,
)

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Tool lifecycle ownership requires POSIX process sessions")
_WAIT = 30.0


class _AliasedWorkerOutput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    status: Literal["ready"]
    text: str = Field(validation_alias="wire_text", serialization_alias="wire_text")


class _AliasedWorkerPlugin(FixturePlugin):
    services = (
        replace(
            FixturePlugin.services[0],
            tool_code="private_worker_alias",
            ui=FixturePlugin.services[0].ui.model_copy(
                update={
                    "component_key": "private-worker-alias",
                    "version": "2.0.0",
                }
            ),
            output_type=_AliasedWorkerOutput,
        ),
    )

    def compute(self, tool_code, parameters, context):
        assert tool_code == self.services[0].tool_code
        return _AliasedWorkerOutput.model_validate({"status": "ready", "wire_text": parameters.text})


class _PrimaryDispatchOutput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    service: Literal["private_worker_primary"]
    text: str


class _SecondaryDispatchOutput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    service: Literal["private_worker_secondary"]
    length: int


class _TwoServiceWorkerPlugin(ToolPlugin):
    contract_version = "3.2.1"
    implementation_version = "7.8.9"
    services = (
        replace(
            FixturePlugin.services[0],
            tool_code="private_worker_primary",
            ui=FixturePlugin.services[0].ui.model_copy(
                update={
                    "component_key": "private-worker-primary",
                    "version": "3.0.0",
                }
            ),
            output_type=_PrimaryDispatchOutput,
        ),
        replace(
            FixturePlugin.services[0],
            tool_code="private_worker_secondary",
            ui=FixturePlugin.services[0].ui.model_copy(
                update={
                    "component_key": "private-worker-secondary",
                    "version": "4.1.0",
                }
            ),
            output_type=_SecondaryDispatchOutput,
        ),
    )

    def compute(self, tool_code, parameters, context):
        context.checkpoint()
        if tool_code == "private_worker_primary":
            return _PrimaryDispatchOutput(service=tool_code, text=parameters.text)
        if tool_code == "private_worker_secondary":
            return _SecondaryDispatchOutput(service=tool_code, length=len(parameters.text))
        raise AssertionError(f"Worker dispatched an unknown private service: {tool_code}")


def _policy(**changes) -> ToolPlatformPolicy:
    """Leave generous real startup headroom; timeout races use explicit clocks."""
    values = {
        "workers": 2,
        "max_pending_items": 8,
        "max_pending_per_principal": 4,
        "queue_timeout_ms": 30_000,
        "engine_timeout_ms": 30_000,
        "job_timeout_ms": 60_000,
        "soft_timeout_ms": 50_000,
        "output_reserve_ms": 5_000,
        "cleanup_timeout_ms": 5_000,
        "request_timeout_ms": 120_000,
        "client_timeout_ms": 130_000,
        "memory_limit_bytes": 1_073_741_824,
    }
    values.update(changes)
    return ToolPlatformPolicy.model_validate(values)


def _item(correlation: str, scenario: str = "echo", **parameters) -> ToolComputeItem:
    descriptor = FixtureRegistry.get_definition(FIXTURE_TOOL_CODE).descriptor
    return ToolComputeItem(
        correlation_id=correlation,
        tool_code=descriptor.tool_code,
        contract_version=descriptor.contract_version,
        implementation_version=descriptor.implementation_version,
        schema_fingerprint=descriptor.schema_fingerprint,
        parameters={"operation": "exercise", "scenario": scenario, **parameters},
    )


def _batch(*items: ToolComputeItem) -> ToolComputeBatchRequest:
    return ToolComputeBatchRequest(request_id=uuid4().hex, items=list(items))


def _owned_job(item: ToolComputeItem | None = None, *, max_result_bytes: int = 262_144):
    item = item or _item("private-item")
    started = time.monotonic()
    spec = ToolWorkerJob(
        execution_id=uuid4().hex,
        tool_code=item.tool_code,
        contract_version=item.contract_version,
        implementation_version=item.implementation_version,
        schema_fingerprint=item.schema_fingerprint,
        parameters=encode_json(item.parameters),
        soft_deadline=started + 50,
        hard_deadline=started + 60,
        max_parameter_bytes=131_072,
        max_result_bytes=max_result_bytes,
        max_json_depth=32,
    )
    return executor_module._OwnedJob(spec, "private-principal", 0, started, started)


async def _until(predicate, description: str):
    """Poll a stated condition with a deadline, never delay before an assertion."""
    loop = asyncio.get_running_loop()
    result = loop.create_future()
    scheduled = None

    def inspect_condition():
        nonlocal scheduled
        if result.done():
            return
        try:
            value = predicate()
        except Exception as exc:
            result.set_exception(exc)
        else:
            if value:
                result.set_result(value)
            else:
                scheduled = loop.call_later(0.01, inspect_condition)

    inspect_condition()
    try:
        return await asyncio.wait_for(result, timeout=_WAIT)
    except TimeoutError as exc:
        raise AssertionError(f"Condition did not become true: {description}") from exc
    finally:
        if scheduled is not None:
            scheduled.cancel()


def _assert_native_termination(handle: SpawnHandle) -> None:
    assert handle.owned_identities, "A boot/identity barrier must precede termination assertions"
    for identity in handle.owned_identities:
        assert identity.current() is None, f"Production cleanup left {identity.role} {identity.pid} alive"
    # Every recorded sender is now terminated, so this drain is a real closing
    # barrier rather than a timing-dependent absence probe on a living worker.
    handle.drain()


async def _begin_worker(harness: SpawnHarness, *, stage: str | None = "compute") -> SpawnHandle:
    handle = await asyncio.to_thread(harness.next_handle, _WAIT)
    boot = await asyncio.to_thread(handle.receive, "boot", _WAIT)
    assert boot["execution_id"] == handle.execution_id
    assert handle.requested_daemon is False
    await asyncio.to_thread(handle.send, "start")
    if stage is not None:
        await asyncio.to_thread(handle.receive, stage, _WAIT)
    return handle


@dataclass
class _Runtime:
    harness: SpawnHarness
    executors: list[ToolExecutor] = field(default_factory=list)
    tasks: list[asyncio.Task] = field(default_factory=list)

    def executor(self, **policy_changes) -> ToolExecutor:
        value = ToolExecutor(_policy(**policy_changes), FixtureRegistry)
        self.executors.append(value)
        return value

    def compute(self, executor: ToolExecutor, batch: ToolComputeBatchRequest, principal: str = "private-principal") -> asyncio.Task:
        task = asyncio.create_task(executor.compute(batch, principal_key=principal))
        self.tasks.append(task)
        return task


@pytest_asyncio.fixture
async def runtime(monkeypatch):
    harness = SpawnHarness()
    # Replace only this module's binding, not multiprocessing.get_context globally.
    monkeypatch.setattr(executor_module, "multiprocessing", harness)
    owned = _Runtime(harness)
    try:
        yield owned
    finally:
        for task in owned.tasks:
            if not task.done():
                task.cancel()
        try:
            for executor in owned.executors:
                await executor.shutdown()
        finally:
            try:
                await asyncio.to_thread(harness.cleanup)
            finally:
                if owned.tasks:
                    await asyncio.wait_for(asyncio.gather(*owned.tasks, return_exceptions=True), timeout=_WAIT)
                io_tasks = {job.io_task for executor in owned.executors for job in executor._jobs.values() if job.io_task is not None}
                if io_tasks:
                    await asyncio.wait_for(asyncio.gather(*io_tasks, return_exceptions=True), timeout=_WAIT)


class _Clock:
    def __init__(self, now: float):
        self.now = now

    def monotonic(self) -> float:
        return self.now


def test_engine_window_starts_when_full_engine_and_post_processing_budget_remain(monkeypatch):
    clock = _Clock(100.0)
    monkeypatch.setattr(base_module, "time", clock)
    context = ToolExecutionContext(
        execution_id="owned-engine-window",
        soft_deadline=105.0,
        hard_deadline=106.0,
        cancelled=lambda: False,
        engine_timeout_ms=4_000,
    )

    window = context.claim_engine_window(post_engine_reserve_ms=1_000)

    assert window.timeout_ms == 4_000
    assert window.post_engine_reserve_ms == 1_000
    assert window.deadline == 104.0


@pytest.mark.parametrize(
    ("cancelled", "remaining_ms"),
    [
        pytest.param(True, 10_000, id="disconnect-before-engine-start"),
        pytest.param(False, 4_000, id="insufficient-soft-wall"),
    ],
)
def test_engine_window_rejects_before_engine_start_when_cancelled_or_budget_cannot_fit(
    monkeypatch,
    cancelled,
    remaining_ms,
):
    clock = _Clock(100.0)
    monkeypatch.setattr(base_module, "time", clock)
    context = ToolExecutionContext(
        execution_id="owned-rejected-engine-window",
        soft_deadline=clock.now + remaining_ms / 1_000,
        hard_deadline=clock.now + 20,
        cancelled=lambda: cancelled,
        engine_timeout_ms=4_000,
    )
    engine_starts = []

    def start_engine():
        window = context.claim_engine_window(post_engine_reserve_ms=1_000)
        engine_starts.append(window)

    with pytest.raises(ToolExecutionError) as caught:
        start_engine()

    assert caught.value.code == "execution_limit"
    assert caught.value.retryable is True
    assert engine_starts == []


class _AccountingOwner:
    """No native processes: an event-gated completion source for quota races."""

    def __init__(self, *, cleaned: bool = True, tree=None):
        self.release = threading.Event()
        self.entered = threading.Condition()
        self.jobs = []
        self.cleaned = cleaned
        self.tree = tree

    def __call__(self, job, registry_class, cleanup_ms, resource_controller=None):
        if self.tree is not None:
            job.tree = self.tree
        with self.entered:
            self.jobs.append(job)
            self.entered.notify_all()
        if not self.release.wait(_WAIT):
            raise AssertionError("The test did not release its accounting owner")
        error = None if self.cleaned else ToolError(code="cleanup_failed", retryable=False)
        value = FixtureOutput(status="ready", text="private", pid=1, execution_id=job.spec.execution_id).model_dump()
        return executor_module._Outcome(value if self.cleaned else None, error, ToolItemMetrics(), self.cleaned)

    def wait_for_jobs(self, count: int):
        with self.entered:
            if not self.entered.wait_for(lambda: len(self.jobs) >= count, timeout=_WAIT):
                raise AssertionError(f"Expected {count} owned accounting jobs, received {len(self.jobs)}")
            return tuple(self.jobs)


@asynccontextmanager
async def _accounting_executor(monkeypatch, *, policy=None, owner=None):
    owner = owner or _AccountingOwner()
    executor = ToolExecutor(policy or _policy(), FixtureRegistry)
    monkeypatch.setattr(executor_module, "_run_owned_job", owner)
    try:
        yield executor, owner
    finally:
        owner.release.set()
        await executor.shutdown()
        io_tasks = [job.io_task for job in owner.jobs if job.io_task is not None]
        if io_tasks:
            await asyncio.wait_for(asyncio.gather(*io_tasks, return_exceptions=True), timeout=_WAIT)


_GIB = 1_073_741_824


class _PerJobOwner:
    """Release independently identified jobs without starting native processes."""

    def __init__(self):
        self._condition = threading.Condition()
        self._gates: dict[str, threading.Event] = {}
        self.jobs = []

    def __call__(self, job, registry_class, cleanup_ms, resource_controller=None):
        gate = threading.Event()
        with self._condition:
            self._gates[job.spec.execution_id] = gate
            self.jobs.append(job)
            self._condition.notify_all()
        if not gate.wait(_WAIT):
            raise AssertionError(f"The test did not release execution {job.spec.execution_id}")
        metrics = ToolItemMetrics(
            total_ms=7,
            resources=ToolResourceMetrics(
                memory=ToolMemoryMetrics(
                    mode="process_tree_observed",
                    limit_bytes=job.spec.memory_limit_bytes,
                    peak_observed_bytes=job.spec.memory_limit_bytes // 2,
                )
            ),
        )
        value = FixtureOutput(
            status="ready",
            text="private",
            pid=1,
            execution_id=job.spec.execution_id,
        ).model_dump()
        return executor_module._Outcome(value, None, metrics, True)

    def wait_for_jobs(self, count: int):
        with self._condition:
            if not self._condition.wait_for(lambda: len(self.jobs) >= count, timeout=_WAIT):
                raise AssertionError(f"Expected {count} owned jobs, received {len(self.jobs)}")
            return tuple(self.jobs)

    def release_job(self, job) -> None:
        with self._condition:
            self._gates[job.spec.execution_id].set()

    def release_all(self) -> None:
        with self._condition:
            for gate in self._gates.values():
                gate.set()


class _ImmediateOutcomeOwner:
    def __init__(self, code: str, *, retryable: bool):
        self.code = code
        self.retryable = retryable

    def __call__(self, job, registry_class, cleanup_ms, resource_controller=None):
        metrics = ToolItemMetrics(
            total_ms=7,
            resources=ToolResourceMetrics(
                memory=ToolMemoryMetrics(
                    mode="process_tree_observed",
                    limit_bytes=job.spec.memory_limit_bytes,
                    peak_observed_bytes=536_870_912,
                )
            ),
        )
        return executor_module._Outcome(
            None,
            ToolError(code=self.code, retryable=self.retryable),
            metrics,
            True,
        )


class _CancellationOwner:
    def __init__(self):
        self._condition = threading.Condition()
        self.job = None

    def __call__(self, job, registry_class, cleanup_ms, resource_controller=None):
        with self._condition:
            self.job = job
            self._condition.notify_all()
        if not job.cancel.wait(_WAIT):
            raise AssertionError("Executor cancellation did not reach the physical owner")
        return executor_module._Outcome(
            None,
            ToolError(code="execution_limit", retryable=True),
            ToolItemMetrics(
                total_ms=7,
                resources=ToolResourceMetrics(
                    memory=ToolMemoryMetrics(
                        mode="process_tree_observed",
                        limit_bytes=job.spec.memory_limit_bytes,
                        peak_observed_bytes=0,
                    )
                ),
            ),
            True,
        )

    def wait_for_job(self):
        with self._condition:
            if not self._condition.wait_for(lambda: self.job is not None, timeout=_WAIT):
                raise AssertionError("Executor did not start the owned job")
            return self.job


class _PolicyExecutor(ToolExecutor):
    def __init__(self, policy, operations):
        super().__init__(policy, FixtureRegistry)
        self.operations = operations

    def _operation(self, item, snapshot):
        operation = item.parameters.get("operation") if isinstance(item.parameters, dict) else None
        try:
            return executor_module.effective_operation(
                self.operations[operation],
                self.policy,
            )
        except KeyError as exc:
            raise ToolExecutionError("invalid_parameters") from exc


class _TwoLaneNoWaitQueue:
    """Two immediate grants; later callers deterministically observe expiry."""

    def __init__(self, clock):
        self._lanes = deque((0, 1))
        self._clock = clock

    async def get(self):
        if self._lanes:
            return self._lanes.popleft()
        self._clock.now = 105.0
        raise TimeoutError

    def put_nowait(self, lane):
        self._lanes.append(lane)

    def qsize(self):
        return len(self._lanes)


def _policy_item(correlation: str, operation: str) -> ToolComputeItem:
    return _item(correlation, text=correlation).model_copy(
        update={
            "parameters": {
                "operation": operation,
                "scenario": "echo",
                "text": correlation,
            }
        }
    )


@pytest.mark.asyncio
async def test_two_lane_pool_accounts_zero_one_and_two_gibibyte_reservations(monkeypatch):
    owner = _PerJobOwner()
    executor = ToolExecutor(_policy(workers=2, memory_limit_bytes=_GIB), FixtureRegistry)
    monkeypatch.setattr(executor_module, "_run_owned_job", owner)
    first = second = None
    try:
        empty = executor.snapshot()
        assert empty.resources.memory_capacity_bytes == 2 * _GIB
        assert empty.resources.memory_reserved_bytes == 0

        first = asyncio.create_task(
            executor.compute(
                _batch(_item("reservation-one")),
                principal_key="reservation-principal-one",
            )
        )
        (first_job,) = await asyncio.to_thread(owner.wait_for_jobs, 1)
        one = executor.snapshot()
        assert (one.active, one.pending) == (1, 1)
        assert one.resources.memory_capacity_bytes == 2 * _GIB
        assert one.resources.memory_reserved_bytes == _GIB

        second = asyncio.create_task(
            executor.compute(
                _batch(_item("reservation-two")),
                principal_key="reservation-principal-two",
            )
        )
        jobs = await asyncio.to_thread(owner.wait_for_jobs, 2)
        second_job = next(job for job in jobs if job.spec.execution_id != first_job.spec.execution_id)
        full = executor.snapshot()
        assert (full.active, full.pending) == (2, 2)
        assert full.resources.memory_capacity_bytes == 2 * _GIB
        assert full.resources.memory_reserved_bytes == 2 * _GIB

        owner.release_job(first_job)
        first_response = await asyncio.wait_for(first, timeout=_WAIT)
        assert first_response.success_count == 1
        await _until(
            lambda: executor.snapshot().resources.memory_reserved_bytes == _GIB,
            "one memory reservation released after proven cleanup",
        )

        owner.release_job(second_job)
        second_response = await asyncio.wait_for(second, timeout=_WAIT)
        assert second_response.success_count == 1
        await _until(
            lambda: executor.snapshot().resources.memory_reserved_bytes == 0,
            "all memory reservations released after proven cleanup",
        )
        assert executor.snapshot().active == 0
        assert executor._available.qsize() == 2
    finally:
        owner.release_all()
        for task in (first, second):
            if task is not None and not task.done():
                task.cancel()
        await asyncio.gather(
            *(task for task in (first, second) if task is not None),
            return_exceptions=True,
        )
        await executor.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("code", "retryable"),
    [
        pytest.param("execution_timeout", True, id="hard-timeout"),
        pytest.param("memory_limit", False, id="oom"),
        pytest.param("worker_crashed", False, id="crash"),
    ],
)
async def test_terminal_resource_failures_remain_platform_errors_and_release_reservation(
    monkeypatch,
    code,
    retryable,
):
    executor = ToolExecutor(_policy(workers=2, memory_limit_bytes=_GIB), FixtureRegistry)
    monkeypatch.setattr(
        executor_module,
        "_run_owned_job",
        _ImmediateOutcomeOwner(code, retryable=retryable),
    )
    try:
        response = await executor.compute(
            _batch(_item(f"terminal-{code}")),
            principal_key=f"terminal-principal-{code}",
        )
        (result,) = response.results
        assert isinstance(result, ToolComputeFailure)
        assert result.status == "error"
        assert result.error.code == code
        assert result.error.retryable is retryable
        assert "result" not in result.model_dump(mode="json")
        assert result.metrics.total_ms == 7
        assert result.metrics.resources is not None
        assert result.metrics.resources.memory.model_dump(mode="json") == {
            "mode": "process_tree_observed",
            "limit_bytes": _GIB,
            "peak_observed_bytes": 536_870_912,
        }
        await _until(
            lambda: executor.snapshot().resources.memory_reserved_bytes == 0,
            f"{code} released its memory reservation after cleanup",
        )
        assert executor.snapshot().active == 0
        assert executor._available.qsize() == 2
    finally:
        await executor.shutdown()


@pytest.mark.asyncio
async def test_cancelled_compute_propagates_to_owner_and_releases_memory_only_after_cleanup(
    monkeypatch,
):
    owner = _CancellationOwner()
    executor = ToolExecutor(_policy(workers=1, memory_limit_bytes=_GIB), FixtureRegistry)
    monkeypatch.setattr(executor_module, "_run_owned_job", owner)
    task = asyncio.create_task(
        executor.compute(
            _batch(_item("disconnect-owned")),
            principal_key="disconnect-principal",
        )
    )
    try:
        job = await asyncio.to_thread(owner.wait_for_job)
        active = executor.snapshot()
        assert active.resources.memory_capacity_bytes == _GIB
        assert active.resources.memory_reserved_bytes == _GIB

        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

        assert job.cancel.is_set()
        await _until(
            lambda: executor.snapshot().resources.memory_reserved_bytes == 0,
            "disconnect cleanup released the memory reservation",
        )
        assert executor.snapshot().active == 0
        assert executor._available.qsize() == 1
    finally:
        if owner.job is not None:
            owner.job.cancel.set()
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await executor.shutdown()


@pytest.mark.asyncio
async def test_mixed_policy_batch_uses_longest_outer_budget_and_keeps_item_deadlines(
    monkeypatch,
):
    short = ToolOperationPolicy(
        operation="short",
        queue_timeout_ms=1_000,
    )
    long = ToolOperationPolicy(
        operation="long",
        queue_timeout_ms=5_000,
        engine_timeout_ms=30_000,
        job_timeout_ms=45_000,
        soft_timeout_ms=44_000,
        cleanup_timeout_ms=5_000,
        request_timeout_ms=60_000,
        client_timeout_ms=66_000,
    )
    executor = _PolicyExecutor(
        ToolPlatformPolicy(),
        {"short": short, "long": long},
    )
    owner = _PerJobOwner()
    clock = _Clock(100.0)
    monkeypatch.setattr(executor_module, "_run_owned_job", owner)
    monkeypatch.setattr(executor_module, "time", clock)
    batch = _batch(
        _policy_item("mixed-short", "short"),
        _policy_item("mixed-long", "long"),
    )
    task = None
    try:
        snapshot = FixtureRegistry.get_snapshot()
        assert executor.batch_request_timeout_ms(batch, snapshot) == 60_000
        effective_by_operation = {item.parameters["operation"]: executor._operation(item, snapshot) for item in batch.items}
        assert max(policy.client_timeout_ms for policy in effective_by_operation.values()) == 66_000
        assert effective_by_operation["short"].queue_timeout_ms == 1_000
        assert effective_by_operation["long"].queue_timeout_ms == 5_000

        task = asyncio.create_task(
            executor.compute(
                batch,
                principal_key="mixed-policy-principal",
                request_started=clock.now,
            )
        )
        jobs = await asyncio.to_thread(owner.wait_for_jobs, 2)
        by_operation = {decode_json(job.spec.parameters)["operation"]: job for job in jobs}
        assert by_operation["short"].spec.hard_deadline == 105.0
        assert by_operation["short"].spec.soft_deadline == 104.0
        assert by_operation["long"].spec.hard_deadline == 145.0
        assert by_operation["long"].spec.soft_deadline == 144.0
        assert by_operation["short"].spec.engine_timeout_ms == 4_000
        assert by_operation["long"].spec.engine_timeout_ms == 30_000
        assert by_operation["short"].spec.soft_timeout_ms == 4_000
        assert by_operation["long"].spec.soft_timeout_ms == 44_000

        owner.release_all()
        response = await asyncio.wait_for(task, timeout=_WAIT)
        assert {result.correlation_id for result in response.results} == {
            "mixed-short",
            "mixed-long",
        }
        assert all(result.status == "success" for result in response.results)
    finally:
        owner.release_all()
        if task is not None and not task.done():
            task.cancel()
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)
        await executor.shutdown()


@pytest.mark.asyncio
async def test_four_long_items_on_two_lanes_timeout_the_second_wave_without_clock_wait(
    monkeypatch,
):
    long = ToolOperationPolicy(
        operation="long",
        queue_timeout_ms=5_000,
        engine_timeout_ms=30_000,
        job_timeout_ms=45_000,
        soft_timeout_ms=44_000,
        cleanup_timeout_ms=5_000,
        request_timeout_ms=60_000,
        client_timeout_ms=66_000,
    )
    executor = _PolicyExecutor(
        ToolPlatformPolicy(),
        {"long": long},
    )
    clock = _Clock(100.0)
    executor._available = _TwoLaneNoWaitQueue(clock)
    owner = _AccountingOwner()
    monkeypatch.setattr(executor_module, "_run_owned_job", owner)
    monkeypatch.setattr(executor_module, "time", clock)
    correlations = {
        "long-alpha",
        "long-beta",
        "long-gamma",
        "long-delta",
    }
    task = asyncio.create_task(
        executor.compute(
            _batch(*(_policy_item(correlation, "long") for correlation in correlations)),
            principal_key="four-long-principal",
        )
    )
    try:
        jobs = await asyncio.to_thread(owner.wait_for_jobs, 2)
        started = {decode_json(job.spec.parameters)["text"] for job in jobs}
        assert len(started) == 2
        assert clock.now == 105.0
        owner.release.set()
        response = await asyncio.wait_for(task, timeout=_WAIT)
        successes = {result.correlation_id for result in response.results if result.status == "success"}
        queue_timeouts = {result.correlation_id for result in response.results if result.status == "error" and result.error.code == "queue_timeout"}
        assert successes == started
        assert queue_timeouts == correlations - started
        assert all(result.execution_id is None for result in response.results if result.correlation_id in queue_timeouts)
        assert all(result.metrics.queue_wait_ms == 5_000 and result.metrics.total_ms == 5_000 for result in response.results if result.correlation_id in queue_timeouts)
        assert long.queue_timeout_ms == 5_000
        await _until(
            lambda: executor.snapshot().resources.memory_reserved_bytes == 0,
            "first wave released both reservations",
        )
        assert executor._available.qsize() == 2
    finally:
        owner.release.set()
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await executor.shutdown()


@pytest.mark.asyncio
async def test_independent_lanes_run_identical_items_without_coalescing(runtime):
    executor = runtime.executor()
    task = runtime.compute(executor, _batch(_item("owned-a", "hold"), _item("owned-b", "hold")))
    handles = [await _begin_worker(runtime.harness) for _ in range(2)]

    # Both real computes are blocked at their own control pipe simultaneously.
    assert len({handle.execution_id for handle in handles}) == 2
    roots = {identity.pid for handle in handles for identity in handle.owned_identities if identity.role == "root"}
    assert len(roots) == 2
    assert executor.snapshot().active == 2
    assert executor.snapshot().pending == 2
    for handle in handles:
        compute_frames = [frame for frame in handle.frames if frame["kind"] == "compute"]
        assert [frame["tool_code"] for frame in compute_frames] == [FIXTURE_TOOL_CODE]
        await asyncio.to_thread(handle.send, "release")

    response = await asyncio.wait_for(task, timeout=_WAIT)
    assert [result.correlation_id for result in response.results] == ["owned-a", "owned-b"]
    assert {result.execution_id for result in response.results} == {handle.execution_id for handle in handles}
    assert response.success_count == 2
    assert response.failed_count == 0
    for result in response.results:
        assert result.result["execution_id"] == result.execution_id
        assert result.result["pid"] in roots
    for handle in handles:
        await asyncio.to_thread(_assert_native_termination, handle)
    await _until(lambda: executor.snapshot().pending == 0, "all physical job credits returned")
    assert executor.snapshot().active == 0
    assert executor.snapshot().degraded_lanes == 0


@pytest.mark.asyncio
async def test_parameters_over_the_operation_limit_answer_an_item_error_and_start_nothing(runtime):
    """The planner's preview words a refused scenario by this code (PN §9.30): the batch answers it, it does not fail."""
    executor = runtime.executor(max_parameter_bytes=1_024)

    response = await asyncio.wait_for(runtime.compute(executor, _batch(_item("owned-oversize", text="x" * 1_024))), timeout=_WAIT)

    [result] = response.results
    assert (result.status, result.error.code, result.execution_id) == ("error", "input_limit_exceeded", None)


@pytest.mark.asyncio
async def test_out_of_order_completion_preserves_request_order_and_correlation(runtime):
    executor = runtime.executor()
    task = runtime.compute(
        executor,
        _batch(_item("owned-first", "hold", text="first"), _item("owned-second", "hold", text="second")),
    )
    handles = [await _begin_worker(runtime.harness) for _ in range(2)]
    by_text = {decode_json(executor._jobs[handle.execution_id].spec.parameters)["text"]: handle for handle in handles}
    await asyncio.to_thread(by_text["second"].send, "release")
    await _until(lambda: executor.snapshot().completed == 1, "second physical item completed while first remains gated")
    await asyncio.to_thread(_assert_native_termination, by_text["second"])
    assert not task.done(), "The batch must still wait for its explicitly gated first item"
    await asyncio.to_thread(by_text["first"].send, "release")

    response = await asyncio.wait_for(task, timeout=_WAIT)
    assert [result.correlation_id for result in response.results] == ["owned-first", "owned-second"]
    by_correlation = {result.correlation_id: result for result in response.results}
    for correlation, text in (("owned-first", "first"), ("owned-second", "second")):
        result = by_correlation[correlation]
        assert result.status == "success"
        assert result.execution_id == by_text[text].execution_id
        assert result.result["text"] == text
    await asyncio.to_thread(_assert_native_termination, by_text["first"])


@pytest.mark.asyncio
async def test_batch_principal_and_global_quotas_do_not_consume_rejected_credit(monkeypatch):
    policy = _policy(workers=2, max_pending_items=4, max_pending_per_principal=2)
    async with _accounting_executor(monkeypatch, policy=policy) as (executor, owner):
        first = asyncio.create_task(executor.compute(_batch(_item("first-a"), _item("first-b")), principal_key="owned-first"))
        second = None
        try:
            await asyncio.to_thread(owner.wait_for_jobs, 2)
            before = executor.snapshot()
            with pytest.raises(ToolExecutionError) as same_principal:
                await executor.compute(_batch(_item("rejected-same")), principal_key="owned-first")
            assert same_principal.value.code == "queue_full"
            assert same_principal.value.retryable is True
            assert executor.snapshot() == before

            second = asyncio.create_task(executor.compute(_batch(_item("second-a"), _item("second-b")), principal_key="owned-second"))
            await _until(lambda: executor.snapshot().pending == 4 and executor.snapshot().queued == 2, "second principal queued behind two occupied lanes")
            before = executor.snapshot()
            with pytest.raises(ToolExecutionError) as global_capacity:
                await executor.compute(_batch(_item("rejected-global")), principal_key="owned-third")
            assert global_capacity.value.code == "queue_full"
            assert executor.snapshot() == before

            second.cancel()
            with pytest.raises(asyncio.CancelledError):
                await second
            await _until(lambda: executor.snapshot().pending == 2 and executor.snapshot().queued == 0, "only cancelled queued tickets released")
            assert executor.snapshot().active == 2
            assert len(owner.jobs) == 2
            owner.release.set()
            response = await asyncio.wait_for(first, timeout=_WAIT)
            assert response.success_count == 2
            await _until(lambda: executor.snapshot().pending == 0, "all owned quota credits returned once")
        finally:
            owner.release.set()
            for task in (first, second):
                if task is not None and not task.done():
                    task.cancel()
            await asyncio.gather(*(task for task in (first, second) if task is not None), return_exceptions=True)


@pytest.mark.asyncio
async def test_per_principal_item_limit_is_checked_before_any_job(monkeypatch):
    async with _accounting_executor(monkeypatch, policy=_policy(max_pending_per_principal=1)) as (executor, owner):
        with pytest.raises(ToolExecutionError) as caught:
            await executor.compute(_batch(_item("owned-a"), _item("owned-b")), principal_key="owned-principal")
        assert caught.value.code == "queue_full"
        assert executor.snapshot().pending == 0
        assert executor.snapshot().active == 0
        assert owner.jobs == []


@pytest.mark.asyncio
async def test_cancellation_before_item_body_returns_every_ticket_exactly_once():
    entered = []

    class CancelBeforeStartExecutor(ToolExecutor):
        def _admit(self, principal_key, count):
            admitted = super()._admit(principal_key, count)

            def cancel_registered_items():
                for task in tuple(self._items):
                    task.cancel()

            # This callback is queued before compute schedules the item bodies.
            asyncio.get_running_loop().call_soon(cancel_registered_items)
            return admitted

        async def _run_item(self, *args, **kwargs):
            entered.append(True)
            return await super()._run_item(*args, **kwargs)

    executor = CancelBeforeStartExecutor(_policy(), FixtureRegistry)
    try:
        with pytest.raises(asyncio.CancelledError):
            await executor.compute(_batch(_item("owned-a"), _item("owned-b")), principal_key="owned-principal")
        await _until(lambda: executor.snapshot().completed == 2, "both cancelled task callbacks completed")
        assert entered == []
        snapshot = executor.snapshot()
        assert (snapshot.pending, snapshot.active, snapshot.queued, snapshot.failed) == (0, 0, 0, 2)
        assert not executor._items
        assert not executor._principals
        assert not executor._batches
        assert executor._available.qsize() == executor.policy.workers
    finally:
        await executor.shutdown()


@pytest.mark.asyncio
async def test_queued_items_keep_the_common_admission_deadline(monkeypatch):
    clock = _Clock(100.0)
    monkeypatch.setattr(executor_module, "time", clock)
    async with _accounting_executor(monkeypatch, policy=_policy(workers=1)) as (executor, owner):
        task = asyncio.create_task(executor.compute(_batch(_item("owned-first"), _item("owned-queued")), principal_key="owned-principal"))
        try:
            (job,) = await asyncio.to_thread(owner.wait_for_jobs, 1)
            assert job.admitted_at == 100.0
            await _until(lambda: executor.snapshot().queued == 1, "second item waiting on the occupied lane")
            clock.now = 131.0
            owner.release.set()
            response = await asyncio.wait_for(task, timeout=_WAIT)
            by_id = {item.correlation_id: item for item in response.results}
            assert by_id["owned-first"].status == "success"
            assert by_id["owned-queued"].status == "error"
            assert by_id["owned-queued"].error.code == "queue_timeout"
            assert by_id["owned-queued"].execution_id is None
            assert len(owner.jobs) == 1
            await _until(lambda: executor.snapshot().pending == 0, "expired queued ticket returned its credit")
            assert executor._available.qsize() == 1
        finally:
            owner.release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("request_started", "hard", "soft"),
    [pytest.param(98.0, 102.0, 101.5, id="the-job-s-own-time"), pytest.param(97.0, 101.0, 100.5, id="less-than-the-job-s-time")],
)
async def test_request_origin_caps_job_deadlines_before_startup(monkeypatch, request_started, hard, soft):
    """What is left of the request caps both deadlines. The soft one is the latest moment, the hard one less the output's
    reserve, whatever the start takes; the calculation's own time goes beside it, for the worker to count."""
    clock = _Clock(100.0)
    monkeypatch.setattr(executor_module, "time", clock)
    policy = _policy(
        workers=1,
        ingress_timeout_ms=1_000,
        queue_timeout_ms=1_000,
        engine_timeout_ms=1_000,
        job_timeout_ms=2_000,
        soft_timeout_ms=1_000,
        output_reserve_ms=500,
        cleanup_timeout_ms=1_000,
        response_reserve_ms=1_000,
        request_timeout_ms=6_000,
        client_timeout_ms=7_000,
    )
    async with _accounting_executor(monkeypatch, policy=policy) as (executor, owner):
        task = asyncio.create_task(executor.compute(_batch(_item("owned")), principal_key="owned-principal", request_started=request_started))
        try:
            (job,) = await asyncio.to_thread(owner.wait_for_jobs, 1)
            assert job.admitted_at == job.granted_at == 100.0
            assert job.spec.hard_deadline == hard
            assert job.spec.soft_deadline == soft
            assert job.spec.soft_timeout_ms == 1_000
            owner.release.set()
            response = await asyncio.wait_for(task, timeout=_WAIT)
            assert response.success_count == 1
        finally:
            owner.release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)


@pytest.mark.asyncio
async def test_cancel_before_ready_never_constructs_the_plugin_and_reaps_root(runtime):
    executor = runtime.executor(workers=1)
    task = runtime.compute(executor, _batch(_item("owned", "hold")))
    handle = await asyncio.to_thread(runtime.harness.next_handle, _WAIT)
    await asyncio.to_thread(handle.receive, "boot", _WAIT)
    # The wrapper gate has not opened: production ready/ACK cannot have happened.
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(task, timeout=_WAIT)

    await _until(lambda: executor.snapshot().pending == 0, "pre-ready cancellation finished physical cleanup")
    await asyncio.to_thread(_assert_native_termination, handle)
    assert {frame["kind"] for frame in handle.frames} == {"boot"}
    assert executor.snapshot().active == 0
    assert executor._available.qsize() == 1


@pytest.mark.asyncio
async def test_cold_start_is_inside_the_absolute_hard_deadline(monkeypatch):
    harness = SpawnHarness()
    monkeypatch.setattr(executor_module, "multiprocessing", harness)
    clock = _Clock(time.monotonic())
    monkeypatch.setattr(executor_module, "time", clock)
    job = _owned_job()
    task = asyncio.create_task(asyncio.to_thread(executor_module._run_owned_job, job, FixtureRegistry, 5_000))
    try:
        handle = await asyncio.to_thread(harness.next_handle, _WAIT)
        await asyncio.to_thread(handle.receive, "boot", _WAIT)
        # Advance only the supervisor's clock; asyncio and native cleanup clocks
        # remain real. The child has not been permitted to send ready.
        clock.now = job.spec.hard_deadline + 1
        outcome = await asyncio.wait_for(asyncio.shield(task), timeout=_WAIT)
        assert outcome.error.code == "execution_timeout"
        assert outcome.error.retryable is True
        assert outcome.cleaned is True
        assert outcome.metrics.startup_ms is None
        assert outcome.metrics.compute_ms is None
        assert job.tree.closed is True
        await asyncio.to_thread(_assert_native_termination, handle)
        assert {frame["kind"] for frame in handle.frames} == {"boot"}
    finally:
        job.cancel.set()
        try:
            await asyncio.wait_for(asyncio.shield(task), timeout=_WAIT)
        finally:
            await asyncio.to_thread(harness.cleanup)


@pytest.mark.asyncio
async def test_partial_raw_frame_honors_hard_deadline_and_releases_owned_lane(runtime, monkeypatch):
    clock = _Clock(time.monotonic())
    monkeypatch.setattr(executor_module, "time", clock)
    executor = runtime.executor(workers=1)
    task = runtime.compute(executor, _batch(_item("owned", "partial_frame")))
    handle = await _begin_worker(runtime.harness, stage="partial-frame")
    job = executor._jobs[handle.execution_id]

    assert not task.done(), "A partial frame must keep the physical reader pending"
    clock.now = job.spec.hard_deadline + 1
    response = await asyncio.wait_for(task, timeout=_WAIT)
    (result,) = response.results

    assert result.status == "error"
    assert result.error.code == "execution_timeout"
    assert result.error.retryable is True
    assert result.metrics.cleanup_ms is not None
    await asyncio.to_thread(_assert_native_termination, handle)
    await _until(lambda: executor.snapshot().pending == 0, "partial-frame timeout completed physical cleanup")
    assert job.io_task is not None and job.io_task.done()
    assert job.tree is not None and job.tree.closed is True
    snapshot = executor.snapshot()
    assert (snapshot.pending, snapshot.active, snapshot.degraded_lanes, snapshot.available) == (0, 0, 0, True)
    assert executor._available.qsize() == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("scenario", "parameters", "expected_code"),
    [
        ("crash", {}, "worker_crashed"),
        ("oversize", {"size": 2_048}, "output_limit_exceeded"),
        ("unicode", {}, "invalid_output"),
        ("invalid_output", {}, "invalid_output"),
        ("not_model", {}, "invalid_output"),
        ("echo", {"text": 123}, "invalid_parameters"),
    ],
)
async def test_real_worker_failures_are_platform_errors_and_leave_no_owned_process(runtime, scenario, parameters, expected_code):
    executor = runtime.executor(workers=1, max_result_bytes=1_024)
    task = runtime.compute(executor, _batch(_item("owned", scenario, **parameters)))
    handle = await _begin_worker(runtime.harness, stage=None)
    response = await asyncio.wait_for(task, timeout=_WAIT)
    (result,) = response.results

    assert result.correlation_id == "owned"
    assert result.execution_id == handle.execution_id
    assert result.status == "error"
    assert result.error.code == expected_code
    assert response.success_count == 0
    assert response.failed_count == 1
    assert "PRIVATE_OUTPUT_REJECTED" not in result.error.model_dump_json()
    await _until(lambda: executor.snapshot().pending == 0, "failed job released only after cleanup")
    await asyncio.to_thread(_assert_native_termination, handle)
    assert executor.snapshot().active == 0
    assert executor.snapshot().degraded_lanes == 0
    if scenario == "invalid_output":
        assert result.metrics.output_validation_ms is not None
        assert result.error.issue_count > 0
    if expected_code == "invalid_parameters":
        assert result.metrics.input_validation_ms is not None
        assert result.metrics.compute_ms is None
        assert not any(frame["kind"] in {"constructed", "compute"} for frame in handle.frames)


# J-19: a worker_crashed says how the worker ended, so a crash under load can be
# triaged: killed by a signal (OOM killer, SIGKILL) or an exit of its own. The
# status is read before the cleanup that may signal the worker, and logged once,
# without any of the item's input or output.
_EXECUTOR_LOGGER = "backend.app.services.tools.executor"
_CRASH_EVENT = "Tool worker crashed"
_CRASH_EVENT_KEYS = frozenset({"execution_id", "tool_code", "exit_code", "crash_reason", "crash_cause", "peak_observed_bytes", "memory_limit_bytes", "memory_mode", "execution_ms"})
# Not keyword arguments of the log call: the event name, and what the capture adds.
_CAPTURE_KEYS = frozenset({"event", "log_level", "logger"})
_CAPTURE_PROBE_EVENT = "J-19 capture probe"
# How a missing ToolItemMetrics.worker_exit_code reads: it fails on the assertion that needs it.
_ABSENT = "<absent: ToolItemMetrics has no worker_exit_code>"


async def _run_one_worker_item(runtime: _Runtime, executor: ToolExecutor, item: ToolComputeItem, *, stage: str):
    """Run ``item`` on a real worker and prove production cleanup before the caller asserts anything.

    ``stage`` is the control frame the worker publishes just before it ends: the
    barrier that the scenario itself ended the job, not an earlier failure.
    """
    task = runtime.compute(executor, _batch(item))
    handle = await _begin_worker(runtime.harness, stage=stage)
    response = await asyncio.wait_for(task, timeout=_WAIT)
    (result,) = response.results
    assert result.correlation_id == item.correlation_id
    assert result.execution_id == handle.execution_id
    # Before any J-19 assertion, so a red there never hides a leaked worker.
    await _until(lambda: executor.snapshot().pending == 0, "the job released its lane only after cleanup")
    await asyncio.to_thread(_assert_native_termination, handle)
    snapshot = executor.snapshot()
    assert (snapshot.active, snapshot.degraded_lanes) == (0, 0)
    return result


async def _run_one_worker_item_capturing_logs(runtime: _Runtime, executor: ToolExecutor, item: ToolComputeItem, *, stage: str):
    """``_run_one_worker_item`` under ``capture_logs``; barrier first: the capture sees a warning from the executor's logger.

    capture_logs swaps structlog's processors inside the configured list, so a
    logger cached before the capture still reaches it (test_post_migration.py,
    section 13). The I/O owner logs from a worker thread, so the probe does too.
    """
    with capture_logs(processors=[structlog.stdlib.add_logger_name]) as logs:
        result = await _run_one_worker_item(runtime, executor, item, stage=stage)
        await asyncio.to_thread(get_logger(_EXECUTOR_LOGGER).warning, _CAPTURE_PROBE_EVENT)
    probes = [(entry.get("logger"), entry.get("log_level")) for entry in logs if entry.get("event") == _CAPTURE_PROBE_EVENT]
    assert probes == [(_EXECUTOR_LOGGER, "warning")], f"barrier: capture_logs did not see the probe warning from {_EXECUTOR_LOGGER!r} among {[entry.get('event') for entry in logs]}"
    return result, logs


def _crash_events(logs: list[dict]) -> list[dict]:
    return [entry for entry in logs if entry.get("event") == _CRASH_EVENT]


@pytest.mark.asyncio
class TestJ19CrashedWorkerExitStatus:
    """J-19: ``worker_crashed`` carries the worker's own exit status, and one structured warning.

    ``ToolItemMetrics.worker_exit_code`` is the exit code of a worker that exited,
    the negative signal number of one killed by a signal, and None when the crash
    is seen while the worker still runs. Every other outcome leaves it None.
    """

    @pytest.mark.parametrize(
        ("scenario", "expected_exit_code"),
        [("crash", 23), ("signal_kill", -signal.SIGKILL)],
        ids=["R1-os-exit-23", "R2-sigkill-minus-9"],
    )
    async def test_crashed_worker_reports_how_it_ended(self, runtime, scenario, expected_exit_code):
        """R1, R2 (RED until J-19): ``os._exit(23)`` reads 23 and a SIGKILL reads -9, never the cleanup's own signal."""
        executor = runtime.executor(workers=1)
        result = await _run_one_worker_item(runtime, executor, _item("owned", scenario), stage="compute")

        assert result.status == "error"
        assert result.error.code == "worker_crashed"
        assert getattr(result.metrics, "worker_exit_code", _ABSENT) == expected_exit_code

    async def test_crash_seen_while_the_worker_lives_has_no_exit_status(self, runtime):
        """R3 (RED until J-19): the worker closes its response pipe and lingers, so it has no exit status of its own.

        Only production cleanup ends it, and the helper proves the tree is gone.
        Reading the status after that cleanup would report the supervisor's own
        SIGTERM (-15) instead of None.
        """
        executor = runtime.executor(workers=1)
        result = await _run_one_worker_item(runtime, executor, _item("owned", "close_and_linger"), stage="lingering")

        assert result.status == "error"
        assert result.error.code == "worker_crashed"
        assert getattr(result.metrics, "worker_exit_code", _ABSENT) is None

    async def test_worker_crash_logs_one_structured_warning_without_item_data(self, runtime):
        """R4 (RED until J-19): exactly one ``Tool worker crashed`` warning, with these keys and none of the item's data."""
        marker = f"PRIVATE_J19_INPUT_{uuid4().hex}"
        item = _item("owned", "crash", text=marker)
        executor = runtime.executor(workers=1)
        result, logs = await _run_one_worker_item_capturing_logs(runtime, executor, item, stage="compute")

        assert result.status == "error"
        assert result.error.code == "worker_crashed"
        assert result.metrics.resources is not None, "cleanup publishes the memory facts the warning repeats"
        memory = result.metrics.resources.memory
        events = _crash_events(logs)
        assert len(events) == 1, f"expected exactly one {_CRASH_EVENT!r} warning; captured events: {[entry.get('event') for entry in logs]}"
        (event,) = events
        assert (event.get("logger"), event.get("log_level")) == (_EXECUTOR_LOGGER, "warning"), event
        assert set(event) - _CAPTURE_KEYS == _CRASH_EVENT_KEYS, f"the keys of the log call: {sorted(set(event) - _CAPTURE_KEYS)}"
        assert (event["execution_id"], event["tool_code"], event["exit_code"]) == (result.execution_id, item.tool_code, 23)
        # The raising site, as one of a closed set of reasons (GPAC-d follow-up of project 67): a worker that exits closes its
        # end of the pipe, so the parent reads the end of the file.
        assert (event["crash_reason"], event["crash_cause"]) == ("pipe_closed", None), event
        assert event["exit_code"] == getattr(result.metrics, "worker_exit_code", _ABSENT), "the warning and the metric carry the same exit status"
        assert (event["memory_limit_bytes"], event["memory_mode"]) == (memory.limit_bytes, memory.mode)
        peak = event["peak_observed_bytes"]
        assert peak is None or (type(peak) is int and peak >= 0), f"peak_observed_bytes is None or a byte count; got {peak!r}"
        assert type(event["execution_ms"]) is int and event["execution_ms"] >= 0, f"execution_ms is an int of milliseconds; got {event['execution_ms']!r}"
        assert not [entry for entry in logs if marker in repr(entry)], "the item's parameter value reached the log"

    async def test_successful_item_has_no_exit_status_and_logs_no_crash(self, runtime):
        """C1 (CONTROL): a success carries no exit status, no crash warning, and none of its input or output in the log."""
        marker = f"PRIVATE_J19_ECHO_{uuid4().hex}"
        executor = runtime.executor(workers=1)
        result, logs = await _run_one_worker_item_capturing_logs(runtime, executor, _item("owned", "echo", text=marker), stage="compute")

        assert result.status == "success"
        assert result.result["text"] == marker, "the output carries the marker, so the log check below covers it too"
        assert getattr(result.metrics, "worker_exit_code", None) is None
        assert _crash_events(logs) == []
        assert not [entry for entry in logs if marker in repr(entry)], "the item's input or output reached the log"

    @pytest.mark.parametrize(
        ("scenario", "parameters", "expected_code"),
        [("invalid_output", {}, "invalid_output"), ("oversize", {"size": 2_048}, "output_limit_exceeded")],
        ids=["C2-invalid-output", "C2-oversize"],
    )
    async def test_worker_reported_failure_has_no_exit_status_and_logs_no_crash(self, runtime, scenario, parameters, expected_code):
        """C2 (CONTROL): a failure the worker reports itself is not a crash: no exit status, no crash warning."""
        executor = runtime.executor(workers=1, max_result_bytes=1_024)
        result, logs = await _run_one_worker_item_capturing_logs(runtime, executor, _item("owned", scenario, **parameters), stage="compute")

        assert result.status == "error"
        assert result.error.code == expected_code
        assert getattr(result.metrics, "worker_exit_code", None) is None
        assert _crash_events(logs) == []


@pytest.mark.asyncio
async def test_each_completed_item_gets_a_new_execution_instead_of_a_cached_worker(runtime):
    executor = runtime.executor(workers=1)
    execution_ids = set()
    for correlation in ("owned-first", "owned-next"):
        task = runtime.compute(executor, _batch(_item(correlation)))
        handle = await _begin_worker(runtime.harness)
        response = await asyncio.wait_for(task, timeout=_WAIT)
        (result,) = response.results
        assert result.status == "success"
        assert result.correlation_id == correlation
        assert result.execution_id == handle.execution_id
        assert result.execution_id not in execution_ids
        execution_ids.add(result.execution_id)
        await asyncio.to_thread(_assert_native_termination, handle)
        await _until(lambda: executor.snapshot().pending == 0, "completed execution credit returned")
    assert len(runtime.harness.handles) == len(execution_ids) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("command", ["release", "fail", "crash"])
@pytest.mark.parametrize("ignore_term", [False, True], ids=["term", "force-kill"])
async def test_root_child_and_grandchild_are_reaped_before_publishing_result(runtime, command, ignore_term):
    executor = runtime.executor(workers=1)
    task = runtime.compute(executor, _batch(_item("owned", "descendants", ignore_term=ignore_term, text="PRIVATE_TREE_SENTINEL")))
    handle = await _begin_worker(runtime.harness, stage="tree")
    assert {identity.role for identity in handle.owned_identities} == {"root", "child", "grandchild"}
    live = await asyncio.to_thread(lambda: all(identity.current() is not None for identity in handle.owned_identities))
    assert live, "The complete live tree must be observed before requesting teardown"

    await asyncio.to_thread(handle.send, command)
    response = await asyncio.wait_for(task, timeout=_WAIT)
    (result,) = response.results
    if command == "release":
        assert result.status == "success"
    else:
        assert result.status == "error"
        assert result.error.code == ("execution_failed" if command == "fail" else "worker_crashed")
        assert "PRIVATE_TREE_SENTINEL" not in result.error.model_dump_json()
    assert result.metrics.cleanup_ms is not None
    await asyncio.to_thread(_assert_native_termination, handle)
    await _until(lambda: executor.snapshot().pending == 0, "tree teardown released its lane")
    assert executor.snapshot().active == 0
    assert executor.snapshot().degraded_lanes == 0


@pytest.mark.asyncio
async def test_hard_timeout_reaps_a_live_descendant_tree(monkeypatch):
    harness = SpawnHarness()
    monkeypatch.setattr(executor_module, "multiprocessing", harness)
    clock = _Clock(time.monotonic())
    monkeypatch.setattr(executor_module, "time", clock)
    job = _owned_job(_item("owned", "descendants", ignore_term=True))
    task = asyncio.create_task(asyncio.to_thread(executor_module._run_owned_job, job, FixtureRegistry, 5_000))
    try:
        handle = await _begin_worker(harness, stage="tree")
        assert {identity.role for identity in handle.owned_identities} == {"root", "child", "grandchild"}
        clock.now = job.spec.hard_deadline + 1
        outcome = await asyncio.wait_for(asyncio.shield(task), timeout=_WAIT)
        assert outcome.error.code == "execution_timeout"
        assert outcome.cleaned is True
        assert outcome.value is None
        await asyncio.to_thread(_assert_native_termination, handle)
        assert job.tree.closed is True
    finally:
        job.cancel.set()
        try:
            await asyncio.wait_for(asyncio.shield(task), timeout=_WAIT)
        finally:
            await asyncio.to_thread(harness.cleanup)


@pytest.mark.asyncio
@pytest.mark.parametrize("stop", ["cancel", "shutdown"])
async def test_cancellation_and_shutdown_reap_descendants_and_preserve_credit_ownership(runtime, stop):
    executor = runtime.executor(workers=1)
    task = runtime.compute(executor, _batch(_item("owned", "descendants", ignore_term=True)))
    handle = await _begin_worker(runtime.harness, stage="tree")
    if stop == "cancel":
        task.cancel()
    else:
        await executor.shutdown()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(task, timeout=_WAIT)
    await _until(lambda: executor.snapshot().pending == 0, "cancelled tree completed cleanup")
    await asyncio.to_thread(_assert_native_termination, handle)
    assert executor.snapshot().active == 0
    assert executor.snapshot().degraded_lanes == 0
    if stop == "shutdown":
        assert executor.snapshot().available is False
        with pytest.raises(ToolExecutionError) as caught:
            await executor.compute(_batch(_item("after-shutdown")), principal_key="owned-new-principal")
        assert caught.value.code == "service_unavailable"
        assert len(runtime.harness.handles) == 1


class _RetainedTree:
    """A non-native teardown witness: false means no proof of termination."""

    def __init__(self):
        self.closed = False
        self.can_clean = False
        self.attempts = []

    def cleanup(self, deadline):
        self.attempts.append(deadline)
        self.closed = self.can_clean
        return self.closed


@pytest.mark.asyncio
async def test_quarantine_retains_credit_and_prevents_singleton_replacement_until_reaped(monkeypatch):
    tree = _RetainedTree()
    owner = _AccountingOwner(cleaned=False, tree=tree)
    async with _accounting_executor(monkeypatch, policy=_policy(workers=1), owner=owner) as (executor, _):
        monkeypatch.setattr(executor_module, "_executor", executor)
        task = asyncio.create_task(executor.compute(_batch(_item("owned")), principal_key="owned-principal"))
        try:
            await asyncio.to_thread(owner.wait_for_jobs, 1)
            owner.release.set()
            response = await asyncio.wait_for(task, timeout=_WAIT)
            (result,) = response.results
            assert isinstance(result, ToolComputeFailure)
            assert result.status == "error"
            assert result.error.code == "cleanup_failed"
            assert "result" not in result.model_dump(mode="json")
            snapshot = executor.snapshot()
            assert (snapshot.pending, snapshot.active, snapshot.degraded_lanes, snapshot.available) == (1, 1, 1, False)
            assert snapshot.resources.memory_capacity_bytes == _GIB
            assert snapshot.resources.memory_reserved_bytes == _GIB
            assert executor._available.qsize() == 0
            with pytest.raises(ToolExecutionError) as unavailable:
                await executor.compute(_batch(_item("not-a-replacement")), principal_key="owned-other")
            assert unavailable.value.code == "service_unavailable"
            assert len(owner.jobs) == 1

            await executor_module.shutdown_tool_executor()
            assert tree.attempts
            assert executor_module.get_tool_executor() is executor
            assert executor.snapshot().pending == 1

            # ``can_clean`` is the fake subtree-empty proof. Until it becomes
            # true, the lane credit and its memory reservation remain owned.
            tree.can_clean = True
            await executor_module.shutdown_tool_executor()
            assert executor.snapshot().pending == 0
            assert executor.snapshot().resources.memory_reserved_bytes == 0
            assert executor_module._executor is None
            replacement = executor_module.get_tool_executor()
            assert replacement is not executor
            await executor_module.shutdown_tool_executor()
            assert executor_module._executor is None
        finally:
            tree.can_clean = True
            owner.release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            await executor.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("terminal", ["cancelled", "exception", "unclean"])
async def test_physical_owner_callback_never_releases_an_unproven_job(terminal):
    executor = ToolExecutor(_policy(workers=1), FixtureRegistry)
    executor._admit("owned-principal", 1)
    lane = executor._available.get_nowait()
    job = _owned_job()
    job.principal_key = "owned-principal"
    job.lane = lane
    job.tree = _RetainedTree()
    executor._jobs[job.spec.execution_id] = job
    future = asyncio.get_running_loop().create_future()
    job.io_task = future
    if terminal == "cancelled":
        future.cancel()
    elif terminal == "exception":
        future.set_exception(RuntimeError("PRIVATE_OWNER_FAILURE"))
    else:
        future.set_result(executor_module._Outcome(None, ToolError(code="cleanup_failed", retryable=False), ToolItemMetrics(), False))
    try:
        executor._job_finished(job, future)
        assert job.quarantined is True
        snapshot = executor.snapshot()
        assert (snapshot.pending, snapshot.active, snapshot.degraded_lanes) == (1, 1, 1)
        assert executor._available.qsize() == 0
    finally:
        job.tree.can_clean = True
        await executor.shutdown()
    assert executor.snapshot().pending == 0


class _Frames:
    def __init__(self, frames, events):
        self._reader, writer = os.pipe()
        self._kinds = deque(frame["kind"] for frame in frames)
        self._fileno_calls = 0
        self.events = events
        try:
            for frame in frames:
                payload = encode_json(frame)
                framed = struct.pack("!i", len(payload)) + payload
                written = os.write(writer, framed)
                assert written == len(framed)
        finally:
            os.close(writer)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        os.close(self._reader)

    def fileno(self):
        if self._fileno_calls % 2 == 0:
            assert self._kinds, "Protocol fixture exhausted before the expected terminal state"
            self.events.append(("read", self._kinds.popleft()))
        self._fileno_calls += 1
        return self._reader


class _Commands:
    def __init__(self, events):
        self.events = events

    def send_bytes(self, value):
        self.events.append(("command", value))


class _SessionWitness:
    def __init__(self, events, *, outcome, error=None):
        self.events = events
        self.outcome = outcome
        self.error = error

    def observe_memory_limit(self, root_pid, root_birth, process_group):
        self.events.append(("observe", (root_pid, root_birth, process_group)))
        if self.error is not None:
            raise self.error
        return self.outcome


class _OwnedTreeWitness:
    """No-argument owned-tree surface over the resource-session protocol."""

    def __init__(
        self,
        events,
        resource_session,
        *,
        root_pid,
        root_birth,
        process_group,
        cleanup_outcome=True,
    ):
        if process_group != root_pid:
            raise ValueError("Worker process is not contained in its own group")
        self.events = events
        self.resource_session = resource_session
        self.process = SimpleNamespace(pid=root_pid, exitcode=None)
        self.root_pid = root_pid
        self.root_birth = root_birth
        self.process_group = process_group
        self.cleanup_outcome = cleanup_outcome
        self.last_observation = None
        self.closed = False
        self.events.append(("identity", (self.root_pid, self.root_birth)))
        self.events.append(("containment", self.process_group))
        self.events.append(("session", "observed-ready"))

    def observe_memory_limit(self):
        try:
            self.last_observation = self.resource_session.observe_memory_limit(
                self.root_pid,
                self.root_birth,
                self.process_group,
            )
        except ToolExecutionError:
            raise
        except (PermissionError, OSError, RuntimeError, ValueError) as exc:
            raise ToolExecutionError("service_unavailable", retryable=True) from exc

    def confirm_session(self, *, pid, group_id, created_at):
        if (pid, created_at) != (self.root_pid, self.root_birth) or group_id != self.process_group or group_id != pid:
            raise ValueError("Worker session does not match captured ownership")
        self.events.append(
            (
                "adopt",
                {"pid": pid, "group_id": group_id, "created_at": created_at},
            )
        )

    def cleanup(self, deadline):
        assert deadline >= time.monotonic()
        self.events.append(("cleanup", self.cleanup_outcome))
        self.closed = self.cleanup_outcome
        return self.cleanup_outcome


def _prepared_observed_tree(events, *, outcome=None, error=None, cleanup_outcome=True):
    session = _SessionWitness(events, outcome=outcome, error=error)
    return _OwnedTreeWitness(
        events,
        session,
        root_pid=101,
        root_birth=1.25,
        process_group=101,
        cleanup_outcome=cleanup_outcome,
    )


def _ready(job):
    return {"kind": "ready", "execution_id": job.spec.execution_id, "pid": 101, "pgid": 101, "created_at": 1.25}


def _result(job):
    return {
        "kind": "result",
        "execution_id": job.spec.execution_id,
        "status": "success",
        "metrics": ToolItemMetrics().model_dump(),
        "result": {"private": True},
    }


def test_ready_is_adopted_before_ack_and_result_consumption():
    job = _owned_job()
    events = []
    observation = resources_module.MemoryObservation(
        current_bytes=256,
        peak_observed_bytes=512,
        limit_exceeded=False,
    )
    job.tree = _prepared_observed_tree(events, outcome=observation)
    with _Frames([_ready(job), _result(job)], events) as frames:
        value, error = executor_module._wait_result(frames, _Commands(events), job)

    assert error is None
    assert value == {"private": True}
    assert events == [
        ("identity", (101, 1.25)),
        ("containment", 101),
        ("session", "observed-ready"),
        ("read", "ready"),
        ("observe", (101, 1.25, 101)),
        ("observe", (101, 1.25, 101)),
        ("adopt", {"pid": 101, "group_id": 101, "created_at": 1.25}),
        ("command", b"\x00"),
        ("read", "result"),
        ("observe", (101, 1.25, 101)),
        ("observe", (101, 1.25, 101)),
    ]
    assert job.metrics.startup_ms is not None
    assert job.tree.last_observation is observation


@pytest.mark.parametrize("fault", ["result-before-ready", "duplicate-ready", "wrong-execution", "ready-extra", "ready-boolean-pid"])
def test_malformed_handshake_cannot_authorize_or_publish_a_result(fault):
    job = _owned_job()
    events = []
    job.tree = _prepared_observed_tree(events)
    ready = _ready(job)
    frames = [ready]
    if fault == "result-before-ready":
        frames = [_result(job)]
    elif fault == "duplicate-ready":
        frames = [ready, dict(ready)]
    elif fault == "wrong-execution":
        ready["execution_id"] = "unrelated-execution"
    elif fault == "ready-extra":
        ready["unexpected"] = "private"
    else:
        ready["pid"] = True
    with _Frames(frames, events) as response:
        with pytest.raises(ToolExecutionError) as caught:
            executor_module._wait_result(response, _Commands(events), job)
    assert caught.value.code == "worker_crashed"
    # The site, as the crash line names it (GPAC-d follow-up).
    expected = {"result-before-ready": "frame_out_of_order", "duplicate-ready": "frame_out_of_order", "wrong-execution": "frame_of_another_job", "ready-extra": "ready_frame_invalid", "ready-boolean-pid": "ready_frame_invalid"}
    assert caught.value.reason == expected[fault]
    commands = [value for kind, value in events if kind == "command"]
    assert commands == ([b"\x00"] if fault == "duplicate-ready" else [])


def test_parent_rechecks_result_byte_limit_instead_of_truncating():
    job = _owned_job(max_result_bytes=4)
    frame = _result(job)
    frame["result"] = "é"
    value, error = executor_module._accept_result(frame, job)
    assert value == "é"
    assert error is None
    frame["result"] = "éa"
    with pytest.raises(ToolExecutionError) as caught:
        executor_module._accept_result(frame, job)
    assert caught.value.code == "output_limit_exceeded"


def test_raw_frame_length_over_the_owned_limit_is_rejected_before_payload_read():
    job = _owned_job(max_result_bytes=4)
    reader, writer = os.pipe()
    try:
        declared_length = (1 << 31) - 1
        assert os.write(writer, struct.pack("!i", declared_length)) == 4
    finally:
        os.close(writer)

    with os.fdopen(reader, "rb") as response:
        with pytest.raises(ToolExecutionError) as caught:
            executor_module._read_frame(response, job)

    assert caught.value.code == "output_limit_exceeded"


def test_the_executor_factory_counts_the_cpus_once_and_says_so(monkeypatch):
    """TURNI step 4: the platform counts the usable CPUs when it builds its executor, once per API process, and logs the
    number. The constructor stays free of I/O: a test executor built without a count applies no CPU table."""
    counts = []

    def count():
        counts.append(1)
        return 3

    monkeypatch.setattr(executor_module, "cpu_count_usable", count)
    monkeypatch.setattr(executor_module, "_executor", None)
    with capture_logs(processors=[structlog.stdlib.add_logger_name]) as logs:
        first = executor_module.get_tool_executor()
        second = executor_module.get_tool_executor()
    assert first is second and first.usable_cpus == 3 and len(counts) == 1
    assert [entry["usable_cpus"] for entry in logs if entry.get("event") == "Tool executor built"] == [3]
    assert executor_module.ToolExecutor().usable_cpus is None


def _exited_worker_tree(exit_code: int) -> SimpleNamespace:
    """A worker tree whose process has already exited with ``exit_code``; its memory reading does nothing."""
    return SimpleNamespace(process=SimpleNamespace(exitcode=exit_code), observe_memory_limit=lambda: None)


def test_a_frame_written_by_a_worker_that_exited_after_an_empty_poll_is_read(monkeypatch):
    """GPAC-d of project 67: the worker writes its last frame and exits between the parent's empty ``select`` and its exit
    check. The frame is in the pipe: the parent reads it, it does not answer ``worker_crashed`` (two PAC gallery reds on a
    busy machine, 21/11/2026)."""
    job = _owned_job()
    job.tree = _exited_worker_tree(0)
    reader, writer = os.pipe()
    real_select = executor_module.select.select
    polls = {"count": 0}

    def select_then_worker_finishes(read, write, error, timeout):
        polls["count"] += 1
        if polls["count"] == 1:
            # The poll times out empty; right after it the worker writes its frame and exits (exit code 0 above).
            assert os.write(writer, b"FRAME") == 5
            return [], [], []
        return real_select(read, write, error, timeout)

    monkeypatch.setattr(executor_module, "select", SimpleNamespace(select=select_then_worker_finishes))
    try:
        with os.fdopen(reader, "rb") as response:
            assert executor_module._read_exact(response, 5, job) == b"FRAME"
    finally:
        os.close(writer)


@pytest.mark.parametrize("exit_code", [0, 23])
def test_a_worker_that_exited_with_nothing_left_in_the_pipe_is_still_a_crash(exit_code):
    """GPAC-d: the second look finds nothing, and nothing more can come from an exited worker: ``worker_crashed``, as
    before, whatever its exit code. The write end stays open, so no end-of-file answers for it."""
    job = _owned_job()
    job.tree = _exited_worker_tree(exit_code)
    reader, writer = os.pipe()
    try:
        with os.fdopen(reader, "rb") as response:
            with pytest.raises(ToolExecutionError) as caught:
                executor_module._read_exact(response, 5, job)
    finally:
        os.close(writer)
    assert caught.value.code == "worker_crashed"
    assert caught.value.reason == "exited_without_frame"


def test_a_crash_names_its_reason_from_a_closed_set():
    """The raising site of a ``worker_crashed`` (GPAC-d follow-up): a frame of another job is ``frame_of_another_job``, a
    worker's end of file is ``pipe_closed``. Every reason the executor raises is in the closed set it logs from."""
    job = _owned_job()
    with _Frames([{**_result(job), "execution_id": "another-job"}], []) as response:
        with pytest.raises(ToolExecutionError) as caught:
            executor_module._read_frame(response, job)
    assert (caught.value.code, caught.value.reason) == ("worker_crashed", "frame_of_another_job")

    reader, writer = os.pipe()
    os.close(writer)
    with os.fdopen(reader, "rb") as response:
        with pytest.raises(ToolExecutionError) as caught:
            executor_module._read_exact(response, 4, job)
    assert (caught.value.code, caught.value.reason) == ("worker_crashed", "pipe_closed")

    reader, writer = os.pipe()
    try:
        assert os.write(writer, struct.pack("!i", -2)) == 4
    finally:
        os.close(writer)
    with os.fdopen(reader, "rb") as response:
        with pytest.raises(ToolExecutionError) as caught:
            executor_module._read_frame(response, job)
    assert (caught.value.code, caught.value.reason) == ("worker_crashed", "frame_length_invalid")

    frame = _result(job)
    frame["unexpected"] = "private"
    with pytest.raises(ToolExecutionError) as caught:
        executor_module._accept_result(frame, job)
    assert (caught.value.code, caught.value.reason) == ("worker_crashed", "result_frame_invalid")


def test_every_worker_crash_names_a_reason_of_the_closed_set():
    """A source scan of ``executor.py`` (GPAC-d follow-up): every ``worker_crashed`` it raises carries a literal reason of
    ``CRASH_REASONS``, every handler that turns an exception into ``worker_crashed`` sets one, and every reason is used.
    A new site without its reason, or a reason nobody raises, fails here."""
    tree = ast.parse(inspect.getsource(executor_module))
    reasons = set(executor_module.CRASH_REASONS)
    assert len(reasons) == len(executor_module.CRASH_REASONS), "a reason is listed twice"
    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "ToolExecutionError" and node.args and getattr(node.args[0], "value", None) == "worker_crashed":
            keywords = {keyword.arg: keyword.value for keyword in node.keywords}
            assert "reason" in keywords, f"line {node.lineno}: worker_crashed raised without a reason"
            assert isinstance(keywords["reason"], ast.Constant) and keywords["reason"].value in reasons, f"line {node.lineno}: reason not in CRASH_REASONS"
            used.add(keywords["reason"].value)
        if isinstance(node, ast.ExceptHandler):
            makes_crash = any(isinstance(call, ast.Call) and getattr(call.func, "id", None) == "_error" and call.args and getattr(call.args[0], "value", None) == "worker_crashed" for call in ast.walk(node))
            if makes_crash:
                assigned = [value for target, value in ((assign.targets[0], assign.value) for assign in ast.walk(node) if isinstance(assign, ast.Assign)) if getattr(target, "attr", None) == "crash_reason"]
                assert assigned, f"line {node.lineno}: a handler makes worker_crashed without setting crash_reason"
                for value in assigned:
                    for constant in ast.walk(value):
                        if isinstance(constant, ast.Constant) and isinstance(constant.value, str):
                            assert constant.value in reasons, f"line {node.lineno}: {constant.value!r} not in CRASH_REASONS"
                            used.add(constant.value)
    assert used == reasons, f"reasons never raised: {sorted(reasons - used)}"


def test_frame_completed_at_deadline_is_not_published_after_decode(monkeypatch):
    job = _owned_job()
    clock = _Clock(job.spec.hard_deadline - 1)
    decode = executor_module.decode_json

    def decode_then_expire(payload, *, max_depth):
        value = decode(payload, max_depth=max_depth)
        clock.now = job.spec.hard_deadline
        return value

    monkeypatch.setattr(executor_module, "time", clock)
    monkeypatch.setattr(executor_module, "decode_json", decode_then_expire)
    with _Frames([_result(job)], []) as response:
        with pytest.raises(ToolExecutionError) as caught:
            executor_module._read_frame(response, job)

    assert caught.value.code == "execution_timeout"
    assert caught.value.retryable is True


def test_worker_serializes_aliases_and_revalidates_the_exact_wire_payload():
    definition = build_tool_definition(_AliasedWorkerPlugin, _AliasedWorkerPlugin.services[0])

    class AliasedRegistry:
        @classmethod
        def get_definition(cls, code):
            return definition if code == definition.descriptor.tool_code else None

        load_definition = get_definition

    class NeverCancelled:
        @staticmethod
        def is_set():
            return False

    now = time.monotonic()
    descriptor = definition.descriptor
    job = ToolWorkerJob(
        execution_id=uuid4().hex,
        tool_code=descriptor.tool_code,
        contract_version=descriptor.contract_version,
        implementation_version=descriptor.implementation_version,
        schema_fingerprint=descriptor.schema_fingerprint,
        parameters=encode_json({"operation": "exercise", "scenario": "echo", "text": "private"}),
        soft_deadline=now + 50,
        hard_deadline=now + 60,
        max_parameter_bytes=131_072,
        max_result_bytes=262_144,
        max_json_depth=32,
    )

    frame = worker_module._execute(job, NeverCancelled(), AliasedRegistry)

    assert frame["status"] == "success"
    assert frame["result"] == {"status": "ready", "wire_text": "private"}
    assert definition.output_adapter.validate_json(encode_json(frame["result"]), strict=True) == _AliasedWorkerOutput.model_validate({"status": "ready", "wire_text": "private"})


@pytest.mark.parametrize(
    ("tool_code", "output_type", "expected_result"),
    [
        (
            "private_worker_primary",
            _PrimaryDispatchOutput,
            {"service": "private_worker_primary", "text": "private"},
        ),
        (
            "private_worker_secondary",
            _SecondaryDispatchOutput,
            {"service": "private_worker_secondary", "length": 7},
        ),
    ],
)
def test_worker_dispatches_requested_sibling_service_and_validates_matching_output(
    tool_code,
    output_type,
    expected_result,
):
    definitions = {service.tool_code: build_tool_definition(_TwoServiceWorkerPlugin, service) for service in _TwoServiceWorkerPlugin.services}

    class DispatchRegistry:
        @classmethod
        def get_definition(cls, code):
            return definitions.get(code)

        load_definition = get_definition

    class NeverCancelled:
        @staticmethod
        def is_set():
            return False

    definition = definitions[tool_code]
    descriptor = definition.descriptor
    now = time.monotonic()
    job = ToolWorkerJob(
        execution_id=uuid4().hex,
        tool_code=tool_code,
        contract_version=descriptor.contract_version,
        implementation_version=descriptor.implementation_version,
        schema_fingerprint=descriptor.schema_fingerprint,
        parameters=encode_json(
            {
                "operation": "exercise",
                "scenario": "echo",
                "text": "private",
            }
        ),
        soft_deadline=now + 50,
        hard_deadline=now + 60,
        max_parameter_bytes=131_072,
        max_result_bytes=262_144,
        max_json_depth=32,
    )

    frame = worker_module._execute(job, NeverCancelled(), DispatchRegistry)

    assert frame["status"] == "success"
    assert frame["result"] == expected_result
    validated = definition.output_adapter.validate_python(frame["result"], strict=True)
    assert type(validated) is output_type


class _CancellationPipe:
    def __init__(self, messages):
        self.messages = deque(messages)
        self.reads = 0

    def poll(self, timeout):
        return bool(self.messages)

    def recv_bytes(self, maxlength):
        self.reads += 1
        value = self.messages.popleft()
        if isinstance(value, Exception):
            raise value
        if len(value) > maxlength:
            raise OSError("Fixture message exceeds the requested bound")
        return value


@pytest.mark.parametrize("first", [b"\x01", b"bad", EOFError(), OSError(), None])
def test_cancel_or_closed_pipe_before_ack_is_terminal(first):
    pipe = _CancellationPipe([] if first is None else [first])
    cancellation = PipeCancellation(pipe)
    assert cancellation.await_start(time.monotonic() + 60) is False
    reads = pipe.reads
    assert cancellation.is_set() is True
    assert pipe.reads == reads


def test_ack_opens_start_once_and_later_cancellation_is_sticky():
    pipe = _CancellationPipe([b"\x00", b"\x01"])
    cancellation = PipeCancellation(pipe)
    assert cancellation.await_start(time.monotonic() + 60) is True
    assert cancellation.is_set() is True
    reads = pipe.reads
    assert cancellation.is_set() is True
    assert pipe.reads == reads == 2


def _delegated_cgroup_tree(tmp_path: Path) -> tuple[Path, Path, Path]:
    root = tmp_path / "cgroup-v2"
    parent = root / "delegated"
    parent.mkdir(parents=True)
    (root / "cgroup.controllers").write_text("cpu memory\n", encoding="ascii")
    (parent / "cgroup.controllers").write_text("cpu memory\n", encoding="ascii")
    (parent / "cgroup.subtree_control").write_text("memory\n", encoding="ascii")
    (parent / "cgroup.procs").write_text("", encoding="ascii")
    (parent / "cgroup.events").write_text("populated 0\n", encoding="ascii")
    proc_self_cgroup = tmp_path / "proc-self-cgroup"
    proc_self_cgroup.write_text("0::/delegated\n", encoding="ascii")
    return root, parent, proc_self_cgroup


def test_resource_controller_advertises_hard_only_after_delegated_writable_proof(
    tmp_path,
    monkeypatch,
):
    root, parent, proc_self_cgroup = _delegated_cgroup_tree(tmp_path)
    monkeypatch.setattr(resources_module.sys, "platform", "linux")

    controller = resources_module.ToolResourceController(
        cgroup_root=root,
        proc_self_cgroup=proc_self_cgroup,
    )

    assert os.access(parent, os.W_OK | os.X_OK)
    assert controller.memory_capability().model_dump(mode="json") == {
        "mode": "cgroup_v2_hard",
        "observation_interval_ms": None,
    }


@pytest.mark.parametrize(
    "capability_gap",
    [
        pytest.param("macos", id="macos"),
        pytest.param("not-delegated", id="linux-memory-not-delegated"),
        pytest.param("not-writable", id="linux-parent-not-writable"),
    ],
)
def test_resource_controller_falls_back_to_observed_and_never_claims_hard_without_proof(
    tmp_path,
    monkeypatch,
    capability_gap,
):
    root, parent, proc_self_cgroup = _delegated_cgroup_tree(tmp_path)
    monkeypatch.setattr(
        resources_module.sys,
        "platform",
        "darwin" if capability_gap == "macos" else "linux",
    )
    if capability_gap == "not-delegated":
        (parent / "cgroup.subtree_control").write_text("cpu\n", encoding="ascii")
    elif capability_gap == "not-writable":
        original_access = resources_module.os.access
        monkeypatch.setattr(
            resources_module.os,
            "access",
            lambda path, mode: (False if Path(path) == parent and mode == os.W_OK | os.X_OK else original_access(path, mode)),
        )

    capability = resources_module.ToolResourceController(
        cgroup_root=root,
        proc_self_cgroup=proc_self_cgroup,
    ).memory_capability()

    assert capability.mode == "process_tree_observed"
    assert capability.observation_interval_ms == resources_module.MEMORY_OBSERVATION_INTERVAL_MS


def test_hard_cgroup_name_is_digest_safe_and_limit_is_read_back(
    tmp_path,
    monkeypatch,
):
    root, parent, proc_self_cgroup = _delegated_cgroup_tree(tmp_path)
    monkeypatch.setattr(resources_module.sys, "platform", "linux")
    events = []
    original_read_text = Path.read_text

    def write_control(path, value):
        events.append(("write", path.name, value))
        path.write_text(value, encoding="ascii")
        if path.name == "memory.max":
            (path.parent / "memory.events").write_text(
                "oom 0\noom_kill 0\noom_group_kill 0\n",
                encoding="ascii",
            )
            (path.parent / "cgroup.events").write_text(
                "populated 0\n",
                encoding="ascii",
            )
            (path.parent / "cgroup.procs").write_text("", encoding="ascii")
            (path.parent / "memory.current").write_text("0\n", encoding="ascii")

    def read_control(path, *args, **kwargs):
        value = original_read_text(path, *args, **kwargs)
        if path.name == "memory.max":
            events.append(("read", path.name, value.strip()))
        return value

    monkeypatch.setattr(
        resources_module.CgroupV2MemoryGroup,
        "_write",
        staticmethod(write_control),
    )
    monkeypatch.setattr(Path, "read_text", read_control)
    controller = resources_module.ToolResourceController(
        cgroup_root=root,
        proc_self_cgroup=proc_self_cgroup,
    )

    group = controller.prepare_memory_group(
        "../../outside\nprivate",
        536_870_912,
    )

    assert group is not None
    assert group.path.parent == parent
    assert re.fullmatch(
        rf"librefolio-tool-{os.getpid()}-[a-f0-9]{{24}}",
        group.path.name,
    )
    assert ".." not in group.path.name
    assert "/" not in group.path.name
    assert events.index(("write", "memory.max", "536870912")) < events.index(("read", "memory.max", "536870912"))
    assert group.limit_bytes == 536_870_912
    group.attach(4242)
    assert (group.path / "cgroup.procs").read_text(encoding="ascii") == "4242"


def test_cgroup_oom_delta_raises_typed_memory_limit_and_reports_bytes(
    tmp_path,
):
    path = tmp_path / "owned-memory-group"
    path.mkdir()
    events = path / "memory.events"
    events.write_text(
        "oom 0\noom_kill 0\noom_group_kill 0\n",
        encoding="ascii",
    )
    (path / "cgroup.events").write_text("populated 0\n", encoding="ascii")
    (path / "memory.current").write_text("384\n", encoding="ascii")
    (path / "memory.peak").write_text("768\n", encoding="ascii")
    group = resources_module.CgroupV2MemoryGroup(path, 1_024)
    events.write_text(
        "oom 0\noom_kill 1\noom_group_kill 0\n",
        encoding="ascii",
    )
    tree = tree_module.OwnedProcessTree(
        _ProcessHandle(exitcode=0),
        memory_limit_bytes=1_024,
    )
    tree.memory_group = group
    tree.memory_mode = "cgroup_v2_hard"

    with pytest.raises(ToolExecutionError) as caught:
        tree.observe_memory_limit()

    assert caught.value.code == "memory_limit"
    assert caught.value.retryable is False
    assert tree.memory_limit_exceeded is True
    assert tree.resource_metrics().model_dump(mode="json") == {
        "memory": {
            "mode": "cgroup_v2_hard",
            "limit_bytes": 1_024,
            "peak_observed_bytes": 768,
        }
    }


def test_empty_cgroup_directory_is_removed_once(
    tmp_path,
    monkeypatch,
):
    path = tmp_path / "empty-memory-group"
    path.mkdir()
    events = path / "memory.events"
    events.write_text("oom 0\n", encoding="ascii")
    group = resources_module.CgroupV2MemoryGroup(path, 1_024)
    events.unlink()
    monkeypatch.setattr(group, "populated", lambda: False)

    assert group.close_if_empty() is True
    assert not path.exists()
    assert group.close_if_empty() is True


class _CgroupDrainWitness:
    def __init__(self, events):
        self.events = events
        self._populated = deque((True, False))
        self.peak_observed_bytes = 512

    def observe(self):
        self.events.append("observe")
        return resources_module.MemoryObservation(
            current_bytes=256,
            peak_observed_bytes=512,
            limit_exceeded=False,
        )

    def populated(self):
        self.events.append("populated")
        return self._populated.popleft()

    def kill(self):
        self.events.append("kill")

    def close_if_empty(self):
        self.events.append("remove")
        assert not self._populated
        return True


def test_cleanup_waits_for_empty_cgroup_subtree_before_removing_it(
    monkeypatch,
):
    events = []
    handle = _ProcessHandle(exitcode=0)
    tree = tree_module.OwnedProcessTree(handle, memory_limit_bytes=1_024)
    tree.memory_group = _CgroupDrainWitness(events)
    tree.memory_mode = "cgroup_v2_hard"
    monkeypatch.setattr(
        tree_module.time,
        "sleep",
        lambda _duration: events.append("wait"),
    )

    assert tree.cleanup(time.monotonic() + 5) is True
    assert events == [
        "observe",
        "populated",
        "wait",
        "populated",
        "observe",
        "remove",
    ]
    assert handle.calls == [("join", 0), ("close",)]
    assert tree.closed is True


class _OwnedRunEndpoint:
    def __init__(self, events, name):
        self.events = events
        self.name = name

    def close(self):
        self.events.append(("close", self.name))

    def send_bytes(self, value):
        self.events.append(("command", self.name, value))


class _OwnedRunProcess:
    pid = 707
    exitcode = 0

    def __init__(self, events):
        self.events = events

    def start(self):
        self.events.append("process-start")


class _OwnedRunContext:
    def __init__(self, events):
        self.events = events
        self._pipe_number = 0

    def Pipe(self, duplex=True):
        self._pipe_number += 1
        return (
            _OwnedRunEndpoint(self.events, f"parent-{self._pipe_number}"),
            _OwnedRunEndpoint(self.events, f"child-{self._pipe_number}"),
        )

    def Process(self, **_kwargs):
        return _OwnedRunProcess(self.events)


class _OwnedRunTree:
    def __init__(self, events, *, cleaned=True, memory_limit_exceeded=False):
        self.events = events
        self.cleaned = cleaned
        self.memory_limit_exceeded = memory_limit_exceeded
        self.closed = False

    def prepare_resources(self, execution_id):
        assert execution_id
        self.events.extend(
            (
                "cgroup-created",
                "memory-limit-written",
                "memory-limit-read-back",
            )
        )

    def bind_started_process(self):
        self.events.append("worker-attached")

    def cleanup(self, deadline):
        assert deadline >= time.monotonic()
        self.events.append("cleanup")
        self.closed = self.cleaned
        return self.cleaned

    def resource_metrics(self):
        return ToolResourceMetrics(
            memory=ToolMemoryMetrics(
                mode="cgroup_v2_hard",
                limit_bytes=_GIB,
                peak_observed_bytes=536_870_912,
            )
        )


def _install_owned_run_fakes(
    monkeypatch,
    *,
    cleaned=True,
    memory_limit_exceeded=False,
    wait_error=None,
):
    events = []
    context = _OwnedRunContext(events)
    tree = _OwnedRunTree(
        events,
        cleaned=cleaned,
        memory_limit_exceeded=memory_limit_exceeded,
    )
    monkeypatch.setattr(
        executor_module,
        "multiprocessing",
        SimpleNamespace(get_context=lambda method: context),
    )
    monkeypatch.setattr(
        executor_module,
        "OwnedProcessTree",
        lambda process, **_kwargs: tree,
    )

    def wait_result(response, cancellation, job):
        if wait_error is not None:
            raise ToolExecutionError(
                wait_error,
                retryable=wait_error == "execution_timeout",
            )
        events.append("ready-accepted")
        cancellation.send_bytes(b"\x00")
        return {"availability": "private-domain-value"}, None

    monkeypatch.setattr(executor_module, "_wait_result", wait_result)
    return events, tree


@pytest.mark.parametrize(
    ("where", "raised", "reason"),
    [("start", OSError("no cgroup"), "start_failed"), ("read", ValueError("bad metrics"), "pipe_error")],
    ids=["before-the-worker-starts", "while-reading"],
)
def test_a_failure_turned_into_a_crash_names_its_site_and_class(monkeypatch, where, raised, reason):
    """GPAC-d follow-up: an ``OSError``, ``EOFError`` or ``ValueError`` becomes ``worker_crashed``. Before the worker was
    started it is ``start_failed``; after, ``pipe_error`` (a pydantic error in a frame is a ``ValueError``). The line also
    names the exception's class, never its message."""
    _events, tree = _install_owned_run_fakes(monkeypatch)
    if where == "start":

        def prepare_resources(execution_id):
            raise raised

        monkeypatch.setattr(tree, "prepare_resources", prepare_resources)
    else:

        def wait_result(response, cancellation, job):
            raise raised

        monkeypatch.setattr(executor_module, "_wait_result", wait_result)
    job = _owned_job()
    with capture_logs(processors=[structlog.stdlib.add_logger_name]) as logs:
        outcome = executor_module._run_owned_job(job, FixtureRegistry)
    assert outcome.error is not None and outcome.error.code == "worker_crashed"
    (event,) = _crash_events(logs)
    assert (event["crash_reason"], event["crash_cause"]) == (reason, type(raised).__name__)
    assert str(raised) not in repr(event), "the exception's message reached the log"


@pytest.mark.asyncio
async def test_observation_failure_cleans_and_quarantines_before_ready_ack():
    events = []
    job = _owned_job()
    tree = _prepared_observed_tree(
        events,
        error=PermissionError("observation denied"),
        cleanup_outcome=False,
    )
    job.tree = tree
    executor = ToolExecutor(
        _policy(workers=1, memory_limit_bytes=job.spec.memory_limit_bytes),
        FixtureRegistry,
    )
    executor._admit("observation-owner", 1)
    job.principal_key = "observation-owner"
    job.lane = executor._available.get_nowait()
    executor._jobs[job.spec.execution_id] = job

    try:
        with _Frames([_ready(job), _result(job)], events) as response:
            with pytest.raises(ToolExecutionError) as caught:
                executor_module._wait_result(response, _Commands(events), job)
        assert caught.value.code == "service_unavailable"
        assert caught.value.retryable is True
        cleaned = tree.cleanup(time.monotonic() + 1)
        assert events == [
            ("identity", (101, 1.25)),
            ("containment", 101),
            ("session", "observed-ready"),
            ("read", "ready"),
            ("observe", (101, 1.25, 101)),
            ("cleanup", False),
        ]

        future = asyncio.get_running_loop().create_future()
        future.set_result(
            executor_module._Outcome(
                None,
                ToolError(code="cleanup_failed", retryable=False),
                job.metrics,
                cleaned,
            )
        )
        job.io_task = future
        executor._job_finished(job, future)
        snapshot = executor.snapshot()
        assert job.quarantined is True
        assert (
            snapshot.pending,
            snapshot.active,
            snapshot.degraded_lanes,
            snapshot.resources.memory_reserved_bytes,
        ) == (1, 1, 1, job.spec.memory_limit_bytes)
        assert executor._available.qsize() == 0
    finally:
        tree.cleanup_outcome = True
        await executor.shutdown()

    released = executor.snapshot()
    assert released.pending == 0
    assert released.resources.memory_reserved_bytes == 0
    assert tree.closed is True


def test_hard_memory_group_is_prepared_and_attached_before_worker_ack(
    monkeypatch,
):
    events, _tree = _install_owned_run_fakes(monkeypatch)
    job = _owned_job()

    outcome = executor_module._run_owned_job(
        job,
        FixtureRegistry,
        resource_controller=object(),
    )

    # ``test_ready_is_adopted_before_ack_and_result_consumption`` exercises the
    # real handshake. This seam proves all hard-memory setup precedes that path.
    ordered = []
    for event in events:
        if isinstance(event, str) and event != "cleanup":
            ordered.append(event)
        elif isinstance(event, tuple) and event and event[0] == "command" and event[-1] == b"\x00":
            ordered.append(event)
    assert ordered == [
        "cgroup-created",
        "memory-limit-written",
        "memory-limit-read-back",
        "process-start",
        "worker-attached",
        "ready-accepted",
        ("command", "child-2", b"\x00"),
    ]
    assert outcome.error is None
    assert outcome.cleaned is True


@pytest.mark.parametrize(
    (
        "wait_error",
        "memory_limit_exceeded",
        "cleaned",
        "expected_code",
    ),
    [
        pytest.param(
            "execution_timeout",
            False,
            True,
            "execution_timeout",
            id="hard-timeout-survives-cleanup",
        ),
        pytest.param(
            "worker_crashed",
            True,
            True,
            "memory_limit",
            id="oom-outranks-crash-after-cleanup",
        ),
        pytest.param(
            "memory_limit",
            True,
            False,
            "cleanup_failed",
            id="cleanup-failure-outranks-oom",
        ),
    ],
)
def test_owned_job_error_precedence_and_nested_resource_metrics(
    monkeypatch,
    wait_error,
    memory_limit_exceeded,
    cleaned,
    expected_code,
):
    _events, tree = _install_owned_run_fakes(
        monkeypatch,
        cleaned=cleaned,
        memory_limit_exceeded=memory_limit_exceeded,
        wait_error=wait_error,
    )
    job = _owned_job()

    outcome = executor_module._run_owned_job(
        job,
        FixtureRegistry,
        resource_controller=object(),
    )

    assert outcome.error is not None
    assert outcome.error.code == expected_code
    assert outcome.value is None
    assert outcome.cleaned is cleaned
    assert outcome.metrics.resources is not None
    assert outcome.metrics.resources.model_dump(mode="json") == {
        "memory": {
            "mode": "cgroup_v2_hard",
            "limit_bytes": _GIB,
            "peak_observed_bytes": 536_870_912,
        }
    }
    assert outcome.metrics.execution_ms is not None
    assert outcome.metrics.cleanup_ms is not None
    assert outcome.metrics.total_ms is not None
    assert tree.closed is cleaned


@dataclass
class _NativeProcess:
    pid: int
    born: float
    state: str = "running"
    running: bool = True
    rss: int = 0
    descendants: tuple = ()
    signals: list = field(default_factory=list)
    children_calls: list = field(default_factory=list)

    def create_time(self):
        return self.born

    def is_running(self):
        return self.running

    def status(self):
        return self.state

    def children(self, recursive=False):
        self.children_calls.append(recursive)
        return list(self.descendants)

    def memory_info(self):
        return SimpleNamespace(rss=self.rss)

    def terminate(self):
        self.signals.append(signal.SIGTERM)

    def kill(self):
        self.signals.append(signal.SIGKILL)


class _ProcessHandle:
    def __init__(self, pid=101, exitcode=0):
        self.pid = pid
        self.exitcode = exitcode
        self.closed = False
        self.calls = []

    def is_alive(self):
        return self.exitcode is None

    def join(self, timeout):
        self.calls.append(("join", timeout))

    def close(self):
        self.closed = True
        self.calls.append(("close",))

    def terminate(self):
        self.calls.append(("terminate",))

    def kill(self):
        self.calls.append(("kill",))


def _native_view(monkeypatch, processes, groups=None):
    events = []
    groups = groups or {}

    def process(pid):
        if pid not in processes:
            raise psutil.NoSuchProcess(pid)
        return processes[pid]

    monkeypatch.setattr(
        tree_module,
        "psutil",
        SimpleNamespace(
            Process=process,
            process_iter=lambda attrs: iter(processes.values()),
            NoSuchProcess=psutil.NoSuchProcess,
            AccessDenied=psutil.AccessDenied,
            STATUS_ZOMBIE=psutil.STATUS_ZOMBIE,
        ),
    )
    monkeypatch.setattr(
        tree_module,
        "os",
        SimpleNamespace(getpgrp=lambda: 999, getpgid=lambda pid: groups.get(pid, -1), killpg=lambda pgid, sig: events.append((pgid, sig))),
    )
    return events


def test_observed_process_tree_sums_owned_rss_enforces_limit_and_leaves_sibling_alone(
    monkeypatch,
):
    child = _NativeProcess(102, 1.5, rss=200)
    grandchild = _NativeProcess(103, 1.75, rss=300)
    sibling = _NativeProcess(201, 2.0, rss=50_000)
    root = _NativeProcess(
        101,
        1.25,
        rss=100,
        descendants=(child, grandchild),
    )
    processes = {member.pid: member for member in (root, child, grandchild, sibling)}
    group_signals = _native_view(
        monkeypatch,
        processes,
        {
            root.pid: root.pid,
            child.pid: root.pid,
            grandchild.pid: root.pid,
            sibling.pid: sibling.pid,
        },
    )
    tree = tree_module.OwnedProcessTree(
        _ProcessHandle(pid=root.pid, exitcode=None),
        memory_limit_bytes=600,
    )
    tree.confirm_session(
        pid=root.pid,
        group_id=root.pid,
        created_at=root.born,
    )

    tree.observe_memory_limit()

    assert tree.memory_mode == "process_tree_observed"
    assert tree.peak_observed_bytes == 600
    assert sibling.pid not in tree.known
    grandchild.rss = 301
    with pytest.raises(ToolExecutionError) as caught:
        tree.observe_memory_limit()
    assert caught.value.code == "memory_limit"
    assert caught.value.retryable is False
    assert tree.memory_limit_exceeded is True
    assert tree.resource_metrics().model_dump(mode="json") == {
        "memory": {
            "mode": "process_tree_observed",
            "limit_bytes": 600,
            "peak_observed_bytes": 601,
        }
    }

    tree._signal(force=True)

    assert group_signals == [(root.pid, signal.SIGKILL)]
    assert root.signals == [signal.SIGKILL]
    assert child.signals == [signal.SIGKILL]
    assert grandchild.signals == [signal.SIGKILL]
    assert sibling.signals == []


@pytest.mark.parametrize("state", ["different-birth", "zombie", "not-running", "gone"])
def test_process_identity_never_targets_a_reused_or_terminated_pid(state, monkeypatch):
    native = _NativeProcess(101, 1.25)
    processes = {101: native}
    if state == "different-birth":
        native.born = 2.5
    elif state == "zombie":
        native.state = psutil.STATUS_ZOMBIE
    elif state == "not-running":
        native.running = False
    else:
        processes.clear()
    _native_view(monkeypatch, processes)
    assert tree_module.ProcessIdentity(101, 1.25).current() is None
    assert native.signals == []


def test_reused_session_leader_pid_cannot_receive_group_or_individual_signals(monkeypatch):
    replacement = _NativeProcess(101, 2.5)
    events = _native_view(monkeypatch, {101: replacement}, {101: 101})
    handle = _ProcessHandle()
    tree = tree_module.OwnedProcessTree(handle)
    tree.root = tree_module.ProcessIdentity(101, 1.25)
    tree.known[101] = tree.root
    tree.group_id = 101

    tree._signal(force=True)

    assert events == []
    assert replacement.signals == []
    assert handle.calls == []


@pytest.mark.parametrize(
    ("pid", "pgid", "birth"),
    [(102, 102, 1.25), (101, 102, 1.25), (101, 101, 2.5)],
)
def test_session_confirmation_rejects_foreign_or_changed_identity(pid, pgid, birth, monkeypatch):
    _native_view(monkeypatch, {})
    tree = tree_module.OwnedProcessTree(_ProcessHandle())
    original = tree_module.ProcessIdentity(101, 1.25)
    tree.root = original
    with pytest.raises(ValueError):
        tree.confirm_session(pid=pid, group_id=pgid, created_at=birth)
    assert tree.root == original
    assert tree.group_id is None
    assert not tree.known


def test_session_confirmation_rejects_the_supervisor_process_group(monkeypatch):
    _native_view(monkeypatch, {})
    tree = tree_module.OwnedProcessTree(_ProcessHandle(pid=999))
    with pytest.raises(ValueError):
        tree.confirm_session(pid=999, group_id=999, created_at=1.25)
    assert tree.group_id is None


def test_tree_tracks_recursive_children_and_group_members_after_leader_exit(monkeypatch):
    child = _NativeProcess(102, 1.5)
    grandchild = _NativeProcess(103, 1.75)
    unrelated = _NativeProcess(201, 2.0)
    root = _NativeProcess(101, 1.25, descendants=(child, grandchild))
    processes = {member.pid: member for member in (root, child, grandchild, unrelated)}
    events = _native_view(monkeypatch, processes, {101: 101, 102: 101, 103: 101, 201: 201})
    tree = tree_module.OwnedProcessTree(_ProcessHandle())
    tree.root = tree_module.ProcessIdentity(101, 1.25)
    tree.known[101] = tree.root
    tree.group_id = 101

    assert {member.pid for member in tree.running_members()} == {101, 102, 103}
    assert root.children_calls == [True]
    del processes[101]
    assert {member.pid for member in tree.running_members()} == {102, 103}
    tree._signal(force=True)
    assert events == [(101, signal.SIGKILL)]
    assert child.signals == grandchild.signals == [signal.SIGKILL]
    assert unrelated.signals == []


def test_running_members_keeps_owned_root_when_unrelated_group_lookup_is_denied(monkeypatch):
    root = _NativeProcess(101, 1.25)
    unrelated = _NativeProcess(201, 2.0)
    processes = {root.pid: root, unrelated.pid: unrelated}
    _native_view(monkeypatch, processes, {root.pid: root.pid})

    def getpgid(pid):
        if pid == unrelated.pid:
            raise PermissionError(errno.EPERM, "permission denied")
        return root.pid

    monkeypatch.setattr(tree_module.os, "getpgid", getpgid)
    tree = tree_module.OwnedProcessTree(_ProcessHandle(pid=root.pid))
    tree.confirm_session(pid=root.pid, group_id=root.pid, created_at=root.born)

    members = tree.running_members()

    assert [member.pid for member in members] == [root.pid]
    assert set(tree.known) == {root.pid}
    assert root.children_calls == [True]


def test_wait_empty_requires_kernel_confirmation_after_process_snapshot_is_empty(monkeypatch):
    handle = _ProcessHandle(exitcode=0)
    _native_view(monkeypatch, {})
    events = []
    probes = iter([None, ProcessLookupError(errno.ESRCH, "No such process")])

    def killpg(group_id, signal_number):
        assert (group_id, signal_number) == (101, 0)
        outcome = next(probes)
        events.append("group-alive" if outcome is None else "group-gone")
        if outcome is not None:
            raise outcome

    monkeypatch.setattr(tree_module.os, "killpg", killpg)
    monkeypatch.setattr(
        tree_module,
        "time",
        SimpleNamespace(
            monotonic=lambda: 100.0,
            sleep=lambda _duration: events.append("recheck"),
        ),
    )
    tree = tree_module.OwnedProcessTree(handle)
    tree.root = tree_module.ProcessIdentity(101, 1.25)
    tree.known[101] = tree.root
    tree.group_id = 101

    assert tree._wait_empty(101.0) is True
    assert events == ["group-alive", "recheck", "group-gone"]


def test_cleanup_tolerates_permission_error_when_group_leader_exits_before_signal(monkeypatch):
    handle = _ProcessHandle(exitcode=None)
    child = _NativeProcess(102, 1.5)
    root = _NativeProcess(101, 1.25, descendants=(child,))
    processes = {root.pid: root, child.pid: child}
    _native_view(monkeypatch, processes, {root.pid: root.pid, child.pid: root.pid})
    tree = tree_module.OwnedProcessTree(handle)
    tree.root = tree_module.ProcessIdentity(root.pid, root.born)
    tree.known[root.pid] = tree.root
    tree.group_id = root.pid
    observations = iter([False, True])
    events = []

    assert tree._group_is_owned() is True

    def wait_empty(_deadline):
        observation = next(observations)
        events.append(("empty", observation))
        assert handle.calls == []
        return observation

    def killpg(group_id, signal_number):
        assert (group_id, signal_number) == (root.pid, signal.SIGTERM)
        events.append(("killpg", signal_number))
        processes.pop(root.pid)
        handle.exitcode = 0
        raise PermissionError(errno.EPERM, "Operation not permitted")

    monkeypatch.setattr(tree, "_wait_empty", wait_empty)
    monkeypatch.setattr(tree_module.os, "killpg", killpg)

    assert tree.cleanup(time.monotonic() + 5) is True
    assert events == [("empty", False), ("killpg", signal.SIGTERM), ("empty", True)]
    assert root.signals == []
    assert child.signals == [signal.SIGTERM]
    assert handle.calls == [("join", 0), ("close",)]
    assert tree.closed is True


@pytest.mark.asyncio
async def test_leaderless_reused_group_is_not_signalled_and_quarantines_its_lane(monkeypatch):
    handle = _ProcessHandle(exitcode=0)
    _native_view(monkeypatch, {})
    now = [100.0]
    group_calls = []

    def killpg(group_id, signal_number):
        group_calls.append((group_id, signal_number))

    def advance_clock(_duration):
        now[0] = 101.0

    monkeypatch.setattr(tree_module.os, "killpg", killpg)
    monkeypatch.setattr(
        tree_module,
        "time",
        SimpleNamespace(monotonic=lambda: now[0], sleep=advance_clock),
    )
    tree = tree_module.OwnedProcessTree(handle)
    tree.root = tree_module.ProcessIdentity(101, 1.25)
    tree.known[101] = tree.root
    tree.group_id = 101

    cleaned = tree.cleanup(100.03)

    assert cleaned is False
    assert group_calls
    assert all(call == (101, 0) for call in group_calls)
    assert tree.closed is False
    assert handle.closed is False
    assert handle.calls == []

    executor = ToolExecutor(_policy(workers=1), FixtureRegistry)
    executor._admit("leaderless-owner", 1)
    job = _owned_job()
    job.principal_key = "leaderless-owner"
    job.lane = executor._available.get_nowait()
    job.tree = tree
    executor._jobs[job.spec.execution_id] = job
    future = asyncio.get_running_loop().create_future()
    future.set_result(
        executor_module._Outcome(
            None,
            ToolError(code="cleanup_failed", retryable=False),
            ToolItemMetrics(),
            cleaned,
        )
    )
    job.io_task = future
    try:
        executor._job_finished(job, future)

        snapshot = executor.snapshot()
        assert job.quarantined is True
        assert (snapshot.pending, snapshot.active, snapshot.degraded_lanes, snapshot.available) == (1, 1, 1, False)
        assert executor._available.qsize() == 0
    finally:
        tree.group_id = None
        await executor.shutdown()

    assert executor.snapshot().pending == 0


@pytest.mark.parametrize("with_child", [False, True], ids=["root-only", "surviving-child"])
def test_root_exit_between_identity_check_and_child_scan_fails_closed_for_unknown_survivors(with_child, monkeypatch):
    handle = _ProcessHandle(exitcode=None)
    processes = {}

    class RemainingChild(_NativeProcess):
        def terminate(self):
            super().terminate()
            self.running = False

        def kill(self):
            super().kill()
            self.running = False

    class ExitingRoot(_NativeProcess):
        def children(self, recursive=False):
            assert recursive is True
            processes.pop(self.pid)
            handle.exitcode = 0
            raise psutil.NoSuchProcess(self.pid)

    root = ExitingRoot(101, 1.25)
    child = RemainingChild(102, 1.5)
    processes[root.pid] = root
    if with_child:
        processes[child.pid] = child
    events = _native_view(monkeypatch, processes, {101: 101, 102: 101})
    tree = tree_module.OwnedProcessTree(handle)
    tree.root = tree_module.ProcessIdentity(101, 1.25)
    tree.known[101] = tree.root
    tree.group_id = 101
    now = [100.0]

    def killpg(group_id, signal_number):
        if signal_number != 0:
            events.append((group_id, signal_number))
            return
        if any(process.running for process in processes.values()):
            return
        raise ProcessLookupError(errno.ESRCH, "No such process")

    monkeypatch.setattr(tree_module.os, "killpg", killpg)
    monkeypatch.setattr(tree_module.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(tree_module.time, "sleep", lambda _duration: now.__setitem__(0, 101.0))

    assert tree.cleanup(100.05) is (not with_child)
    assert tree.closed is (not with_child)
    assert handle.closed is (not with_child)
    assert root.signals == []
    if with_child:
        assert child.running is True
        assert child.signals == []
        assert handle.calls == []
    else:
        assert events == []


@pytest.mark.parametrize("confirmed_empty", [False, True], ids=["retain-handles", "close-after-proof"])
def test_cleanup_escalates_and_retains_handles_until_termination_is_observed(confirmed_empty, monkeypatch):
    handle = _ProcessHandle()
    tree = tree_module.OwnedProcessTree(handle)
    observations = iter([False, False, confirmed_empty])
    events = []
    monkeypatch.setattr(tree, "running_members", lambda: [])
    monkeypatch.setattr(tree, "_wait_empty", lambda deadline: next(observations))
    monkeypatch.setattr(tree, "_signal", lambda force: events.append(force))

    assert tree.cleanup(time.monotonic() + 5) is confirmed_empty
    assert events == [False, True]
    assert tree.closed is confirmed_empty
    assert handle.closed is confirmed_empty
    assert handle.calls == ([("join", 0), ("close",)] if confirmed_empty else [])


def test_cleanup_does_not_claim_success_when_native_inspection_is_denied(monkeypatch):
    handle = _ProcessHandle()
    tree = tree_module.OwnedProcessTree(handle)

    def denied():
        raise psutil.AccessDenied(101)

    monkeypatch.setattr(tree, "running_members", denied)
    assert tree.cleanup(time.monotonic() + 5) is False
    assert tree.closed is False
    assert handle.closed is False
    assert handle.calls == []


# ---------------------------------------------------------------------------
# Progress messages (lot V1 of project 67): child → parent → listener
# ---------------------------------------------------------------------------


async def _run_with_progress(runtime: _Runtime, scenario: str) -> tuple[ToolComputeFailure | object, list]:
    """One real worker item whose progress messages are collected as the executor hands them over."""
    executor = runtime.executor(workers=1)
    events: list = []
    task = asyncio.create_task(executor.compute(_batch(_item("owned-progress", scenario)), principal_key="private-principal", on_progress=events.append))
    runtime.tasks.append(task)
    handle = await _begin_worker(runtime.harness, stage="compute")
    response = await asyncio.wait_for(task, timeout=_WAIT)
    await asyncio.to_thread(_assert_native_termination, handle)
    (result,) = response.results
    return result, events


def _phases(events: list) -> list[tuple[str, int | None, int | None]]:
    return [(event.phase, event.step, event.total) for event in events]


@pytest.mark.asyncio
async def test_report_progress_sends_declared_phases_between_ready_and_result(runtime):
    """A real child reports the declared phases: they reach the listener in order, with the item's correlation id and a
    non-decreasing elapsed time, all before the result, which is intact."""
    result, events = await _run_with_progress(runtime, "progress")

    assert result.status == "success", result
    assert result.result["status"] == "ready"
    assert _phases(events) == [("validate", None, None), ("search", 1, 2), ("search", 2, 2), ("report", None, None)]
    assert {event.correlation_id for event in events} == {"owned-progress"}
    assert {event.phase for event in events} <= set(FIXTURE_PROGRESS_PHASES)
    elapsed = [event.elapsed_ms for event in events]
    assert elapsed == sorted(elapsed) and elapsed[0] >= 0


@pytest.mark.asyncio
async def test_undeclared_phase_or_extra_field_is_dropped_not_fatal(runtime):
    """An undeclared phase, a step over its total, a total without a step, an extra field, a step of the wrong type or
    zero: each is dropped, the calculation ends well, and only the valid message passes (contract §10: not a worker_crashed)."""
    result, events = await _run_with_progress(runtime, "progress_rogue")

    assert result.status == "success", result
    assert _phases(events) == [("report", None, None)]
    assert "PRIVATE" not in repr(events)


@pytest.mark.asyncio
async def test_progress_messages_are_capped_and_deduplicated(runtime):
    """A flood: a repeated (phase, step, total) passes once, and no more than the cap reaches the listener; the result is
    intact."""
    result, events = await _run_with_progress(runtime, "progress_flood")

    assert result.status == "success", result
    phases = _phases(events)
    assert len(phases) == executor_module.TOOL_PROGRESS_MESSAGE_CAP == 50
    assert len(set(phases)) == len(phases)
    assert phases[:3] == [("search", 1, None), ("search", 1, 100), ("search", 2, 100)]


def test_child_progress_reporter_is_bounded_and_closes(monkeypatch):
    """The child's reporter never blocks or raises: it drops a malformed call, stops at its own frame cap (so the pipe
    cannot fill), swallows a broken pipe, and sends nothing once compute has returned."""
    sent: list[bytes] = []

    class _Pipe:
        broken = False

        def send_bytes(self, payload: bytes) -> None:
            if self.broken:
                raise BrokenPipeError
            sent.append(payload)

    pipe = _Pipe()
    reporter = worker_module.PipeProgressReporter(pipe, "e" * 32)
    reporter.report("search", 1, 2)
    for malformed in (("search", True, None), ("search", -1, None), (7, None, None), ("search", 1.5, None)):
        reporter.report(*malformed)
    assert [decode_json(frame) for frame in sent] == [{"kind": "progress", "execution_id": "e" * 32, "phase": "search", "step": 1, "total": 2}]

    for step in range(2, 500):
        reporter.report("search", step, None)
    assert len(sent) == worker_module.CHILD_PROGRESS_FRAME_CAP

    pipe.broken = True
    other = worker_module.PipeProgressReporter(pipe, "f" * 32)
    other.report("search")  # a broken pipe is swallowed

    pipe.broken = False
    closed = worker_module.PipeProgressReporter(pipe, "g" * 32)
    closed.close()
    before = len(sent)
    closed.report("search")
    assert len(sent) == before
    assert not hasattr(closed, "send_frame"), "the reporter writes progress frames only, never a raw frame"

    context = ToolExecutionContext(execution_id="x", soft_deadline=time.monotonic() + 10, hard_deadline=time.monotonic() + 20, cancelled=lambda: False)
    context.report_progress("search", 1, 2)  # no channel: a no-op


# ---------------------------------------------------------------------------
# Worker log lines (lot LOGS of project 67): the child's lines reach the parent's log, bounded and masked
# ---------------------------------------------------------------------------


async def _run_with_logs(runtime: _Runtime, scenario: str) -> tuple[object, list[dict]]:
    """One real worker item, with the parent at INFO and its structured lines captured."""
    executor = runtime.executor(workers=1)
    root = logging.getLogger()
    level = root.level
    root.setLevel(logging.INFO)
    try:
        with capture_logs() as lines, structlog.contextvars.bound_contextvars(request_id="the-request"):
            task = asyncio.create_task(executor.compute(_batch(_item("owned-logs", scenario)), principal_key="private-principal"))
            runtime.tasks.append(task)
            handle = await _begin_worker(runtime.harness, stage="compute")
            response = await asyncio.wait_for(task, timeout=_WAIT)
            await asyncio.to_thread(_assert_native_termination, handle)
    finally:
        root.setLevel(level)
    (result,) = response.results
    return result, lines


@pytest.mark.asyncio
async def test_worker_log_lines_reach_the_parent_log(runtime):
    """A real child's lines reach the parent's log at the parent's level: a structured line keeps its fields and gains the
    item's execution id; a line under the level stays out; a library's plain line arrives as text; a malformed log frame
    is dropped, never fatal, and the result is intact."""
    result, lines = await _run_with_logs(runtime, "log")

    assert result.status == "success", result
    execution_id = result.result["execution_id"]
    worker = [line for line in lines if line.get("worker") == "tool"]
    fixture = [line for line in worker if line["event"] == "Fixture line"]
    assert len(fixture) == 1, worker
    assert fixture[0]["log_level"] == "info"
    assert fixture[0]["seed"] == 11 and fixture[0]["value"] == 1.5
    assert fixture[0]["execution_id"] == execution_id
    assert fixture[0]["worker_logger"] == "tools.fixture"
    assert not [line for line in worker if line["event"] == "Fixture debug line"]
    library = [line for line in worker if line["event"] == "Library line w"]
    assert len(library) == 1 and library[0]["log_level"] == "warning" and library[0]["worker_logger"] == "fixture.library"
    assert "PRIVATE" not in repr(lines)
    (hostile,) = [line for line in worker if line["event"] == "Hostile line %s"]
    assert "positional_args" not in hostile and hostile.get("request_id") != "FAKE"


@pytest.mark.asyncio
async def test_worker_log_flood_is_capped_with_one_count_line(runtime):
    """A flood: the child sends at most its cap of lines, then one line that counts the rest; the result is intact."""
    result, lines = await _run_with_logs(runtime, "log_flood")

    assert result.status == "success", result
    worker = [line for line in lines if line.get("worker") == "tool"]
    flood = [line for line in worker if line["event"] == "Flood line"]
    assert len(flood) == worker_module.CHILD_LOG_FRAME_CAP < FIXTURE_LOG_FLOOD_LINES
    assert [line["index"] for line in flood] == list(range(worker_module.CHILD_LOG_FRAME_CAP))
    (dropped,) = [line for line in worker if line["event"] == "Tool worker log lines dropped"]
    assert dropped["dropped"] == FIXTURE_LOG_FLOOD_LINES - worker_module.CHILD_LOG_FRAME_CAP
    assert dropped["log_level"] == "warning"


def test_child_log_channel_is_bounded_and_silent_elsewhere(monkeypatch):
    """The child's log channel never blocks or raises: it shares the progress frames' lock, stops at its own cap and counts
    the rest in one line at close, cuts a line too long for its frame, swallows a broken pipe, and in a process forked from
    the worker (a seeded run) it sends nothing, so two processes never write on one pipe."""
    sent: list[bytes] = []

    class _Pipe:
        broken = False

        def send_bytes(self, payload: bytes) -> None:
            if self.broken:
                raise BrokenPipeError
            sent.append(payload)

    pipe = _Pipe()
    channel = worker_module.PipeProgressReporter(pipe, "e" * 32)
    channel.log(logging.INFO, "tools.fixture", "one line")
    assert decode_json(sent[0]) == {"kind": "log", "execution_id": "e" * 32, "level": logging.INFO, "logger": "tools.fixture", "message": "one line"}

    channel.log(logging.INFO, "tools.fixture", "x" * 100_000)
    long_line = decode_json(sent[1])
    assert len(sent[1]) <= LOG_FRAME_MAX_BYTES and long_line["message"].startswith("x") and long_line["message"].endswith("…")

    for index in range(worker_module.CHILD_LOG_FRAME_CAP + 40):
        channel.log(logging.INFO, "tools.fixture", f"line {index}")
    assert len(sent) == worker_module.CHILD_LOG_FRAME_CAP
    channel.report("search", 1, 2)  # the progress frames keep their own cap
    assert decode_json(sent[-1])["kind"] == "progress"
    channel.close()
    counted = decode_json(sent[-1])
    assert counted["kind"] == "log" and counted["level"] == logging.WARNING
    assert decode_json(counted["message"].encode()) == {"event": "Tool worker log lines dropped", "dropped": 42}
    before = len(sent)
    channel.log(logging.INFO, "tools.fixture", "after close")
    assert len(sent) == before

    pipe.broken = True
    worker_module.PipeProgressReporter(pipe, "f" * 32).log(logging.INFO, "x", "a broken pipe is swallowed")

    pipe.broken = False
    forked = worker_module.PipeProgressReporter(pipe, "g" * 32)
    monkeypatch.setattr(worker_module.os, "getpid", lambda: -1)
    forked.log(logging.INFO, "x", "from a forked seeded run")
    forked.report("search")
    forked.close()
    assert len(sent) == before


def test_child_log_routing_keeps_the_level_and_masks_secrets():
    """In the child, structured and library lines go to the channel as one rendered line each, at the level the parent
    gave; a secret of the job in flight never leaves the child unmasked."""
    from backend.app.utils.runtime.secret_masking import secrets_in_flight  # noqa: PLC0415 — beside its only use

    sent: list[bytes] = []

    class _Pipe:
        def send_bytes(self, payload: bytes) -> None:
            sent.append(payload)

    channel = worker_module.PipeProgressReporter(_Pipe(), "e" * 32)
    # The routing reconfigures this process's logging: saved and put back here, in the test's own body, so pytest's
    # capture handlers (swapped between setup and call) are never re-attached stale.
    root = logging.getLogger()
    handlers, level, config = root.handlers[:], root.level, structlog.get_config()
    try:
        worker_module.route_logs_to_parent(channel, logging.INFO)
        with secrets_in_flight(frozenset({"S3CRET-VALUE"})):
            get_logger("tools.fixture").info("Token S3CRET-VALUE", key="S3CRET-VALUE", seed=3)
            get_logger("tools.fixture").debug("Hidden line")
            logging.getLogger("fixture.library").warning("Library S3CRET-VALUE")
    finally:
        for handler in root.handlers[:]:
            root.removeHandler(handler)
        for handler in handlers:
            root.addHandler(handler)
        root.setLevel(level)
        structlog.configure(**config)

    frames = [decode_json(frame) for frame in sent]
    assert "S3CRET-VALUE" not in repr(frames)
    assert [frame["logger"] for frame in frames] == ["tools.fixture", "fixture.library"]
    structured = decode_json(frames[0]["message"].encode())
    assert structured["event"] == "Token ***" and structured["key"] == "***" and structured["seed"] == 3
    assert frames[1]["level"] == logging.WARNING and frames[1]["message"] == "Library ***"


def test_execute_puts_the_job_secrets_in_flight(monkeypatch):
    """The worker runs the plugin with the job's secrets in flight, so the lines it logs are masked before they leave."""
    from contextlib import contextmanager  # noqa: PLC0415 — beside its only use

    seen: list[frozenset[str]] = []

    @contextmanager
    def recording(values: frozenset[str]):
        seen.append(values)
        yield

    class _Settings:
        @staticmethod
        def secret_values() -> frozenset[str]:
            return frozenset({"K3Y"})

    monkeypatch.setattr(worker_module, "secrets_in_flight", recording)
    monkeypatch.setattr(FixturePlugin, "bind_settings", lambda self, bound: None, raising=False)
    frame = worker_module._execute(_in_process_job("echo", settings=_Settings()), SimpleNamespace(is_set=lambda: False), FixtureRegistry)

    assert frame["status"] == "success", frame
    assert seen == [frozenset({"K3Y"})]


def _in_process_job(scenario: str, *, parameters: dict | None = None, **changes) -> ToolWorkerJob:
    """A worker job for the fixture Tool, for the worker's ``_execute`` run in this process."""
    item = _item("in-process", scenario)
    now = time.monotonic()
    job = ToolWorkerJob(
        execution_id=uuid4().hex,
        tool_code=item.tool_code,
        contract_version=item.contract_version,
        implementation_version=item.implementation_version,
        schema_fingerprint=item.schema_fingerprint,
        parameters=encode_json(parameters if parameters is not None else item.parameters),
        soft_deadline=now + 50,
        hard_deadline=now + 60,
        max_parameter_bytes=1_048_576,
        max_result_bytes=1_048_576,
        max_json_depth=32,
    )
    return replace(job, **changes) if changes else job


def _failure_lines(scenario: str, **changes) -> tuple[dict, list[dict]]:
    """The worker run in this process on ``scenario``: its result frame, and its «Tool plugin failed» lines."""
    with capture_logs() as lines:
        frame = worker_module._execute(_in_process_job(scenario, **changes), SimpleNamespace(is_set=lambda: False), FixtureRegistry)
    return frame, [line for line in lines if line["event"] == worker_module.PLUGIN_FAILURE_EVENT]


# ---------------------------------------------------------------------------
# A plugin failure keeps its cause (H-60 follow-up of lot LOGS): one line, the class and the code site, never the message
# ---------------------------------------------------------------------------


def test_worker_logs_a_plugin_failure_once_by_class_and_site():
    """A plugin that raises: the item fails with its code, and the worker writes one line naming the Tool, the phase, the
    exception's class and where it was raised, never its message, which can carry the user's amounts."""
    frame, failures = _failure_lines("raise")

    assert frame["status"] == "error" and frame["error"]["code"] == "execution_failed"
    (line,) = failures
    assert line["log_level"] == "error"
    assert line["tool_code"] == FIXTURE_TOOL_CODE and line["phase"] == "compute"
    assert line["error_type"] == "_PrivateFixtureFailure"
    assert line["where"].startswith("backend/test_scripts/test_services/_tools_executor_fixtures.py:")
    assert "PRIVATE" not in repr(line) and "1234.56" not in repr(line)


def test_worker_does_not_log_again_a_failure_the_plugin_logged():
    """A plugin that logged its own failure before re-raising it (the PAC's ``_log_engine_failure``): the «reported» mark
    tells the worker, which writes nothing more. One line per failure."""
    with capture_logs() as lines:
        frame = worker_module._execute(_in_process_job("raise_reported"), SimpleNamespace(is_set=lambda: False), FixtureRegistry)

    assert frame["status"] == "error" and frame["error"]["code"] == "execution_failed"
    assert [line["event"] for line in lines if line["event"] in ("Fixture engine failure", worker_module.PLUGIN_FAILURE_EVENT)] == ["Fixture engine failure"]


def test_worker_logs_an_invalid_output_without_its_text():
    """A result its output contract refuses is a plugin's bug: one line, the phase and the class, never the refused text."""
    frame, failures = _failure_lines("invalid_output")

    assert frame["status"] == "error" and frame["error"]["code"] == "invalid_output"
    (line,) = failures
    assert line["phase"] == "output" and line["error_type"] == "ValidationError"
    assert "PRIVATE_OUTPUT_REJECTED" not in repr(line)


def test_worker_does_not_log_invalid_parameters():
    """Parameters the input contract refuses are the caller's, answered with their own details: no failure line."""
    frame, failures = _failure_lines("echo", parameters={"operation": "exercise", "scenario": "not-a-scenario"})

    assert frame["status"] == "error" and frame["error"]["code"] == "invalid_parameters"
    assert failures == []


@pytest.mark.asyncio
async def test_worker_failure_line_reaches_the_parent_log(runtime):
    """A real child: the failure line is written after compute returned, and still reaches the parent's log, with the item's
    execution id: the channel stays open for log lines until the result frame."""
    result, lines = await _run_with_logs(runtime, "raise")

    assert result.status == "error" and result.error.code == "execution_failed"
    errors = [line for line in lines if line.get("log_level") in {"error", "critical"}]
    (line,) = errors  # one line for the failure: the parent writes none of its own
    assert line.get("worker") == "tool" and line["event"] == worker_module.PLUGIN_FAILURE_EVENT, errors
    assert line["error_type"] == "_PrivateFixtureFailure" and line["phase"] == "compute"
    assert line["execution_id"] and "PRIVATE" not in repr(lines)


@pytest.mark.asyncio
async def test_worker_does_not_log_again_in_a_child_a_failure_the_plugin_logged(runtime):
    """A real child: a failure the plugin logged inside its ``except`` and re-raised (as the PAC does) is marked «reported»
    under the child's own logging, so the parent's log holds the plugin's line only, never the worker's second one."""
    result, lines = await _run_with_logs(runtime, "raise_reported")

    assert result.status == "error" and result.error.code == "execution_failed"
    errors = [line for line in lines if line.get("log_level") in {"error", "critical"}]
    (line,) = errors
    assert line.get("worker") == "tool" and line["event"] == "Fixture engine failure", errors
    assert "PRIVATE" not in repr(lines)


# ---------------------------------------------------------------------------
# The soft time is the calculation's (release 1.5): it counts from the start of ``compute``, and the worker's start has a cap
# of its own, the latest moment the job's time allows
# ---------------------------------------------------------------------------


async def _granted_spec(monkeypatch, clock: _Clock, *, job_timeout_ms: int = 15_000) -> ToolWorkerJob:
    """What the executor sends to a worker it grants now: 4 s of calculation and 1 s for the output. The rest of the job's
    time is the start's: 10 s in the 15 s of a preview, none in 5 s."""
    monkeypatch.setattr(executor_module, "time", clock)
    policy = _policy(workers=1, engine_timeout_ms=4_000, soft_timeout_ms=4_000, output_reserve_ms=1_000, job_timeout_ms=job_timeout_ms)
    async with _accounting_executor(monkeypatch, policy=policy) as (executor, owner):
        task = asyncio.create_task(executor.compute(_batch(_item("owned")), principal_key="owned-principal", request_started=clock.now))
        (job,) = await asyncio.to_thread(owner.wait_for_jobs, 1)
        owner.release.set()
        await asyncio.wait_for(task, timeout=_WAIT)
        return job.spec


#: The parts of a worker's start, in order: the process and its imports, then the steps of its own execution.
_START_STEPS = ("spawn", "definition", "input", "construction")


def _work_after_a_start(monkeypatch, clock: _ChildClock, spec: ToolWorkerJob, compute: Callable[[ToolExecutionContext], None], *, step: str, seconds: float) -> dict:
    """The worker's own execution of ``spec`` in this process, on ``clock``: ``step`` of its start takes ``seconds``, then the
    plugin runs ``compute``. Returns the result frame."""
    monkeypatch.setattr(base_module, "time", clock)
    monkeypatch.setattr(worker_module, "time", clock)
    definition = FixtureRegistry.get_definition(FIXTURE_TOOL_CODE)

    def spend(current: str) -> None:
        if current == step:
            clock.now += seconds

    class _InputAdapter:
        def validate_json(self, payload, **options):
            spend("input")
            return definition.input_adapter.validate_json(payload, **options)

    class _Plugin:
        def __init__(self) -> None:
            spend("construction")

        def compute(self, tool_code, parameters, context) -> FixtureOutput:
            compute(context)
            return FixtureOutput(status="ready", text=parameters.text, pid=1, execution_id=context.execution_id)

    class _Registry:
        @staticmethod
        def get_definition(tool_code):
            spend("definition")
            return replace(definition, input_adapter=_InputAdapter(), plugin_class=_Plugin)

        load_definition = get_definition

    spend("spawn")
    return worker_module._execute(spec, SimpleNamespace(is_set=lambda: False), _Registry)


@pytest.mark.asyncio
@pytest.mark.parametrize("step", _START_STEPS)
async def test_a_slow_start_leaves_the_calculation_its_whole_soft_time(monkeypatch, step):
    """On a busy machine the start alone may take more than the calculation's 4 s: 6 s here, whichever step they go to. A
    calculation of 3 s still answers."""
    clock = _ChildClock(100.0)
    spec = await _granted_spec(monkeypatch, clock)

    def compute(context: ToolExecutionContext) -> None:
        clock.now += 3.0
        context.checkpoint()

    frame = _work_after_a_start(monkeypatch, clock, spec, compute, step=step, seconds=6.0)

    assert frame["status"] == "success", frame["error"]["code"]


@pytest.mark.asyncio
async def test_the_calculation_ends_at_its_soft_time_from_its_own_start(monkeypatch):
    """A slow start gives the calculation no more than its own time: after 6 s of start it goes on just before 4 s and stops at
    4 s, although the job has 5 s left."""
    clock = _ChildClock(100.0)
    spec = await _granted_spec(monkeypatch, clock)
    went_on: list[float] = []

    def compute(context: ToolExecutionContext) -> None:
        started = clock.now
        for elapsed in (3.999, 4.0):
            clock.now = started + elapsed
            context.checkpoint()
            went_on.append(elapsed)

    frame = _work_after_a_start(monkeypatch, clock, spec, compute, step="spawn", seconds=6.0)

    assert went_on == [3.999]
    assert (frame["error"]["code"], frame["error"]["retryable"]) == ("execution_limit", True)


@pytest.mark.asyncio
@pytest.mark.parametrize("step", _START_STEPS)
async def test_a_stuck_start_ends_before_the_calculation(monkeypatch, step):
    """The start's own cap: past the job's latest soft moment, 14 s of 15 here, the worker stops and nothing is calculated."""
    clock = _ChildClock(100.0)
    spec = await _granted_spec(monkeypatch, clock)
    calculated: list[float] = []

    frame = _work_after_a_start(monkeypatch, clock, spec, lambda context: calculated.append(clock.now), step=step, seconds=14.0)

    assert (frame["error"]["code"], frame["error"]["retryable"]) == ("execution_limit", True)
    assert calculated == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("job_timeout_ms", "start_s", "soft_deadline"),
    [
        pytest.param(15_000, 0.0, 104.0, id="at-once"),
        pytest.param(15_000, 6.0, 110.0, id="slow"),
        pytest.param(15_000, 10.0, 114.0, id="the-whole-allowance"),
        pytest.param(15_000, 12.0, 114.0, id="late"),
        pytest.param(5_000, 2.0, 104.0, id="no-allowance"),
    ],
)
async def test_the_calculation_s_deadline_is_its_soft_time_inside_the_job_s(monkeypatch, job_timeout_ms, start_s, soft_deadline):
    """The deadline the plugin reads: 4 s from its start, never past the job's own latest moment, so a late start eats into the
    calculation and not into the output's reserve. A job with no time for the start, as every «plan», keeps the deadline
    counted from its grant."""
    clock = _ChildClock(100.0)
    spec = await _granted_spec(monkeypatch, clock, job_timeout_ms=job_timeout_ms)
    read: list[tuple[float, float]] = []

    _work_after_a_start(monkeypatch, clock, spec, lambda context: read.append((context.soft_deadline, context.hard_deadline)), step="spawn", seconds=start_s)

    assert read == [(soft_deadline, 100.0 + job_timeout_ms / 1000)]


# ---------------------------------------------------------------------------
# The pause between two rounds (lot PN-P2 of release 1.5)
#
# The fixture's operation «search» is resumable, «exercise» is not; the scenario «rounds» delivers its rounds and then ends
# by itself. Whatever ends a pause, the tests below ask for the same three things: no process, the lane back, no credit held.
# ---------------------------------------------------------------------------


@dataclass
class _Search:
    """One calculation somebody may answer: its task, what its channel received in order, and its worker once it runs."""

    executor: ToolExecutor
    principal: str
    task: asyncio.Task
    channel: ToolRoundsChannel
    lines: list
    handle: SpawnHandle | None = None

    @property
    def job(self):
        return self.executor._jobs[self.handle.execution_id]

    @property
    def rounds(self) -> list:
        return [line for line in self.lines if line.kind == "round"]

    @property
    def closed(self) -> list[str]:
        return [line.reason for line in self.lines if line.kind == "closed"]

    def answer(self, answer: str) -> bool:
        return self.executor.answer_round(self.principal, self.handle.execution_id, answer)

    async def shown(self, count: int = 1) -> dict:
        """Wait for the round ``count`` to be shown, and give its result."""
        await _until(lambda: len(self.rounds) >= count, f"round {count} is shown")
        return self.rounds[count - 1].result.result

    async def result(self):
        response = await asyncio.wait_for(self.task, timeout=_WAIT)
        (result,) = response.results
        return result


def _rounds_item(correlation: str = "owned-search", *, operation: str = "search", **parameters) -> ToolComputeItem:
    return _item(correlation, "rounds", operation=operation, **parameters)


def _channel(lines: list) -> ToolRoundsChannel:
    return ToolRoundsChannel(lines.append, time.monotonic() + 120)


def _ask(runtime: _Runtime, executor: ToolExecutor, *items: ToolComputeItem, principal: str = "private-principal") -> _Search:
    """Start a batch whose caller listens to the rounds, as the streaming route does; its worker is not begun."""
    lines: list = []
    channel = _channel(lines)
    task = asyncio.create_task(executor.compute(_batch(*items), principal_key=principal, on_progress=lines.append, rounds=channel))
    runtime.tasks.append(task)
    return _Search(executor, principal, task, channel, lines)


async def _search(runtime: _Runtime, executor: ToolExecutor, *, principal: str = "private-principal", **parameters) -> _Search:
    """One search somebody may answer, its worker at work on the first round."""
    search = _ask(runtime, executor, _rounds_item(**parameters), principal=principal)
    search.handle = await _begin_worker(runtime.harness, stage="round")
    return search


async def _paused(runtime: _Runtime, executor: ToolExecutor, *, principal: str = "private-principal", **parameters) -> _Search:
    search = await _search(runtime, executor, principal=principal, **parameters)
    await search.shown()
    assert executor.snapshot().paused >= 1
    return search


async def _admits_again(executor: ToolExecutor, principal: str) -> None:
    """The user has no batch left. An unknown Tool is admitted as any other, and costs no worker."""
    response = await executor.compute(_batch(_item("again").model_copy(update={"tool_code": "private_unknown"})), principal_key=principal)
    assert [result.error.code for result in response.results] == ["unknown_tool"]


async def _assert_nothing_left(executor: ToolExecutor, *handles: SpawnHandle, principals: tuple[str, ...] = ("private-principal",)) -> None:
    """What every way out of a pause leaves: no process, every lane free, no credit, no batch, no pause."""
    for handle in handles:
        await asyncio.to_thread(_assert_native_termination, handle)
    await _until(lambda: executor.snapshot().pending == 0, "the calculation gave its credit back")
    snapshot = executor.snapshot()
    assert (snapshot.active, snapshot.queued, snapshot.paused, snapshot.degraded_lanes) == (0, 0, 0, 0)
    assert executor._available.qsize() == executor.policy.workers
    assert executor._batches == set() and executor._principals == {}
    if snapshot.available:
        for principal in principals:
            await _admits_again(executor, principal)


def _texts(search: _Search) -> list[str]:
    return [line.result.result["text"] for line in search.rounds]


@pytest.mark.asyncio
async def test_a_paused_calculation_goes_on_in_its_own_process(runtime):
    """Two rounds shown, two «continue», and the calculation ends by itself: one process from the first round to the result,
    which is the last round's own; nothing says «closed». Each round reports the same progress again, and it arrives."""
    executor = runtime.executor(workers=1)
    search = await _search(runtime, executor, rounds=2)
    first = await search.shown()
    line = search.rounds[0]
    assert (line.result.correlation_id, line.result.execution_id, line.result.status) == ("owned-search", search.handle.execution_id, "success")
    assert line.answer_within_ms == executor.policy.round_answer_timeout_ms == 120_000
    assert (executor.snapshot().paused, executor.snapshot().active, search.task.done()) == (1, 1, False)

    assert search.answer("continue") is True
    second = await search.shown(2)
    assert search.answer("continue") is True
    result = await search.result()

    assert result.status == "success", result
    assert [first["text"], second["text"], result.result["text"]] == ["round 1", "round 2", "round 3"]
    assert {first["pid"], second["pid"], result.result["pid"]} == {search.handle.owned_identities[0].pid}
    assert result.execution_id == search.handle.execution_id
    assert [line.kind for line in search.lines] == ["progress", "progress", "round"] * 2 + ["progress", "progress"]
    assert _phases([line for line in search.lines if line.kind == "progress"]) == [("search", 1, 2), ("search", 2, 2)] * 3
    await _assert_nothing_left(executor, search.handle)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("way", "reason"),
    [("enough", "accepted"), ("enough-with-a-tree", "accepted"), ("nobody-answers", "unanswered"), ("memory", "memory"), ("the-child-dies", "failed")],
)
async def test_every_end_of_a_pause_gives_the_shown_result_and_frees_the_lane(runtime, monkeypatch, way, reason):
    """The user keeps the plan (once with live descendants that ignore SIGTERM); nobody answers in time; the memory is near
    its limit, so the round is never put to the question; the paused process dies. The answer is the last shown result, as a
    success, and the reason comes before it."""
    monkeypatch.setattr(executor_module, "_PAUSE_WATCH_SECONDS", 0.05)
    changes = {"nobody-answers": {"round_answer_timeout_ms": 150}, "memory": {"round_memory_percent": 1}}.get(way, {})
    executor = runtime.executor(workers=1, **changes)
    tree = way == "enough-with-a-tree"
    search = await _search(runtime, executor, rounds=1, tree=tree, ignore_term=tree)
    if way != "memory":
        await search.shown()
    if way.startswith("enough"):
        assert len(search.handle.owned_identities) == (3 if tree else 1)
        live = await asyncio.to_thread(lambda: all(identity.current() is not None for identity in search.handle.owned_identities))
        assert live, "PREMISE: the paused processes are alive until the answer"
        assert search.answer("enough") is True
    elif way == "the-child-dies":
        os.kill(search.handle.owned_identities[0].pid, signal.SIGKILL)

    result = await search.result()
    assert result.status == "success", result
    assert (result.result["text"], result.execution_id) == ("round 1", search.handle.execution_id)
    assert search.closed == [reason] and search.lines[-1].kind == "closed" and search.lines[-1].correlation_id == "owned-search"
    if way == "memory":
        assert search.rounds == [], "a final plan is not put to the question"
    else:
        assert [line.result.result for line in search.rounds] == [result.result], "the answer is the very result shown"
    await _assert_nothing_left(executor, search.handle)
    assert (executor.snapshot().completed, executor.snapshot().failed) == (2, 1), "the search succeeded; only the closing probe's unknown Tool failed"


@pytest.mark.asyncio
@pytest.mark.parametrize("way", ["page-closed", "shutdown"])
async def test_a_pause_nobody_waits_for_leaves_nothing(runtime, way):
    """The page is closed (the route cancels the compute), or the server stops: the paused process goes, and its lane is back."""
    executor = runtime.executor(workers=1)
    search = await _paused(runtime, executor)
    if way == "page-closed":
        search.task.cancel()
    else:
        await executor.shutdown()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(search.task, timeout=_WAIT)
    await _assert_nothing_left(executor, search.handle)
    if way == "shutdown":
        with pytest.raises(ToolExecutionError) as caught:
            await _admits_again(executor, "private-principal")
        assert caught.value.code == "service_unavailable"


# -- The server was asked to stop (``begin_shutdown``): what runs ends now, and its item lives to answer.


async def _refuses_new_work(executor: ToolExecutor) -> None:
    with pytest.raises(ToolExecutionError) as caught:
        await executor.compute(_batch(_item("after-the-signal")), principal_key="somebody-new")
    assert (caught.value.code, caught.value.retryable) == ("service_unavailable", True)


async def _shut_down_after_all(executor: ToolExecutor, *handles: SpawnHandle) -> None:
    """The items have answered: nothing is left, and the lifespan's ``shutdown``, later, finds nothing to do."""
    await _assert_nothing_left(executor, *handles)
    await executor.shutdown()
    snapshot = executor.snapshot()
    assert (snapshot.pending, snapshot.active, snapshot.degraded_lanes, snapshot.available) == (0, 0, 0, False)


@pytest.mark.asyncio
@pytest.mark.parametrize("running", ["search", "plain"])
async def test_the_signal_ends_a_running_item_and_a_waiting_one_with_an_answer(runtime, running):
    """One lane: a calculation runs in it — a search with no plan yet, or one that has no rounds — and somebody else's item
    waits for it. Both answer ``service_unavailable``, retryable, in tasks nobody cancelled; the one that waited never got a
    worker. New work is refused at once, before either has ended."""
    executor = runtime.executor(workers=1)
    if running == "search":
        search = await _search(runtime, executor, hold_round=1)
        task, handle = search.task, search.handle
    else:
        task = runtime.compute(executor, _batch(_item("plain", "hold")))
        handle = await _begin_worker(runtime.harness)
    waiting = runtime.compute(executor, _batch(_item("waiting")), principal="who-waits")
    await _until(lambda: executor.snapshot().queued == 1, "the second item waits for the lane")
    items = tuple(executor._items)
    assert len(items) == 2 and executor.snapshot().pending == 2

    executor.begin_shutdown()
    await _refuses_new_work(executor)
    results = [(await asyncio.wait_for(asked, timeout=_WAIT)).results[0] for asked in (task, waiting)]

    assert [(result.status, result.error.code, result.error.retryable) for result in results] == [("error", "service_unavailable", True)] * 2
    assert (results[0].execution_id, results[1].execution_id) == (handle.execution_id, None)
    assert [item.cancelled() for item in items] == [False, False], "the items' tasks lived to answer"
    if running == "search":
        assert (search.rounds, search.closed) == ([], []), "no plan was shown: there is nothing to close"
    assert len(runtime.harness.handles) == 1
    await _shut_down_after_all(executor, handle)


@pytest.mark.asyncio
async def test_the_signal_closes_a_pause_with_the_shown_result(runtime):
    """Paused: the answer is the result shown, as a success, after «closed: server_stopping»: the page tells the user that the
    server is stopping, not that the search broke. Two signals are as one. It ends as after an answer, not as a calculation
    that broke: the log has no failed round."""
    executor = runtime.executor(workers=1)
    search = await _paused(runtime, executor)
    shown = search.rounds[0].result.result

    with capture_logs() as logs:
        executor.begin_shutdown()
        executor.begin_shutdown()
        await _refuses_new_work(executor)
        result = await search.result()

    assert [entry["event"] for entry in logs if entry["log_level"] != "info"] == []
    assert (result.status, result.result, result.execution_id) == ("success", shown, search.handle.execution_id)
    assert search.closed == ["server_stopping"] and search.lines[-1].kind == "closed"
    await _shut_down_after_all(executor, search.handle)


@pytest.mark.asyncio
@pytest.mark.parametrize(("answer", "reason"), [("enough", "accepted"), ("continue", "server_stopping")])
async def test_the_signal_does_not_take_back_an_answer_given_just_before(runtime, answer, reason):
    """The user answered in the same step of the event loop, an instant before the signal. «Enough» stands: the plan was
    accepted, and that is what the page reads. «Continue» stands too, so the next search is under way and is cancelled by the
    stop: its plan is the one shown before it. That search would wait for a command which never comes."""
    executor = runtime.executor(workers=1)
    search = await _paused(runtime, executor, rounds=2, hold_round=2)
    job = search.job

    assert search.answer(answer) is True
    executor.begin_shutdown()
    result = await search.result()

    assert (result.status, result.result["text"]) == ("success", "round 1")
    assert search.closed == [reason] and _texts(search) == ["round 1"]
    if answer == "continue":
        assert job.rounds.count == 1 and job.cancel.is_set(), "the search that went on was cancelled"
    await _shut_down_after_all(executor, search.handle)


def _signal(executor: ToolExecutor) -> Callable[[], None]:
    """The server's stop as a step of a job's own thread: the event loop carries it out, as at the signal, while the thread
    stands where it called this."""
    loop = asyncio.get_running_loop()

    def signal_and_wait() -> None:
        done = threading.Event()

        def stop() -> None:
            executor.begin_shutdown()
            done.set()

        loop.call_soon_threadsafe(stop)
        assert done.wait(_WAIT)

    return signal_and_wait


@pytest.mark.asyncio
async def test_the_signal_between_a_shown_round_and_its_pause_is_the_server_s_too(runtime, monkeypatch):
    """The plan is kept and its pause not open yet: the signal finds no pause to close and cancels the job, which sees it in the
    pause it opens next. The plan is the answer, and the reason is the stop."""
    executor = runtime.executor(workers=1)
    signalled = _signal(executor)
    found = []
    open_pause = JobRounds.open_pause

    def signal_then_open(rounds, now):
        found.append((rounds.count, rounds.paused))
        signalled()
        found.append((rounds.count, rounds.paused, rounds.closed))
        return open_pause(rounds, now)

    monkeypatch.setattr(JobRounds, "open_pause", signal_then_open)
    search = await _search(runtime, executor, rounds=2)
    result = await search.result()

    assert found == [(1, False), (1, False, None)], "PREMISE: a round was shown, and there was no pause to close"
    assert (result.status, result.result["text"], _texts(search)) == ("success", "round 1", ["round 1"])
    assert search.closed == ["server_stopping"] and search.lines[-1].kind == "closed"
    await _shut_down_after_all(executor, search.handle)


@pytest.mark.asyncio
async def test_a_memory_limit_met_while_the_server_stops_is_still_the_memory(runtime, monkeypatch):
    """The next search passes its memory limit in the instant of the signal: the job ended for the memory, and says so."""
    executor = runtime.executor(workers=1)
    signalled = _signal(executor)
    search = await _paused(runtime, executor, rounds=2, hold_round=2)
    job = search.job

    def over_the_limit():
        signalled()
        job.tree.memory_limit_exceeded = True
        raise ToolExecutionError("memory_limit")

    assert search.answer("continue") is True
    monkeypatch.setattr(job.tree, "observe_memory_limit", over_the_limit)
    result = await search.result()

    assert job.cancel.is_set() and job.cancel_code == "service_unavailable", "PREMISE: the stop found the job running"
    assert (result.status, result.result["text"], search.closed) == ("success", "round 1", ["memory"])
    await _shut_down_after_all(executor, search.handle)


@pytest.mark.asyncio
async def test_a_result_that_had_arrived_before_the_signal_is_the_answer(runtime, monkeypatch):
    """The last round ended by itself and its result was accepted; the signal comes while its process is put away. The answer is
    that result, not the plan shown before it, and nothing says «closed»."""
    executor = runtime.executor(workers=1)
    signalled = _signal(executor)
    search = await _paused(runtime, executor, rounds=1, hold_round=2)
    job = search.job
    cleanup = job.tree.cleanup

    def signal_then_clean(deadline):
        signalled()
        return cleanup(deadline)

    monkeypatch.setattr(job.tree, "cleanup", signal_then_clean)
    assert search.answer("continue") is True
    await asyncio.to_thread(search.handle.send, "release")
    result = await search.result()

    assert job.cancel.is_set() and job.cancel_code == "service_unavailable", "PREMISE: the stop found the job still there"
    assert (result.status, result.result["text"]) == ("success", "round 2")
    assert (search.closed, _texts(search)) == ([], ["round 1"])
    await _shut_down_after_all(executor, search.handle)


@pytest.mark.asyncio
@pytest.mark.parametrize("plan", [False, True], ids=["no-plan-yet", "plan-shown"])
async def test_the_signal_leaves_the_reason_of_a_job_already_cancelled(runtime, plan):
    """A job cancelled for a reason of its own an instant before the signal answers as it would have: ``execution_limit``, or
    the plan it showed, closed as «failed»: it is not the stop that ended it."""
    executor = runtime.executor(workers=1)
    search = await (_paused(runtime, executor) if plan else _search(runtime, executor, hold_round=1))

    search.job.cancel.set()
    executor.begin_shutdown()
    result = await search.result()

    if plan:
        assert (result.status, result.result["text"], search.closed) == ("success", "round 1", ["failed"])
    else:
        assert (result.status, result.error.code, result.error.retryable) == ("error", "execution_limit", True)
    await _shut_down_after_all(executor, search.handle)


@pytest.mark.asyncio
async def test_the_signal_before_the_first_calculation_leaves_a_closed_executor(monkeypatch):
    """No calculation was ever asked, so the process has no executor: the signal leaves one that refuses, which a request
    still being read finds. The lifespan's step then clears it. A second signal keeps the one there is."""
    monkeypatch.setattr(executor_module, "_executor", None)
    executor_module.begin_tool_shutdown()
    built = executor_module._executor
    assert built is not None and executor_module.get_tool_executor() is built
    executor_module.begin_tool_shutdown()
    assert executor_module._executor is built and built.snapshot().available is False
    await _refuses_new_work(built)

    await executor_module.shutdown_tool_executor()
    assert executor_module._executor is None


@pytest.mark.asyncio
async def test_a_newcomer_takes_the_lane_of_the_longest_paused_and_only_that(runtime):
    """Two paused calculations hold both lanes; somebody else asks: the one paused first is closed, the other waits on."""
    executor = runtime.executor(workers=2)
    older = await _paused(runtime, executor, principal="older")
    younger = await _paused(runtime, executor, principal="younger")
    newcomer = runtime.compute(executor, _batch(_item("newcomer")), principal="newcomer")
    handle = await _begin_worker(runtime.harness)
    (served,) = (await asyncio.wait_for(newcomer, timeout=_WAIT)).results
    assert served.status == "success"

    assert (await older.result()).result["text"] == "round 1"
    assert (older.closed, younger.closed, executor.snapshot().paused) == (["yielded"], [], 1)
    assert younger.answer("enough") is True
    assert (await younger.result()).result["text"] == "round 1"
    assert younger.closed == ["accepted"]
    await _assert_nothing_left(executor, older.handle, younger.handle, handle, principals=("older", "younger", "newcomer"))


@pytest.mark.asyncio
async def test_a_search_is_not_stopped_for_a_newcomer_but_its_pause_is(runtime):
    """Every lane searches: the newcomer waits in the queue, as today. As soon as the search pauses, its lane goes to them,
    after its round was shown."""
    executor = runtime.executor(workers=1)
    search = await _search(runtime, executor, hold_round=1)
    newcomer = runtime.compute(executor, _batch(_item("newcomer")), principal="newcomer")
    await _until(lambda: executor.snapshot().queued == 1, "the newcomer waits in the queue")
    assert (search.closed, search.job.cancel.is_set(), newcomer.done()) == ([], False, False)

    await asyncio.to_thread(search.handle.send, "release")
    handle = await _begin_worker(runtime.harness)
    (served,) = (await asyncio.wait_for(newcomer, timeout=_WAIT)).results
    result = await search.result()
    assert (served.status, result.status, result.result["text"]) == ("success", "success", "round 1")
    assert [line.kind for line in search.lines][-2:] == ["round", "closed"] and search.closed == ["yielded"]
    await _assert_nothing_left(executor, search.handle, handle, principals=("private-principal", "newcomer"))


@pytest.mark.asyncio
async def test_a_new_plan_of_the_same_user_replaces_the_paused_one(runtime):
    """The user starts another plan while one is paused: never «queue full»; the paused one ends on its shown result."""
    executor = runtime.executor(workers=1)
    paused = await _paused(runtime, executor)
    new = await _search(runtime, executor)
    assert (await paused.result()).result["text"] == "round 1"
    assert paused.closed == ["replaced"]
    await new.shown()
    assert new.answer("enough") is True
    assert (await new.result()).status == "success"
    assert new.closed == ["accepted"]
    await _assert_nothing_left(executor, paused.handle, new.handle)


@pytest.mark.asyncio
async def test_a_user_s_preview_runs_beside_their_pause_and_a_search_that_went_on_keeps_them_busy(runtime):
    """While a plan is paused the same user's non-resumable calculation runs, and takes no lane from it: one is free. The plan
    searches on while that one still runs, and when it ends the user is busy all the same, with the plan: a record of the
    busy users, and not of their batches, would have let them go."""
    executor = runtime.executor(workers=2)
    search = await _paused(runtime, executor, hold_round=2)
    preview = runtime.compute(executor, _batch(_item("preview", "hold")))
    handle = await _begin_worker(runtime.harness)
    assert (search.closed, executor.snapshot().paused, executor.snapshot().active) == ([], 1, 2), "a free lane: the pause goes on while the preview runs"

    assert search.answer("continue") is True
    await asyncio.to_thread(handle.send, "release")
    (served,) = (await asyncio.wait_for(preview, timeout=_WAIT)).results
    assert served.status == "success"
    for item in (_rounds_item("a-new-plan"), _item("a-new-preview")):
        with pytest.raises(ToolExecutionError) as caught:
            await executor.compute(_batch(item), principal_key="private-principal")
        assert caught.value.code == "queue_full"
    await asyncio.to_thread(search.handle.send, "release")
    assert (await search.result()).result["text"] == "round 2"
    assert search.closed == []
    await _assert_nothing_left(executor, search.handle, handle)


@pytest.mark.asyncio
async def test_only_the_first_answer_to_one_s_own_pause_counts(runtime):
    """Another user's id, an unknown id, a second answer, a calculation that searches or that has no rounds: refused, and
    nothing changes. The round that follows is answered as any other."""
    executor = runtime.executor(workers=2)
    plain = runtime.compute(executor, _batch(_item("plain", "hold")), principal="plain")
    plain_handle = await _begin_worker(runtime.harness)
    search = await _search(runtime, executor, rounds=2, hold_round=1)
    assert search.answer("enough") is False, "it searches: there is no pause to answer"
    await asyncio.to_thread(search.handle.send, "release")
    await search.shown()

    execution_id = search.handle.execution_id
    assert executor.answer_round("somebody-else", execution_id, "enough") is False
    assert executor.answer_round("private-principal", uuid4().hex, "enough") is False
    assert executor.answer_round("plain", plain_handle.execution_id, "enough") is False
    assert (executor.snapshot().paused, search.closed) == (1, [])

    # Both answers in one step of the event loop: the child cannot have paused again in between.
    assert [search.answer("continue"), search.answer("enough"), search.answer("continue")] == [True, False, False]
    assert (await search.shown(2))["text"] == "round 2"
    assert search.closed == []
    assert search.answer("enough") is True
    assert (await search.result()).result["text"] == "round 2"
    assert search.closed == ["accepted"]

    await asyncio.to_thread(plain_handle.send, "release")
    assert (await asyncio.wait_for(plain, timeout=_WAIT)).results[0].status == "success"
    await _assert_nothing_left(executor, search.handle, plain_handle, principals=("private-principal", "plain"))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("how", "code"),
    [("fail", "execution_failed"), ("crash", "worker_crashed"), ("timeout", "execution_timeout"), ("refused", "invalid_output"), ("memory", "memory_limit")],
)
async def test_a_round_that_fails_leaves_the_shown_result(runtime, monkeypatch, how, code):
    """The second round raises, dies, passes its own hard deadline, returns what the contract refuses, or grows past the memory
    limit: the item is a success with the first round's result, and says why the search ended. The log keeps the real cause,
    and only a crash is logged as one."""
    executor = runtime.executor(workers=1)
    with capture_logs() as logs:
        search = await _paused(runtime, executor, rounds=2, hold_round=0 if how == "refused" else 2, bad_round=2 if how == "refused" else 0, text="PRIVATE_TREE_SENTINEL")
        job = search.job
        if how == "timeout":
            job.rounds.limits = replace(job.rounds.limits, job_timeout_ms=300, soft_timeout_ms=200, output_reserve_ms=100)
        assert search.answer("continue") is True
        if how in ("fail", "crash"):
            await asyncio.to_thread(search.handle.send, how)
        elif how == "memory":

            def over_the_limit():
                job.tree.memory_limit_exceeded = True
                raise ToolExecutionError("memory_limit")

            monkeypatch.setattr(job.tree, "observe_memory_limit", over_the_limit)
        result = await search.result()

    assert (result.status, result.result["text"]) == ("success", "round 1"), result
    assert search.closed == ["memory" if how == "memory" else "failed"] and search.lines[-1].kind == "closed"
    assert _texts(search) == ["round 1"]
    (failure,) = [entry for entry in logs if entry["event"] == "Tool round failed after a shown result"]
    assert (failure["code"], failure["round"], failure["execution_id"]) == (code, 1, search.handle.execution_id)
    assert [event["execution_id"] for event in _crash_events(logs)] == ([search.handle.execution_id] if how == "crash" else [])
    assert "PRIVATE" not in repr(logs)
    await _assert_nothing_left(executor, search.handle)


@pytest.mark.asyncio
@pytest.mark.parametrize("where", ["in-the-pause", "in-the-next-round"])
async def test_a_memory_that_cannot_be_read_is_not_the_server_stopping(runtime, monkeypatch, where):
    """Reading the memory fails with the very code a stop gives, ``service_unavailable``, and nobody stopped the server: the
    search failed. The reason goes by who ended the calculation, not by its code."""
    monkeypatch.setattr(executor_module, "_PAUSE_WATCH_SECONDS", 0.05)
    executor = runtime.executor(workers=1)

    def unreadable():
        raise ToolExecutionError("service_unavailable", retryable=True)

    with capture_logs() as logs:
        search = await _paused(runtime, executor, rounds=2, hold_round=2)
        job = search.job
        if where == "in-the-next-round":
            assert search.answer("continue") is True
        monkeypatch.setattr(job.tree, "observe_memory_limit", unreadable)
        result = await search.result()

    (failure,) = [entry for entry in logs if entry["event"] == "Tool round failed after a shown result"]
    assert (failure["code"], job.cancel.is_set(), executor.snapshot().available) == ("service_unavailable", False, True)
    assert (result.status, result.result["text"], search.closed) == ("success", "round 1", ["failed"])
    await _assert_nothing_left(executor, search.handle)


@pytest.mark.asyncio
async def test_a_failed_cleanup_gives_the_plan_and_quarantines_the_lane(runtime, monkeypatch):
    """The user keeps the plan, and the platform cannot prove its process is gone: the plan is the answer all the same, and
    the lane does not come back until the process does go."""
    executor = runtime.executor(workers=1)
    search = await _paused(runtime, executor)
    with monkeypatch.context() as patched:
        patched.setattr(search.job.tree, "cleanup", lambda deadline: False)
        assert search.answer("enough") is True
        result = await search.result()
    assert (result.status, result.result["text"], search.closed) == ("success", "round 1", ["accepted"])
    snapshot = executor.snapshot()
    assert (snapshot.degraded_lanes, snapshot.pending, snapshot.paused, snapshot.available) == (1, 1, 0, False)
    assert executor._available.qsize() == 0

    await executor.shutdown()  # the cleanup works again: the lane's job is reaped
    await asyncio.to_thread(_assert_native_termination, search.handle)
    assert executor.snapshot().pending == 0


@pytest.mark.asyncio
async def test_rounds_are_offered_as_long_as_the_memory_allows(runtime):
    """No count ends the rounds, the memory's share does: eight are offered in a row, and the ninth, read at the share, is the
    final plan, never put to the question."""
    executor = runtime.executor(workers=1)
    search = await _search(runtime, executor, rounds=20)
    for number in range(1, 9):
        assert (await search.shown(number))["text"] == f"round {number}"
        if number == 8:
            search.job.rounds.limits = replace(search.job.rounds.limits, memory_bytes=1)
        assert search.answer("continue") is True
    result = await search.result()
    assert result.result["text"] == "round 9"
    assert (_texts(search), search.closed) == ([f"round {number}" for number in range(1, 9)], ["memory"])
    await _assert_nothing_left(executor, search.handle)


@pytest.mark.asyncio
@pytest.mark.parametrize("why", ["nobody-listens", "not-resumable", "two-items"])
async def test_a_calculation_nobody_can_pause_is_today_s(runtime, why):
    """A resumable operation whose caller cannot answer (``POST /tools/compute``), an operation that is not resumable, a batch
    of two: the plugin sees that it cannot pause, and the result is the one round's, with no line about rounds."""
    executor = runtime.executor(workers=2)
    if why == "nobody-listens":
        lines, task, count = [], runtime.compute(executor, _batch(_rounds_item(rounds=3))), 1
    else:
        items = [_rounds_item(rounds=3, operation="exercise")] if why == "not-resumable" else [_rounds_item(name, rounds=3) for name in ("one", "two")]
        search = _ask(runtime, executor, *items)
        lines, task, count = search.lines, search.task, len(items)
    handles = [await _begin_worker(runtime.harness, stage=None) for _ in range(count)]
    results = (await asyncio.wait_for(task, timeout=_WAIT)).results
    assert [(result.status, result.result["text"]) for result in results] == [("success", "round 1")] * count
    assert {line.kind for line in lines} <= {"progress"}
    await _assert_nothing_left(executor, *handles)
    for handle in handles:
        assert [(frame["number"], frame["can_pause"]) for frame in handle.frames if frame["kind"] == "round"] == [(1, False)]


@pytest.mark.asyncio
async def test_a_first_round_the_contract_refuses_is_a_plain_failure(runtime):
    """Nothing was shown yet, so there is no result to fall back on: the item fails as a refused final result does."""
    executor = runtime.executor(workers=1)
    search = await _search(runtime, executor, bad_round=1)
    result = await search.result()
    assert (result.status, result.error.code) == ("error", "invalid_output")
    assert (search.rounds, search.closed) == ([], [])
    await _assert_nothing_left(executor, search.handle)


# -- The real executor behind the streaming route. Here and not in test_tools_api.py: it owns native processes, and this file's
#    unit is the exclusive one.


async def _post(app: FastAPI, path: str, body: dict, *, query: bytes = b"", on_body=lambda body: None, disconnect: asyncio.Event) -> tuple[int, bytes]:
    """POST to the app at the ASGI level, message by message; ``disconnect`` closes the browser."""
    payload = encode_json(body)
    requests = deque([{"type": "http.request", "body": payload, "more_body": False}])
    messages: list[dict] = []

    async def receive() -> dict:
        if requests:
            return requests.popleft()
        await disconnect.wait()
        return {"type": "http.disconnect"}

    async def send(message: dict) -> None:
        messages.append(message)
        if message.get("body"):
            on_body(message["body"])

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query,
        "root_path": "",
        "headers": [(b"host", b"tools.test"), (b"content-type", b"application/json"), (b"content-length", str(len(payload)).encode())],
        "client": ("127.0.0.1", 50000),
        "server": ("tools.test", 80),
    }
    await asyncio.wait_for(app(scope, receive, send), timeout=_WAIT)
    return messages[0]["status"], b"".join(message.get("body", b"") for message in messages)


@pytest.mark.asyncio
@pytest.mark.parametrize("way", ["page-closed", "enough"])
async def test_the_route_s_pause_leaves_no_process(runtime, monkeypatch, way):
    """Through the streaming route: the page closed during a real pause ends its process; «enough», sent on the other route,
    ends it too, and the stream then says why and gives the shown result. No other user's answer reaches it."""
    executor = runtime.executor(workers=1)
    monkeypatch.setattr(tools_api, "get_tool_executor", lambda: executor)
    app = FastAPI()
    app.include_router(tools_api.router, prefix="/api/v1")
    user = SimpleNamespace(id=1)
    app.dependency_overrides[get_current_user] = lambda: user
    round_sent, disconnect = asyncio.Event(), asyncio.Event()
    batch = _batch(_rounds_item()).model_dump(mode="json")
    stream = asyncio.create_task(_post(app, "/api/v1/tools/compute/stream", batch, query=b"pausable=true", on_body=lambda body: round_sent.set() if b'"round"' in body else None, disconnect=disconnect))
    runtime.tasks.append(stream)
    handle = await _begin_worker(runtime.harness, stage="round")
    await asyncio.wait_for(round_sent.wait(), timeout=_WAIT)
    assert executor.snapshot().paused == 1

    if way == "page-closed":
        disconnect.set()
    else:
        answer = f"/api/v1/tools/rounds/{handle.execution_id}"
        user.id = 2
        assert (await _post(app, answer, {"answer": "enough"}, disconnect=disconnect))[0] == 409
        user.id = 1
        assert (await _post(app, answer, {"answer": "enough"}, disconnect=disconnect))[0] == 200
    status, body = await asyncio.wait_for(stream, timeout=_WAIT)
    lines = [decode_json(line.encode()) for line in body.decode().splitlines()]
    assert status == 200
    kinds = [line["kind"] for line in lines if line["kind"] != "progress"]
    if way == "page-closed":
        assert kinds == ["round"]
    else:
        assert kinds == ["round", "closed", "result"]
        assert next(line for line in lines if line["kind"] == "closed")["reason"] == "accepted"
        (result,) = lines[-1]["response"]["results"]
        assert result["result"] == next(line for line in lines if line["kind"] == "round")["result"]["result"]
    await _until(lambda: executor.snapshot().pending == 0, "the route's calculation gave its credit back")
    await _assert_nothing_left(executor, handle, principals=("1",))


# -- Who gives its lane up, and who counts as busy: the same rules, read on jobs with no process.


def _limits(**changes) -> RoundLimits:
    return replace(RoundLimits(soft_timeout_ms=50_000, job_timeout_ms=60_000, output_reserve_ms=5_000, answer_timeout_ms=120_000, memory_bytes=_GIB), **changes)


def _job_rounds(*, on_round=lambda *_: None, on_resumed=lambda deadline: None, **limits) -> JobRounds:
    return JobRounds(limits=_limits(**limits), on_round=on_round, on_resumed=on_resumed)


def _standing_jobs(*states: str, free: int = 0, queued: int = 0) -> tuple[ToolExecutor, list]:
    """An executor whose lanes hold jobs in these states, the paused ones in the order they paused, and ``free`` lanes more."""
    executor = ToolExecutor(_policy(workers=len(states) + free, max_pending_items=max(8, len(states) + free)), FixtureRegistry)
    jobs = []
    for since, state in enumerate(states):
        job = _owned_job()
        job.lane = executor._available.get_nowait()
        job.principal_key = f"user-{since}"
        if state != "no-rounds":
            job.rounds = _job_rounds()
        if state in ("paused", "leaving", "quarantined"):
            job.rounds.open_pause(100.0 + since)
        if state in ("leaving", "quarantined"):
            assert job.rounds.decide("accepted")
        job.quarantined = state == "quarantined"
        executor._jobs[job.spec.execution_id] = job
        executor._pending += 1
        executor._principals[job.principal_key] = 1
        jobs.append(job)
    executor._queued = queued
    return executor, jobs


@pytest.mark.parametrize(
    ("states", "free", "queued", "yielded"),
    [
        pytest.param(("paused", "paused"), 0, 1, [0], id="the-longest-paused"),
        pytest.param(("paused", "paused"), 0, 2, [0, 1], id="one-each"),
        pytest.param(("paused", "searching"), 1, 1, [], id="a-lane-is-free"),
        pytest.param(("paused", "leaving"), 0, 1, [], id="another-is-leaving"),
        pytest.param(("paused", "leaving"), 0, 2, [0], id="one-leaving-is-not-enough-for-two"),
        pytest.param(("paused", "quarantined"), 0, 1, [0], id="a-lost-lane-does-not-count"),
        pytest.param(("searching", "no-rounds"), 0, 1, [], id="every-lane-searches"),
        pytest.param(("paused", "paused"), 0, 0, [], id="nobody-waits"),
    ],
)
def test_a_pause_gives_its_lane_up_only_to_somebody_who_needs_it(states, free, queued, yielded):
    executor, jobs = _standing_jobs(*states, free=free, queued=queued)
    before = [job.rounds.closed if job.rounds is not None else None for job in jobs]
    executor._yield_lanes()
    after = [job.rounds.closed if job.rounds is not None else None for job in jobs]
    assert [index for index, reason in enumerate(after) if reason == "yielded"] == yielded
    assert [reason for index, reason in enumerate(after) if index not in yielded] == [reason for index, reason in enumerate(before) if index not in yielded]


@pytest.mark.asyncio
async def test_a_lane_that_does_not_come_back_is_asked_of_the_next_pause():
    """Somebody waits for a lane that was on its way back; its cleanup fails, so a paused calculation gives them its own."""
    executor, (paused, leaving) = _standing_jobs("paused", "leaving", queued=1)
    executor._yield_lanes()
    assert paused.paused
    task = asyncio.get_running_loop().create_future()
    task.set_result(executor_module._Outcome(None, ToolError(code="cleanup_failed", retryable=False), ToolItemMetrics(), False))
    executor._job_finished(leaving, task)
    assert (leaving.quarantined, paused.rounds.closed) == (True, "yielded")


def test_a_calculation_at_rest_counts_for_nobody_s_quota():
    """Two paused calculations and a searching one: the quotas count the searching one alone; a quarantined one counts too."""
    executor, jobs = _standing_jobs("paused", "leaving", "searching", free=1)
    executor.policy = executor.policy.model_copy(update={"max_pending_items": 2, "max_pending_per_principal": 1})
    for principal, admitted in (("user-0", True), ("user-1", False), ("somebody-else", False)):
        if admitted:
            executor._admit(principal, 1)
        else:  # the one place left is taken now
            with pytest.raises(ToolExecutionError) as caught:
                executor._admit(principal, 1)
            assert caught.value.code == "queue_full"
    executor._release_credit("user-0")
    jobs[1].quarantined = True
    with pytest.raises(ToolExecutionError):
        executor._admit("user-1", 1)


# -- The record of one job's rounds


@pytest.mark.parametrize(("first", "closed"), [("continue", None), ("accepted", "accepted"), ("unanswered", "unanswered"), ("yielded", "yielded"), ("replaced", "replaced")])
def test_the_first_decision_of_a_pause_stands(first, closed):
    rounds = _job_rounds()
    assert rounds.decide(first) is False, "no pause yet"
    assert (rounds.closed, rounds.decided.is_set()) == (None, False)
    assert rounds.open_pause(100.0) == rounds.answer_deadline == 220.0
    assert (rounds.paused, rounds.resting) == (True, True)
    assert rounds.decide(first) is True
    assert [rounds.decide(other) for other in ("continue", "accepted", "yielded")] == [False] * 3
    assert (rounds.closed, rounds.decided.is_set(), rounds.paused, rounds.resting) == (closed, True, False, closed is not None)


def test_a_new_pause_waits_for_its_own_decision_and_closing_keeps_the_earlier_reason():
    rounds = _job_rounds()
    rounds.open_pause(100.0)
    assert rounds.decide("continue")
    rounds.open_pause(200.0)
    assert (rounds.decided.is_set(), rounds.answer_deadline) == (False, 320.0), "the first pause's answer is spent"
    assert rounds.decide("yielded")
    rounds.close("failed")
    assert (rounds.closed, rounds.paused) == ("yielded", False)

    alone = _job_rounds()
    alone.open_pause(100.0)
    alone.close("failed")
    assert (alone.closed, alone.paused, alone.resting) == ("failed", False, True)
    assert alone.decide("continue") is False


def test_of_many_who_decide_at_once_one_is_heard():
    """An answer, the deadline, a newcomer and a new plan race from their threads: one True each pause, and its reason."""
    decisions = ("continue", "accepted", "unanswered", "yielded", "replaced")
    for _ in range(50):
        rounds = _job_rounds()
        rounds.open_pause(100.0)
        together = threading.Barrier(len(decisions))
        heard: dict[str, bool] = {}

        def decide(decision, rounds=rounds, together=together, heard=heard):
            together.wait(_WAIT)
            heard[decision] = rounds.decide(decision)

        threads = [threading.Thread(target=decide, args=(decision,)) for decision in decisions]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(_WAIT)
        (winner,) = [decision for decision, won in heard.items() if won]
        assert len(heard) == len(decisions)
        assert rounds.closed == (None if winner == "continue" else winner)


# -- Deadlines, a round at a time


def _round_frame(job) -> dict:
    return {**_result(job), "kind": "round"}


@pytest.mark.parametrize(("elapsed", "ends"), [(59.0, "result"), (60.0, "timeout")], ids=["inside-its-own-deadline", "at-its-own-deadline"])
def test_the_supervisor_gives_every_round_its_own_hard_deadline(monkeypatch, elapsed, ends):
    """The first round's hard deadline passes during a long pause, and nothing fires, neither then nor while the second round
    is read; that round has the operation's whole time from the answer on, and no more. The child is told the same two."""
    clock = _Clock(100.0)
    monkeypatch.setattr(executor_module, "time", clock)
    events, resumed, seen = [], [], []
    job = _owned_job()
    job.spec = replace(job.spec, soft_deadline=150.0, hard_deadline=160.0)
    job.tree = _prepared_observed_tree(events)
    job.tree.current_observed_bytes = 0

    def on_round(shown, metrics, answer_deadline):
        seen.append((shown, answer_deadline, job.spec.hard_deadline))
        clock.now += 119.0  # past the first round's hard deadline, inside the pause's own
        assert job.rounds.decide("continue")

    class _Continued(_Commands):
        def send_bytes(self, value):
            super().send_bytes(value)
            if decode_continue(value) is not None:
                clock.now += elapsed

    job.rounds = _job_rounds(on_round=on_round, on_resumed=resumed.append)
    with _Frames([_ready(job), _round_frame(job), _result(job)], events) as response:
        if ends == "result":
            assert executor_module._wait_result(response, _Continued(events), job) == ({"private": True}, None)
        else:
            with pytest.raises(ToolExecutionError) as caught:
                executor_module._wait_result(response, _Continued(events), job)
            assert caught.value.code == "execution_timeout"
    assert seen == [({"private": True}, 220.0, 220.0)]
    assert resumed == [279.0] and job.spec.hard_deadline == 279.0
    commands = [event[1] for event in events if event[0] == "command"]
    assert (commands[0], decode_continue(commands[1])) == (b"\x00", (269.0, 279.0))


def test_the_supervisor_counts_messages_and_log_lines_anew_in_every_round(monkeypatch):
    """The caps and the memory of what was already forwarded are a round's: the second round's messages arrive although the
    first round reported the same ones and filled both caps."""
    monkeypatch.setattr(executor_module, "TOOL_PROGRESS_MESSAGE_CAP", 2)
    monkeypatch.setattr(executor_module, "TOOL_LOG_LINE_CAP", 2)
    events, forwarded = [], []
    job = _owned_job()
    job.tree = _prepared_observed_tree(events)
    job.tree.current_observed_bytes = 0
    job.progress_phases = FIXTURE_PROGRESS_PHASES
    job.on_progress = lambda *message: forwarded.append(message)
    job.rounds = _job_rounds(on_round=lambda *_: job.rounds.decide("continue"))
    common = {"execution_id": job.spec.execution_id}
    messages = [{"kind": "progress", **common, "phase": "search", "step": step, "total": 9} for step in (1, 1, 2, 3)]
    lines = [{"kind": "log", **common, "level": logging.INFO, "logger": "tools.fixture", "message": f"round line {number}"} for number in (1, 2, 3)]
    with capture_logs() as logs, _Frames([_ready(job), *messages, *lines, _round_frame(job), *messages, *lines, _result(job)], events) as response:
        assert executor_module._wait_result(response, _Commands(events), job) == ({"private": True}, None)
    assert forwarded == [("search", 1, 9), ("search", 2, 9)] * 2
    assert [entry["event"] for entry in logs if entry["event"].startswith("round line")] == ["round line 1", "round line 2"] * 2


def test_the_child_s_caps_start_again_with_a_round():
    """The child's own caps of messages and log lines: full in the first round, whole again in the second. The lines dropped in
    all rounds are counted once, at the end; a round's result is not one of the messages, and a broken pipe is not hidden."""
    sent: list[dict] = []

    class _Pipe:
        broken = False

        def send_bytes(self, payload: bytes) -> None:
            if self.broken:
                raise BrokenPipeError
            sent.append(decode_json(payload))

    pipe = _Pipe()
    reporter = worker_module.PipeProgressReporter(pipe, "e" * 32)

    def flood() -> dict[str, int]:
        sent.clear()
        for step in range(1, 300):
            reporter.report("search", step)
            reporter.log(logging.INFO, "tools.fixture", f"line {step}")
        return {kind: sum(frame["kind"] == kind for frame in sent) for kind in ("progress", "log")}

    whole = {"progress": worker_module.CHILD_PROGRESS_FRAME_CAP, "log": worker_module.CHILD_LOG_FRAME_CAP}
    assert flood() == whole
    assert flood() == {"progress": 0, "log": 0}
    reporter.send_round(encode_json({"kind": "round"}))
    assert sent == [{"kind": "round"}]
    reporter.open_round()
    assert flood() == whole
    sent.clear()
    reporter.close()
    (counted,) = sent
    assert decode_json(counted["message"].encode())["dropped"] == 299 + 2 * (299 - worker_module.CHILD_LOG_FRAME_CAP)
    pipe.broken = True
    with pytest.raises(OSError):
        reporter.send_round(b"{}")


class _TickingClock(_Clock):
    """A second passes at every reading: a wait that nothing else ends reaches its deadline, whatever the machine does."""

    def monotonic(self) -> float:
        self.now += 1.0
        return self.now


@pytest.mark.parametrize("cancelled", [False, True], ids=["nobody-answers", "cancelled"])
def test_a_pause_ends_at_its_own_deadline_or_with_a_cancellation(monkeypatch, cancelled):
    """Nobody answers: at the pause's deadline, not before, the shown result is the answer, and the child is sent no «go on».
    A cancellation is seen long before that, and leaves no pause open."""
    clock = _TickingClock(100.0)
    monkeypatch.setattr(executor_module, "time", clock)
    monkeypatch.setattr(executor_module, "_PAUSE_POLL_SECONDS", 0.001)
    events, deadlines = [], []
    job = _owned_job()
    job.spec = replace(job.spec, soft_deadline=1_000.0, hard_deadline=1_000.0)
    job.tree = _prepared_observed_tree(events)
    job.tree.current_observed_bytes = 0

    def on_round(shown, metrics, answer_deadline):
        deadlines.append(answer_deadline)
        if cancelled:
            job.cancel.set()

    job.rounds = _job_rounds(on_round=on_round)
    with _Frames([_ready(job), _round_frame(job)], events) as response:
        if cancelled:
            with pytest.raises(ToolExecutionError) as caught:
                executor_module._wait_result(response, _Commands(events), job)
            assert caught.value.code == "execution_limit"
        else:
            assert executor_module._wait_result(response, _Commands(events), job) == ({"private": True}, None)
    assert (job.rounds.closed, job.rounds.paused) == ("failed" if cancelled else "unanswered", False)
    assert (clock.now >= deadlines[0]) is not cancelled
    assert [event for event in events if event[0] == "command"] == [("command", b"\x00")]


@pytest.mark.asyncio
@pytest.mark.parametrize("moved", [True, False], ids=["the-round-moved-it", "nothing-moved-it"])
async def test_the_job_s_waiter_follows_the_deadline_of_the_round(moved):
    """The event loop waits for the job until its hard deadline and the cleanup's time. A round or a pause that moves the
    deadline moves the wait; a deadline nobody moved still ends it, and quarantines the lane."""
    executor = ToolExecutor(_policy(), FixtureRegistry)
    job = _owned_job()
    job.cleanup_timeout_ms = 50
    old = time.monotonic() + 0.05
    job.spec = replace(job.spec, hard_deadline=old)
    job.io_task = asyncio.get_running_loop().create_future()
    waiting = asyncio.create_task(executor._await_job(job))
    await asyncio.sleep(0)  # the waiter runs once: it holds the old deadline
    outcome = executor_module._Outcome({"private": True}, None, ToolItemMetrics(), True)
    if not moved:
        assert (await asyncio.wait_for(waiting, timeout=_WAIT)).error.code == "cleanup_failed"
        assert job.quarantined and job.cancel.is_set()
        job.io_task.set_result(outcome)
        return
    job.spec = replace(job.spec, hard_deadline=old + 600)
    await _until(lambda: time.monotonic() > old + 0.2, "the first round's deadline and its cleanup are past")
    assert not waiting.done()
    job.io_task.set_result(outcome)
    assert await asyncio.wait_for(waiting, timeout=_WAIT) is outcome
    assert not job.quarantined


class _ChildClock(_Clock):
    def monotonic_ns(self) -> int:
        return int(self.now * 1_000_000_000)


def _child_rounds(monkeypatch, *, answer: Callable[[_ChildClock], bytes | None], **parameters):
    """The worker's own execution of the rounds scenario, in this process: every round frame is answered with what ``answer``
    gives. Returns the frames it sent, the final one last, and the clock."""
    clock = _ChildClock(1_000.0)
    monkeypatch.setattr(base_module, "time", clock)
    monkeypatch.setattr(worker_module, "time", clock)
    commands = _CancellationPipe([])
    frames: list[dict] = []

    class _Response:
        def send_bytes(self, payload: bytes) -> None:
            frames.append(decode_json(payload))
            if frames[-1]["kind"] == "round":
                commands.messages.append(answer(clock))

    changes = {name: parameters.pop(name) for name in ("max_result_bytes",) if name in parameters}
    item = _rounds_item(**parameters)
    job = _in_process_job("rounds", parameters=item.parameters, pausable=True, soft_deadline=1_050.0, hard_deadline=1_060.0, **changes)
    reporter = worker_module.PipeProgressReporter(_Response(), job.execution_id)
    frames.append(worker_module._execute(job, PipeCancellation(commands), FixtureRegistry, reporter))
    return frames, clock


@pytest.mark.parametrize(("time_left", "status"), [(50.0, "success"), (0.0, "error")], ids=["whole-limits", "no-time-left"])
def test_the_child_goes_on_with_the_round_s_own_deadlines(monkeypatch, time_left, status):
    """The child paused past every deadline of its first round goes on with those the parent sends, and stops at them. The
    time it waited is not time it computed."""

    def answer(clock):
        clock.now += 1_000.0
        return encode_continue(clock.now + time_left, clock.now + time_left + 10)

    frames, _clock = _child_rounds(monkeypatch, answer=answer)
    assert [frame["kind"] for frame in frames] == ["progress", "progress", "round"] + (["progress", "progress"] if status == "success" else []) + [frames[-1]["kind"]]
    final = frames[-1]
    assert (final["kind"], final["status"]) == ("result", status)
    if status == "success":
        assert final["result"]["text"] == "round 2"
        assert final["metrics"]["compute_ms"] == 0, "the clock moved only during the pause"
    else:
        assert final["error"]["code"] == "execution_limit"


@pytest.mark.parametrize("command", [b"\x01", EOFError(), OSError()], ids=["stopped", "parent-gone", "broken-pipe"])
def test_a_paused_child_that_is_not_told_to_go_on_stops(monkeypatch, command):
    """Stopped by its parent, or left alone by one that vanished: the calculation ends there, as a platform limit, and no line
    calls it a failure of the plugin."""
    with capture_logs() as logs:
        frames, _clock = _child_rounds(monkeypatch, answer=lambda clock: command)
    assert [frame["kind"] for frame in frames] == ["progress", "progress", "round", "result"]
    assert (frames[-1]["error"]["code"], frames[-1]["error"]["retryable"]) == ("execution_limit", True)
    assert [entry for entry in logs if entry["event"] == worker_module.PLUGIN_FAILURE_EVENT] == []


@pytest.mark.parametrize(
    ("bad", "code", "logged"),
    [("invalid_output", "invalid_output", "ValidationError"), ("not_model", "invalid_output", "PydanticSerializationError"), ("oversize", "output_limit_exceeded", None)],
)
def test_a_round_s_result_is_checked_as_a_final_one(monkeypatch, bad, code, logged):
    """A round the contract refuses, or over the operation's bytes, never reaches the parent: the calculation fails with the
    code its final result would have. The refused model is logged once, by class, never by value."""
    with capture_logs() as logs:
        frames, _clock = _child_rounds(monkeypatch, answer=lambda clock: b"\x01", bad_round=1, bad=bad, max_result_bytes=1_024)
    assert [frame["kind"] for frame in frames] == ["progress", "progress", "result"]
    assert (frames[-1]["status"], frames[-1]["error"]["code"]) == ("error", code)
    failures = [entry for entry in logs if entry["event"] == worker_module.PLUGIN_FAILURE_EVENT]
    assert [(entry["phase"], entry["error_type"]) for entry in failures] == ([] if logged is None else [("round", logged)])
    assert "PRIVATE" not in repr(logs) and "PRIVATE" not in repr(frames)
