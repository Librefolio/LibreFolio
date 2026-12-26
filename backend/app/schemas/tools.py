"""Versioned transport contracts for atomic, authenticated Tools."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import ConfigDict, Field, JsonValue, computed_field, field_validator, model_validator

from backend.app.schemas.common import StrictModel

ToolCode = Annotated[str, Field(strict=True, min_length=1, max_length=64, pattern=r"^[a-z][a-z0-9_]*$")]
ToolVersion = Annotated[
    str,
    Field(
        strict=True,
        max_length=64,
        pattern=r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-((0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*)(\.(0|[1-9][0-9]*|[0-9A-Za-z-]*[A-Za-z-][0-9A-Za-z-]*))*))?(\+[0-9A-Za-z-]+(\.[0-9A-Za-z-]+)*)?$",
    ),
]
ToolToken = Annotated[str, Field(strict=True, min_length=1, max_length=64, pattern=r"^[!-~]+$")]
ToolFingerprint = Annotated[str, Field(strict=True, pattern=r"^[a-f0-9]{64}$")]
ToolMilliseconds = Annotated[int, Field(strict=True, ge=0)]
ToolBytes = Annotated[int, Field(strict=True, ge=0)]
ToolPositiveInt = Annotated[int, Field(strict=True, gt=0)]
#: A progress phase name, declared by the service on its operation (lot V1 of project 67); the client reads its text from
#: the Tool's i18n keys, ``tools.<tool>.progress.<phase>``.
ToolProgressPhase = Annotated[str, Field(strict=True, min_length=1, max_length=32, pattern=r"^[a-z][a-z0-9_]*$")]
#: The most phases an operation declares. The progress messages of one item have their own cap,
#: ``TOOL_PROGRESS_MESSAGE_CAP`` in the executor.
TOOL_MAX_PROGRESS_PHASES = 16
ToolFieldPath = Annotated[list[Annotated[str, Field(strict=True, max_length=64)] | Annotated[int, Field(strict=True, ge=0)]], Field(max_length=16)]
ToolMemoryLimitMode = Literal["cgroup_v2_hard", "process_tree_observed", "unavailable"]

#: What the page answers to a paused calculation: search for another round, or keep the plan it shows.
ToolRoundAnswer = Literal["continue", "enough"]
#: Why a calculation that could pause ended on the plan it had already shown: the user kept it; nobody answered in time;
#: another calculation needed its lane; the same user started a new plan; its memory was near the limit; the round after
#: it failed; the server was asked to stop.
ToolClosedReason = Literal["accepted", "unanswered", "yielded", "replaced", "memory", "failed", "server_stopping"]

ToolErrorCode = Literal[
    "unknown_tool",
    "tool_unavailable",
    "version_mismatch",
    "invalid_parameters",
    "input_limit_exceeded",
    "queue_full",
    "queue_timeout",
    "execution_limit",
    "execution_timeout",
    "worker_crashed",
    "execution_failed",
    "invalid_output",
    "output_limit_exceeded",
    "memory_limit",
    "cleanup_failed",
    "service_unavailable",
]
ToolDiscoveryReason = Literal[
    "import_failed",
    "invalid_plugin",
    "invalid_code",
    "duplicate_code",
    "invalid_descriptor",
    "invalid_input_model",
    "invalid_output_model",
    "invalid_schema",
    "invalid_operation_policy",
    "invalid_settings",
]


class ToolTransportModel(StrictModel):
    model_config = ConfigDict(strict=True, frozen=True, allow_inf_nan=False, json_schema_serialization_defaults_required=True)


class ToolPlatformPolicy(ToolTransportModel):
    """Effective per-API-process limits, not a throughput guarantee."""

    workers: ToolPositiveInt = 2
    max_batch_items: Annotated[int, Field(strict=True, ge=1, le=4)] = 4
    max_pending_items: ToolPositiveInt = 8
    max_pending_per_principal: ToolPositiveInt = 4
    max_batches_per_principal: Annotated[int, Field(strict=True, ge=1, le=1)] = 1
    max_request_bytes: ToolPositiveInt = 1_048_576
    # An item's two caps go together (PN-LIMITI of release 1.5): a plan with an order for every Asset takes about 3.4 times the
    # bytes of its request. What bounds them is ``memory_limit_bytes``: measured at 262 144 bytes, a plan came within 20 MB of it.
    max_parameter_bytes: ToolPositiveInt = 196_608
    max_result_bytes: ToolPositiveInt = 786_432
    max_response_bytes: ToolPositiveInt = 3_211_264
    envelope_reserve_bytes: ToolPositiveInt = 65_536
    max_json_depth: Annotated[int, Field(strict=True, ge=1, le=64)] = 32
    queue_timeout_ms: ToolPositiveInt = 5_000
    # The time ceilings hold the longest operation a shipped Tool declares: the planner's plan, in either Tool, in three
    # turns of three runs on one usable CPU (TURNI of project 67, specification §16.22). They are fixed numbers, the same on every machine;
    # each operation declares its own limits under them, and ``effective_operation`` takes the smaller.
    #   engine  = three runs of 30 s and the 5 s grace between turns         100 000 = 3 × 30 000 + 2 × 5 000
    #   soft    = engine + today's 14 s past it (44 000 − 30 000)          114 000 = 100 000 + 14 000
    #             (the runs' worst end, the last grace at 105 s, then leaves 9 s for start-up and model; today 6 s)
    #   job     = soft + output_reserve                                      115 000
    #   request = ingress + queue + job + cleanup + response                 130 000
    #   client  = request + today's 6 s of transport                         136 000
    engine_timeout_ms: ToolPositiveInt = 100_000
    job_timeout_ms: ToolPositiveInt = 115_000
    soft_timeout_ms: ToolPositiveInt = 114_000
    output_reserve_ms: ToolPositiveInt = 1_000
    cleanup_timeout_ms: ToolPositiveInt = 5_000
    # The largest parameters arrive in time from about 0.5 Mbit/s up.
    ingress_timeout_ms: ToolPositiveInt = 3_000
    response_reserve_ms: ToolPositiveInt = 2_000
    request_timeout_ms: ToolPositiveInt = 130_000
    client_timeout_ms: ToolPositiveInt = 136_000
    memory_limit_bytes: ToolPositiveInt = 1_073_741_824
    # The pause of a resumable calculation (lot PN-P2 of release 1.5; the developer's rules of 20/11/2026). Off the wire: the
    # page reads the time to answer from the round's line.
    #: How long a paused calculation waits for an answer.
    round_answer_timeout_ms: ToolPositiveInt = Field(default=120_000, exclude=True)
    #: From this share of its memory limit on, a calculation is not offered another round.
    round_memory_percent: Annotated[int, Field(strict=True, ge=1, le=100)] = Field(default=80, exclude=True)

    @model_validator(mode="after")
    def coherent_limits(self) -> Self:
        if self.workers > self.max_pending_items:
            raise ValueError("Worker count cannot exceed pending-item capacity")
        if self.max_pending_per_principal > self.max_pending_items:
            raise ValueError("Principal capacity cannot exceed process capacity")
        if self.engine_timeout_ms > self.soft_timeout_ms:
            raise ValueError("The engine budget cannot exceed the cooperative soft deadline")
        if self.soft_timeout_ms + self.output_reserve_ms > self.job_timeout_ms:
            raise ValueError("The job deadline must reserve time for validated output")
        server_bound = self.ingress_timeout_ms + self.queue_timeout_ms + self.job_timeout_ms + self.cleanup_timeout_ms + self.response_reserve_ms
        if server_bound > self.request_timeout_ms:
            raise ValueError("Request deadline must include admission, queue, job, cleanup and response")
        if self.client_timeout_ms <= self.request_timeout_ms:
            raise ValueError("Client timeout must leave transport time after the server deadline")
        if self.max_batch_items * self.max_result_bytes + self.envelope_reserve_bytes > self.max_response_bytes:
            raise ValueError("Response capacity must cover every item and its envelope")
        if self.max_batch_items * self.max_parameter_bytes + self.envelope_reserve_bytes > self.max_request_bytes:
            raise ValueError("Request capacity must cover every item and its envelope")
        if self.workers * self.memory_limit_bytes > 9_007_199_254_740_991:
            raise ValueError("Pool memory reservation must fit the safe JSON integer range")
        return self


class ToolOperationPolicy(ToolTransportModel):
    operation: ToolCode
    # CF-7a: `pure` and `deduplication` are fixed values: kept for the registry's checks, off the wire.
    pure: Literal[True] = Field(default=True, exclude=True)
    deterministic: bool = True
    deduplication: Literal["none"] = Field(default="none", exclude=True)
    # Lot PN-P2 of release 1.5: the calculation can pause after a round and go on (``ToolExecutionContext.deliver_round``).
    # Off the wire: the page asks for the pause on the streaming route, and the platform decides.
    resumable: bool = Field(default=False, exclude=True)
    max_parameter_bytes: ToolPositiveInt = 131_072
    max_result_bytes: ToolPositiveInt = 262_144
    queue_timeout_ms: ToolPositiveInt = 5_000
    engine_timeout_ms: ToolPositiveInt = 4_000
    job_timeout_ms: ToolPositiveInt = 5_000
    soft_timeout_ms: ToolPositiveInt = 4_000
    cleanup_timeout_ms: ToolPositiveInt = 2_000
    request_timeout_ms: ToolPositiveInt = 20_000
    client_timeout_ms: ToolPositiveInt = 25_000
    memory_limit_bytes: ToolPositiveInt = 1_073_741_824
    # Not strict on the container only: JSON has no tuple, and a catalog read back gives a list; each name stays strict.
    progress_phases: Annotated[tuple[ToolProgressPhase, ...], Field(strict=False, max_length=TOOL_MAX_PROGRESS_PHASES)] = Field(
        default=(),
        description="The phases a calculation of this operation reports, in order; none for an operation that reports none.",
    )

    @field_validator("progress_phases")
    @classmethod
    def unique_progress_phases(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(value)) != len(value):
            raise ValueError("A progress phase is declared once")
        return value

    @field_validator("pure", mode="before")
    @classmethod
    def require_pure_boolean(cls, value: object) -> object:
        if type(value) is not bool:
            raise ValueError("Tool purity must be a boolean literal")
        return value

    @model_validator(mode="after")
    def ordered_deadlines(self) -> Self:
        if self.engine_timeout_ms > self.soft_timeout_ms:
            raise ValueError("The engine budget cannot exceed the cooperative soft deadline")
        if self.soft_timeout_ms >= self.job_timeout_ms:
            raise ValueError("Soft deadline must precede the hard job deadline")
        if self.queue_timeout_ms + self.job_timeout_ms + self.cleanup_timeout_ms >= self.request_timeout_ms:
            raise ValueError("The request deadline must leave time around queue, job and cleanup")
        if self.client_timeout_ms <= self.request_timeout_ms:
            raise ValueError("Client timeout must leave transport time after the server deadline")
        return self


class ToolUIDescriptor(ToolTransportModel):
    kind: Literal["custom"] = Field(..., json_schema_extra={"enum": ["custom"]})
    component_key: Annotated[str, Field(strict=True, min_length=1, max_length=64, pattern=r"^[a-z][a-z0-9-]*$")]
    version: ToolVersion


class ToolDocumentation(ToolTransportModel):
    path: Annotated[str, Field(strict=True, min_length=1, max_length=256)]
    version: ToolVersion

    @field_validator("path")
    @classmethod
    def relative_documentation_path(cls, value: str) -> str:
        parts = value.removesuffix("/").split("/")
        if value.startswith("/") or value.startswith("mkdocs/") or any(part in ("", ".", "..") for part in parts):
            raise ValueError("Documentation path must be relative to the documentation root")
        if any(not (character.isascii() and (character.isalnum() or character in "-_/")) for character in value):
            raise ValueError("Documentation path cannot contain a URL, query, fragment or escape")
        return value


class ToolDescriptor(ToolTransportModel):
    tool_code: ToolCode
    contract_version: ToolVersion
    implementation_version: ToolVersion
    schema_fingerprint: ToolFingerprint
    name: Annotated[str, Field(strict=True, min_length=1, max_length=128)]
    description: Annotated[str, Field(strict=True, min_length=1, max_length=512)]
    name_i18n_key: Annotated[str, Field(strict=True, max_length=128)] | None = None
    description_i18n_key: Annotated[str, Field(strict=True, max_length=128)] | None = None
    category: ToolCode
    icon_key: ToolCode
    ui: ToolUIDescriptor
    documentation: ToolDocumentation
    input_schema: dict[str, JsonValue]
    output_schema: dict[str, JsonValue]
    operations: Annotated[list[ToolOperationPolicy], Field(min_length=1, max_length=16)]

    @model_validator(mode="after")
    def unique_operations(self) -> Self:
        if len({policy.operation for policy in self.operations}) != len(self.operations):
            raise ValueError("Tool operation names must be unique")
        return self


class ToolUnavailableSummary(ToolTransportModel):
    tool_code: ToolCode | None
    reason: Literal["unavailable"] = "unavailable"


class ToolCatalogResponse(ToolTransportModel):
    catalog_version: Literal["2"] = Field(..., json_schema_extra={"enum": ["2"]})
    policy: ToolPlatformPolicy
    items: list[ToolDescriptor]
    unavailable: list[ToolUnavailableSummary]


class ToolComputeItem(ToolTransportModel):
    correlation_id: ToolToken
    tool_code: ToolCode
    contract_version: ToolVersion
    implementation_version: ToolVersion
    schema_fingerprint: ToolFingerprint
    parameters: JsonValue


class ToolComputeBatchRequest(ToolTransportModel):
    request_id: ToolToken
    items: Annotated[list[ToolComputeItem], Field(min_length=1, max_length=4)]

    @model_validator(mode="after")
    def unique_correlations(self) -> Self:
        if len({item.correlation_id for item in self.items}) != len(self.items):
            raise ValueError("Each compute item must have a distinct correlation ID")
        return self


class ToolValidationIssue(ToolTransportModel):
    code: Annotated[str, Field(strict=True, min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")]
    path: ToolFieldPath


class ToolError(ToolTransportModel):
    code: ToolErrorCode
    retryable: bool
    issues: Annotated[list[ToolValidationIssue], Field(max_length=32)] = Field(default_factory=list)
    issue_count: Annotated[int, Field(strict=True, ge=0)] = 0


class ToolMemoryMetrics(ToolTransportModel):
    """Observed memory facts; enforcement strength is explicit in ``mode``."""

    mode: Literal["cgroup_v2_hard", "process_tree_observed"]
    limit_bytes: ToolPositiveInt
    peak_observed_bytes: ToolBytes | None = None


class ToolResourceMetrics(ToolTransportModel):
    memory: ToolMemoryMetrics


class ToolItemMetrics(ToolTransportModel):
    """Monotonic durations; unobserved phases are null, never invented zeroes."""

    queue_wait_ms: ToolMilliseconds | None = None
    startup_ms: ToolMilliseconds | None = None
    input_validation_ms: ToolMilliseconds | None = None
    compute_ms: ToolMilliseconds | None = None
    output_validation_ms: ToolMilliseconds | None = None
    serialization_ms: ToolMilliseconds | None = None
    execution_ms: ToolMilliseconds | None = None
    cleanup_ms: ToolMilliseconds | None = None
    total_ms: ToolMilliseconds | None = None
    # CF-7a: the observed memory and the crash's exit status stay in the process (the executor's crash log reads them)
    # and leave the wire, where nobody read them.
    resources: ToolResourceMetrics | None = Field(default=None, exclude=True)
    # J-19: a crashed worker's own exit status, read before the cleanup that may signal it: an exit code, or the negative
    # number of the signal that ended it. Null for any other outcome, and for a crash seen while the worker still ran (the
    # pipe broke, or the protocol failed, with the child alive). A comment, not the class docstring: a multi-line docstring
    # becomes the OpenAPI description, which the client generator writes as a JS template literal without escaping its
    # backticks.
    worker_exit_code: int | None = Field(default=None, exclude=True)


class ToolBatchMetrics(ToolTransportModel):
    server_processing_ms: ToolMilliseconds


class ToolResultIdentity(ToolTransportModel):
    correlation_id: ToolToken
    tool_code: ToolCode
    contract_version: ToolVersion
    implementation_version: ToolVersion
    schema_fingerprint: ToolFingerprint
    execution_id: ToolToken | None
    metrics: ToolItemMetrics


class ToolComputeSuccess(ToolResultIdentity):
    status: Literal["success"] = Field(..., json_schema_extra={"enum": ["success"]})
    execution_id: ToolToken
    result: JsonValue


class ToolComputeFailure(ToolResultIdentity):
    status: Literal["error"] = Field(..., json_schema_extra={"enum": ["error"]})
    error: ToolError


ToolComputeResult = Annotated[ToolComputeSuccess | ToolComputeFailure, Field(discriminator="status")]


class ToolComputeProgress(ToolTransportModel):
    """One progress message of the streaming route (lot V1 of project 67): the phase a calculation is in, and «n of m»
    inside it. Never a datum of the scenario or the result, never a percentage."""

    kind: Literal["progress"] = Field(..., json_schema_extra={"enum": ["progress"]})
    correlation_id: ToolToken
    phase: ToolProgressPhase
    step: Annotated[int, Field(strict=True, ge=1)] | None
    total: Annotated[int, Field(strict=True, ge=1)] | None
    # CF-7a: off the wire, nobody read it. Optional: a client that validates a progress line must accept it without.
    elapsed_ms: ToolMilliseconds | None = Field(default=None, exclude=True)

    @model_validator(mode="after")
    def step_within_total(self) -> Self:
        if self.total is not None and (self.step is None or self.step > self.total):
            raise ValueError("A progress total needs a step no larger than it")
        return self


class ToolComputeBatchResponse(ToolTransportModel):
    """Counts describe platform outcomes, not financially ready scenarios."""

    request_id: ToolToken
    results: Annotated[list[ToolComputeResult], Field(min_length=1, max_length=4)]
    metrics: ToolBatchMetrics

    @model_validator(mode="after")
    def unique_correlations(self) -> Self:
        if len({result.correlation_id for result in self.results}) != len(self.results):
            raise ValueError("Compute results must retain distinct correlation IDs")
        return self

    @computed_field
    @property
    def success_count(self) -> int:
        return sum(result.status == "success" for result in self.results)

    @computed_field
    @property
    def failed_count(self) -> int:
        return len(self.results) - self.success_count


class ToolDiscoveryFailure(ToolTransportModel):
    tool_code: ToolCode | None
    filename: Annotated[str, Field(strict=True, max_length=138, pattern=r"^(?:[A-Za-z0-9_.-]+|[A-Za-z0-9_-]+/plugin\.py)$")]
    reason: ToolDiscoveryReason


class ToolMemoryCapability(ToolTransportModel):
    mode: ToolMemoryLimitMode
    observation_interval_ms: ToolPositiveInt | None = None

    @model_validator(mode="after")
    def observed_mode_has_interval(self) -> Self:
        if (self.mode == "process_tree_observed") != (self.observation_interval_ms is not None):
            raise ValueError("Only observed process-tree enforcement declares a sampling interval")
        return self


class ToolResourceCapabilities(ToolTransportModel):
    memory: ToolMemoryCapability


class ToolPoolResourceReservation(ToolTransportModel):
    memory_capacity_bytes: ToolBytes
    memory_reserved_bytes: ToolBytes

    @model_validator(mode="after")
    def reservation_fits_capacity(self) -> Self:
        if self.memory_reserved_bytes > self.memory_capacity_bytes:
            raise ValueError("Active memory reservation cannot exceed pool capacity")
        return self


class ToolPoolSnapshot(ToolTransportModel):
    available: bool
    active: Annotated[int, Field(strict=True, ge=0)]
    queued: Annotated[int, Field(strict=True, ge=0)]
    pending: Annotated[int, Field(strict=True, ge=0)]
    degraded_lanes: Annotated[int, Field(strict=True, ge=0)]
    completed: Annotated[int, Field(strict=True, ge=0)]
    failed: Annotated[int, Field(strict=True, ge=0)]
    # Lot PN-P2: how many of the active calculations are paused, waiting for an answer. In the process only, as ``resources``.
    paused: Annotated[int, Field(strict=True, ge=0)] = Field(default=0, exclude=True)
    # CF-7a: the pool's memory accounting stays in the process and leaves the wire, where nobody read it. Optional:
    # the model reads back what it writes, and the wire has no such field.
    resources: ToolPoolResourceReservation | None = Field(default=None, exclude=True)


class ToolComputeRound(ToolTransportModel):
    """A round of a resumable calculation has ended (lot PN-P2 of release 1.5): its whole result, as the result line would
    carry it. The calculation is paused: POST /tools/rounds/{execution_id} answers it within answer_within_ms."""

    kind: Literal["round"] = Field(..., json_schema_extra={"enum": ["round"]})
    result: ToolComputeSuccess
    answer_within_ms: ToolPositiveInt


class ToolComputeWaiting(ToolTransportModel):
    """Nothing new, the stream is alive: sent on a stream that may pause when it has been silent for a while, so that no
    proxy takes a pause for a dead connection."""

    kind: Literal["waiting"] = Field(..., json_schema_extra={"enum": ["waiting"]})


class ToolComputeClosed(ToolTransportModel):
    """The calculation will search no more, and why. The result line that follows carries the last plan it had."""

    kind: Literal["closed"] = Field(..., json_schema_extra={"enum": ["closed"]})
    correlation_id: ToolToken
    reason: ToolClosedReason


class ToolRoundAnswerRequest(ToolTransportModel):
    answer: ToolRoundAnswer


class ToolRoundAnswerResponse(ToolTransportModel):
    execution_id: ToolToken
    answer: ToolRoundAnswer


class ToolComputeStreamResult(ToolTransportModel):
    """The last line of the streaming route: the answer ``POST /tools/compute`` gives for the same request."""

    kind: Literal["result"] = Field(..., json_schema_extra={"enum": ["result"]})
    response: ToolComputeBatchResponse


#: One line of ``POST /tools/compute/stream``: progress messages, then the result line. A stream that may pause
#: (``pausable``) also carries the rounds, the waiting lines and why the search was closed.
ToolComputeStreamLine = Annotated[ToolComputeProgress | ToolComputeRound | ToolComputeWaiting | ToolComputeClosed | ToolComputeStreamResult, Field(discriminator="kind")]


class ToolDiagnosticsResponse(ToolTransportModel):
    scope: Literal["api_process"] = Field(..., json_schema_extra={"enum": ["api_process"]})
    runtime_id: ToolToken
    policy: ToolPlatformPolicy
    loaded: list[ToolDescriptor]
    failures: list[ToolDiscoveryFailure]
    # CF-7a: the memory capability, its only field, leaves the wire (nobody read it); so does the object it leaves empty.
    # Optional: the model reads back what it writes, and the wire has no such field.
    capabilities: ToolResourceCapabilities | None = Field(default=None, exclude=True)
    pool: ToolPoolSnapshot
