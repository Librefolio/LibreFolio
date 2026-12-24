"""Private Tool registry/catalog tests, without workers or application startup.

Every registry subclass, discovery directory and imported fixture namespace is
owned by one test. Normal application imports are never replaced or bypassed.
The temporary exports below only let real discovered fixture files refer to
their own registry; cleanup removes only those test-owned imports and exports.
"""

from __future__ import annotations

import json
import sys
import time
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from textwrap import dedent
from types import SimpleNamespace
from typing import Annotated, Literal, Self, TypedDict
from uuid import uuid4

import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError, computed_field
from pydantic.dataclasses import dataclass as pydantic_dataclass

from backend.app.config import is_test_mode
from backend.app.schemas.pac_allocator.preview import PAC_TOOL_INPUT_ADAPTER, REBALANCER_TOOL_INPUT_ADAPTER
from backend.app.schemas.tools import ToolComputeItem, ToolDiscoveryFailure, ToolDocumentation, ToolOperationPolicy, ToolPlatformPolicy, ToolUIDescriptor
from backend.app.services.pac_allocator.progress import PLANNER_PHASES
from backend.app.services.pac_allocator.seed_runs import RUN_COUNT, RUN_GRACE_SECONDS
from backend.app.services.platform.provider_registry import AbstractPluginRegistry, register_plugin
from backend.app.services.tool_plugins.pac_allocator import plugin as pac_plugin
from backend.app.services.tool_plugins.pac_allocator.plugin import PacAllocatorTool
from backend.app.services.tools import registry as registry_module
from backend.app.services.tools.base import ToolDefinitionError, ToolExecutionContext, ToolPlugin, ToolService
from backend.app.services.tools.catalog import effective_catalog_entries, effective_descriptor, effective_operation, get_tool_catalog, operations_for
from backend.app.services.tools.executor import ToolExecutor
from backend.app.services.tools.registry import ToolDefinition, ToolPluginRegistry, ToolRegistrySnapshot, build_tool_definition
from backend.app.services.tools.schema_export import TOOL_MANIFEST_KEY, build_tool_contracts_document
from backend.app.services.tools.wire import MAX_SAFE_JSON_INTEGER, encode_json
from backend.test_scripts.test_schemas.test_pac_planner_schemas import _pac_request
from backend.test_scripts.test_services import _reb_small_requests as reb


class _StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class _Text(_StrictModel):
    text: str


class _InspectInput(_StrictModel):
    operation: Literal["inspect"]
    payload: _Text
    label: str | None = None


class _RepeatInput(_StrictModel):
    operation: Literal["repeat"]
    text: str


class _ReadyOutput(_StrictModel):
    status: Literal["ready"]
    payload: _Text


class _UnavailableOutput(_StrictModel):
    status: Literal["unavailable"]
    reason: Literal["private_input"]


