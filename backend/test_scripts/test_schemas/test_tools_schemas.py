"""Private DTO contract tests; no application, registry, worker or database setup.

The primitive models below only supply genuine Pydantic schemas for transport
fixtures. They are not registered plugins or substitutes for a financial model.
Normal package imports are intentional: these tests do not bypass package
initializers or the runner's global conftest.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Literal, get_args

import pytest
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

from backend.app.schemas.tools import (
    ToolCatalogResponse,
    ToolClosedReason,
    ToolComputeBatchRequest,
    ToolComputeBatchResponse,
    ToolComputeClosed,
    ToolComputeFailure,
    ToolComputeItem,
    ToolComputeProgress,
    ToolComputeResult,
    ToolComputeRound,
    ToolComputeStreamLine,
    ToolComputeStreamResult,
    ToolComputeSuccess,
    ToolComputeWaiting,
    ToolDescriptor,
    ToolDiagnosticsResponse,
    ToolDocumentation,
    ToolItemMetrics,
    ToolMemoryCapability,
    ToolMemoryMetrics,
    ToolOperationPolicy,
    ToolPlatformPolicy,
    ToolPoolResourceReservation,
    ToolPoolSnapshot,
    ToolResourceMetrics,
    ToolRoundAnswerRequest,
    ToolRoundAnswerResponse,
    ToolUIDescriptor,
    ToolVersion,
)


class _PrivateInput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    operation: Literal["inspect"]
    text: str | None = None


class _PrivateOutput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    operation: Literal["inspect"]
    availability: Literal["ready", "invalid"]
    text: str | None


def _ui() -> dict:
    return {"kind": "custom", "component_key": "private-dto-probe", "version": "1.0.0"}


def _documentation() -> dict:
    return {"path": "user/tools/private-dto-probe/", "version": "1.0.0"}


def _operation() -> dict:
    return {"operation": "inspect"}


def _descriptor() -> dict:
    return {
        "tool_code": "private_dto_probe",
        "contract_version": "1.0.0",
        "implementation_version": "1.0.0",
        "schema_fingerprint": "a" * 64,
        "name": "Private DTO probe",
        "description": "A test-owned primitive transport fixture.",
        "category": "testing",
        "icon_key": "code",
        "ui": _ui(),
        "documentation": _documentation(),
        "input_schema": _PrivateInput.model_json_schema(mode="validation"),
        "output_schema": _PrivateOutput.model_json_schema(mode="serialization"),
        "operations": [_operation()],
    }


def _identity(correlation_id: str) -> dict:
    return {
        "correlation_id": correlation_id,
        "tool_code": "private_dto_probe",
        "contract_version": "1.0.0",
        "implementation_version": "1.0.0",
        "schema_fingerprint": "a" * 64,
    }


def _item(correlation_id: str = "item-a") -> dict:
    return {**_identity(correlation_id), "parameters": {"operation": "inspect", "text": "private"}}


def _success(correlation_id: str = "item-a") -> dict:
    return {
        **_identity(correlation_id),
        "execution_id": f"execution-{correlation_id}",
        "metrics": {},
        "status": "success",
        "result": _PrivateOutput(operation="inspect", availability="ready", text=None).model_dump(),
    }


def _failure(correlation_id: str = "item-b") -> dict:
    return {
        **_identity(correlation_id),
        "execution_id": None,
        "metrics": {},
        "status": "error",
        "error": {
            "code": "invalid_parameters",
            "retryable": False,
            "issues": [{"code": "string_type", "path": ["text"]}],
            "issue_count": 1,
        },
    }


def _request() -> dict:
    return {"request_id": "private-request", "items": [_item()]}


def _response() -> dict:
    return {
        "request_id": "private-request",
        "results": [_success(), _failure()],
        "metrics": {"server_processing_ms": 7},
    }


def _catalog() -> dict:
    return {
        "catalog_version": "2",
        "policy": {},
        "items": [_descriptor()],
        "unavailable": [{"tool_code": "private_unavailable", "reason": "unavailable"}],
    }


def _diagnostics() -> dict:
    return {
        "scope": "api_process",
        "runtime_id": "private-runtime",
        "policy": {},
        "loaded": [_descriptor()],
        "failures": [{"tool_code": None, "filename": "private_broken.py", "reason": "import_failed"}],
        "capabilities": {
            "memory": {
                "mode": "process_tree_observed",
                "observation_interval_ms": 50,
            }
        },
        "pool": {
            "available": True,
            "active": 0,
            "queued": 0,
            "pending": 0,
            "degraded_lanes": 0,
            "completed": 0,
            "failed": 0,
            "resources": {
                "memory_capacity_bytes": 2_147_483_648,
                "memory_reserved_bytes": 0,
            },
        },
    }


def _boundary_policy() -> dict:
    """Small owned limits exactly covering both envelopes and every timed phase."""
    return {
        "workers": 2,
        "max_batch_items": 4,
        "max_pending_items": 8,
        "max_pending_per_principal": 4,
        "max_batches_per_principal": 1,
        "max_request_bytes": 48,
        "max_parameter_bytes": 8,
        "max_result_bytes": 16,
        "max_response_bytes": 80,
        "envelope_reserve_bytes": 16,
        "max_json_depth": 4,
        "queue_timeout_ms": 5,
        "engine_timeout_ms": 4,
        "job_timeout_ms": 5,
        "soft_timeout_ms": 4,
        "output_reserve_ms": 1,
        "cleanup_timeout_ms": 2,
        "ingress_timeout_ms": 2,
        "response_reserve_ms": 2,
        "request_timeout_ms": 16,
        "client_timeout_ms": 17,
        "memory_limit_bytes": 8,
    }


def _at(payload: dict, path: tuple[str | int, ...]) -> dict:
    """Address only a known location in a fresh, test-owned payload."""
    node = payload
    for part in path:
        node = node[part]
    return node


@pytest.mark.parametrize(
    ("model", "factory", "path"),
    [
        pytest.param(ToolComputeBatchRequest, _request, (), id="request"),
        pytest.param(ToolComputeBatchRequest, _request, ("items", 0), id="request-item"),
        pytest.param(ToolCatalogResponse, _catalog, (), id="catalog"),
        pytest.param(ToolCatalogResponse, _catalog, ("policy",), id="platform-policy"),
        pytest.param(ToolCatalogResponse, _catalog, ("items", 0), id="descriptor"),
        pytest.param(ToolCatalogResponse, _catalog, ("items", 0, "ui"), id="ui"),
        pytest.param(ToolCatalogResponse, _catalog, ("items", 0, "documentation"), id="documentation"),
        pytest.param(ToolCatalogResponse, _catalog, ("items", 0, "operations", 0), id="operation-policy"),
        pytest.param(ToolCatalogResponse, _catalog, ("unavailable", 0), id="unavailable"),
        pytest.param(ToolComputeBatchResponse, _response, (), id="response"),
        pytest.param(ToolComputeBatchResponse, _response, ("metrics",), id="batch-metrics"),
        pytest.param(ToolComputeBatchResponse, _response, ("results", 0), id="success"),
        pytest.param(ToolComputeBatchResponse, _response, ("results", 1), id="failure"),
        pytest.param(ToolComputeBatchResponse, _response, ("results", 0, "metrics"), id="item-metrics"),
        pytest.param(ToolComputeBatchResponse, _response, ("results", 1, "error"), id="error"),
        pytest.param(ToolComputeBatchResponse, _response, ("results", 1, "error", "issues", 0), id="validation-issue"),
        pytest.param(ToolDiagnosticsResponse, _diagnostics, (), id="diagnostics"),
        pytest.param(ToolDiagnosticsResponse, _diagnostics, ("capabilities",), id="capabilities"),
        pytest.param(ToolDiagnosticsResponse, _diagnostics, ("capabilities", "memory"), id="memory-capability"),
        pytest.param(ToolDiagnosticsResponse, _diagnostics, ("pool",), id="pool"),
        pytest.param(ToolDiagnosticsResponse, _diagnostics, ("pool", "resources"), id="pool-resources"),
        pytest.param(ToolDiagnosticsResponse, _diagnostics, ("failures", 0), id="discovery-failure"),
    ],
)
def test_transport_forbids_extras_at_each_envelope_level(model, factory, path):
    payload = factory()
    model.model_validate(payload)
    _at(payload, path)["unexpected_test_field"] = "private"

    with pytest.raises(ValidationError) as caught:
        model.model_validate(payload)

    assert any(issue["type"] == "extra_forbidden" and issue["loc"][-1] == "unexpected_test_field" for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    ("model", "factory", "path", "field", "value"),
    [
        (ToolComputeBatchRequest, _request, (), "request_id", 1),
        (ToolComputeBatchRequest, _request, ("items", 0), "correlation_id", b"item-a"),
        (ToolComputeBatchRequest, _request, ("items", 0), "tool_code", b"private_dto_probe"),
        (ToolComputeBatchRequest, _request, ("items", 0), "contract_version", 1),
        (ToolComputeBatchRequest, _request, ("items", 0), "schema_fingerprint", b"a" * 64),
        (ToolCatalogResponse, _catalog, ("policy",), "workers", True),
        (ToolCatalogResponse, _catalog, ("policy",), "max_parameter_bytes", "131072"),
        (ToolCatalogResponse, _catalog, ("items", 0, "ui"), "version", "1"),
        (ToolCatalogResponse, _catalog, ("items", 0, "ui"), "version", "01.0.0"),
        (ToolCatalogResponse, _catalog, ("items", 0, "ui"), "version", True),
        (ToolCatalogResponse, _catalog, ("items", 0, "ui"), "version", 1),
        (ToolCatalogResponse, _catalog, ("items", 0, "ui"), "version", 1.0),
        (ToolCatalogResponse, _catalog, ("items", 0, "operations", 0), "deterministic", "true"),
        (ToolCatalogResponse, _catalog, ("items", 0, "operations", 0), "deterministic", 1),
        (ToolCatalogResponse, _catalog, ("items", 0, "operations", 0), "pure", 1),
        (ToolCatalogResponse, _catalog, ("items", 0, "documentation"), "version", 1),
        (ToolComputeBatchResponse, _response, ("metrics",), "server_processing_ms", 7.0),
        (ToolComputeBatchResponse, _response, ("results", 1, "error"), "retryable", 0),
        (ToolComputeBatchResponse, _response, ("results", 1, "error"), "issue_count", "1"),
        (ToolDiagnosticsResponse, _diagnostics, ("capabilities", "memory"), "observation_interval_ms", "50"),
        (ToolDiagnosticsResponse, _diagnostics, ("pool",), "available", 1),
        (ToolDiagnosticsResponse, _diagnostics, ("pool",), "active", False),
        (ToolDiagnosticsResponse, _diagnostics, ("pool", "resources"), "memory_capacity_bytes", True),
        (ToolDiagnosticsResponse, _diagnostics, ("pool", "resources"), "memory_reserved_bytes", "0"),
    ],
)
def test_transport_does_not_coerce_nested_metadata_types(model, factory, path, field, value):
    payload = factory()
    model.model_validate(payload)
    _at(payload, path)[field] = value

    with pytest.raises(ValidationError) as caught:
        model.model_validate(payload)

    assert any(field in issue["loc"] for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    ("model", "factory", "fields"),
    [
        (ToolUIDescriptor, _ui, ("kind", "component_key", "version")),
        (ToolCatalogResponse, _catalog, ("catalog_version",)),
        (
            ToolDiagnosticsResponse,
            _diagnostics,
            (
                "scope",
                "runtime_id",
                "policy",
                "loaded",
                "failures",
                "pool",
            ),
        ),
        (ToolOperationPolicy, _operation, ("operation",)),
        (ToolDocumentation, _documentation, ("path", "version")),
        (
            ToolDescriptor,
            _descriptor,
            ("contract_version", "implementation_version", "schema_fingerprint", "ui", "documentation", "operations"),
        ),
        (
            ToolComputeItem,
            _item,
            ("correlation_id", "tool_code", "contract_version", "implementation_version", "schema_fingerprint", "parameters"),
        ),
        (ToolComputeSuccess, _success, ("status", "execution_id", "metrics", "result")),
        (ToolComputeFailure, _failure, ("status", "execution_id", "metrics", "error")),
    ],
)
def test_required_contract_fields_are_not_supplied_by_defaults(model, factory, fields):
    model.model_validate(factory())
    for field in fields:
        payload = factory()
        del payload[field]
        with pytest.raises(ValidationError) as caught:
            model.model_validate(payload)
        assert any(issue["type"] == "missing" and issue["loc"] == (field,) for issue in caught.value.errors(include_input=False)), field


@pytest.mark.parametrize(
    "path",
    [
        pytest.param(("capabilities", "memory"), id="memory-capability"),
        pytest.param(("capabilities", "memory", "mode"), id="memory-capability-mode"),
        pytest.param(("pool", "resources", "memory_capacity_bytes"), id="memory-capacity"),
        pytest.param(("pool", "resources", "memory_reserved_bytes"), id="memory-reserved"),
    ],
)
def test_resource_contract_fields_are_required(path):
    payload = _diagnostics()
    parent = _at(payload, path[:-1])
    del parent[path[-1]]

    with pytest.raises(ValidationError) as caught:
        ToolDiagnosticsResponse.model_validate(payload)

    assert any(issue["loc"] == path for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    ("model", "factory", "field", "value"),
    [
        (ToolUIDescriptor, _ui, "kind", "generated"),
        (ToolCatalogResponse, _catalog, "catalog_version", "1"),
        (ToolCatalogResponse, _catalog, "catalog_version", 2),
        (ToolDiagnosticsResponse, _diagnostics, "scope", "global"),
        (ToolComputeSuccess, _success, "status", "ready"),
        (ToolComputeFailure, _failure, "status", "failed"),
        (ToolOperationPolicy, _operation, "pure", False),
        (ToolOperationPolicy, _operation, "deduplication", "exact"),
    ],
)
def test_literal_metadata_rejects_other_variants(model, factory, field, value):
    payload = factory()
    payload[field] = value
    with pytest.raises(ValidationError) as caught:
        model.model_validate(payload)
    assert any(issue["type"] == "literal_error" and issue["loc"] == (field,) for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize("mode", ["validation", "serialization"])
@pytest.mark.parametrize(
    ("model", "field", "literal"),
    [
        (ToolUIDescriptor, "kind", "custom"),
        (ToolCatalogResponse, "catalog_version", "2"),
        (ToolDiagnosticsResponse, "scope", "api_process"),
        (ToolComputeSuccess, "status", "success"),
        (ToolComputeFailure, "status", "error"),
    ],
)
def test_exported_literal_metadata_is_explicit_and_required(model, field, literal, mode):
    schema = model.model_json_schema(mode=mode)
    assert field in schema["required"]
    assert schema["properties"][field]["enum"] == [literal]


def test_ui_descriptor_exports_only_the_strict_semver_version_contract():
    descriptor = ToolUIDescriptor.model_validate(_ui())
    assert descriptor.version == "1.0.0"
    assert descriptor.model_dump(mode="json") == _ui()

    schema = ToolUIDescriptor.model_json_schema(mode="serialization")
    assert set(schema["properties"]) == {"kind", "component_key", "version"}
    assert set(schema["required"]) == {"kind", "component_key", "version"}
    assert schema["properties"]["version"]["type"] == "string"
    assert "ui_contract_version" not in schema["properties"]

    legacy = _ui()
    legacy.pop("version")
    legacy["ui_contract_version"] = 1
    with pytest.raises(ValidationError) as caught:
        ToolUIDescriptor.model_validate(legacy)
    errors = caught.value.errors(include_input=False)
    assert any(issue["type"] == "missing" and issue["loc"] == ("version",) for issue in errors)
    assert any(issue["type"] == "extra_forbidden" and issue["loc"] == ("ui_contract_version",) for issue in errors)


def test_descriptor_uses_optional_i18n_key_metadata():
    payload = _descriptor()
    descriptor = ToolDescriptor.model_validate(payload)
    assert descriptor.name_i18n_key is None
    assert descriptor.description_i18n_key is None

    payload.update(name_i18n_key="tools.private.name", description_i18n_key="tools.private.description")
    descriptor = ToolDescriptor.model_validate(payload)
    assert descriptor.name_i18n_key == payload["name_i18n_key"]
    assert descriptor.description_i18n_key == payload["description_i18n_key"]


def test_descriptor_rejects_duplicate_operation_names():
    payload = _descriptor()
    payload["operations"] = [_operation(), _operation()]
    with pytest.raises(ValidationError) as caught:
        ToolDescriptor.model_validate(payload)
    assert any(issue["type"] == "value_error" for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize("factory", [_success, _failure], ids=["success", "error"])
def test_result_union_requires_the_status_discriminator(factory):
    payload = factory()
    del payload["status"]
    with pytest.raises(ValidationError) as caught:
        TypeAdapter(ToolComputeResult).validate_python(payload)
    assert any(issue["type"] == "union_tag_not_found" for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize("status", ["ready", "invalid", "failed", None, 1])
def test_result_union_does_not_treat_domain_availability_as_platform_status(status):
    payload = _success()
    payload["status"] = status
    with pytest.raises(ValidationError) as caught:
        TypeAdapter(ToolComputeResult).validate_python(payload)
    assert any(issue["type"] == "union_tag_invalid" for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    ("factory", "status", "missing_field", "extra_field"),
    [(_success, "error", "error", "result"), (_failure, "success", "result", "error")],
)
def test_result_discriminator_selects_only_its_own_payload(factory, status, missing_field, extra_field):
    payload = factory()
    payload.update(status=status, execution_id="private-execution")
    with pytest.raises(ValidationError) as caught:
        TypeAdapter(ToolComputeResult).validate_python(payload)
    errors = caught.value.errors(include_input=False)
    assert any(issue["type"] == "missing" and issue["loc"][-1] == missing_field for issue in errors)
    assert any(issue["type"] == "extra_forbidden" and issue["loc"][-1] == extra_field for issue in errors)


def test_success_requires_a_nonnull_execution_id():
    payload = _success()
    payload["execution_id"] = None
    with pytest.raises(ValidationError) as caught:
        ToolComputeSuccess.model_validate(payload)
    assert any(issue["loc"] == ("execution_id",) for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize("execution_id", [None, "private-execution"])
def test_failure_can_describe_rejection_before_or_after_execution(execution_id):
    payload = _failure()
    payload["execution_id"] = execution_id
    assert ToolComputeFailure.model_validate(payload).execution_id == execution_id


@pytest.mark.parametrize(
    "parameters",
    [None, True, 1, 1.0, "1", "  unparsed text  ", [], {}, ["text", None, False], {"operation": "not_a_plugin_operation"}],
)
def test_parameters_are_arbitrary_json_until_per_item_validation(parameters):
    payload = _item()
    payload["parameters"] = deepcopy(parameters)
    item = ToolComputeItem.model_validate(payload)
    assert type(item.parameters) is type(parameters)
    assert item.parameters == parameters


def test_parameters_preserve_omission_null_text_and_scalar_types():
    raw = {
        "explicit_null": None,
        "string": "1",
        "integer": 1,
        "float": 1.0,
        "boolean": True,
        "text": "  e\u0301 🚀\r\n ",
    }
    payload = _item()
    payload["parameters"] = deepcopy(raw)
    actual = ToolComputeItem.model_validate(payload).model_dump()["parameters"]

    assert actual == raw
    assert "operation" not in actual
    assert actual["explicit_null"] is None
    for key in ("string", "integer", "float", "boolean"):
        assert type(actual[key]) is type(raw[key]), key


def test_parameters_do_not_expand_optional_defaults_or_conflate_missing_with_null():
    omitted = _item("omitted-text")
    omitted["parameters"] = {"operation": "inspect"}
    explicit_null = _item("null-text")
    explicit_null["parameters"] = {"operation": "inspect", "text": None}
    payload = _request()
    payload["items"] = [omitted, explicit_null]

    request = ToolComputeBatchRequest.model_validate(payload)
    by_correlation = {item.correlation_id: item.parameters for item in request.items}
    assert by_correlation["omitted-text"] == {"operation": "inspect"}
    assert "text" not in by_correlation["omitted-text"]
    assert by_correlation["null-text"] == {"operation": "inspect", "text": None}
    assert by_correlation["null-text"]["text"] is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("correlation_id", ""),
        ("correlation_id", "two words"),
        ("correlation_id", "x" * 65),
        ("tool_code", "Private_dto_probe"),
        ("tool_code", " private_dto_probe"),
        ("tool_code", "private-dto-probe"),
        ("schema_fingerprint", "a" * 63),
        ("schema_fingerprint", "A" * 64),
    ],
)
def test_invalid_envelope_identity_is_rejected_before_domain_validation(field, value):
    payload = _item()
    payload.update(parameters=None)
    payload[field] = value
    with pytest.raises(ValidationError) as caught:
        ToolComputeItem.model_validate(payload)
    assert any(issue["loc"] == (field,) for issue in caught.value.errors(include_input=False))


def test_repeated_tool_and_identical_parameters_are_distinct_request_items():
    payload = _request()
    payload["items"] = [_item("item-a"), _item("item-b")]
    request = ToolComputeBatchRequest.model_validate(payload)
    assert [item.correlation_id for item in request.items] == ["item-a", "item-b"]
    assert {item.tool_code for item in request.items} == {"private_dto_probe"}
    assert all(item.parameters == {"operation": "inspect", "text": "private"} for item in request.items)


@pytest.mark.parametrize(
    ("model", "factory", "field", "duplicate_items"),
    [
        (ToolComputeBatchRequest, _request, "items", lambda: [_item("same-id"), _item("same-id")]),
        (ToolComputeBatchResponse, _response, "results", lambda: [_success("same-id"), _failure("same-id")]),
    ],
)
def test_correlation_ids_must_be_unique_within_each_envelope(model, factory, field, duplicate_items):
    payload = factory()
    payload[field] = duplicate_items()
    with pytest.raises(ValidationError) as caught:
        model.model_validate(payload)
    assert any(issue["type"] == "value_error" for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize("size", [0, 5])
@pytest.mark.parametrize(
    ("model", "factory", "field", "item_factory"),
    [(ToolComputeBatchRequest, _request, "items", _item), (ToolComputeBatchResponse, _response, "results", _success)],
)
def test_batch_cardinality_is_bounded(model, factory, field, item_factory, size):
    payload = factory()
    payload[field] = [item_factory(f"item-{index}") for index in range(size)]
    with pytest.raises(ValidationError) as caught:
        model.model_validate(payload)
    assert any(issue["loc"] == (field,) for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize("size", [1, 4])
def test_request_accepts_both_batch_size_boundaries(size):
    payload = _request()
    correlations = [f"item-{index}" for index in range(size)]
    payload["items"] = [_item(correlation) for correlation in correlations]
    request = ToolComputeBatchRequest.model_validate(payload)
    assert [item.correlation_id for item in request.items] == correlations


def test_response_counts_platform_success_even_when_domain_result_is_invalid():
    invalid = _success("domain-invalid")
    invalid["result"] = _PrivateOutput(operation="inspect", availability="invalid", text=None).model_dump()
    payload = _response()
    payload["results"] = [_success("domain-ready"), invalid, _failure("platform-error")]
    response = ToolComputeBatchResponse.model_validate(payload)

    assert response.success_count == 2
    assert response.failed_count == 1
    by_correlation = {item.correlation_id: item for item in response.results}
    assert by_correlation["domain-invalid"].status == "success"
    assert by_correlation["domain-invalid"].result == invalid["result"]
    serialized = response.model_dump(mode="json")
    assert serialized["success_count"] == 2
    assert serialized["failed_count"] == 1


@pytest.mark.parametrize("count_field", ["success_count", "failed_count"])
def test_response_counts_cannot_be_supplied_or_overridden(count_field):
    payload = _response()
    payload[count_field] = 99
    with pytest.raises(ValidationError) as caught:
        ToolComputeBatchResponse.model_validate(payload)
    assert any(issue["type"] == "extra_forbidden" and issue["loc"] == (count_field,) for issue in caught.value.errors(include_input=False))


_METRIC_PHASES = (
    "queue_wait_ms",
    "startup_ms",
    "input_validation_ms",
    "compute_ms",
    "output_validation_ms",
    "serialization_ms",
    "execution_ms",
    "cleanup_ms",
    "total_ms",
)


def test_unobserved_metric_phases_serialize_as_null_not_zero():
    expected = dict.fromkeys(_METRIC_PHASES)  # CF-7a: `resources` and `worker_exit_code` never leave the process
    assert ToolItemMetrics().model_dump(mode="json") == expected
    assert ToolItemMetrics.model_validate(expected).model_dump(mode="json") == expected

    observed = ToolItemMetrics(queue_wait_ms=0, cleanup_ms=2)
    expected.update(queue_wait_ms=0, cleanup_ms=2)
    assert observed.model_dump(mode="json") == expected


@pytest.mark.parametrize(
    ("mode", "observation_interval_ms"),
    [
        pytest.param("cgroup_v2_hard", None, id="hard"),
        pytest.param("process_tree_observed", 50, id="observed"),
        pytest.param("unavailable", None, id="unavailable"),
    ],
)
def test_memory_capability_accepts_only_coherent_mode_and_sampling_interval(
    mode,
    observation_interval_ms,
):
    capability = ToolMemoryCapability(
        mode=mode,
        observation_interval_ms=observation_interval_ms,
    )
    assert capability.model_dump(mode="json") == {
        "mode": mode,
        "observation_interval_ms": observation_interval_ms,
    }


@pytest.mark.parametrize(
    ("mode", "observation_interval_ms"),
    [
        pytest.param("process_tree_observed", None, id="observed-without-interval"),
        pytest.param("cgroup_v2_hard", 50, id="hard-with-interval"),
        pytest.param("unavailable", 50, id="unavailable-with-interval"),
    ],
)
def test_memory_capability_rejects_incoherent_sampling_metadata(
    mode,
    observation_interval_ms,
):
    with pytest.raises(ValidationError) as caught:
        ToolMemoryCapability(
            mode=mode,
            observation_interval_ms=observation_interval_ms,
        )
    assert any(issue["type"] == "value_error" for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    ("capacity", "reserved"),
    [
        pytest.param(0, 0, id="zero"),
        pytest.param(2_147_483_648, 0, id="idle-two-gib"),
        pytest.param(2_147_483_648, 1_073_741_824, id="one-of-two-gib"),
        pytest.param(2_147_483_648, 2_147_483_648, id="full-two-gib"),
    ],
)
def test_pool_memory_reservation_accepts_owned_capacity_boundaries(
    capacity,
    reserved,
):
    reservation = ToolPoolResourceReservation(
        memory_capacity_bytes=capacity,
        memory_reserved_bytes=reserved,
    )
    assert reservation.memory_capacity_bytes == capacity
    assert reservation.memory_reserved_bytes == reserved


@pytest.mark.parametrize(
    ("capacity", "reserved"),
    [
        pytest.param(1, 2, id="reserved-over-capacity"),
        pytest.param(-1, 0, id="negative-capacity"),
        pytest.param(1, -1, id="negative-reservation"),
        pytest.param(True, 0, id="boolean-capacity"),
    ],
)
def test_pool_memory_reservation_rejects_invalid_byte_accounting(
    capacity,
    reserved,
):
    with pytest.raises(ValidationError):
        ToolPoolResourceReservation(
            memory_capacity_bytes=capacity,
            memory_reserved_bytes=reserved,
        )


def test_item_resource_metrics_keep_bytes_nested_outside_duration_fields():
    metrics = ToolItemMetrics(
        total_ms=7,
        resources=ToolResourceMetrics(
            memory=ToolMemoryMetrics(
                mode="process_tree_observed",
                limit_bytes=1_073_741_824,
                peak_observed_bytes=536_870_912,
            )
        ),
    )

    # CF-7a: the bytes stay on the in-process object, nested apart from the durations, and leave the wire.
    assert metrics.resources is not None and metrics.resources.memory.model_dump(mode="json") == {
        "mode": "process_tree_observed",
        "limit_bytes": 1_073_741_824,
        "peak_observed_bytes": 536_870_912,
    }
    assert metrics.model_dump(mode="json") == {**dict.fromkeys(_METRIC_PHASES), "total_ms": 7}
    with pytest.raises(ValidationError):
        ToolMemoryMetrics(
            mode="unavailable",
            limit_bytes=1_073_741_824,
        )


@pytest.mark.parametrize("phase", _METRIC_PHASES)
@pytest.mark.parametrize("value", [-1, True, "0", 0.0])
def test_observed_item_durations_are_strict_nonnegative_integers(phase, value):
    with pytest.raises(ValidationError) as caught:
        ToolItemMetrics.model_validate({phase: value})
    assert any(issue["loc"] == (phase,) for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    ("field", "ceiling"),
    [
        ("queue_timeout_ms", 5_000),
        ("engine_timeout_ms", 100_000),
        ("job_timeout_ms", 115_000),
        ("soft_timeout_ms", 114_000),
        ("output_reserve_ms", 1_000),
        ("cleanup_timeout_ms", 5_000),
        ("ingress_timeout_ms", 3_000),
        ("request_timeout_ms", 130_000),
        ("client_timeout_ms", 136_000),
        ("memory_limit_bytes", 1_073_741_824),
    ],
)
def test_platform_policy_exposes_long_operation_ceilings(field, ceiling):
    assert getattr(ToolPlatformPolicy(), field) == ceiling


def test_platform_byte_caps_hold_a_full_batch_of_the_largest_items():
    """PN-LIMITI of release 1.5: what one item may send and get back, and the whole request and response around a batch. The
    response is an exact fit, a full batch of the largest results and the envelope; the request keeps room past its own."""
    policy = ToolPlatformPolicy()
    caps = {name: getattr(policy, name) for name in ("max_parameter_bytes", "max_result_bytes", "max_request_bytes", "max_response_bytes")}
    assert caps == {"max_parameter_bytes": 196_608, "max_result_bytes": 786_432, "max_request_bytes": 1_048_576, "max_response_bytes": 3_211_264}
    assert policy.max_batch_items * policy.max_result_bytes + policy.envelope_reserve_bytes == policy.max_response_bytes
    assert policy.max_batch_items * policy.max_parameter_bytes + policy.envelope_reserve_bytes <= policy.max_request_bytes


def test_platform_ceilings_hold_three_turns():
    """TURNI step 3 of project 67 (specification §16.22): the ceilings hold the Rebalancer's worst case, three turns of three
    runs on one usable CPU, as fixed numbers, the same on every machine. Its runs' window is three limits of 30 s and the
    grace (5 s) between turns: 100 s. Its runs end at most 105 s after they start (the last run's grace); the soft deadline
    keeps the 6 s today's single turn keeps past its worst case (38 s within 44 s) for the child's start-up, the request's
    normalization and the model built before the runs. Every other ceiling follows from the platform's own identities."""
    policy = ToolPlatformPolicy()
    run_limit_ms, grace_ms, turns = 30_000, 5_000, 3
    window_ms = turns * run_limit_ms + (turns - 1) * grace_ms
    assert policy.engine_timeout_ms == window_ms == 100_000
    # The rule step 4 derives its rows from: soft is the window plus today's 14 s past it (44 s − 30 s).
    assert policy.soft_timeout_ms - policy.engine_timeout_ms == 44_000 - 30_000
    assert policy.soft_timeout_ms - (window_ms + grace_ms) >= 44_000 - 38_000, "the margin of today's tightest case"
    assert policy.soft_timeout_ms + policy.output_reserve_ms == policy.job_timeout_ms
    assert policy.ingress_timeout_ms + policy.queue_timeout_ms + policy.job_timeout_ms + policy.cleanup_timeout_ms + policy.response_reserve_ms == policy.request_timeout_ms
    assert policy.client_timeout_ms - policy.request_timeout_ms == 66_000 - 60_000, "today's transport time after the server's deadline"


def test_platform_policy_accepts_exact_envelope_and_deadline_boundaries():
    payload = _boundary_policy()
    policy = ToolPlatformPolicy.model_validate(payload)
    assert policy.model_dump() == payload
    assert policy.max_batch_items * policy.max_parameter_bytes + policy.envelope_reserve_bytes == policy.max_request_bytes
    assert policy.max_batch_items * policy.max_result_bytes + policy.envelope_reserve_bytes == policy.max_response_bytes
    assert policy.engine_timeout_ms <= policy.soft_timeout_ms
    assert policy.soft_timeout_ms + policy.output_reserve_ms == policy.job_timeout_ms
    assert (policy.ingress_timeout_ms + policy.queue_timeout_ms + policy.job_timeout_ms + policy.cleanup_timeout_ms + policy.response_reserve_ms) == policy.request_timeout_ms
    assert policy.client_timeout_ms > policy.request_timeout_ms
    assert policy.workers * policy.memory_limit_bytes <= 9_007_199_254_740_991


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("workers", 9),
        ("max_pending_per_principal", 9),
        ("engine_timeout_ms", 5),
        ("soft_timeout_ms", 5),
        ("output_reserve_ms", 2),
        ("queue_timeout_ms", 6),
        ("job_timeout_ms", 6),
        ("cleanup_timeout_ms", 3),
        ("ingress_timeout_ms", 3),
        ("response_reserve_ms", 3),
        ("request_timeout_ms", 15),
        ("client_timeout_ms", 16),
        ("client_timeout_ms", 15),
        ("max_request_bytes", 47),
        ("max_response_bytes", 79),
        ("max_parameter_bytes", 9),
        ("max_result_bytes", 17),
        ("envelope_reserve_bytes", 17),
        ("memory_limit_bytes", 4_503_599_627_370_496),
    ],
)
def test_platform_policy_rejects_incoherent_capacity_and_deadlines(field, value):
    payload = _boundary_policy()
    payload[field] = value
    with pytest.raises(ValidationError) as caught:
        ToolPlatformPolicy.model_validate(payload)
    assert any(issue["type"] == "value_error" for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("workers", 0),
        ("max_batch_items", 0),
        ("max_batch_items", 5),
        ("max_batches_per_principal", 2),
        ("max_json_depth", 0),
        ("max_json_depth", 65),
        ("engine_timeout_ms", 0),
        ("memory_limit_bytes", 0),
    ],
)
def test_platform_policy_rejects_out_of_range_resource_limits(field, value):
    payload = _boundary_policy()
    payload[field] = value
    with pytest.raises(ValidationError) as caught:
        ToolPlatformPolicy.model_validate(payload)
    assert any(issue["loc"] == (field,) for issue in caught.value.errors(include_input=False))


