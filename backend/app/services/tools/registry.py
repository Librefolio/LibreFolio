"""Transactional Tool specialization of the shared plugin registry."""

from __future__ import annotations

import inspect
import re
import sys
import threading
from collections import Counter
from collections.abc import Iterator, Mapping, Set
from contextlib import contextmanager
from dataclasses import dataclass
from types import MappingProxyType
from typing import ClassVar

from pydantic import TypeAdapter, ValidationError

from backend.app.logging_config import get_logger
from backend.app.schemas.tools import ToolDescriptor, ToolDiscoveryFailure, ToolDiscoveryReason, ToolOperationPolicy
from backend.app.services.platform.provider_registry import PLUGIN_MODULE_NAME, AbstractPluginRegistry
from backend.app.services.plugin_settings.fields import SettingsDeclarationError, claim_env_variables, validate_declaration
from backend.app.services.plugin_settings.groups import validate_plugin_groups
from backend.app.services.tools.base import ToolDefinitionError, ToolPlugin, ToolService
from backend.app.services.tools.schema import declared_operations, generate_tool_schema, require_roundtrip_output, schema_fingerprint
from backend.app.services.tools.wire import encode_json

logger = get_logger(__name__)
_CODE_PATTERN = re.compile(r"[a-z][a-z0-9_]{0,63}")
_MODULE_STEM_PATTERN = re.compile(r"[A-Za-z0-9_.-]{1,128}")
_MAX_SERVICES_PER_PLUGIN = 16


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    plugin_class: type[ToolPlugin]
    service: ToolService
    input_adapter: TypeAdapter
    output_adapter: TypeAdapter
    descriptor: ToolDescriptor


@dataclass(frozen=True, slots=True)
class ToolRegistrySnapshot:
    definitions: Mapping[str, ToolDefinition]
    failures: tuple[ToolDiscoveryFailure, ...]


def _claim_code(service: object) -> str | None:
    if not isinstance(service, ToolService):
        return None
    value = service.tool_code
    return value if isinstance(value, str) and _CODE_PATTERN.fullmatch(value) else None


def _claimed_services(plugin_class: object) -> tuple[object, ...]:
    if not isinstance(plugin_class, type):
        return (None,)
    value = inspect.getattr_static(plugin_class, "services", None)
    if not isinstance(value, tuple) or not 1 <= len(value) <= _MAX_SERVICES_PER_PLUGIN:
        return (None,)
    return value


def _safe_filename(module_name: str, namespace: str) -> str:
    """The plugin's file within its family folder: ``<name>/plugin.py`` for a folder, ``<stem>.py`` for a module."""
    relative = module_name[len(namespace) + 1 :] if module_name.startswith(namespace + ".") else module_name.rsplit(".", 1)[-1]
    folder, _, leaf = relative.rpartition(".")
    if leaf == PLUGIN_MODULE_NAME and folder and "." not in folder and _MODULE_STEM_PATTERN.fullmatch(folder):
        return f"{folder}/{PLUGIN_MODULE_NAME}.py"
    stem = relative.rsplit(".", 1)[-1]
    return f"{stem}.py" if _MODULE_STEM_PATTERN.fullmatch(stem) else "plugin.py"


def _registration_module(namespace: str) -> str:
    frame = inspect.currentframe()
    caller_module: str | None = None
    try:
        while frame is not None:
            module_name = frame.f_globals.get("__name__")
            if isinstance(module_name, str) and module_name not in (__name__, AbstractPluginRegistry.__module__):
                if caller_module is None:
                    caller_module = module_name
                if frame.f_code.co_name == "<module>" and module_name.startswith(namespace + "."):
                    return module_name
            frame = frame.f_back
    finally:
        del frame
    if caller_module is not None:
        return caller_module
    raise RuntimeError("Tool registration has no identifiable source module")