class _LooseText(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore")

    text: str


class _LooseInput(BaseModel):
    model_config = ConfigDict(strict=True, extra="allow")

    operation: Literal["inspect"]
    payload: _Text


class _NestedLooseInput(_StrictModel):
    operation: Literal["inspect"]
    payload: _LooseText


class _NestedLooseOutput(_StrictModel):
    status: Literal["ready"]
    payload: _LooseText


class _TypedPayload(TypedDict):
    text: str


class _NestedTypedDictInput(_StrictModel):
    operation: Literal["inspect"]
    payload: _TypedPayload


@pydantic_dataclass(config=ConfigDict(strict=True, extra="forbid"))
class _DataclassPayload:
    text: str


class _NestedDataclassOutput(_StrictModel):
    status: Literal["ready"]
    payload: _DataclassPayload


class _ComputedOutput(_StrictModel):
    status: Literal["ready"]
    payload: _Text

    @computed_field
    @property
    def summary(self) -> str:
        return f"{self.status}:{self.payload.text}"


class _SerializationAliasOutput(_StrictModel):
    status: Literal["ready"]
    payload: _Text = Field(serialization_alias="wire_payload")


class _ValidationAliasOutput(_StrictModel):
    status: Literal["ready"]
    payload: _Text = Field(validation_alias="wire_payload")


class _RoundTripAliasOutput(_StrictModel):
    status: Literal["ready"]
    payload: _Text = Field(validation_alias="wire_payload", serialization_alias="wire_payload")


class _TupleInput(_StrictModel):
    operation: Literal["inspect"]
    values: tuple[int, str]


class _SetOutput(_StrictModel):
    status: Literal["ready"]
    values: set[str]


class _IntegerBoundsInput(_StrictModel):
    operation: Literal["inspect"]
    unbounded: int
    minimum_only: Annotated[int, Field(ge=-17)]
    maximum_only: Annotated[int, Field(le=23)]
    narrower: Annotated[int, Field(ge=-17, le=23)]


class _NoOperationInput(_StrictModel):
    payload: _Text


class _DefaultOperationInput(_StrictModel):
    operation: Literal["inspect"] = "inspect"
    payload: _Text


class _StringOperationInput(_StrictModel):
    operation: str
    payload: _Text


class _NumericOperationInput(_StrictModel):
    operation: Literal[1]
    payload: _Text


class _RecursiveInput(_StrictModel):
    operation: Literal["inspect"]
    child: Self | None = None


def _private_service(code: object = "private_probe", **attributes) -> ToolService:
    values = {
        "tool_code": code,
        "name": "Private registry probe",
        "description": "A private typed fixture for Tool publication tests.",
        "category": "testing",
        "icon_key": "code",
        "ui": ToolUIDescriptor(
            kind="custom",
            component_key="private-registry-probe",
            version="1.0.0",
        ),
        "documentation": ToolDocumentation(
            path="user/tools/private-registry-probe/",
            version="1.0.0",
        ),
        "operations": (ToolOperationPolicy(operation="inspect"),),
        "input_type": _InspectInput,
        "output_type": _ReadyOutput,
    }
    values.update(attributes)
    return ToolService(**values)


def _long_operation_policy(operation: str = "inspect", *, deterministic: bool = True) -> ToolOperationPolicy:
    return ToolOperationPolicy(
        operation=operation,
        deterministic=deterministic,
        max_parameter_bytes=262_144,
        max_result_bytes=1_048_576,
        queue_timeout_ms=10_000,
        # Above every platform ceiling (three turns of the Rebalancer, TURNI step 3), so the platform lowers each one.
        engine_timeout_ms=120_000,
        job_timeout_ms=130_000,
        soft_timeout_ms=125_000,
        cleanup_timeout_ms=7_000,
        request_timeout_ms=150_000,
        client_timeout_ms=160_000,
        memory_limit_bytes=2_147_483_648,
    )


def _bundled_services() -> tuple[ToolService, ToolService]:
    return (
        _private_service(
            "private_bundle_inspect",
            name="Private inspect service",
            ui=ToolUIDescriptor(
                kind="custom",
                component_key="private-bundle-inspect",
                version="1.2.3",
            ),
        ),
        _private_service(
            "private_bundle_repeat",
            name="Private repeat service",
            ui=ToolUIDescriptor(
                kind="custom",
                component_key="private-bundle-repeat",
                version="2.4.0",
            ),
            operations=(ToolOperationPolicy(operation="repeat"),),
            input_type=_RepeatInput,
        ),
    )


class _PrivatePlugin(ToolPlugin):
    """A primitive fixture, never a registered production plugin or PAC oracle."""

    contract_version = "1.0.0"
    implementation_version = "1.0.0"
    services = (_private_service(),)

    def __init__(self):
        raise AssertionError("Catalog and discovery must not construct the private plugin")

    def compute(self, tool_code, parameters, context):
        raise AssertionError("Registry tests must not execute a Tool")

    def probe(self):
        raise AssertionError("Catalog and discovery must not probe a Tool")

    def reset(self):
        raise AssertionError("Catalog and discovery must not reset a Tool")


def _register_through_helper(registry: type[ToolPluginRegistry], plugin_class: type) -> None:
    register_plugin(registry)(plugin_class)


@dataclass(frozen=True)
class _DiscoveryFixture:
    registry: type[ToolPluginRegistry]
    directory: Path
    namespace: str
    registry_symbol: str

    def _imports(self) -> str:
        return f"from {__name__} import {self.registry_symbol} as Registry\nfrom {__name__} import _PrivatePlugin, _private_service, _register_through_helper\nfrom backend.app.services.platform.provider_registry import register_plugin\n"

    def write_module(self, stem: str, body: str) -> str:
        (self.directory / f"{stem}.py").write_text(self._imports() + dedent(body), encoding="utf-8")
        return f"{self.namespace}.{stem}"

    def write_folder(self, name: str, body: str) -> str:
        """A plugin as the first-party families lay one out: ``<name>/__init__.py`` (a docstring) and ``<name>/plugin.py``."""
        folder = self.directory / name
        folder.mkdir()
        (folder / "__init__.py").write_text('"""Private Tool fixture: the code is in plugin.py."""\n', encoding="utf-8")
        (folder / "plugin.py").write_text(self._imports() + dedent(body), encoding="utf-8")
        return f"{self.namespace}.{name}.plugin"


@pytest.fixture
def discovery_factory(tmp_path, monkeypatch):
    owned_namespaces: set[str] = set()

    def make() -> _DiscoveryFixture:
        suffix = uuid4().hex
        namespace = f"_private_tool_registry_{suffix}"
        directory = tmp_path / namespace
        directory.mkdir()

        class PrivateRegistry(ToolPluginRegistry):
            @classmethod
            def _get_plugin_directory(cls) -> Path:
                return directory

            @classmethod
            def _get_module_namespace(cls) -> str:
                return namespace

        registry_symbol = f"_fixture_registry_{suffix}"
        # These are exports of this test module, not fake application modules.
        monkeypatch.setitem(globals(), registry_symbol, PrivateRegistry)
        owned_namespaces.add(namespace)
        return _DiscoveryFixture(PrivateRegistry, directory, namespace, registry_symbol)

    try:
        yield make
    finally:
        for module_name in tuple(sys.modules):
            if any(module_name.startswith(namespace + ".") for namespace in owned_namespaces):
                sys.modules.pop(module_name, None)


@pytest.fixture
def plugin_factory():
    service_fields = set(ToolService.__dataclass_fields__)

    def make(
        code: object = "private_probe",
        *,
        services: object | None = None,
        **attributes,
    ) -> type[_PrivatePlugin]:
        service_attributes = {name: value for name, value in attributes.items() if name in service_fields}
        plugin_attributes = {name: value for name, value in attributes.items() if name not in service_fields}
        plugin_attributes["services"] = services if services is not None else (_private_service(code, **service_attributes),)
        return type(
            "PrivateClaimant",
            (_PrivatePlugin,),
            {"__module__": __name__, **plugin_attributes},
        )

    return make


def _only_service(plugin: type[ToolPlugin]) -> ToolService:
    assert len(plugin.services) == 1
    (service,) = plugin.services
    assert isinstance(service, ToolService)
    return service


def _only_code(plugin: type[ToolPlugin]) -> str:
    code = _only_service(plugin).tool_code
    assert isinstance(code, str)
    return code


def _build(plugin: type[ToolPlugin]):
    return build_tool_definition(plugin, _only_service(plugin))


def _publish(discovery, *plugins):
    for plugin in plugins:
        register_plugin(discovery.registry)(plugin)
    return discovery.registry.get_snapshot()


def test_real_registry_subclass_and_decorator_publish_typed_models(discovery_factory, plugin_factory):
    discovery = discovery_factory()
    plugin = plugin_factory()
    service = _only_service(plugin)
    assert issubclass(discovery.registry, AbstractPluginRegistry)
    assert register_plugin(discovery.registry)(plugin) is plugin

    snapshot = discovery.registry.get_snapshot()
    definition = snapshot.definitions[service.tool_code]
    assert discovery.registry.get_plugin(service.tool_code) is plugin
    assert discovery.registry.get_definition(service.tool_code) is definition
    assert definition.plugin_class is plugin
    assert definition.service is service
    assert not snapshot.failures
    assert definition.descriptor.ui == service.ui
    assert definition.descriptor.documentation == service.documentation
    assert {policy.operation for policy in definition.descriptor.operations} == {"inspect"}

    parameters = definition.input_adapter.validate_python({"operation": "inspect", "payload": {"text": " e\u0301 🚀 "}})
    result = definition.output_adapter.validate_python({"status": "ready", "payload": {"text": " e\u0301 🚀 "}})
    assert isinstance(parameters, _InspectInput)
    assert isinstance(result, _ReadyOutput)
    assert parameters.payload.text == result.payload.text == " e\u0301 🚀 "


def test_one_plugin_publishes_two_complete_services_with_shared_backend_versions(
    discovery_factory,
    plugin_factory,
):
    inspect_service, repeat_service = _bundled_services()
    plugin = plugin_factory(
        services=(inspect_service, repeat_service),
        contract_version="3.1.4",
        implementation_version="9.2.6",
    )

    discovery = discovery_factory()
    snapshot = _publish(discovery, plugin)

    assert tuple(snapshot.definitions) == (
        "private_bundle_inspect",
        "private_bundle_repeat",
    )
    assert not snapshot.failures
    inspect_definition = snapshot.definitions[inspect_service.tool_code]
    repeat_definition = snapshot.definitions[repeat_service.tool_code]
    assert inspect_definition.plugin_class is repeat_definition.plugin_class is plugin
    assert inspect_definition.service is inspect_service
    assert repeat_definition.service is repeat_service
    assert {definition.descriptor.contract_version for definition in snapshot.definitions.values()} == {"3.1.4"}
    assert {definition.descriptor.implementation_version for definition in snapshot.definitions.values()} == {"9.2.6"}
    assert inspect_definition.descriptor.ui.model_dump(mode="json") == {
        "kind": "custom",
        "component_key": "private-bundle-inspect",
        "version": "1.2.3",
    }
    assert repeat_definition.descriptor.ui.model_dump(mode="json") == {
        "kind": "custom",
        "component_key": "private-bundle-repeat",
        "version": "2.4.0",
    }
    assert {policy.operation for policy in inspect_definition.descriptor.operations} == {"inspect"}
    assert {policy.operation for policy in repeat_definition.descriptor.operations} == {"repeat"}
    assert inspect_definition.descriptor.schema_fingerprint != repeat_definition.descriptor.schema_fingerprint


def test_schema_export_uses_manifest_v2_and_service_ui_semver(
    discovery_factory,
    plugin_factory,
):
    services = _bundled_services()
    plugin = plugin_factory(
        services=services,
        contract_version="3.1.4",
        implementation_version="9.2.6",
    )
    document = build_tool_contracts_document(_publish(discovery_factory(), plugin))

    assert document["info"]["version"] == "2"
    manifest = document[TOOL_MANIFEST_KEY]
    assert manifest["manifestVersion"] == 2
    exported = {item["toolCode"]: item for item in manifest["tools"]}
    assert set(exported) == {service.tool_code for service in services}
    assert exported["private_bundle_inspect"]["uiVersion"] == "1.2.3"
    assert exported["private_bundle_repeat"]["uiVersion"] == "2.4.0"
    for item in exported.values():
        assert set(item) == {
            "toolCode",
            "contractVersion",
            "schemaFingerprint",
            "componentKey",
            "uiVersion",
            "input",
            "output",
            "operations",
        }
        assert "uiContractVersion" not in item
    serialized = json.dumps(document)
    assert "ui_contract_version" not in serialized
    assert "uiContractVersion" not in serialized


@pytest.mark.parametrize("direction", ["input", "output"])
@pytest.mark.parametrize(
    ("payload", "error_type"),
    [({"text": "private", "unexpected": True}, "extra_forbidden"), ({"text": 1}, "string_type")],
)
def test_published_adapters_enforce_real_nested_models(direction, payload, error_type, discovery_factory, plugin_factory):
    plugin = plugin_factory()
    definition = _publish(discovery_factory(), plugin).definitions[_only_code(plugin)]
    adapter = definition.input_adapter if direction == "input" else definition.output_adapter
    envelope = {"operation": "inspect"} if direction == "input" else {"status": "ready"}

    with pytest.raises(ValidationError) as caught:
        adapter.validate_python({**envelope, "payload": deepcopy(payload)})

    assert any(issue["type"] == error_type and issue["loc"][0] == "payload" for issue in caught.value.errors(include_input=False))


def test_subclasses_do_not_share_claims_or_published_definitions(discovery_factory, plugin_factory):
    first = discovery_factory()
    second = discovery_factory()
    first_plugin = plugin_factory("private_shared_code")
    second_plugin = plugin_factory("private_shared_code")

    first_snapshot = _publish(first, first_plugin)
    second_snapshot = _publish(second, second_plugin)

    assert first_snapshot.definitions["private_shared_code"].plugin_class is first_plugin
    assert second_snapshot.definitions["private_shared_code"].plugin_class is second_plugin
    assert first_snapshot is not second_snapshot
    assert not first_snapshot.failures
    assert not second_snapshot.failures


def test_same_class_object_registration_is_idempotent_before_and_after_publication(discovery_factory, plugin_factory):
    discovery = discovery_factory()
    plugin = plugin_factory()
    code = _only_code(plugin)
    register_plugin(discovery.registry)(plugin)
    register_plugin(discovery.registry)(plugin)
    snapshot = discovery.registry.get_snapshot()

    register_plugin(discovery.registry)(plugin)

    assert discovery.registry.get_snapshot() is snapshot
    assert set(snapshot.definitions) == {code}
    assert snapshot.definitions[code].plugin_class is plugin
    assert not snapshot.failures


def test_distinct_classes_with_identical_names_are_still_duplicate_claimants(discovery_factory, plugin_factory):
    first = plugin_factory("private_duplicate")
    second = plugin_factory("private_duplicate")
    assert first is not second
    assert (first.__module__, first.__qualname__) == (second.__module__, second.__qualname__)

    snapshot = _publish(discovery_factory(), first, second)

    assert "private_duplicate" not in snapshot.definitions
    failures = [failure for failure in snapshot.failures if failure.tool_code == "private_duplicate"]
    assert len(failures) == 2
    assert {failure.reason for failure in failures} == {"duplicate_code"}


def test_duplicate_sibling_service_codes_quarantine_every_claim_deterministically(
    discovery_factory,
    plugin_factory,
):
    duplicate_code = "private_sibling_duplicate"
    plugin = plugin_factory(
        services=(
            _private_service(
                duplicate_code,
                ui=ToolUIDescriptor(
                    kind="custom",
                    component_key="private-sibling-first",
                    version="1.0.0",
                ),
            ),
            _private_service(
                duplicate_code,
                ui=ToolUIDescriptor(
                    kind="custom",
                    component_key="private-sibling-second",
                    version="2.0.0",
                ),
            ),
            _private_service("private_sibling_healthy"),
        )
    )

    discovery = discovery_factory()
    snapshot = _publish(discovery, plugin)

    assert set(snapshot.definitions) == {"private_sibling_healthy"}
    assert [(failure.tool_code, failure.reason, failure.filename) for failure in snapshot.failures] == [
        (
            duplicate_code,
            "duplicate_code",
            "test_tools_registry.py",
        ),
        (
            duplicate_code,
            "duplicate_code",
            "test_tools_registry.py",
        ),
    ]
    catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)
    assert catalog.catalog_version == "2"
    assert {item.tool_code for item in catalog.items} == {"private_sibling_healthy"}
    assert [(item.tool_code, item.reason) for item in catalog.unavailable] == [(duplicate_code, "unavailable")]


@pytest.mark.parametrize("reverse", [False, True], ids=["valid-first", "rival-first"])
@pytest.mark.parametrize("rival_kind", ["valid", "invalid-descriptor", "invalid-model", "not-a-plugin"])
def test_all_duplicate_claimants_are_quarantined_regardless_of_import_order(reverse, rival_kind, discovery_factory):
    discovery = discovery_factory()
    valid = """
        @register_plugin(Registry)
        class Claimant(_PrivatePlugin):
            services = (_private_service("private_duplicate"),)
    """
    rivals = {
        "valid": valid,
        "invalid-descriptor": """
            @register_plugin(Registry)
            class Claimant(_PrivatePlugin):
                services = (_private_service("private_duplicate"),)
                contract_version = "not-a-semver"
        """,
        "invalid-model": """
            @register_plugin(Registry)
            class Claimant(_PrivatePlugin):
                services = (_private_service("private_duplicate", input_type=str),)
        """,
        "not-a-plugin": """
            @register_plugin(Registry)
            class Claimant:
                services = (_private_service("private_duplicate"),)
        """,
    }
    first, second = (rivals[rival_kind], valid) if reverse else (valid, rivals[rival_kind])
    discovery.write_module("a_claim", first)
    discovery.write_module("b_claim", second)
    discovery.write_module(
        "z_healthy",
        """
        @register_plugin(Registry)
        class Healthy(_PrivatePlugin):
            services = (_private_service("private_healthy"),)
        """,
    )

    snapshot = discovery.registry.get_snapshot()

    assert set(snapshot.definitions) == {"private_healthy"}
    duplicate_failures = [failure for failure in snapshot.failures if failure.tool_code == "private_duplicate"]
    assert len(duplicate_failures) == 2
    assert {failure.reason for failure in duplicate_failures} == {"duplicate_code"}
    assert {failure.filename for failure in duplicate_failures} == {"a_claim.py", "b_claim.py"}
    catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)
    assert {descriptor.tool_code for descriptor in catalog.items} == {"private_healthy"}
    assert [(item.tool_code, item.reason) for item in catalog.unavailable] == [("private_duplicate", "unavailable")]