def test_operation_policy_is_pure_without_deduplication():
    policy = ToolOperationPolicy.model_validate(_operation())
    assert policy.operation == "inspect"
    assert policy.pure is True
    assert policy.deduplication == "none"


def test_operation_policy_preserves_ordinary_defaults_and_generic_limits():
    assert ToolOperationPolicy.model_validate(_operation()).model_dump(mode="json") == {
        "operation": "inspect",
        "deterministic": True,
        "max_parameter_bytes": 131_072,
        "max_result_bytes": 262_144,
        "queue_timeout_ms": 5_000,
        "engine_timeout_ms": 4_000,
        "job_timeout_ms": 5_000,
        "soft_timeout_ms": 4_000,
        "cleanup_timeout_ms": 2_000,
        "request_timeout_ms": 20_000,
        "client_timeout_ms": 25_000,
        "memory_limit_bytes": 1_073_741_824,
        "progress_phases": [],
    }


@pytest.mark.parametrize("soft_timeout", [5, 6])
def test_operation_soft_deadline_must_precede_hard_deadline(soft_timeout):
    with pytest.raises(ValidationError) as caught:
        ToolOperationPolicy(operation="inspect", soft_timeout_ms=soft_timeout, job_timeout_ms=5)
    assert any(issue["type"] == "value_error" for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"engine_timeout_ms": 4_001}, id="engine-after-soft"),
        pytest.param({"cleanup_timeout_ms": 10_000}, id="request-has-no-slack"),
        pytest.param({"request_timeout_ms": 12_000}, id="request-equals-inner-budgets"),
        pytest.param({"client_timeout_ms": 20_000}, id="client-not-after-request"),
    ],
)
def test_operation_policy_rejects_incoherent_generic_deadlines(changes):
    with pytest.raises(ValidationError) as caught:
        ToolOperationPolicy(operation="inspect", **changes)
    assert any(issue["type"] == "value_error" for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    "field",
    [
        "max_parameter_bytes",
        "max_result_bytes",
        "queue_timeout_ms",
        "engine_timeout_ms",
        "job_timeout_ms",
        "soft_timeout_ms",
        "cleanup_timeout_ms",
        "request_timeout_ms",
        "client_timeout_ms",
        "memory_limit_bytes",
    ],
)
def test_operation_policy_rejects_nonpositive_generic_limits(field):
    with pytest.raises(ValidationError) as caught:
        ToolOperationPolicy(
            operation="inspect",
            **{field: 0},
        )
    assert any(issue["loc"] == (field,) for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize("path", ["user/tools/private-dto-probe", "user/tools/private-dto-probe/", "developer/tools_1"])
def test_documentation_accepts_safe_relative_paths_without_rewriting(path):
    assert ToolDocumentation(path=path, version="1.0.0").path == path


@pytest.mark.parametrize(
    "path",
    [
        "",
        "/user/tools",
        "mkdocs/user/tools",
        "../tools",
        "user/../tools",
        "user/./tools",
        "user//tools",
        "https://example.invalid/tools",
        "user/tools?lang=en",
        "user/tools#section",
        "user/%2e%2e/tools",
        "user\\tools",
        "user/é",
    ],
)
def test_documentation_rejects_absolute_escaped_or_ambiguous_paths(path):
    with pytest.raises(ValidationError) as caught:
        ToolDocumentation(path=path, version="1.0.0")
    assert any(issue["loc"] == ("path",) for issue in caught.value.errors(include_input=False))


@pytest.mark.parametrize(
    "version",
    ["0.0.0", "1.2.3", "1.2.3-0", "1.2.3-rc.1", "1.2.3-0A", "1.2.3-alpha-1+build.001", "1.2.3+001"],
)
def test_semver_accepts_valid_prerelease_and_build_identifiers_without_normalizing(version):
    assert TypeAdapter(ToolVersion).validate_python(version) == version


@pytest.mark.parametrize(
    "version",
    [
        "1",
        "1.2",
        "v1.2.3",
        "01.2.3",
        "1.02.3",
        "1.2.03",
        "1.2.3-01",
        "1.2.3-alpha.01",
        "1.2.3-",
        "1.2.3-alpha..1",
        "1.2.3+",
        "1.2.3+build..1",
        "1.2.3-β",
        " 1.2.3",
        "1.2.3 ",
        "1.2.3+" + "a" * 59,
    ],
)
def test_semver_rejects_invalid_grammar_and_oversized_versions(version):
    with pytest.raises(ValidationError):
        TypeAdapter(ToolVersion).validate_python(version)


# ---------------------------------------------------------------------------
# CF-7a (K14): twelve metric and capability fields nobody reads leave the wire, never the process. The executor still
# sets and reads them (the crash log, the pool's memory accounting); `model_dump(mode="json")` is what the routes send.
# ---------------------------------------------------------------------------


def test_removed_tool_metrics_stay_in_the_process_and_leave_the_wire():
    metrics = ToolItemMetrics.model_validate(
        {
            "total_ms": 12,
            "resources": {"memory": {"mode": "process_tree_observed", "limit_bytes": 1_073_741_824, "peak_observed_bytes": 52_428_800}},
            "worker_exit_code": -9,
        }
    )
    assert metrics.worker_exit_code == -9
    assert metrics.resources is not None and metrics.resources.memory.peak_observed_bytes == 52_428_800
    wire = metrics.model_dump(mode="json")
    assert "resources" not in wire and "worker_exit_code" not in wire
    assert wire["total_ms"] == 12


def test_removed_tool_diagnostics_fields_leave_the_wire():
    diagnostics = ToolDiagnosticsResponse.model_validate(_diagnostics())
    assert diagnostics.pool.resources.memory_reserved_bytes == 0
    assert diagnostics.capabilities.memory.observation_interval_ms == 50
    wire = diagnostics.model_dump(mode="json")
    assert "capabilities" not in wire, "an object left with no field is no answer: it leaves with its last field"
    assert "resources" not in wire["pool"]
    assert "pure" not in wire["loaded"][0]["operations"][0]
    assert "deterministic" in wire["loaded"][0]["operations"][0], "the operation's limits stay: CF-7a shows them"


def test_removed_tool_progress_and_operation_fields_leave_the_wire():
    progress = ToolComputeProgress.model_validate({"kind": "progress", "correlation_id": "item-a", "phase": "search", "step": 1, "total": 3, "elapsed_ms": 40})
    assert progress.elapsed_ms == 40
    assert "elapsed_ms" not in progress.model_dump(mode="json")
    policy = ToolOperationPolicy.model_validate(_operation())
    assert (policy.pure, policy.deduplication) == (True, "none")
    # CF-7a: two fixed values say nothing to the reader; the registry still checks them in the process.
    assert not {"pure", "deduplication"} & set(policy.model_dump(mode="json"))


@pytest.mark.parametrize(
    ("model", "factory"),
    [
        pytest.param(ToolDiagnosticsResponse, _diagnostics, id="diagnostics"),
        pytest.param(ToolCatalogResponse, _catalog, id="catalog"),
        pytest.param(ToolComputeProgress, lambda: {"kind": "progress", "correlation_id": "item-a", "phase": "search", "step": 1, "total": 3, "elapsed_ms": 40}, id="progress"),
    ],
)
def test_response_models_read_back_their_own_wire(model, factory):
    # Train 3 red of CF-7a: a field off the wire but still required broke every client that validates the answer.
    wire = model.model_validate(factory()).model_dump(mode="json")
    assert model.model_validate(wire).model_dump(mode="json") == wire


@pytest.mark.parametrize(
    ("model", "removed"),
    [
        (ToolItemMetrics, {"resources", "worker_exit_code"}),
        (ToolComputeProgress, {"elapsed_ms"}),
        (ToolOperationPolicy, {"pure", "deduplication"}),
        (ToolDiagnosticsResponse, {"capabilities"}),
    ],
)
def test_removed_tool_fields_are_absent_from_the_published_schema(model, removed):
    properties = set(model.model_json_schema(mode="serialization")["properties"])
    assert not removed & properties


# ---------------------------------------------------------------------------
# The lines of a stream that may pause, and its answers (lot PN-P2 of release 1.5)
# ---------------------------------------------------------------------------


def _stream_lines() -> dict[str, tuple[type, dict]]:
    return {
        "progress": (ToolComputeProgress, {"kind": "progress", "correlation_id": "item-a", "phase": "search", "step": 1, "total": 3}),
        "round": (ToolComputeRound, {"kind": "round", "result": _success(), "answer_within_ms": 120_000}),
        "waiting": (ToolComputeWaiting, {"kind": "waiting"}),
        "closed": (ToolComputeClosed, {"kind": "closed", "correlation_id": "item-a", "reason": "accepted"}),
        "result": (ToolComputeStreamResult, {"kind": "result", "response": _response()}),
    }


@pytest.mark.parametrize("kind", ["progress", "round", "waiting", "closed", "result"])
def test_every_stream_line_is_read_by_its_kind_and_reads_back_its_wire(kind):
    adapter = TypeAdapter(ToolComputeStreamLine)
    model, payload = _stream_lines()[kind]
    line = adapter.validate_python(payload)
    assert type(line) is model
    wire = adapter.dump_python(line, mode="json")
    assert wire["kind"] == kind
    # The counts of a response are computed: they are written on the wire, and refused on the way in.
    read_back = {**payload, "kind": kind} if kind == "result" else wire
    assert adapter.dump_python(adapter.validate_python(read_back), mode="json") == wire
    with pytest.raises(ValidationError):
        adapter.validate_python({**payload, "private_extra": True})


def test_a_stream_line_of_no_known_kind_is_refused():
    adapter = TypeAdapter(ToolComputeStreamLine)
    for payload in ({}, {"kind": "paused"}, {"correlation_id": "item-a", "reason": "accepted"}):
        with pytest.raises(ValidationError):
            adapter.validate_python(payload)


def test_a_round_carries_a_success_and_a_closing_one_of_seven_reasons():
    """A round is a result to show, never a failure; the page has a text for each reason, so the set is closed."""
    with pytest.raises(ValidationError):
        ToolComputeRound.model_validate({"kind": "round", "result": _failure("item-a"), "answer_within_ms": 120_000})
    for answer_within_ms in (0, "120000", None):
        with pytest.raises(ValidationError):
            ToolComputeRound.model_validate({"kind": "round", "result": _success(), "answer_within_ms": answer_within_ms})
    assert get_args(ToolClosedReason) == ("accepted", "unanswered", "yielded", "replaced", "memory", "failed", "server_stopping")
    with pytest.raises(ValidationError):
        ToolComputeClosed.model_validate({"kind": "closed", "correlation_id": "item-a", "reason": "cancelled"})


def test_a_round_is_answered_with_one_of_two_words():
    for answer in ("continue", "enough"):
        assert ToolRoundAnswerRequest.model_validate({"answer": answer}).answer == answer
        response = ToolRoundAnswerResponse(execution_id="execution-a", answer=answer)
        assert response.model_dump(mode="json") == {"execution_id": "execution-a", "answer": answer}
    for refused in ({}, {"answer": "stop"}, {"answer": None}, {"answer": True}, {"answer": "enough", "seconds": 30}):
        with pytest.raises(ValidationError):
            ToolRoundAnswerRequest.model_validate(refused)


def test_the_pause_s_policy_stays_in_the_process():
    """The time to answer, the memory share, which operation can pause and how many are paused: read in the process, never on
    the wire (the page reads the time from the round's line), and absent from the published schemas."""
    platform = ToolPlatformPolicy()
    assert (platform.round_answer_timeout_ms, platform.round_memory_percent) == (120_000, 80)
    operation = ToolOperationPolicy(operation="inspect", resumable=True)
    assert (operation.resumable, ToolOperationPolicy(operation="inspect").resumable) == (True, False)
    pool = ToolPoolSnapshot.model_validate({**_diagnostics()["pool"], "active": 2, "paused": 1})
    assert pool.paused == 1
    for value, private in ((platform, {"round_answer_timeout_ms", "round_memory_percent"}), (operation, {"resumable"}), (pool, {"paused"})):
        assert private <= set(type(value).model_fields)
        assert not private & set(value.model_dump(mode="json")), type(value).__name__
        assert not private & set(type(value).model_json_schema(mode="serialization")["properties"]), type(value).__name__
    for refused in (0, 101, 80.0):
        with pytest.raises(ValidationError):
            ToolPlatformPolicy(round_memory_percent=refused)