def _validate_plugin_class(plugin_class: object) -> type[ToolPlugin]:
    if not isinstance(plugin_class, type) or not issubclass(plugin_class, ToolPlugin) or inspect.isabstract(plugin_class):
        raise ToolDefinitionError("invalid_plugin")
    if inspect.iscoroutinefunction(plugin_class.compute):
        raise ToolDefinitionError("invalid_plugin")
    try:
        inspect.signature(plugin_class).bind()
    except TypeError as exc:
        raise ToolDefinitionError("invalid_plugin") from exc
    return plugin_class


def _check_settings_declaration(plugin_class: type[ToolPlugin], tool_code: str) -> None:
    """This registry builds its own definitions, so the checks of the shared ``register`` (the declaration, the shared groups it
    names, the claim of the environment variables) are made here, per tool code: an invalid declaration quarantines that service
    only (``invalid_settings``). A Tool keeps no secret, so it may not name a group that holds one (project 76, G1)."""
    fields = getattr(plugin_class, "settings_fields", ())
    groups = getattr(plugin_class, "settings_groups", ())
    if not fields and not groups:
        return
    try:
        if fields:
            validate_declaration(fields, family="tool")
        if groups:
            validate_plugin_groups(plugin_class, family="tool")
        claim_env_variables("tool", tool_code, fields)
    except SettingsDeclarationError as exc:
        raise ToolDefinitionError("invalid_settings") from exc


#: What a row of a service's CPU table may change: the time limits, nothing else (TURNI of project 67).
_ROW_TIME_FIELDS = frozenset({"queue_timeout_ms", "engine_timeout_ms", "job_timeout_ms", "soft_timeout_ms", "cleanup_timeout_ms", "request_timeout_ms", "client_timeout_ms"})


def _check_cpu_table(service: ToolService) -> None:
    """A CPU table starts at one CPU, its rows go up, and each row holds the service's operations with only their time
    limits changed; otherwise the service is quarantined as an invalid operation policy. Whether a row fits the platform's
    ceilings is the catalog's to say, as for ``operations``."""
    table = service.operations_by_usable_cpus
    if not table:
        return
    declared = {policy.operation: policy for policy in service.operations}
    previous = 0
    for row in table:
        if not (isinstance(row, tuple) and len(row) == 2):
            raise ToolDefinitionError("invalid_operation_policy")
        minimum, operations = row
        if type(minimum) is not int or minimum <= previous or (previous == 0 and minimum != 1):
            raise ToolDefinitionError("invalid_operation_policy")
        previous = minimum
        if not isinstance(operations, tuple) or not all(isinstance(policy, ToolOperationPolicy) for policy in operations):
            raise ToolDefinitionError("invalid_operation_policy")
        if sorted(policy.operation for policy in operations) != sorted(declared):
            raise ToolDefinitionError("invalid_operation_policy")
        for policy in operations:
            # ``resumable`` stays off the wire, so off the dump: it is compared by itself.
            same_pause = policy.resumable == declared[policy.operation].resumable
            if not same_pause or policy.model_dump(exclude=_ROW_TIME_FIELDS) != declared[policy.operation].model_dump(exclude=_ROW_TIME_FIELDS):
                raise ToolDefinitionError("invalid_operation_policy")


def build_tool_definition(plugin_class: type[ToolPlugin], service: ToolService) -> ToolDefinition:
    plugin_class = _validate_plugin_class(plugin_class)
    if not isinstance(service, ToolService):
        raise ToolDefinitionError("invalid_descriptor")
    if _claim_code(service) is None:
        raise ToolDefinitionError("invalid_code")
    try:
        input_adapter = service.input_adapter()
        input_schema = generate_tool_schema(input_adapter, "validation")
        output_adapter = service.output_adapter()
        require_roundtrip_output(output_adapter)
        output_schema = generate_tool_schema(output_adapter, "serialization")
    except ToolDefinitionError:
        raise
    except Exception as exc:
        # One malformed bundled service must not hide sibling services.
        raise ToolDefinitionError("invalid_schema") from exc
    _check_settings_declaration(plugin_class, service.tool_code)
    operations = declared_operations(input_schema)
    if not service.operations or {policy.operation for policy in service.operations} != operations:
        raise ToolDefinitionError("invalid_operation_policy")
    _check_cpu_table(service)
    try:
        descriptor = ToolDescriptor(
            tool_code=service.tool_code,
            contract_version=plugin_class.contract_version,
            implementation_version=plugin_class.implementation_version,
            schema_fingerprint=schema_fingerprint(input_schema, output_schema, operations),
            name=service.name,
            description=service.description,
            name_i18n_key=service.name_i18n_key,
            description_i18n_key=service.description_i18n_key,
            category=service.category,
            icon_key=service.icon_key,
            ui=service.ui,
            documentation=service.documentation,
            input_schema=input_schema,
            output_schema=output_schema,
            operations=[policy.model_copy(deep=True) for policy in service.operations],
        )
        encode_json(descriptor.model_dump(mode="json"), max_depth=64)
    except (AttributeError, TypeError, ValueError, ValidationError) as exc:
        raise ToolDefinitionError("invalid_descriptor") from exc
    return ToolDefinition(plugin_class, service, input_adapter, output_adapter, descriptor)