@pytest.mark.parametrize(
    ("attribute", "bad_type", "reason"),
    [
        ("input_type", int, "invalid_input_model"),
        ("input_type", dict[str, str], "invalid_input_model"),
        ("output_type", str, "invalid_output_model"),
        ("output_type", list[_ReadyOutput], "invalid_schema"),
        ("input_type", _LooseInput, "invalid_input_model"),
        ("input_type", _NestedLooseInput, "invalid_input_model"),
        ("output_type", _NestedLooseOutput, "invalid_output_model"),
    ],
)
def test_invalid_or_open_models_quarantine_only_their_tool(attribute, bad_type, reason, discovery_factory, plugin_factory):
    broken = plugin_factory("private_invalid_model", **{attribute: bad_type})
    healthy = plugin_factory("private_healthy")
    snapshot = _publish(discovery_factory(), broken, healthy)

    assert set(snapshot.definitions) == {_only_code(healthy)}
    failures = [failure for failure in snapshot.failures if failure.tool_code == _only_code(broken)]
    assert {failure.reason for failure in failures} == {reason}


@pytest.mark.parametrize(
    ("broken_attributes", "reason"),
    [
        pytest.param({"ui": None}, "invalid_descriptor", id="descriptor"),
        pytest.param(
            {"input_type": _LooseInput},
            "invalid_input_model",
            id="schema",
        ),
    ],
)
def test_malformed_service_quarantines_only_that_sibling(
    broken_attributes,
    reason,
    discovery_factory,
    plugin_factory,
):
    healthy = _private_service("private_bundled_healthy")
    broken = _private_service(
        "private_bundled_broken",
        **broken_attributes,
    )
    plugin = plugin_factory(services=(healthy, broken))

    snapshot = _publish(discovery_factory(), plugin)

    assert set(snapshot.definitions) == {healthy.tool_code}
    assert snapshot.definitions[healthy.tool_code].plugin_class is plugin
    assert snapshot.definitions[healthy.tool_code].service is healthy
    assert [(failure.tool_code, failure.reason) for failure in snapshot.failures] == [(broken.tool_code, reason)]


@pytest.mark.parametrize(
    ("attribute", "bad_type", "reason"),
    [
        pytest.param("input_type", _NestedTypedDictInput, "invalid_input_model", id="nested-typed-dict"),
        pytest.param("output_type", _NestedDataclassOutput, "invalid_output_model", id="nested-pydantic-dataclass"),
    ],
)
def test_nested_non_model_shapes_quarantine_only_their_claim(attribute, bad_type, reason, discovery_factory, plugin_factory):
    broken = plugin_factory("private_nested_shape", **{attribute: bad_type})
    healthy = plugin_factory("private_healthy")

    snapshot = _publish(discovery_factory(), broken, healthy)

    assert set(snapshot.definitions) == {_only_code(healthy)}
    assert [(failure.tool_code, failure.reason) for failure in snapshot.failures] == [(_only_code(broken), reason)]


@pytest.mark.parametrize(
    ("output_type", "code"),
    [
        pytest.param(_ComputedOutput, "private_computed_output", id="computed-field"),
        pytest.param(_SerializationAliasOutput, "private_serialization_alias", id="serialization-only-alias"),
        pytest.param(_ValidationAliasOutput, "private_validation_alias", id="validation-only-alias"),
    ],
)
def test_non_roundtrippable_outputs_are_quarantined_without_hiding_healthy_tools(output_type, code, discovery_factory, plugin_factory):
    broken = plugin_factory(code, output_type=output_type)
    healthy = plugin_factory("private_healthy")

    snapshot = _publish(discovery_factory(), broken, healthy)

    assert set(snapshot.definitions) == {_only_code(healthy)}
    assert [(failure.tool_code, failure.reason) for failure in snapshot.failures] == [(_only_code(broken), "invalid_output_model")]


def test_matching_validation_and_serialization_alias_is_published_only_when_wire_roundtrip_succeeds(plugin_factory):
    definition = _build(plugin_factory("private_roundtrip_alias", output_type=_RoundTripAliasOutput))
    value = _RoundTripAliasOutput.model_validate({"status": "ready", "wire_payload": {"text": "private"}})

    wire_value = definition.output_adapter.dump_python(value, mode="json", by_alias=True, warnings="error")
    payload = encode_json(wire_value)
    validated = definition.output_adapter.validate_json(payload, strict=True)

    assert wire_value == {
        "status": "ready",
        "wire_payload": {"text": "private"},
    }
    assert validated == value
    assert "wire_payload" in definition.descriptor.output_schema["properties"]
    assert "payload" not in definition.descriptor.output_schema["properties"]


def test_frontend_unsupported_tuple_and_set_schemas_are_quarantined_individually(discovery_factory, plugin_factory):
    tuple_claim = plugin_factory("private_tuple_schema", input_type=_TupleInput)
    set_claim = plugin_factory("private_set_schema", output_type=_SetOutput)
    healthy = plugin_factory("private_healthy")

    snapshot = _publish(discovery_factory(), tuple_claim, set_claim, healthy)

    assert set(snapshot.definitions) == {_only_code(healthy)}
    assert len(snapshot.failures) == 2
    assert {(failure.tool_code, failure.reason) for failure in snapshot.failures} == {
        (_only_code(tuple_claim), "invalid_schema"),
        (_only_code(set_claim), "invalid_schema"),
    }


def test_published_integer_schema_injects_safe_bounds_without_widening_stricter_fields(plugin_factory):
    definition = _build(plugin_factory("private_integer_bounds", input_type=_IntegerBoundsInput))
    properties = definition.descriptor.input_schema["properties"]

    assert {name: (properties[name]["minimum"], properties[name]["maximum"]) for name in ("unbounded", "minimum_only", "maximum_only", "narrower")} == {
        "unbounded": (-MAX_SAFE_JSON_INTEGER, MAX_SAFE_JSON_INTEGER),
        "minimum_only": (-17, MAX_SAFE_JSON_INTEGER),
        "maximum_only": (-MAX_SAFE_JSON_INTEGER, 23),
        "narrower": (-17, 23),
    }


@pytest.mark.parametrize("input_type", [_NoOperationInput, _DefaultOperationInput, _StringOperationInput, _NumericOperationInput])
def test_input_operations_are_required_literal_strings_without_defaults(input_type, plugin_factory):
    plugin = plugin_factory(input_type=input_type)
    with pytest.raises(ToolDefinitionError) as caught:
        _build(plugin)
    assert caught.value.reason == "invalid_operation_policy"


@pytest.mark.parametrize("declared", [(), ("repeat",), ("inspect", "repeat"), ("inspect", "inspect")])
def test_policy_operations_must_match_input_without_duplicates(declared, discovery_factory, plugin_factory):
    plugin = plugin_factory("private_mismatched_policy", operations=tuple(ToolOperationPolicy(operation=name) for name in declared))
    healthy = plugin_factory("private_healthy")
    snapshot = _publish(discovery_factory(), plugin, healthy)

    assert set(snapshot.definitions) == {_only_code(healthy)}
    failures = [failure for failure in snapshot.failures if failure.tool_code == _only_code(plugin)]
    assert failures
    assert all(failure.reason in {"invalid_operation_policy", "invalid_descriptor"} for failure in failures)


def test_input_and_output_discriminated_unions_publish_real_branch_adapters(discovery_factory, plugin_factory):
    input_type = Annotated[_InspectInput | _RepeatInput, Field(discriminator="operation")]
    output_type = Annotated[_ReadyOutput | _UnavailableOutput, Field(discriminator="status")]
    plugin = plugin_factory(
        "private_union",
        input_type=input_type,
        output_type=output_type,
        operations=(ToolOperationPolicy(operation="inspect"), ToolOperationPolicy(operation="repeat")),
    )
    definition = _publish(discovery_factory(), plugin).definitions[_only_code(plugin)]

    assert {policy.operation for policy in definition.descriptor.operations} == {"inspect", "repeat"}
    inspect_input = definition.input_adapter.validate_python({"operation": "inspect", "payload": {"text": "private"}})
    repeat_input = definition.input_adapter.validate_python({"operation": "repeat", "text": "private"})
    ready_output = definition.output_adapter.validate_python({"status": "ready", "payload": {"text": "private"}})
    unavailable_output = definition.output_adapter.validate_python({"status": "unavailable", "reason": "private_input"})
    assert isinstance(inspect_input, _InspectInput)
    assert isinstance(repeat_input, _RepeatInput)
    assert isinstance(ready_output, _ReadyOutput)
    assert isinstance(unavailable_output, _UnavailableOutput)
    with pytest.raises(ValidationError):
        definition.input_adapter.validate_python({"text": "private"})
    with pytest.raises(ValidationError):
        definition.output_adapter.validate_python({"status": "other", "reason": "private_input"})


@pytest.mark.parametrize("direction", ["input", "output"])
def test_model_unions_require_an_explicit_discriminator(direction, discovery_factory, plugin_factory):
    attributes = (
        {
            "input_type": _InspectInput | _RepeatInput,
            "operations": (ToolOperationPolicy(operation="inspect"), ToolOperationPolicy(operation="repeat")),
        }
        if direction == "input"
        else {"output_type": _ReadyOutput | _UnavailableOutput}
    )
    plugin = plugin_factory("private_untagged_union", **attributes)
    healthy = plugin_factory("private_healthy")
    snapshot = _publish(discovery_factory(), plugin, healthy)

    assert _only_code(plugin) not in snapshot.definitions
    assert snapshot.definitions[_only_code(healthy)].plugin_class is healthy
    failures = [failure for failure in snapshot.failures if failure.tool_code == _only_code(plugin)]
    assert failures
    assert all(failure.reason in {"invalid_input_model", "invalid_output_model", "invalid_schema"} for failure in failures)


def test_local_recursive_model_references_are_supported(plugin_factory):
    definition = _build(plugin_factory(input_type=_RecursiveInput))
    parameters = definition.input_adapter.validate_python({"operation": "inspect", "child": {"operation": "inspect", "child": None}})
    assert isinstance(parameters, _RecursiveInput)
    assert isinstance(parameters.child, _RecursiveInput)
    assert parameters.child.operation == "inspect"
    assert parameters.child.child is None


@pytest.mark.parametrize(
    "schema_extra",
    [
        {"$ref": "#/$defs/private_missing"},
        {"$ref": "https://example.invalid/private.json"},
        {"$id": "https://example.invalid/private.json"},
        {"$dynamicRef": "#"},
        {"$recursiveRef": "#"},
        {"discriminator": {"propertyName": "operation", "mapping": {"inspect": "#/$defs/private_missing"}}},
        {"discriminator": {"propertyName": "operation", "mapping": {"inspect": "https://example.invalid/private.json"}}},
    ],
)
def test_unresolved_or_remote_schema_references_quarantine_real_models(schema_extra, discovery_factory, plugin_factory):
    class InvalidReferenceInput(_InspectInput):
        # A real model with deliberately invalid export metadata, not a hand-written root schema.
        model_config = ConfigDict(strict=True, extra="forbid", json_schema_extra=deepcopy(schema_extra))

    broken = plugin_factory("private_invalid_reference", input_type=InvalidReferenceInput)
    healthy = plugin_factory("private_healthy")
    snapshot = _publish(discovery_factory(), broken, healthy)

    assert set(snapshot.definitions) == {_only_code(healthy)}
    failures = [failure for failure in snapshot.failures if failure.tool_code == _only_code(broken)]
    assert {failure.reason for failure in failures} == {"invalid_schema"}


def test_unresolved_python_annotations_cannot_publish_a_tool(discovery_factory, plugin_factory):
    class UnresolvedInput(_StrictModel):
        operation: Literal["inspect"]
        payload: "NeverDefinedPrivateModel"  # noqa: F821, UP037 - unresolved on purpose

    broken = plugin_factory("private_unresolved", input_type=UnresolvedInput)
    healthy = plugin_factory("private_healthy")
    snapshot = _publish(discovery_factory(), broken, healthy)

    assert _only_code(broken) not in snapshot.definitions
    assert snapshot.definitions[_only_code(healthy)].plugin_class is healthy
    failures = [failure for failure in snapshot.failures if failure.tool_code == _only_code(broken)]
    assert failures
    assert all(failure.reason in {"invalid_input_model", "invalid_schema"} for failure in failures)


@pytest.mark.parametrize("code", [None, "", "Private_probe", "private-probe", " private_probe", "private_probe "])
def test_invalid_code_claimants_cannot_become_canonical_aliases(code, discovery_factory, plugin_factory):
    healthy = plugin_factory("private_healthy")
    broken = plugin_factory(code)
    snapshot = _publish(discovery_factory(), broken, healthy)

    assert set(snapshot.definitions) == {_only_code(healthy)}
    assert {(failure.tool_code, failure.reason) for failure in snapshot.failures} == {(None, "invalid_code")}


@pytest.mark.parametrize(
    "kind",
    [
        "not-a-class",
        "not-a-plugin",
        "abstract",
        "missing-services",
        "empty-services",
        "oversized-services",
        "non-tuple-services",
        "required-constructor",
        "async-compute",
        "invalid-metadata",
    ],
)
def test_invalid_plugins_and_constructor_signatures_are_quarantined(kind, discovery_factory, plugin_factory):
    class AbstractClaim(ToolPlugin):
        contract_version = "1.0.0"
        implementation_version = "1.0.0"
        services = (_private_service("private_invalid"),)

    class MissingServices(ToolPlugin):
        contract_version = "1.0.0"
        implementation_version = "1.0.0"

        def compute(self, tool_code, parameters, context):
            raise AssertionError("A structurally invalid plugin must not execute")

    def required_constructor(self, required_argument):
        raise AssertionError("A required constructor must be inspected, not invoked")

    async def async_compute(self, tool_code, parameters, context):
        raise AssertionError("Async Tool definitions must not be invoked")

    claims = {
        "not-a-class": object(),
        "not-a-plugin": type(
            "PrivateUnrelatedClass",
            (),
            {"services": (_private_service("private_invalid"),)},
        ),
        "abstract": AbstractClaim,
        "missing-services": MissingServices,
        "empty-services": plugin_factory(services=()),
        "oversized-services": plugin_factory(services=tuple(_private_service(f"private_invalid_{index}") for index in range(17))),
        "non-tuple-services": plugin_factory(services=[_private_service("private_invalid")]),
        "required-constructor": plugin_factory("private_invalid", __init__=required_constructor),
        "async-compute": plugin_factory("private_invalid", compute=async_compute),
        "invalid-metadata": plugin_factory("private_invalid", ui=None),
    }
    discovery = discovery_factory()
    healthy = plugin_factory("private_healthy")
    snapshot = _publish(discovery, claims[kind], healthy)

    assert set(snapshot.definitions) == {_only_code(healthy)}
    expected_reason = "invalid_descriptor" if kind == "invalid-metadata" else "invalid_plugin"
    assert {failure.reason for failure in snapshot.failures} == {expected_reason}


@pytest.mark.parametrize("lookup", ["PRIVATE_PROBE", " private_probe", "private_probe ", "private-probe", "private"])
def test_lookups_match_codes_exactly(lookup, discovery_factory, plugin_factory):
    discovery = discovery_factory()
    plugin = plugin_factory("private_probe")
    code = _only_code(plugin)
    _publish(discovery, plugin)

    assert discovery.registry.get_definition(code).plugin_class is plugin
    assert discovery.registry.get_plugin(code) is plugin
    assert discovery.registry.get_definition(lookup) is None
    assert discovery.registry.get_plugin(lookup) is None


@pytest.mark.parametrize("through_helper", [False, True], ids=["decorator", "helper"])
@pytest.mark.parametrize("spoof_module", [False, True], ids=["original-module", "spoofed-module"])
def test_registration_is_rolled_back_when_its_import_caller_fails(through_helper, spoof_module, discovery_factory):
    discovery = discovery_factory()
    registration = "_register_through_helper(Registry, Broken)" if through_helper else "register_plugin(Registry)(Broken)"
    body = 'class Broken(_PrivatePlugin):\n    services = (_private_service("private_broken"),)\n' + ('    __module__ = "backend.app.services.tools.base"\n' if spoof_module else "") + registration + '\nraise RuntimeError("PRIVATE_IMPORT_INPUT_SENTINEL")\n'
    failed_module = discovery.write_module("a_broken", body)
    discovery.write_module(
        "z_healthy",
        """
        @register_plugin(Registry)
        class Healthy(_PrivatePlugin):
            services = (_private_service("private_healthy"),)
        """,
    )

    snapshot = discovery.registry.get_snapshot()

    assert failed_module not in sys.modules
    assert set(snapshot.definitions) == {"private_healthy"}
    assert discovery.registry.get_definition("private_broken") is None
    failures = [failure for failure in snapshot.failures if failure.tool_code == "private_broken"]
    assert {(failure.filename, failure.reason) for failure in failures} == {("a_broken.py", "import_failed")}
    public_failures = [failure.model_dump(mode="json") for failure in snapshot.failures]
    public_json = json.dumps(public_failures)
    assert "PRIVATE_IMPORT_INPUT_SENTINEL" not in public_json
    assert str(discovery.directory) not in public_json
    assert "Traceback" not in public_json
    assert all(set(failure) == {"tool_code", "filename", "reason"} for failure in public_failures)
    catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)
    assert {descriptor.tool_code for descriptor in catalog.items} == {"private_healthy"}
    assert ("private_broken", "unavailable") in {(item.tool_code, item.reason) for item in catalog.unavailable}


def test_import_failure_diagnostics_sanitize_an_unsafe_module_filename(discovery_factory):
    discovery = discovery_factory()
    discovery.write_module("private é", 'raise RuntimeError("PRIVATE_RAW_EXCEPTION_SENTINEL")\n')

    snapshot = discovery.registry.get_snapshot()

    assert not snapshot.definitions
    assert [(failure.filename, failure.reason) for failure in snapshot.failures] == [("plugin.py", "import_failed")]
    public_json = json.dumps([failure.model_dump(mode="json") for failure in snapshot.failures])
    assert "PRIVATE_RAW_EXCEPTION_SENTINEL" not in public_json
    assert "private é" not in public_json
    assert str(discovery.directory) not in public_json


# ---------------------------------------------------------------------------
# Plugin folders (U-1): a Tool plugin is ``<name>/plugin.py``, loaded as
# ``<namespace>.<name>.plugin``. A failure names the file that failed within
# the family folder — ``<name>/plugin.py`` — and nothing more of the path.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("registers_first", [False, True], ids=["raises-before-registering", "registers-then-raises"])
def test_a_folder_plugin_failing_to_import_is_reported_as_its_plugin_module(registers_first, discovery_factory):
    discovery = discovery_factory()
    registration = 'class Broken(_PrivatePlugin):\n    services = (_private_service("private_broken"),)\nregister_plugin(Registry)(Broken)\n' if registers_first else ""
    failed_module = discovery.write_folder("a_broken", registration + 'raise RuntimeError("PRIVATE_IMPORT_INPUT_SENTINEL")\n')
    healthy_module = discovery.write_folder(
        "z_healthy",
        """
        @register_plugin(Registry)
        class Healthy(_PrivatePlugin):
            services = (_private_service("private_healthy"),)
        """,
    )

    snapshot = discovery.registry.get_snapshot()

    # Discovery went on past the failure, and a folder plugin publishes through its plugin module.
    assert set(snapshot.definitions) == {"private_healthy"}
    assert snapshot.definitions["private_healthy"].plugin_class.__module__ == healthy_module
    # The failed folder leaves neither its plugin module nor its package behind.
    assert failed_module not in sys.modules
    assert failed_module.removesuffix(".plugin") not in sys.modules
    expected = [(None, "a_broken/plugin.py", "import_failed")]
    if registers_first:
        expected.append(("private_broken", "a_broken/plugin.py", "import_failed"))
    assert [(failure.tool_code, failure.filename, failure.reason) for failure in snapshot.failures] == expected
    public_json = json.dumps([failure.model_dump(mode="json") for failure in snapshot.failures])
    assert "PRIVATE_IMPORT_INPUT_SENTINEL" not in public_json
    assert str(discovery.directory) not in public_json
    assert "Traceback" not in public_json
    catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)
    assert {descriptor.tool_code for descriptor in catalog.items} == {"private_healthy"}
    if registers_first:
        assert ("private_broken", "unavailable") in {(item.tool_code, item.reason) for item in catalog.unavailable}