def _resolve_claim(
    claim: object,
    service: object,
    module_name: str,
    failed_modules: Set[str],
    collisions: Set[str],
    namespace: str,
) -> ToolDefinition | ToolDiscoveryFailure:
    code = _claim_code(service)
    reason: ToolDiscoveryReason
    if code in collisions:
        reason = "duplicate_code"
    elif module_name in failed_modules:
        reason = "import_failed"
    elif not isinstance(claim, type) or not issubclass(claim, ToolPlugin):
        reason = "invalid_plugin"
    elif service is None:
        reason = "invalid_plugin"
    elif code is None:
        reason = "invalid_code"
    else:
        try:
            return build_tool_definition(claim, service)
        except ToolDefinitionError as exc:
            reason = exc.reason
        except Exception:
            reason = "invalid_descriptor"
    return ToolDiscoveryFailure(tool_code=code, filename=_safe_filename(module_name, namespace), reason=reason)


@dataclass(frozen=True, slots=True)
class _ClaimedServices:
    """Every service the discovered plugins claim, before any schema is built, and what refuses one of them."""

    services: tuple[tuple[str, object, object], ...]  # (module, plugin class, service)
    failed_modules: frozenset[str]
    collisions: frozenset[str]


class ToolPluginRegistry(AbstractPluginRegistry):
    _claims: ClassVar[dict[str, list[object]]] = {}
    _lock: ClassVar[threading.RLock] = threading.RLock()
    _snapshot: ClassVar[ToolRegistrySnapshot | None] = None
    _discovering: ClassVar[bool] = False

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls._claims = {}
        cls._lock = threading.RLock()
        cls._snapshot = None
        cls._discovering = False

    @classmethod
    def _get_plugin_folder(cls) -> str:
        return "tool_plugins"

    @classmethod
    def _get_plugin_code_attr(cls) -> str:
        return "services"

    @classmethod
    def settings_family(cls) -> str | None:
        return "tool"

    @classmethod
    def register(cls, plugin_class: type) -> None:
        with cls._lock:
            if cls._snapshot is not None:
                if any(claim is plugin_class for claims in cls._claims.values() for claim in claims):
                    return
                raise RuntimeError("Tool registration is closed after discovery")
            if any(claim is plugin_class for claims in cls._claims.values() for claim in claims):
                return
            module_name = _registration_module(cls._get_module_namespace())
            cls._claims.setdefault(module_name, []).append(plugin_class)

    @classmethod
    def auto_discover(cls) -> None:
        with cls._lock:
            if cls._snapshot is not None:
                return
            with cls._importing_plugins():
                super().auto_discover()
                cls._publish_snapshot()

    @classmethod
    @contextmanager
    def _importing_plugins(cls) -> Iterator[None]:
        """While the plugins are imported and their claims read, under ``_lock``, nothing they call may read the registry."""
        if cls._discovering:
            raise RuntimeError("Tool discovery cannot observe partial registration")
        cls._discovering = True
        try:
            yield
        finally:
            cls._discovering = False

    @classmethod
    def _claimed(cls) -> _ClaimedServices:
        """The claims of every discovered plugin, expanded into services: the one reading behind the snapshot and a lone
        definition, so that both refuse the same ones. It builds no schema."""
        failed_modules = {failure.module_name for failure in cls._discovery_errors}
        namespace = cls._get_module_namespace() + "."
        failed_modules.update(module_name for module_name in cls._claims if module_name.startswith(namespace) and module_name not in sys.modules)
        services = tuple((module_name, claim, service) for module_name, claims in sorted(cls._claims.items()) for claim in claims for service in _claimed_services(claim))
        codes = Counter(code for _module_name, _claim, service in services if (code := _claim_code(service)) is not None)
        return _ClaimedServices(services, frozenset(failed_modules), frozenset(code for code, claimants in codes.items() if claimants > 1))

    @classmethod
    def _resolved(cls, claimed: _ClaimedServices, module_name: str, claim: object, service: object) -> ToolDefinition | ToolDiscoveryFailure | None:
        """The definition of one claimed service, built here; the reason it is quarantined, logged; None when withheld."""
        entry = _resolve_claim(claim, service, module_name, claimed.failed_modules, claimed.collisions, cls._get_module_namespace())
        if isinstance(entry, ToolDiscoveryFailure):
            logger.warning("Tool service quarantined", tool_code=entry.tool_code, filename=entry.filename, reason=entry.reason)
            return entry
        # X-R44: a plugin that exists for the tests is not served outside test mode (the snapshot is built once).
        return None if cls._withheld(entry.plugin_class) else entry

    @classmethod
    def _publish_snapshot(cls) -> None:
        claimed = cls._claimed()
        module_namespace = cls._get_module_namespace()
        failures = [ToolDiscoveryFailure(tool_code=None, filename=_safe_filename(module_name, module_namespace), reason="import_failed") for module_name in sorted(claimed.failed_modules)]
        definitions: dict[str, ToolDefinition] = {}
        for module_name, claim, service in claimed.services:
            entry = cls._resolved(claimed, module_name, claim, service)
            if isinstance(entry, ToolDefinition):
                definitions[entry.descriptor.tool_code] = entry
            elif entry is not None:
                failures.append(entry)
        ordered = dict(sorted(definitions.items()))
        cls._snapshot = ToolRegistrySnapshot(MappingProxyType(ordered), tuple(failures))
        setattr(cls, cls._get_storage_attribute(), {code: definition.plugin_class for code, definition in ordered.items()})

    @classmethod
    def get_snapshot(cls) -> ToolRegistrySnapshot:
        cls.auto_discover()
        with cls._lock:
            if cls._snapshot is None:
                raise RuntimeError("Tool discovery did not publish a snapshot")
            return cls._snapshot

    @classmethod
    def get_definition(cls, code: str) -> ToolDefinition | None:
        return cls.get_snapshot().definitions.get(code)

    @classmethod
    def load_definition(cls, code: str) -> ToolDefinition | None:
        """The definition of ``code`` for a process that runs that Tool only: a worker (lot PN-AVVIO of release 1.5).

        The answer is ``get_definition``'s: the plugins are discovered and their claims read in the same way, so a
        collision, a failed module or a withheld plugin gives None here too. The schemas and the fingerprint are built for
        ``code`` alone, a cost each job would otherwise pay for every Tool. A published snapshot answers when there is
        one; none is published here, so the catalogue of this process stays whole.
        """
        with cls._lock:
            if cls._snapshot is None:
                with cls._importing_plugins():
                    super().auto_discover()
                    claimed = cls._claimed()
                    entries = [cls._resolved(claimed, *service) for service in claimed.services if _claim_code(service[2]) == code]
                return next((entry for entry in entries if isinstance(entry, ToolDefinition)), None)
            return cls._snapshot.definitions.get(code)

    @classmethod
    def get_plugin_instance(cls, code: str, **kwargs):
        definition = cls.get_definition(code)
        if definition is None:
            return None
        return definition.plugin_class(**kwargs)