def test_an_unsafe_plugin_folder_name_is_reported_as_plugin_py(discovery_factory):
    discovery = discovery_factory()
    discovery.write_folder("private é", 'raise RuntimeError("PRIVATE_RAW_EXCEPTION_SENTINEL")\n')

    snapshot = discovery.registry.get_snapshot()

    assert not snapshot.definitions
    assert [(failure.filename, failure.reason) for failure in snapshot.failures] == [("plugin.py", "import_failed")]
    public_json = json.dumps([failure.model_dump(mode="json") for failure in snapshot.failures])
    assert "PRIVATE_RAW_EXCEPTION_SENTINEL" not in public_json
    assert "private é" not in public_json
    assert str(discovery.directory) not in public_json


# What a failure may name: a module of the family root, or the plugin module of
# one of its folders — at most 128 characters of folder name, then /plugin.py.
_LONGEST_FOLDER = "f" * 128


@pytest.mark.parametrize("filename", ["a_broken.py", "plugin.py", "a_broken/plugin.py", f"{_LONGEST_FOLDER}/plugin.py"])
def test_a_discovery_failure_names_a_family_module_or_a_plugin_folder_module(filename):
    assert ToolDiscoveryFailure(tool_code=None, filename=filename, reason="import_failed").filename == filename


@pytest.mark.parametrize(
    "filename",
    [
        "a/b.py",  # a module of a folder that is not plugin.py
        "name/other.py",
        "../plugin.py",  # a path out of the family folder
        "./plugin.py",
        "a/b/plugin.py",  # deeper than one folder
        "/plugin.py",  # an absolute path
        "name/plugin.py/",
        "name\\plugin.py",
        f"{_LONGEST_FOLDER}x/plugin.py",  # 139 characters
    ],
)
def test_a_discovery_failure_never_names_another_path(filename):
    with pytest.raises(ValidationError):
        ToolDiscoveryFailure(tool_code=None, filename=filename, reason="import_failed")


def test_snapshot_cannot_publish_during_an_import(discovery_factory):
    discovery = discovery_factory()
    discovery.write_module(
        "private_reentrant",
        """
        @register_plugin(Registry)
        class Pending(_PrivatePlugin):
            services = (_private_service("private_pending"),)

        try:
            Registry.get_snapshot()
        except RuntimeError:
            pass
        else:
            raise AssertionError("A partial snapshot was observable during import")
        """,
    )

    snapshot = discovery.registry.get_snapshot()

    assert set(snapshot.definitions) == {"private_pending"}
    assert not snapshot.failures


# ---------------------------------------------------------------------------
# One Tool alone (lot PN-AVVIO of release 1.5): ``load_definition(code)``, the
# worker's door. It discovers the folder as the snapshot does, so it gives the
# snapshot's answer for that code, but builds that Tool only and publishes
# nothing. Each case loads first and publishes after, on the same folder.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _LoneLoads:
    """What ``load_definition`` answered for each code, what it built, and the snapshot published after it."""

    definitions: dict[str, ToolDefinition | None]
    built: list[object]
    snapshot: ToolRegistrySnapshot


def _load_definition(registry: type[ToolPluginRegistry], code: str) -> ToolDefinition | None:
    if not hasattr(registry, "load_definition"):
        pytest.fail("ToolPluginRegistry has no load_definition: a worker can read its Tool only by building every Tool")
    return registry.load_definition(code)


def _load_then_publish(monkeypatch, registry: type[ToolPluginRegistry], *codes: str) -> _LoneLoads:
    """Each of ``codes`` alone, then the snapshot; the two must agree on every code."""
    built: list[object] = []

    def recorded_build(plugin_class, service):
        built.append(service.tool_code)
        return build_tool_definition(plugin_class, service)

    with monkeypatch.context() as patch:
        patch.setattr(registry_module, "build_tool_definition", recorded_build)
        definitions = {code: _load_definition(registry, code) for code in codes}
    assert registry._snapshot is None, "load_definition published a snapshot"

    snapshot = registry.get_snapshot()

    assert registry.get_snapshot() is snapshot is registry._snapshot
    for code, loaded in definitions.items():
        published = snapshot.definitions.get(code)
        assert (loaded is None) == (published is None), f"{code}: loaded alone {loaded}, published {published}"
        if loaded is not None:
            assert loaded.plugin_class is published.plugin_class, code
            assert loaded.service is published.service, code
            assert loaded.descriptor.model_dump_json() == published.descriptor.model_dump_json(), code
    return _LoneLoads(definitions, built, snapshot)


def _write_claim(discovery: _DiscoveryFixture, stem: str, code: str, *, service: str = "", body: str = "", after: str = "") -> str:
    """A plugin file that claims ``code``: ``service`` goes to its service, ``body`` to its class, ``after`` below it."""
    source = f"@register_plugin(Registry)\nclass Claimant(_PrivatePlugin):\n    services = (_private_service({code!r}{service}),)\n"
    return discovery.write_module(stem, source + (f"    {body}\n" if body else "") + (f"{after}\n" if after else ""))


def test_a_lone_load_builds_its_tool_only_and_answers_as_the_snapshot(monkeypatch, discovery_factory):
    """Two files and a bundle of two services: whichever is asked, and in whichever order, only that one is built."""
    discovery = discovery_factory()
    _write_claim(discovery, "a_first", "private_first")
    _write_claim(discovery, "b_second", "private_second")
    discovery.write_module(
        "c_bundle",
        """
        @register_plugin(Registry)
        class Bundle(_PrivatePlugin):
            services = (_private_service("private_bundled_one"), _private_service("private_bundled_two"))
        """,
    )

    lone = _load_then_publish(monkeypatch, discovery.registry, "private_second", "private_bundled_two")

    assert lone.built == ["private_second", "private_bundled_two"]
    assert None not in lone.definitions.values()
    assert set(lone.snapshot.definitions) == {"private_first", "private_second", "private_bundled_one", "private_bundled_two"}
    assert not lone.snapshot.failures


@pytest.mark.parametrize("lookup", ["", "private_other", "Private_healthy", "private-healthy", " private_healthy", "private_healthy "])
def test_a_lone_load_of_a_code_nobody_claims_answers_nothing(lookup, monkeypatch, discovery_factory):
    discovery = discovery_factory()
    _write_claim(discovery, "a_healthy", "private_healthy")

    lone = _load_then_publish(monkeypatch, discovery.registry, lookup)

    assert lone.definitions == {lookup: None}
    assert lone.built == []
    assert set(lone.snapshot.definitions) == {"private_healthy"}


@pytest.mark.parametrize("rival", ["valid", "invalid-descriptor", "failed-import"])
@pytest.mark.parametrize("reverse", [False, True], ids=["valid-first", "rival-first"])
def test_a_lone_load_sees_a_collision_with_any_other_claimant(reverse, rival, monkeypatch, discovery_factory):
    """The rivals are in other files, and one of them does not even build or import: the code is nobody's all the same."""
    discovery = discovery_factory()
    rival_source = {"valid": {}, "invalid-descriptor": {"body": 'contract_version = "not-a-semver"'}, "failed-import": {"after": 'raise RuntimeError("PRIVATE_IMPORT_INPUT_SENTINEL")'}}[rival]
    claims = [{}, rival_source]
    for stem, source in zip(("a_claim", "b_claim"), reversed(claims) if reverse else claims, strict=True):
        _write_claim(discovery, stem, "private_duplicate", **source)
    _write_claim(discovery, "z_healthy", "private_healthy")

    lone = _load_then_publish(monkeypatch, discovery.registry, "private_duplicate", "private_healthy")

    assert lone.definitions["private_duplicate"] is None
    assert lone.definitions["private_healthy"] is not None
    assert lone.built == ["private_healthy"]
    assert [failure.reason for failure in lone.snapshot.failures if failure.tool_code == "private_duplicate"] == ["duplicate_code", "duplicate_code"]


def test_a_lone_load_never_serves_a_tool_whose_module_failed_to_import(monkeypatch, discovery_factory):
    """The module registered its Tool, then raised: the claim stays, the Tool does not exist. Its sibling still loads."""
    discovery = discovery_factory()
    failed_module = _write_claim(discovery, "a_broken", "private_broken", after='raise RuntimeError("PRIVATE_IMPORT_INPUT_SENTINEL")')
    _write_claim(discovery, "z_healthy", "private_healthy")

    lone = _load_then_publish(monkeypatch, discovery.registry, "private_broken", "private_healthy")

    assert failed_module not in sys.modules
    assert lone.definitions["private_broken"] is None
    assert lone.definitions["private_healthy"] is not None
    assert ("private_broken", "import_failed") in {(failure.tool_code, failure.reason) for failure in lone.snapshot.failures}


@pytest.mark.parametrize("bundled", [False, True], ids=["another-file", "same-plugin"])
def test_a_lone_load_does_not_build_a_broken_sibling(bundled, monkeypatch, discovery_factory):
    """The broken schema costs nothing until it is asked for, and then it is refused as the snapshot refuses it."""
    discovery = discovery_factory()
    if bundled:
        discovery.write_module(
            "a_bundle",
            """
            @register_plugin(Registry)
            class Bundle(_PrivatePlugin):
                services = (_private_service("private_broken", input_type=str), _private_service("private_healthy"))
            """,
        )
    else:
        _write_claim(discovery, "a_broken", "private_broken", service=", input_type=str")
        _write_claim(discovery, "z_healthy", "private_healthy")

    lone = _load_then_publish(monkeypatch, discovery.registry, "private_healthy")
    assert lone.built == ["private_healthy"]
    assert lone.definitions["private_healthy"] is not None
    assert [(failure.tool_code, failure.reason) for failure in lone.snapshot.failures] == [("private_broken", "invalid_input_model")]


def test_a_lone_load_of_a_broken_schema_answers_nothing(monkeypatch, discovery_factory):
    discovery = discovery_factory()
    _write_claim(discovery, "a_broken", "private_broken", service=", input_type=str")
    _write_claim(discovery, "z_healthy", "private_healthy")

    lone = _load_then_publish(monkeypatch, discovery.registry, "private_broken", "private_healthy")

    assert lone.definitions["private_broken"] is None
    assert lone.definitions["private_healthy"] is not None


@pytest.mark.parametrize("test_mode", ["1", "0"], ids=["test-mode", "production"])
def test_a_lone_load_withholds_a_test_only_tool_outside_test_mode(test_mode, monkeypatch, discovery_factory):
    monkeypatch.setenv("LIBREFOLIO_TEST_MODE", test_mode)
    assert is_test_mode() is (test_mode == "1"), "barrier: the variable decides the mode"
    discovery = discovery_factory()
    _write_claim(discovery, "a_double", "private_double", body="test_only = True")
    _write_claim(discovery, "z_healthy", "private_healthy")

    lone = _load_then_publish(monkeypatch, discovery.registry, "private_double", "private_healthy")

    assert (lone.definitions["private_double"] is not None) is is_test_mode()
    assert lone.definitions["private_healthy"] is not None
    assert not lone.snapshot.failures


def test_a_load_after_the_publication_answers_from_the_snapshot(monkeypatch, discovery_factory):
    """The same object, nothing built again: a test registry, or a server, that published first keeps its one definition."""
    discovery = discovery_factory()
    _write_claim(discovery, "a_healthy", "private_healthy")
    snapshot = discovery.registry.get_snapshot()

    def forbidden_build(plugin_class, service):
        raise AssertionError("A published snapshot must not be built again")

    monkeypatch.setattr(registry_module, "build_tool_definition", forbidden_build)

    assert _load_definition(discovery.registry, "private_healthy") is snapshot.definitions["private_healthy"]
    assert _load_definition(discovery.registry, "private_other") is None
    assert discovery.registry.get_snapshot() is snapshot


@pytest.mark.parametrize("door", ["get_snapshot()", 'load_definition("private_reentrant")'])
def test_nothing_reads_the_registry_while_a_lone_load_imports_the_plugins(door, monkeypatch, discovery_factory):
    """A plugin that reads its own registry while it is imported would see the files before it only: it is refused, as during
    the snapshot's discovery, and no partial snapshot is left behind."""
    discovery = discovery_factory()
    _write_claim(
        discovery,
        "a_reentrant",
        "private_reentrant",
        after=f"""
try:
    Registry.{door}
except RuntimeError:
    pass
else:
    raise AssertionError("A partial registry was observable during import")""",
    )
    _write_claim(discovery, "z_healthy", "private_healthy")

    lone = _load_then_publish(monkeypatch, discovery.registry, "private_reentrant", "private_healthy")

    assert set(lone.snapshot.definitions) == {"private_reentrant", "private_healthy"}
    assert not lone.snapshot.failures


def test_catalog_and_snapshot_do_not_construct_compute_probe_or_rediscover(discovery_factory, plugin_factory, monkeypatch):
    discovery = discovery_factory()
    plugin = plugin_factory()
    code = _only_code(plugin)
    snapshot = _publish(discovery, plugin)

    def forbidden_directory(cls):
        raise AssertionError("Reading a published snapshot must not restart discovery")

    monkeypatch.setattr(discovery.registry, "_get_plugin_directory", classmethod(forbidden_directory))
    first_catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)
    second_catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)

    assert discovery.registry.get_snapshot() is snapshot
    assert discovery.registry.get_definition(code).plugin_class is plugin
    assert {descriptor.tool_code for descriptor in first_catalog.items} == {code}
    assert first_catalog == second_catalog
    assert not first_catalog.unavailable


def test_constructor_typeerror_is_not_retried_with_different_arguments(discovery_factory, plugin_factory):
    calls = []

    def constructor(self, **kwargs):
        calls.append(dict(kwargs))
        raise TypeError("PRIVATE_CONSTRUCTOR_SENTINEL")

    discovery = discovery_factory()
    plugin = plugin_factory(__init__=constructor)
    code = _only_code(plugin)
    _publish(discovery, plugin)

    with pytest.raises(TypeError, match="PRIVATE_CONSTRUCTOR_SENTINEL"):
        discovery.registry.get_plugin_instance(code, private_argument="owned")

    assert calls == [{"private_argument": "owned"}]


def test_publication_closes_registration_without_replacing_healthy_definitions(discovery_factory, plugin_factory):
    discovery = discovery_factory()
    healthy = plugin_factory()
    healthy_code = _only_code(healthy)
    snapshot = _publish(discovery, healthy)

    with pytest.raises(RuntimeError):
        register_plugin(discovery.registry)(plugin_factory("private_late"))
    with pytest.raises(TypeError):
        snapshot.definitions["private_late"] = snapshot.definitions[healthy_code]

    assert discovery.registry.get_snapshot() is snapshot
    assert set(snapshot.definitions) == {healthy_code}


def test_catalog_descriptors_are_independent_deep_copies(discovery_factory, plugin_factory):
    discovery = discovery_factory()
    plugin = plugin_factory()
    service = _only_service(plugin)
    code = service.tool_code
    snapshot = _publish(discovery, plugin)
    original = deepcopy(snapshot.definitions[code].descriptor.model_dump())
    first_catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)
    first_descriptor = next(item for item in first_catalog.items if item.tool_code == code)

    first_descriptor.input_schema["properties"]["payload"]["description"] = "private mutation"
    first_descriptor.output_schema["properties"]["status"]["const"] = "mutated"
    first_descriptor.operations.clear()
    first_catalog.items.clear()

    next_catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)
    next_descriptor = next(item for item in next_catalog.items if item.tool_code == code)
    assert snapshot.definitions[code].descriptor.model_dump() == original
    assert next_descriptor.model_dump() == original
    assert {policy.operation for policy in service.operations} == {"inspect"}


@pytest.mark.parametrize("reverse", [False, True])
def test_catalog_order_and_fingerprint_are_stable_without_changing_registration_order(reverse, discovery_factory, plugin_factory):
    discovery = discovery_factory()
    first = plugin_factory("private_a")
    second = plugin_factory("private_z")
    plugins = (second, first) if reverse else (first, second)
    snapshot = _publish(discovery, *plugins)
    catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)

    assert [descriptor.tool_code for descriptor in catalog.items] == ["private_a", "private_z"]
    for descriptor in catalog.items:
        assert descriptor.schema_fingerprint == snapshot.definitions[descriptor.tool_code].descriptor.schema_fingerprint
    assert snapshot.definitions[_only_code(first)].descriptor.schema_fingerprint == snapshot.definitions[_only_code(second)].descriptor.schema_fingerprint


def test_effective_policy_only_lowers_limits_and_reserves_output_time():
    declared = _long_operation_policy(deterministic=False)
    original = declared.model_dump()

    effective = effective_operation(declared, ToolPlatformPolicy())

    assert (effective.pure, effective.deduplication) == (True, "none")  # CF-7a: kept in the process, off the wire
    assert effective.model_dump(mode="json") == {
        "operation": "inspect",
        "deterministic": False,
        "max_parameter_bytes": 196_608,
        "max_result_bytes": 786_432,
        "queue_timeout_ms": 5_000,
        "engine_timeout_ms": 100_000,
        "job_timeout_ms": 115_000,
        "soft_timeout_ms": 114_000,
        "cleanup_timeout_ms": 5_000,
        "request_timeout_ms": 130_000,
        "client_timeout_ms": 136_000,
        "memory_limit_bytes": 1_073_741_824,
        "progress_phases": [],
    }
    assert declared.model_dump() == original


# -- TURNI step 4 of project 67: an operation's limits by the machine's usable CPUs --------------------------------------
#
# A service may declare its operations' limits by usable CPUs: rows of (fewest CPUs, operations), from one CPU up. The
# platform picks the row once, when it builds its executor, and the catalog and every job read the same row. Without a count
# (a test executor, a probe), the service's own operations hold.

_ONE_CPU_INSPECT = ToolOperationPolicy(operation="inspect", engine_timeout_ms=8_000, soft_timeout_ms=9_000, job_timeout_ms=10_000, request_timeout_ms=24_000, client_timeout_ms=30_000)
_CPU_TABLE = ((1, (_ONE_CPU_INSPECT,)), (2, (ToolOperationPolicy(operation="inspect"),)))
_TIMES = ("engine_timeout_ms", "soft_timeout_ms", "job_timeout_ms", "request_timeout_ms", "client_timeout_ms")


@pytest.mark.parametrize(("cpus", "engine_ms"), [(None, 4_000), (1, 8_000), (2, 4_000), (16, 4_000)], ids=["no-count", "one-cpu", "two-cpus", "sixteen-cpus"])
def test_a_cpu_table_gives_the_catalog_its_row(plugin_factory, cpus, engine_ms):
    """The catalog's effective operation comes from the row of the CPUs counted; no count is the service's own operations."""
    definition = _build(plugin_factory("private_turns", operations_by_usable_cpus=_CPU_TABLE))
    (chosen,) = operations_for(definition, cpus)
    assert chosen.engine_timeout_ms == engine_ms
    (published,) = effective_descriptor(definition, ToolPlatformPolicy(), cpus).operations
    assert published.model_dump(include=set(_TIMES)) == effective_operation(chosen, ToolPlatformPolicy()).model_dump(include=set(_TIMES))


@pytest.mark.parametrize(
    "table",
    [
        ((2, (ToolOperationPolicy(operation="inspect"),)),),
        ((1, (ToolOperationPolicy(operation="other"),)),),
        ((1, (_ONE_CPU_INSPECT.model_copy(update={"max_result_bytes": 1_024}),)),),
        ((1, (_ONE_CPU_INSPECT.model_copy(update={"resumable": True}),)),),
        ((1, (_ONE_CPU_INSPECT,)), (1, (ToolOperationPolicy(operation="inspect"),))),
        ((1, ()),),
    ],
    ids=["not-from-one-cpu", "another-operation", "more-than-times", "another-pause", "rows-not-ascending", "an-empty-row"],
)
def test_a_cpu_table_is_checked_at_registration(plugin_factory, table):
    """A row starts the table at one CPU, keeps the service's operation names, changes only the time limits, and the rows
    go up: anything else quarantines the service, as an invalid operation policy does."""
    with pytest.raises(ToolDefinitionError) as caught:
        _build(plugin_factory("private_bad_turns", operations_by_usable_cpus=table))
    assert caught.value.reason == "invalid_operation_policy"


@pytest.mark.parametrize("cpus", [None, 1, 2, 16])
def test_a_job_reads_the_same_cpu_row_as_the_catalog(plugin_factory, cpus):
    """One chooser: the job's effective operation is the catalog's, for the CPUs the executor was built with."""
    definition = _build(plugin_factory("private_turns", operations_by_usable_cpus=_CPU_TABLE))
    descriptor = definition.descriptor
    snapshot = SimpleNamespace(definitions={"private_turns": definition}, failures=())
    item = ToolComputeItem(correlation_id="turns", tool_code="private_turns", contract_version=descriptor.contract_version, implementation_version=descriptor.implementation_version, schema_fingerprint=descriptor.schema_fingerprint, parameters={"operation": "inspect"})
    executor = ToolExecutor(usable_cpus=cpus)
    (catalog,) = effective_descriptor(definition, executor.policy, cpus).operations
    assert executor._operation(item, snapshot) == catalog


_TODAY_S_PLAN_LIMITS = {"queue_timeout_ms": 5_000, "engine_timeout_ms": 30_000, "job_timeout_ms": 45_000, "soft_timeout_ms": 44_000, "cleanup_timeout_ms": 5_000, "request_timeout_ms": 60_000, "client_timeout_ms": 66_000}
_TODAY_S_PREVIEW_LIMITS = {"queue_timeout_ms": 5_000, "engine_timeout_ms": 4_000, "job_timeout_ms": 15_000, "soft_timeout_ms": 4_000, "cleanup_timeout_ms": 2_000, "request_timeout_ms": 27_000, "client_timeout_ms": 33_000}


@pytest.mark.parametrize("tool_code", ["pac_allocator", "portfolio_rebalancer"])
def test_raising_the_platform_ceilings_moves_no_shipped_operation(tool_code):
    """TURNI step 3: the ceilings rise to three turns, and every shipped operation keeps its effective limits, as literal
    numbers, when no CPUs are counted: both plans and both previews. Step 4 gives the Rebalancer's plan its rows by CPUs
    (the tests below); with no count, both Tools declare the one-turn row, today's numbers."""
    operations = {operation.operation: operation for operation in ToolPluginRegistry.get_definition(tool_code).descriptor.operations}
    for name, expected in (("plan", _TODAY_S_PLAN_LIMITS), ("preview", _TODAY_S_PREVIEW_LIMITS)):
        effective = effective_operation(operations[name], ToolPlatformPolicy()).model_dump(mode="json")
        assert {key: effective[key] for key in expected} == expected, (tool_code, name)


_TURN_ROWS = {
    1: {"engine_timeout_ms": 100_000, "soft_timeout_ms": 114_000, "job_timeout_ms": 115_000, "request_timeout_ms": 130_000, "client_timeout_ms": 136_000},
    2: {"engine_timeout_ms": 65_000, "soft_timeout_ms": 79_000, "job_timeout_ms": 80_000, "request_timeout_ms": 95_000, "client_timeout_ms": 101_000},
    3: {"engine_timeout_ms": 30_000, "soft_timeout_ms": 44_000, "job_timeout_ms": 45_000, "request_timeout_ms": 60_000, "client_timeout_ms": 66_000},
}


@pytest.mark.parametrize("cpus", [None, 1, 2, 3, 16])
def test_both_plan_limits_follow_the_turns(cpus):
    """TURNI step 4 (the plan's ``test_rebalancer_plan_limits_follow_the_turns``): each Tool's plan takes the row of the
    CPUs counted, three turns on one, two on two, one from three up; the platform lowers no time of any row. The PAC since
    SLIP of project 67 (S4: three searches, T7 retired — and with it the coordinator's condition of 21/11 that the PAC kept
    the one-turn row on every machine). Both previews keep theirs."""
    rows = {}
    for tool_code in ("pac_allocator", "portfolio_rebalancer"):
        definition = ToolPluginRegistry.get_definition(tool_code)
        chosen = {operation.operation: operation for operation in operations_for(definition, cpus)}
        for name, declared in chosen.items():
            # The platform lowers no time of any row (nor a byte cap: the test below).
            assert effective_operation(declared, ToolPlatformPolicy()).model_dump(include=set(_TIMES)) == declared.model_dump(include=set(_TIMES)), (tool_code, name)
        rows[tool_code] = chosen
    times = list(_TURN_ROWS[3])
    expected = _TURN_ROWS[3] if cpus is None or cpus >= 3 else _TURN_ROWS[cpus]
    for tool_code in rows:
        assert rows[tool_code]["plan"].model_dump(include=set(times)) == expected, tool_code
    for tool_code in rows:
        assert rows[tool_code]["preview"].model_dump(include=set(_TODAY_S_PREVIEW_LIMITS)) == _TODAY_S_PREVIEW_LIMITS


@pytest.mark.parametrize("tool_code", ["pac_allocator", "portfolio_rebalancer"])
@pytest.mark.parametrize("cpus", [None, 1, 2, 3])
def test_the_planner_s_operations_declare_the_platform_s_byte_caps_on_every_row(tool_code, cpus):
    """PN-LIMITI of release 1.5: the smaller of the operation's cap and the platform's holds, and nothing says which one it
    was. Each operation declares the platform's own caps, so an answer the platform has room for is never refused, and no
    larger number is declared than the one that holds."""
    expected = {"plan": (196_608, 786_432), "preview": (196_608, 786_432)}
    chosen = operations_for(ToolPluginRegistry.get_definition(tool_code), cpus)
    effective = [effective_operation(operation, ToolPlatformPolicy()) for operation in chosen]
    for stage, operations in (("declared", chosen), ("effective", effective)):
        assert {operation.operation: (operation.max_parameter_bytes, operation.max_result_bytes) for operation in operations} == expected, stage


@pytest.mark.parametrize("tool_code", ["pac_allocator", "portfolio_rebalancer"])
@pytest.mark.parametrize("cpus", [None, 1, 2, 3])
def test_only_the_preview_gives_the_worker_s_start_a_time_of_its_own(tool_code, cpus):
    """The soft time counts from the start of the calculation, and the start has what the job leaves past it and the output's
    reserve. A preview is short and a busy machine starts a worker in seconds, so its start has more than twice the
    calculation's time, and the request and the page wait for the whole of it. A «plan» leaves its start nothing: its
    deadlines stay the ones counted from the grant."""
    platform = ToolPlatformPolicy()
    chosen = {operation.operation: effective_operation(operation, platform) for operation in operations_for(ToolPluginRegistry.get_definition(tool_code), cpus)}
    start_ms = {name: policy.job_timeout_ms - policy.soft_timeout_ms - platform.output_reserve_ms for name, policy in chosen.items()}
    assert start_ms["plan"] == 0
    preview = chosen["preview"]
    assert start_ms["preview"] > 2 * preview.soft_timeout_ms
    assert preview.request_timeout_ms == platform.ingress_timeout_ms + preview.queue_timeout_ms + preview.job_timeout_ms + preview.cleanup_timeout_ms + platform.response_reserve_ms
    assert preview.client_timeout_ms > preview.request_timeout_ms


def test_the_turn_rule_is_tied_to_the_grace_and_the_run_count():
    """The rule's window carries the seeded runs' own grace between turns, and its worst case (one CPU, every search in its
    own turn) is the platform's ceilings, field by field."""
    worst = pac_plugin.plan_policy(pac_plugin.turns_for(1))
    assert pac_plugin.turns_for(1) == RUN_COUNT
    assert worst.engine_timeout_ms == RUN_COUNT * pac_plugin.RUN_LIMIT_MS + (RUN_COUNT - 1) * int(RUN_GRACE_SECONDS * 1000)
    platform = ToolPlatformPolicy()
    for field in ("engine_timeout_ms", "soft_timeout_ms", "job_timeout_ms", "request_timeout_ms", "client_timeout_ms"):
        assert getattr(worst, field) == getattr(platform, field), field


@pytest.mark.parametrize(
    ("tool_code", "window_ms", "expected"),
    [
        ("portfolio_rebalancer", 100_000, {"solver_time_budget_seconds": 30.0, "solver_window_seconds": 100.0}),
        ("portfolio_rebalancer", 65_000, {"solver_time_budget_seconds": 30.0, "solver_window_seconds": 65.0}),
        ("portfolio_rebalancer", 30_000, {"solver_time_budget_seconds": 30.0, "solver_window_seconds": 30.0}),
        ("pac_allocator", 100_000, {"solver_time_budget_seconds": 30.0, "solver_window_seconds": 100.0}),
        ("pac_allocator", 30_000, {"solver_time_budget_seconds": 30.0, "solver_window_seconds": 30.0}),
    ],
)
def test_compute_gives_each_search_its_limit_and_the_tool_its_window(monkeypatch, tool_code, window_ms, expected):
    """TURNI step 4: the claimed window is the whole of the turns, and each search keeps its own 30 s; both Tools, the PAC
    since SLIP of project 67 (three searches). Never the window as one search's budget."""
    seen = {}

    def spy(parameters, **kwargs):
        seen.update({key: value for key, value in kwargs.items() if key.startswith("solver_")})
        return "planned"

    monkeypatch.setattr(pac_plugin, "plan_rebalancing", spy)
    monkeypatch.setattr(pac_plugin, "plan_pac_allocation", spy)
    parameters = REBALANCER_TOOL_INPUT_ADAPTER.validate_python(reb.t4()) if tool_code == "portfolio_rebalancer" else PAC_TOOL_INPUT_ADAPTER.validate_python(_pac_request())
    started = time.monotonic()
    context = ToolExecutionContext(execution_id="turns", soft_deadline=started + 600, hard_deadline=started + 700, cancelled=lambda: False, engine_timeout_ms=window_ms)
    assert PacAllocatorTool().compute(tool_code, parameters, context) == "planned"
    assert seen == expected


def test_effective_policy_rejects_request_without_platform_envelope_time():
    declared = ToolOperationPolicy(
        operation="inspect",
        request_timeout_ms=13_000,
    )

    with pytest.raises(ToolDefinitionError) as caught:
        effective_operation(declared, ToolPlatformPolicy())

    assert caught.value.reason == "invalid_operation_policy"


def test_one_invalid_effective_policy_does_not_hide_healthy_tools_or_poison_snapshot(discovery_factory, plugin_factory):
    discovery = discovery_factory()
    tight = plugin_factory(
        "private_tight_deadline",
        operations=(
            ToolOperationPolicy(
                operation="inspect",
                engine_timeout_ms=800,
                job_timeout_ms=1_000,
                soft_timeout_ms=900,
            ),
        ),
    )
    healthy = plugin_factory("private_healthy")
    snapshot = _publish(discovery, tight, healthy)
    assert not snapshot.failures
    assert set(snapshot.definitions) == {_only_code(tight), _only_code(healthy)}

    descriptors, failures = effective_catalog_entries(ToolPlatformPolicy(), discovery.registry)
    assert {descriptor.tool_code for descriptor in descriptors} == {_only_code(healthy)}
    assert {(failure.tool_code, failure.reason) for failure in failures} == {(_only_code(tight), "invalid_operation_policy")}
    catalog = get_tool_catalog(ToolPlatformPolicy(), discovery.registry)
    assert {descriptor.tool_code for descriptor in catalog.items} == {_only_code(healthy)}
    assert [(item.tool_code, item.reason) for item in catalog.unavailable] == [(_only_code(tight), "unavailable")]

    relaxed_reserve = ToolPlatformPolicy(output_reserve_ms=100)
    next_catalog = get_tool_catalog(relaxed_reserve, discovery.registry)
    assert {descriptor.tool_code for descriptor in next_catalog.items} == {_only_code(tight), _only_code(healthy)}
    assert not next_catalog.unavailable
    assert discovery.registry.get_snapshot() is snapshot
    assert not snapshot.failures


# ---------------------------------------------------------------------------
# The application's own PAC service (read-only). This is the one test in this
# file that reads the real registry: discovery goes through the normal imports
# of backend/app/services/tool_plugins/ — the snapshot the app publishes at
# startup and GET /tools/catalog serves. Private registries created by the
# other tests reset their own state in __init_subclass__, so the order of the
# two never matters.
# ---------------------------------------------------------------------------

# Wording of the P1 prototype card ("Distribute investable liquidity across
# selected Assets by target percentage."), removed with the P1 services.
P1_PROTOTYPE_WORDING = ("investable liquidity", "target percentage")


def test_registered_pac_allocator_service_is_the_v2_planner_card():
    definition = ToolPluginRegistry.get_definition("pac_allocator")
    assert definition is not None, "pac_allocator is not published by the application registry"
    descriptor = definition.descriptor

    # The i18n key is the card's contract: the frontend catalogues own the text.
    assert descriptor.name_i18n_key == "tools.pacAllocator.name"
    assert descriptor.description_i18n_key == "tools.pacAllocator.description"
    assert descriptor.ui.model_dump(mode="json") == {"kind": "custom", "component_key": "pac-allocator", "version": "2.0.0"}
    assert (descriptor.contract_version, descriptor.implementation_version) == ("2.1.0", "2.1.2")
    assert [policy.operation for policy in descriptor.operations] == ["plan", "preview"]

    # The English fallback is shown whenever a catalogue misses the key: it must
    # describe the planner, not the deleted prototype.
    fallback = descriptor.description.casefold()
    assert fallback.strip()
    assert [wording for wording in P1_PROTOTYPE_WORDING if wording in fallback] == []

    # What the catalog serves is that same descriptor, not a stale copy.
    catalog = get_tool_catalog(ToolPlatformPolicy())
    served = next(item for item in catalog.items if item.tool_code == "pac_allocator")
    assert (served.description, served.description_i18n_key, served.ui) == (descriptor.description, descriptor.description_i18n_key, descriptor.ui)
    assert "pac_allocator" not in {item.tool_code for item in catalog.unavailable}


def test_both_services_declare_plan_and_preview():
    """B4 test 13 (contract §11): each planner service answers ``plan`` and ``preview``; the preview claims no engine window
    of its own (its limits are shorter than the plan's) and returns a small result; both services declare the same two policies,
    the plan's one-turn row, and the same rows by usable CPUs (TURNI of project 67; the PAC since SLIP, three searches)."""
    pac = ToolPluginRegistry.get_definition("pac_allocator").descriptor
    rebalancer = ToolPluginRegistry.get_definition("portfolio_rebalancer").descriptor
    for descriptor in (pac, rebalancer):
        policies = {policy.operation: policy for policy in descriptor.operations}
        assert list(policies) == ["plan", "preview"]
        assert policies["preview"].engine_timeout_ms < policies["plan"].engine_timeout_ms
        assert policies["preview"].request_timeout_ms < policies["plan"].request_timeout_ms
        assert policies["preview"].max_result_bytes <= policies["plan"].max_result_bytes
    assert pac.operations == rebalancer.operations
    for tool_code in ("pac_allocator", "portfolio_rebalancer"):
        assert [cpus for cpus, _operations in ToolPluginRegistry.get_definition(tool_code).service.operations_by_usable_cpus] == [1, 2, 3], tool_code
    assert ToolPluginRegistry.get_definition("pac_allocator").service.operations_by_usable_cpus == ToolPluginRegistry.get_definition("portfolio_rebalancer").service.operations_by_usable_cpus


def test_registered_portfolio_rebalancer_service_is_published():
    """B3 test 12 (D9, U3 of project 67): the Rebalancer is the plugin's second service, ``plan`` only, with its own card,
    component and page, and the catalog serves it."""
    definition = ToolPluginRegistry.get_definition("portfolio_rebalancer")
    assert definition is not None, "portfolio_rebalancer is not published by the application registry"
    descriptor = definition.descriptor

    assert (descriptor.name_i18n_key, descriptor.description_i18n_key) == ("tools.portfolioRebalancer.name", "tools.portfolioRebalancer.description")
    assert descriptor.ui.model_dump(mode="json") == {"kind": "custom", "component_key": "portfolio-rebalancer", "version": "1.0.0"}
    assert descriptor.documentation is not None and descriptor.documentation.path == "user/tools/portfolio-rebalancer/"
    assert (descriptor.contract_version, descriptor.implementation_version) == ("2.1.0", "2.1.2")
    assert [policy.operation for policy in descriptor.operations] == ["plan", "preview"]
    assert descriptor.icon_key == "scale" and descriptor.name == "Portfolio rebalancer"
    assert [wording for wording in P1_PROTOTYPE_WORDING if wording in descriptor.description.casefold()] == []

    pac = ToolPluginRegistry.get_definition("pac_allocator").descriptor
    # The same operation policy as the PAC: the same engine window and the same zero margin.
    assert descriptor.operations == pac.operations

    catalog = get_tool_catalog(ToolPlatformPolicy())
    served = next(item for item in catalog.items if item.tool_code == "portfolio_rebalancer")
    assert (served.description, served.description_i18n_key, served.ui) == (descriptor.description, descriptor.description_i18n_key, descriptor.ui)
    assert "portfolio_rebalancer" not in {item.tool_code for item in catalog.unavailable}


# ---------------------------------------------------------------------------
# Progress phases (lot V1 of project 67): declared on the operation, in order
# ---------------------------------------------------------------------------


def test_progress_phases_are_declared_in_order(plugin_factory):
    """An operation publishes its progress phases in the declared order, through the effective catalog policy too; a
    repeated or malformed name, or too many phases, is refused at declaration."""
    phases = ("validate", "model", "search", "verify", "report")
    plugin = plugin_factory(operations=(ToolOperationPolicy(operation="inspect", progress_phases=phases),))
    definition = _build(plugin)
    (policy,) = definition.descriptor.operations
    assert policy.progress_phases == phases
    assert effective_operation(policy, ToolPlatformPolicy()).progress_phases == phases
    assert policy.model_dump(mode="json")["progress_phases"] == list(phases)
    assert ToolOperationPolicy(operation="inspect").progress_phases == ()

    for refused in (("search", "search"), ("Search",), ("search phase",), ("x" * 33,), ("",), tuple(f"p{index}" for index in range(17))):
        with pytest.raises(ValidationError):
            ToolOperationPolicy(operation="inspect", progress_phases=refused)


def test_progress_phases_do_not_move_the_schema_fingerprint(plugin_factory):
    """The schema fingerprint reads the schemas and the operation names: the same service with phases, without, or with
    other phases has one fingerprint."""
    fingerprints = {_build(plugin_factory(operations=(ToolOperationPolicy(operation="inspect", progress_phases=phases),))).descriptor.schema_fingerprint for phases in ((), ("validate", "search"), ("validate", "model", "search", "verify", "report"))}
    assert len(fingerprints) == 1


def test_planner_services_declare_their_progress_phases():
    """V2 test 7 (project 67): both planner services declare the five phases, in order, on ``plan``; ``preview`` runs no
    optimizer and declares none. The phases are the engine's own list."""
    assert PLANNER_PHASES == ("validate", "model", "search", "verify", "report")
    for service in PacAllocatorTool.services:
        definition = build_tool_definition(PacAllocatorTool, service)
        phases = {policy.operation: policy.progress_phases for policy in definition.descriptor.operations}
        assert phases == {"plan": PLANNER_PHASES, "preview": ()}, service.tool_code


# ---------------------------------------------------------------------------
# The pause between two rounds (lot PN-P2 of release 1.5): an operation's own declaration, inside the process
# ---------------------------------------------------------------------------


def test_resumable_does_not_move_the_schema_fingerprint(plugin_factory):
    """Whether an operation can pause is the platform's business, not the contract's: a page built before still matches."""
    descriptors = [_build(plugin_factory(operations=(ToolOperationPolicy(operation="inspect", resumable=resumable),))).descriptor for resumable in (False, True)]
    assert [descriptor.operations[0].resumable for descriptor in descriptors] == [False, True], "PREMISE: the two declarations differ"
    assert len({descriptor.schema_fingerprint for descriptor in descriptors}) == 1


@pytest.mark.parametrize("resumable", [False, True])
def test_the_effective_policy_keeps_what_the_operation_declares_about_the_pause(resumable):
    assert effective_operation(ToolOperationPolicy(operation="inspect", resumable=resumable), ToolPlatformPolicy()).resumable is resumable


@pytest.mark.parametrize("tool_code", ["pac_allocator", "portfolio_rebalancer"])
@pytest.mark.parametrize("cpus", [None, 1, 2, 3, 16])
def test_both_planners_plans_can_pause_on_every_machine_and_no_preview_can(tool_code, cpus):
    """Read as a job reads it, through the executor built with those CPUs."""
    snapshot = ToolPluginRegistry.get_snapshot()
    descriptor = snapshot.definitions[tool_code].descriptor
    executor = ToolExecutor(usable_cpus=cpus)

    def resumable(operation: str) -> bool:
        item = ToolComputeItem(correlation_id="pause", tool_code=tool_code, contract_version=descriptor.contract_version, implementation_version=descriptor.implementation_version, schema_fingerprint=descriptor.schema_fingerprint, parameters={"operation": operation})
        return executor._operation(item, snapshot).resumable

    assert (resumable("plan"), resumable("preview")) == (True, False)


def test_the_exported_contract_names_the_lines_of_a_pause(discovery_factory, plugin_factory):
    """The page's typed codecs are built from the exported roles: a round and its closing are there, as they are sent."""
    transport = build_tool_contracts_document(_publish(discovery_factory(), plugin_factory()))[TOOL_MANIFEST_KEY]["transport"]
    assert set(transport) == {"catalog", "computeRequest", "computeResponse", "computeProgress", "computeRound", "computeClosed", "diagnostics"}
    assert {role: (transport[role]["model"], transport[role]["mode"]) for role in ("computeRound", "computeClosed")} == {
        "computeRound": ("ToolComputeRound", "serialization"),
        "computeClosed": ("ToolComputeClosed", "serialization"),
    }
