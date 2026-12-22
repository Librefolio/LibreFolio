"""
PV-I3 · the address of an icon or an avatar in the API's models (LibreFolio 1.5, Privacy).

Under test: ``IconAddress`` and ``StoredIconAddress`` (``backend/app/schemas/common.py``) and every field that takes them. In
the JSON of an answer an address on another site is the one the instance serves it at, signed: the browser asks nobody else.
In the process, and in what is stored, it is always the original: a form that sends back what it was given stores the original.

- ICT-001…009, the types: what is served and what passes unchanged, the way back (absolute, with blanks around, twice
  served), nested in ``Optional``, ``dict`` and ``list``, non-strings refused, FastAPI's bodies and answers.
- ICT-010…014, the limit of 500 characters of ``StoredIconAddress``, counted on the original; clearing, as before.
- ICT-020…026, the GATE: every field called ``icon``, ``avatar``, ``logo`` or ``favicon`` of a model of
  ``backend.app.schemas`` or of a route (answers and bodies) behaves as an address, or is in ``NOT_ADDRESSES`` with its
  reason. Read from what the field does, not from the name of its type. No ``maxLength`` in the answers' schemas:
  a served address is longer than its original.
- ICT-027…029, the tools: their inputs and outputs hold no address of an icon at all, served or not: a tool runs in a
  worker of its own, where a served one would be signed.
- ICT-030…031, writing the OpenAPI document or the tools' schemas signs nothing: ``api sync`` has no instance key to make.
- ICT-040…045, ``portal_icon_url``: the favicon of the broker's portal, computed by the model.
- ICT-050…053, the answers: no address of another site in an icon field; an old line of the job log, and a new instance key.
- ICT-054, the catalogue of the real enrichers, which a lane's server never lists (it serves only the test one).

No server, no lane database, no network. The key of every signature is this test's, from the environment.

Red until PV-I3: the types do not exist, the fields are plain texts, ``portal_icon_url`` is not there.
"""

from __future__ import annotations

import json
import re
import types
import typing
from collections.abc import Iterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Annotated, Any, Optional

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, BeforeValidator, Field, PlainSerializer, TypeAdapter, ValidationError
from pydantic.errors import PydanticSchemaGenerationError

from backend.app.schemas import common
from backend.app.schemas.assets.assets import FAAssetCreateItem, FAAssetPatchItem, FAinfoResponse
from backend.app.schemas.assets.enrichers import FAEnricherInfo
from backend.app.schemas.assets.metadata import FAAssetMetadataResponse
from backend.app.schemas.brim import BRIMPluginInfo
from backend.app.schemas.brokers import BRAccessItem, BRCreateItem, BRDiscoveryItem, BRListResponse, BRReadItem, BRUpdateItem
from backend.app.schemas.fx import FXProviderInfo
from backend.app.schemas.plugin_settings import PluginSettingsPluginRead
from backend.app.schemas.portfolio.planner_source import PortfolioPlannerSourceAsset, PortfolioPlannerSourceBroker
from backend.app.schemas.provider import FAProviderInfo, FAProviderSearchResultItem
from backend.app.schemas.settings import OnboardingWelcomeSettings, SchedulerLogResponse, UserSettingsRead, UserSettingsUpdate
from backend.app.schemas.users import AdminUserRead, UserSearchItem
from backend.app.services.enrichers.bindings import enrichers_catalogue
from backend.app.services.enrichers.registry import EnricherRegistry
from backend.app.services.icons import signing
from backend.app.services.icons.signing import SERVED_ICON_PREFIX, original_icon_url, served_icon_url
from backend.app.services.tools.registry import ToolPluginRegistry
from backend.app.services.tools.schema_export import export_tool_contracts_document
from backend.test_scripts.icon_addresses import icon_key_of_the_test, is_external, stored_icon  # noqa: F401 - the fixture is used by name
from backend.test_scripts.test_schemas.test_excluded_fields_gate import _all_models, _models_in, _routes

pytestmark = pytest.mark.usefixtures("icon_key_of_the_test")

ADDRESS = "https://site.example/icon.png?size=64&v=2"
NOW = datetime(2026, 3, 2, 9, 30, tzinfo=UTC)
#: What no browser asks another site for: the same in the process, in the JSON and on the way back.
UNCHANGED = [None, "", "data:image/png;base64,AAAA", "/api/v1/uploads/file/3", "/icons/asset-types/other.png"]
BOTH_TYPES = pytest.mark.parametrize("name", ["IconAddress", "StoredIconAddress"])


def _type(name: str) -> Any:
    """A type of the contract, read when a test needs it: before PV-I3 every test fails by itself, not the collection."""
    found = getattr(common, name, None)
    if found is None:
        pytest.fail(f"backend.app.schemas.common.{name} does not exist (PV-I3)")
    return found


def _served(address: str) -> str:
    """The address the instance serves the icon at. Signed here: in these tests the instance is this process."""
    served = served_icon_url(address)
    assert served is not None and served.startswith(SERVED_ICON_PREFIX)
    return served


def _model_with(annotation: Any) -> type[BaseModel]:
    return type("IconModel", (BaseModel,), {"__annotations__": {"icon_url": annotation}, "__module__": __name__, "icon_url": None})


# =============================================================================
# ICT-001…009 · THE TYPES
# =============================================================================


@BOTH_TYPES
def test_the_json_holds_the_served_address_and_the_process_the_original(name: str) -> None:
    """ICT-001: ``model_dump_json`` and ``model_dump(mode="json")`` serve, ``model_dump()`` and the attribute do not."""
    item = _model_with(Optional[_type(name)])(icon_url=ADDRESS)
    assert (item.icon_url, item.model_dump()) == (ADDRESS, {"icon_url": ADDRESS})
    assert item.model_dump(mode="json") == json.loads(item.model_dump_json()) == {"icon_url": _served(ADDRESS)}


@BOTH_TYPES
@pytest.mark.parametrize("value", UNCHANGED)
def test_what_needs_no_serving_is_unchanged_everywhere(name: str, value: str | None) -> None:
    """ICT-002."""
    model = _model_with(Optional[_type(name)])
    item = model(icon_url=value)
    assert item.model_dump() == item.model_dump(mode="json") == json.loads(item.model_dump_json()) == {"icon_url": value}
    assert model.model_validate_json(item.model_dump_json()) == item


@BOTH_TYPES
def test_a_served_address_comes_back_as_the_original(name: str) -> None:
    """ICT-003: relative, absolute as «copy image address» gives it, with blanks around, with the query a page
    added to it, and signed by whoever."""
    adapter = TypeAdapter(_type(name))
    served = _served(ADDRESS)
    unsigned = served.rpartition(".")[0]
    for value in (served, f"https://folio.example{served}", f"http://192.168.1.5:6040{served}", f"  {served}\n", f"\thttps://folio.example{served} ", f"{unsigned}.another-instance", f"{served}?img_preview=48x48", f" https://folio.example{served}?img_preview=48x48#top "):
        assert adapter.validate_python(value) == ADDRESS, value
        assert adapter.validate_json(json.dumps(value)) == ADDRESS, value


@BOTH_TYPES
def test_an_address_served_more_than_once_comes_back_to_the_first(name: str) -> None:
    """ICT-004: an absolute served address is, for the signature, another site's address: it can be served again. What comes
    in is never a served one, however many times that happened."""
    twice = _served(f"https://folio.example{_served(ADDRESS)}")
    three = _served(f"http://192.168.1.5:6040{twice}")
    adapter = TypeAdapter(_type(name))
    assert [adapter.validate_python(value) for value in (twice, three)] == [ADDRESS, ADDRESS]


@BOTH_TYPES
def test_a_round_trip_changes_nothing(name: str) -> None:
    """ICT-005: what an answer writes, a request may send back; the second answer is the first."""
    model = _model_with(Optional[_type(name)])
    for address in (ADDRESS, "http://nas.home:8080/icon.png", "https://bücher.example/caffè/图标.png?q=à#é", "//site.example/x", "icons/other.png"):
        wire = model(icon_url=address).model_dump_json()
        again = model.model_validate_json(wire)
        assert (again.icon_url, again.model_dump_json()) == (address, wire)


@BOTH_TYPES
def test_nested_in_a_dict_and_a_list(name: str) -> None:
    """ICT-006: the keys of a map are left alone, usernames included."""
    adapter = TypeAdapter(Optional[dict[str, list[Optional[_type(name)]]]])
    value = {"https://a-key.example": [ADDRESS, None, "/icons/x.png"]}
    wire = {"https://a-key.example": [_served(ADDRESS), None, "/icons/x.png"]}
    assert adapter.dump_python(value) == value
    assert adapter.dump_python(value, mode="json") == json.loads(adapter.dump_json(value)) == wire
    assert adapter.validate_python(wire) == value


@BOTH_TYPES
@pytest.mark.parametrize("value", [5, True, [], {}, ["https://site.example/x"]])
def test_what_is_not_a_text_is_refused_as_before(name: str, value: Any) -> None:
    """ICT-007: the error of a plain text."""
    with pytest.raises(ValidationError) as refused:
        TypeAdapter(_type(name)).validate_python(value)
    assert [error["type"] for error in refused.value.errors()] == ["string_type"]


@BOTH_TYPES
def test_a_text_that_is_no_address_is_a_text(name: str) -> None:
    """ICT-008: no new refusal: the type is not a check of what an address may be."""
    adapter = TypeAdapter(_type(name))
    for value in ("not an address", "javascript:alert(1)", "https://bank.test/a.png?x=1#top", f"{SERVED_ICON_PREFIX}!!!.x", f"https://site.example/x?next={_served(ADDRESS)}"):
        assert adapter.validate_python(value) == value


@BOTH_TYPES
def test_fastapi_reads_and_writes_it_the_same_way(name: str) -> None:
    """ICT-009: a body holds the original in the handler; an answer is served, from a model as from a dictionary."""
    model = _model_with(Optional[_type(name)])
    seen: list[str | None] = []
    app = FastAPI()

    def from_a_model(body) -> Any:
        seen.append(body.icon_url)
        return body

    def from_a_dictionary() -> Any:
        return {"icon_url": ADDRESS}

    from_a_model.__annotations__["body"] = model
    app.post("/model", response_model=model)(from_a_model)
    app.get("/dictionary", response_model=model)(from_a_dictionary)
    client = TestClient(app)
    answers = [client.post("/model", json={"icon_url": _served(ADDRESS)}), client.get("/dictionary")]
    assert [answer.json() for answer in answers] == [{"icon_url": _served(ADDRESS)}] * 2
    assert seen == [ADDRESS]


# =============================================================================
# ICT-010…014 · THE LIMIT OF A STORED ADDRESS
# =============================================================================


def _of_length(length: int) -> str:
    return "https://site.example/".ljust(length, "x")


#: Every body that stores an address where 500 characters fit: the model, its field, what else it requires.
STORING = [
    pytest.param(BRCreateItem, "icon_url", {"name": "Bank"}, id="broker-create"),
    pytest.param(BRUpdateItem, "icon_url", {}, id="broker-update"),
    pytest.param(UserSettingsUpdate, "avatar_url", {}, id="user-settings"),
    pytest.param(OnboardingWelcomeSettings, "avatar_url", {"language": "en", "base_currency": "EUR"}, id="onboarding"),
]


def _error_types(model: type[BaseModel], payload: dict[str, Any]) -> list[tuple[tuple, str]]:
    try:
        model.model_validate(payload)
    except ValidationError as refused:
        return [(error["loc"], error["type"]) for error in refused.errors()]
    return []


@pytest.mark.parametrize(("model", "field", "rest"), STORING)
def test_the_limit_counts_the_original(model: type[BaseModel], field: str, rest: dict[str, Any]) -> None:
    """ICT-010: 500 characters are stored, sent raw or served (some 700 characters); 501 are refused both ways, with the
    error the forms know."""
    fits, too_long = _of_length(500), _of_length(501)
    assert len(_served(fits)) > 500, "barrier: the served form alone would pass the limit"
    for sent in (fits, _served(fits), f"https://folio.example{_served(fits)}"):
        assert _error_types(model, {**rest, field: sent}) == [], f"{len(sent)} characters sent for an original of 500"
        assert getattr(model.model_validate({**rest, field: sent}), field) == fits
    for sent in (too_long, _served(too_long)):
        assert _error_types(model, {**rest, field: sent}) == [((field,), "string_too_long")]


def test_the_limit_is_the_types_own() -> None:
    """ICT-011: and ``IconAddress`` has none."""
    stored, free = TypeAdapter(_type("StoredIconAddress")), TypeAdapter(_type("IconAddress"))
    assert stored.validate_python(_served(_of_length(500))) == _of_length(500)
    assert free.validate_python(_served(_of_length(5000))) == _of_length(5000)
    with pytest.raises(ValidationError) as refused:
        stored.validate_python(_of_length(501))
    (error,) = refused.value.errors()
    assert (error["type"], error["ctx"]) == ("string_too_long", {"max_length": 500})


@pytest.mark.parametrize(("sent", "read"), [(None, None), ("", ""), ("  \n\t", ""), (f"  {ADDRESS} ", ADDRESS)])
def test_clearing_a_brokers_icon_is_as_before(sent: str | None, read: str | None) -> None:
    """ICT-012: null leaves it, a blank text clears it (``update_bulk`` reads "" as «remove»)."""
    update = BRUpdateItem.model_validate({"icon_url": sent})
    assert update.icon_url == read
    assert update.model_fields_set == {"icon_url"}


def test_clearing_an_avatar_is_as_before() -> None:
    """ICT-013."""
    update = UserSettingsUpdate.model_validate({"avatar_url": None})
    assert (update.avatar_url, update.model_fields_set) == (None, {"avatar_url"})


@pytest.mark.parametrize(("model", "rest"), [(FAAssetCreateItem, {"display_name": "Fund", "currency": "EUR"}), (FAAssetPatchItem, {"asset_id": 1})])
def test_an_assets_icon_comes_back_as_the_original_and_has_no_limit(model: type[BaseModel], rest: dict[str, Any]) -> None:
    """ICT-014: the column has none."""
    for address in (ADDRESS, _of_length(3000)):
        assert model.model_validate({**rest, "icon_url": _served(address)}).icon_url == address


# =============================================================================
# ICT-020…026 · THE GATE
# =============================================================================

#: The names that say «this is the address of an image».
ADDRESS_NAME = re.compile(r"icon|avatar|logo|favicon", re.IGNORECASE)

#: ``(module.Class, field)`` → why it is not an address. A drawing of the app has a name, never an address.
NOT_ADDRESSES: dict[tuple[str, str], str] = {
    ("backend.app.schemas.ai_export_runtime.AiExportAnalysisCatalogEntry", "icon"): "the name of a lucide drawing («activity»), which the frontend draws itself",
    ("backend.app.schemas.ai_export_runtime.AiExportDatasetCatalogEntry", "icon"): "the name of a lucide drawing («layout-dashboard»), which the frontend draws itself",
    ("backend.app.schemas.signals.result.SignalCatalogDefinition", "icon"): "an emoji the signal declares («↗️»), shown as text",
    ("backend.app.schemas.tools.ToolDescriptor", "icon_key"): "the name of a drawing of the tools' page: a code of 64 characters, never an address",
    ("backend.app.schemas.transactions.type_metadata.TXTypeMetadata", "icon_slug"): "the name of a picture of the app («buy»), from which the frontend writes /icons/transactions/buy.png",
}


def _sample(annotation: Any, leaf: str) -> Any:
    """A value of the shape of ``annotation`` with ``leaf`` where its texts are: ``{"key": leaf}`` for a map, ``[leaf]`` for a list."""
    origin, arguments = typing.get_origin(annotation), typing.get_args(annotation)
    if origin is Annotated:
        return _sample(arguments[0], leaf)
    if origin in (typing.Union, types.UnionType):
        return _sample(next(argument for argument in arguments if argument is not type(None)), leaf)
    if isinstance(origin, type) and issubclass(origin, dict):
        return {"key": _sample(arguments[1], leaf)}
    if isinstance(origin, type) and issubclass(origin, (list, tuple, set, frozenset)):
        return [_sample(arguments[0], leaf)]
    return leaf


def _problem(annotation: Any, metadata: typing.Sequence[Any]) -> str | None:
    """Why a field of this annotation and metadata is not an icon address, from what it does; None when it is one."""
    try:
        adapter = TypeAdapter(Annotated[annotation, *metadata] if metadata else annotation)
    except PydanticSchemaGenerationError as error:
        return f"it cannot be read by itself: {error}"
    original, served = _sample(annotation, ADDRESS), _sample(annotation, _served(ADDRESS))
    try:
        written = adapter.dump_python(original, mode="json", warnings=False)
    except Exception as error:  # noqa: BLE001 - whatever refuses an address is not an address field, and the gate says so
        return f"it cannot write an address: {type(error).__name__}"
    if written != served:
        return f"its JSON is {written!r}, not the served address"
    try:
        read = adapter.validate_python(served)
    except ValidationError as error:
        return f"it refuses the served address: {error.errors()[0]['type']}"
    return None if read == original else f"a served address is read as {read!r}, not as the original"


def _fields_named_as_addresses(models: typing.Iterable[type[BaseModel]]) -> Iterator[tuple[type[BaseModel], str, Any, list[Any]]]:
    for model in sorted(models, key=lambda item: (item.__module__, item.__qualname__)):
        for name, field in model.model_fields.items():
            if ADDRESS_NAME.search(name):
                yield model, name, field.annotation, field.metadata
        for name, computed in model.model_computed_fields.items():
            if ADDRESS_NAME.search(name):
                yield model, name, computed.return_type, []


def _violations(models: typing.Iterable[type[BaseModel]]) -> dict[tuple[str, str], str]:
    found = {(f"{model.__module__}.{model.__qualname__}", name): _problem(annotation, metadata) for model, name, annotation, metadata in _fields_named_as_addresses(models)}
    return {field: problem for field, problem in found.items() if problem is not None}


@pytest.fixture(scope="module")
def every_model() -> set[type[BaseModel]]:
    """Every model of the package and of the routes (answers and bodies), nested ones included; not the tools', which hold no
    address at all (ICT-027)."""
    return _all_models() - _tool_models()


def _tool_models() -> set[type[BaseModel]]:
    """Every model of the input and of the output of every tool, nested ones included."""
    found: set[type[BaseModel]] = set()
    for definition in ToolPluginRegistry.get_snapshot().definitions.values():
        _models_in(definition.service.input_type, found)
        _models_in(definition.service.output_type, found)
    return found


def test_every_field_named_as_an_icon_is_an_address_of_the_instance(every_model: set[type[BaseModel]]) -> None:
    """ICT-020: the gate."""
    found = {field: problem for field, problem in _violations(every_model).items() if field not in NOT_ADDRESSES}
    assert not found, f"{len(found)} fields hold the address of an image and do not take IconAddress (or StoredIconAddress, for a stored one of 500 characters) of backend.app.schemas.common. A name of a drawing goes in NOT_ADDRESSES, with its reason:\n" + "\n".join(
        f"  {model}.{field}: {problem}" for (model, field), problem in sorted(found.items())
    )


def test_every_exception_is_still_needed_and_says_why(every_model: set[type[BaseModel]]) -> None:
    """ICT-021: an exception whose field is gone, or became an address, leaves the list."""
    assert all(reason.strip() for reason in NOT_ADDRESSES.values())
    stale = sorted(set(NOT_ADDRESSES) - set(_violations(every_model)))
    assert not stale, f"exceptions that no longer apply, to remove: {stale}"


def test_the_gate_catches_a_plain_text_whatever_holds_it() -> None:
    """ICT-022: ``Optional``, a map, a list, a limit, a computed field, and a field that only writes or only reads."""
    writes = Annotated[str, PlainSerializer(served_icon_url, return_type=str, when_used="json")]
    reads = Annotated[str, BeforeValidator(original_icon_url)]

    class Plain(BaseModel):
        icon_url: str
        avatar_url: Optional[str] = None
        logo: str | None = Field(None, max_length=500)
        favicons: dict[str, str] = {}
        site_icons: list[str] = []
        avatars_by_user: Optional[dict[str, Optional[str]]] = None
        icon_count: int = 0
        icon_only_written: writes = ""
        icon_only_read: reads = ""
        name: str = ""

        @property
        def ignored_icon(self) -> str:
            return ""

    names = {field for _model, field in _violations([Plain])}
    assert names == set(Plain.model_fields) - {"name"}


def test_the_gate_lets_an_address_pass_whatever_holds_it() -> None:
    """ICT-023: by what the field does, with a type of this test: without it, a gate that refuses everything would look right."""
    address = Annotated[str, BeforeValidator(original_icon_url), PlainSerializer(served_icon_url, return_type=str, when_used="json")]

    class Good(BaseModel):
        icon_url: address
        avatar_url: Optional[address] = None
        favicons: dict[str, address] = {}
        site_icons: list[address] = []
        avatars_by_user: Optional[dict[str, Optional[address]]] = None

    assert _violations([Good]) == {}


def test_the_gate_reads_the_answers_and_the_bodies(every_model: set[type[BaseModel]]) -> None:
    """ICT-024: barrier: the walk still reaches a nested answer and a body."""
    reached = {model for model, _name, _annotation, _metadata in _fields_named_as_addresses(every_model)}
    assert {BRReadItem, BRUpdateItem, OnboardingWelcomeSettings, FAProviderSearchResultItem, PortfolioPlannerSourceBroker} <= reached


def _route_models() -> tuple[set[type[BaseModel]], list[tuple[str, str]]]:
    """The models the routes answer with, and the parts of a body, outside a model, whose name says «address of an image»."""
    from backend.app.main import app  # noqa: PLC0415 - the real app, as api sync reads it; imported when first needed

    answers: set[type[BaseModel]] = set()
    loose: list[tuple[str, str]] = []
    for route in _routes(app.routes):
        _models_in(route.response_model, answers)
        for extra in (route.responses or {}).values():
            _models_in(extra.get("model") if isinstance(extra, dict) else None, answers)
        loose += [(route.path, parameter.name) for parameter in route.dependant.body_params if ADDRESS_NAME.search(parameter.name)]
    return answers, loose


def test_no_answer_declares_a_length_for_an_address() -> None:
    """ICT-025: the client checks what it reads against the schema: a served address is longer than its original, and any
    limit would make a whole list unreadable."""
    answers, _loose = _route_models()
    assert {BRReadItem, UserSettingsRead} <= answers, "barrier: the walk reaches the answers"
    limited = []
    for model, name, _annotation, _metadata in _fields_named_as_addresses(answers):
        key = (f"{model.__module__}.{model.__qualname__}", name)
        declared = model.model_json_schema(mode="serialization", by_alias=False)["properties"].get(name)
        if key not in NOT_ADDRESSES and declared is not None and "maxLength" in json.dumps(declared):
            limited.append(".".join(key))
    assert limited == []


def test_no_route_takes_an_address_outside_a_model() -> None:
    """ICT-026: the gate reads models; a loose part of a body would pass unseen."""
    assert _route_models()[1] == []


def _addresses_in(models: typing.Iterable[type[BaseModel]]) -> dict[str, str]:
    """The fields of ``models`` that hold the address of an image: by their name (``NOT_ADDRESSES`` left out), or because they
    behave as one whatever their name is."""
    found: dict[str, str] = {}
    for model in models:
        place = f"{model.__module__}.{model.__qualname__}"
        fields = [(name, field.annotation, field.metadata) for name, field in model.model_fields.items()]
        fields += [(name, computed.return_type, []) for name, computed in model.model_computed_fields.items()]
        for name, annotation, metadata in fields:
            if ADDRESS_NAME.search(name) and (place, name) not in NOT_ADDRESSES:
                found[f"{place}.{name}"] = "its name says it"
            elif _problem(annotation, metadata) is None:
                found[f"{place}.{name}"] = "its JSON is signed"
    return found


def test_no_tool_takes_or_gives_the_address_of_an_icon() -> None:
    """ICT-027: a tool runs in an isolated worker, which has no business with the instance key: writing an ``IconAddress`` there
    would sign it."""
    found = _addresses_in(_tool_models())
    assert not found, "a tool's input or output holds the address of an icon. Pass the name of a drawing (in NOT_ADDRESSES, with its reason), or let the frontend or the route find the icon outside the tool, from the id:\n" + "\n".join(f"  {field}: {why}" for field, why in sorted(found.items()))


def test_the_walk_of_the_tools_reaches_their_models() -> None:
    """ICT-028: barrier: every tool's own input and output, and models nested in them."""
    tools = _tool_models()
    own = {adapted for definition in ToolPluginRegistry.get_snapshot().definitions.values() for adapted in (definition.service.input_type, definition.service.output_type) if isinstance(adapted, type) and issubclass(adapted, BaseModel)}
    assert own, "no tool was read"
    assert own < tools


def test_an_address_planted_in_a_tool_is_caught() -> None:
    """ICT-029: nested, by its name and by what it does; the texts beside it are left alone."""

    class Inner(BaseModel):
        name: str = ""
        weights: dict[str, float] = {}
        picture: Optional[_type("IconAddress")] = None

    class Outer(BaseModel):
        broker_id: int = 0
        rows: list[Inner] = []
        broker_icon: Optional[str] = None

    planted: set[type[BaseModel]] = set()
    _models_in(Outer, planted)
    assert {field.rpartition(".")[2]: why for field, why in _addresses_in(planted).items()} == {"picture": "its JSON is signed", "broker_icon": "its name says it"}


# =============================================================================
# ICT-030…031 · WRITING THE SCHEMAS SIGNS NOTHING
# =============================================================================


@pytest.fixture
def no_signature(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The key's readings from here on: each one is also an error."""
    asked: list[str] = []

    def refuse() -> bytes:
        asked.append("the key")
        raise AssertionError("the instance key was asked for")

    monkeypatch.setattr(signing, "signing_key", refuse)
    with pytest.raises(AssertionError, match="the instance key was asked for"):
        served_icon_url(ADDRESS)
    asked.clear()
    return asked


def test_the_openapi_document_signs_nothing(monkeypatch: pytest.MonkeyPatch, no_signature: list[str]) -> None:
    """ICT-030: ``api sync`` writes it on a machine that has no instance."""
    from backend.app.main import app  # noqa: PLC0415 - the real app, as api sync reads it; imported when first needed

    monkeypatch.setattr(app, "openapi_schema", None)  # FastAPI keeps the first document: a kept one would sign nothing
    schemas = app.openapi()["components"]["schemas"]
    assert "icon_url" in schemas["BRReadItem"]["properties"]
    assert no_signature == []


def test_the_tools_schemas_sign_nothing(no_signature: list[str]) -> None:
    """ICT-031: ``scripts/export_tool_contracts.py``."""
    assert export_tool_contracts_document()["components"]["schemas"]
    assert no_signature == []


# =============================================================================
# ICT-040…045 · THE ICON OF THE PORTAL
# =============================================================================


def _broker(**fields: Any) -> dict[str, Any]:
    return {"id": 7, "name": "Bank", "allow_cash_overdraft": False, "allow_asset_shorting": False, "is_active": True, "created_at": NOW, "updated_at": NOW, **fields}


def _planner_broker(**fields: Any) -> dict[str, Any]:
    return {
        "broker_id": "broker:7",
        "source_broker_id": 7,
        "name": "Bank",
        "icon_url": None,
        "portal_url": None,
        "default_import_plugin": None,
        "access_role": "OWNER",
        "ownership_share": "1",
        "observed_currencies": ["EUR"],
        "active": True,
        "allow_cash_overdraft": False,
        "allow_asset_shorting": False,
        "operating_profile_status": "not_available",
        "provenance_id": "source:broker-domain",
        **fields,
    }


WITH_A_PORTAL = pytest.mark.parametrize(("model", "payload"), [pytest.param(BRReadItem, _broker, id="broker"), pytest.param(PortfolioPlannerSourceBroker, _planner_broker, id="planner-source")])

PORTALS = {
    "site": ("https://bank.example", "https://bank.example/favicon.ico"),
    "path-query-fragment": ("https://bank.example/login/it?next=/a#top", "https://bank.example/favicon.ico"),
    "port": ("https://bank.example:8443/login", "https://bank.example:8443/favicon.ico"),
    "http": ("http://nas.home:8080/x", "http://nas.home:8080/favicon.ico"),
    "user-info": ("https://user:pw@bank.example/x", "https://bank.example/favicon.ico"),
    "upper-case": ("HTTPS://Bank.Example/Login", "https://bank.example/favicon.ico"),
    "none": (None, None),
    "empty": ("", None),
    "blank": ("   ", None),
    "no-scheme": ("bank.example/login", None),
    "no-host": ("https://", None),
    "bad-host": ("https://[bank", None),
    "bad-port": ("https://bank.example:99999/", None),
    "ftp": ("ftp://bank.example/x", None),
    "script": ("javascript:alert(1)", None),
    "backslash": ("https:\\\\bank.example\\x", None),
    "international-name": ("https://bücher.example/", None),
}


@WITH_A_PORTAL
@pytest.mark.parametrize("kind", list(PORTALS))
def test_the_icon_of_the_portal_is_its_sites_favicon(model: type[BaseModel], payload: Any, kind: str) -> None:
    """ICT-040: the original in the process, served in the JSON; ``portal_url`` as it was, everywhere."""
    portal, icon = PORTALS[kind]
    broker = model.model_validate(payload(portal_url=portal))
    assert getattr(broker, "portal_icon_url", "<no such field>") == icon
    wire = broker.model_dump(mode="json")
    assert wire["portal_icon_url"] == (None if icon is None else _served(icon))
    assert broker.portal_url == broker.model_dump()["portal_url"] == wire["portal_url"] == portal


@WITH_A_PORTAL
@pytest.mark.parametrize("portal", [None, "https://bank.example/login"])
def test_an_icon_of_the_portal_passed_in_is_overwritten(model: type[BaseModel], payload: Any, portal: str | None) -> None:
    """ICT-041: the model decides, whoever builds it."""
    broker = model.model_validate(payload(portal_url=portal, portal_icon_url="https://other.example/x.png"))
    assert broker.portal_icon_url == ("https://bank.example/favicon.ico" if portal else None)


@WITH_A_PORTAL
def test_the_answer_reads_back(model: type[BaseModel], payload: Any) -> None:
    """ICT-042: with the models' refusal of unknown fields: the tests and the clients read an answer with its own model."""
    broker = model.model_validate(payload(portal_url="https://bank.example/login", icon_url=ADDRESS))
    assert broker.portal_icon_url == "https://bank.example/favicon.ico"
    for wire in (broker.model_dump(mode="json"), json.loads(broker.model_dump_json())):
        again = model.model_validate(wire)
        assert again == broker
        assert again.model_dump(mode="json") == wire


def test_a_row_of_the_database_gets_its_portal_icon() -> None:
    """ICT-043: the broker routes read the row's attributes: it has no ``portal_icon_url``."""
    row = SimpleNamespace(**_broker(description=None, portal_url="https://bank.example/login", icon_url=None, default_import_plugin=None, opened_at=None, user_role=None, user_share_percentage=None, operating_profile=None))
    assert BRReadItem.model_validate(row).portal_icon_url == "https://bank.example/favicon.ico"


def test_the_portals_icon_is_an_answer_only() -> None:
    """ICT-044: a form cannot send it."""
    for model, rest in ((BRCreateItem, {"name": "Bank"}), (BRUpdateItem, {})):
        assert _error_types(model, {**rest, "portal_icon_url": "https://bank.example/favicon.ico"}) == [(("portal_icon_url",), "extra_forbidden")]


@WITH_A_PORTAL
def test_the_portals_icon_has_no_limit(model: type[BaseModel], payload: Any) -> None:
    """ICT-045: a long host name, as long as a name may be, is no error of a list."""
    host = ".".join(["a" * 63] * 3 + ["example"])
    assert model.model_validate(payload(portal_url=f"https://{host}/x")).portal_icon_url == f"https://{host}/favicon.ico"


# =============================================================================
# ICT-050…054 · THE ANSWERS
# =============================================================================


def _address_fields(node: Any, where: str = "") -> Iterator[tuple[str, Any]]:
    """Every icon or avatar field of an answer's JSON, wherever it is nested, with its place."""
    if isinstance(node, dict):
        for key, value in node.items():
            if ADDRESS_NAME.search(key):
                yield f"{where}.{key}", value
            yield from _address_fields(value, f"{where}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _address_fields(value, f"{where}[{index}]")


def _of(label: str) -> str:
    """An address of its own for each field, so that one read for another shows."""
    return f"https://{label}.example/x.png"


ACCOUNT = {"id": 1, "username": "ann", "email": "ann@example.com", "created_at": NOW}
#: Each answer, built from addresses on other sites as the services build it, and the original of each of its fields.
ANSWERS: dict[str, tuple[type[BaseModel], dict[str, Any], dict[str, str | None]]] = {
    "broker-list": (
        BRListResponse,
        {"items": [_broker(icon_url=_of("bank"), portal_url="https://portal.example/login")], "inaccessible": [BRDiscoveryItem(id=9, name="Theirs", icon_url=_of("theirs"))]},
        {".items[0].icon_url": _of("bank"), ".items[0].portal_icon_url": "https://portal.example/favicon.ico", ".inaccessible[0].icon_url": _of("theirs")},
    ),
    "broker-access": (BRAccessItem, {"user_id": 1, "username": "ann", "email": "ann@example.com", "role": "OWNER", "share_percentage": "1", "avatar_url": _of("ann"), "created_at": NOW}, {".avatar_url": _of("ann")}),
    "asset": (FAinfoResponse, {"id": 1, "display_name": "Fund", "currency": "EUR", "active": True, "icon_url": _of("fund")}, {".icon_url": _of("fund")}),
    "asset-metadata": (FAAssetMetadataResponse, {"asset_id": 1, "display_name": "Fund", "currency": "EUR", "icon_url": _of("fund")}, {".icon_url": _of("fund")}),
    "asset-of-the-planner": (
        PortfolioPlannerSourceAsset,
        {"asset_id": "asset:1", "source_asset_id": 1, "name": "Fund", "ticker": None, "asset_class": "ETF", "icon_url": _of("fund"), "active": True, "provenance_id": "source:market-data"},
        {".icon_url": _of("fund")},
    ),
    "search-item": (FAProviderSearchResultItem, {"identifier": "X", "identifier_type": "TICKER", "display_name": "Coin", "provider_code": "p", "icon_url": _of("coin")}, {".icon_url": _of("coin")}),
    "asset-plugin": (FAProviderInfo, {"code": "p", "name": "P", "description": "", "supports_search": True, "icon_url": _of("provider")}, {".icon_url": _of("provider")}),
    "fx-plugin": (FXProviderInfo, {"code": "FXP", "name": "P", "base_currency": "EUR", "base_currencies": ["EUR"], "description": "", "icon_url": _of("central-bank")}, {".icon_url": _of("central-bank")}),
    "import-plugin": (BRIMPluginInfo, {"code": "p", "name": "P", "description": "", "plugin_version": "1.0.0", "icon_url": _of("import")}, {".icon_url": _of("import")}),
    "enricher": (FAEnricherInfo, {"code": "p", "name": "P", "accepted_identifier_types": [], "default_priority": {}, "icon": _of("enricher")}, {".icon": _of("enricher")}),
    "plugin-settings": (PluginSettingsPluginRead, {"family": "asset", "plugin_code": "p", "plugin_name": "P", "configured": True, "fields": [], "icon_url": _of("plugin")}, {".icon_url": _of("plugin")}),
    "user-settings": (UserSettingsRead, {"language": "en", "base_currency": "EUR", "ui_preference_defaults": {"theme": "auto", "chart_line_shape": "segments"}, "avatar_url": _of("ann")}, {".avatar_url": _of("ann")}),
    "user-search": (UserSearchItem, {"id": 1, "username": "ann", "avatar_url": _of("ann")}, {".avatar_url": _of("ann")}),
    "account": (AdminUserRead, {**ACCOUNT, "is_active": True, "is_superuser": False, "protected": False, "avatar_url": _of("ann")}, {".avatar_url": _of("ann")}),
}


@pytest.mark.parametrize("kind", list(ANSWERS))
def test_an_answer_carries_no_address_of_another_site(kind: str) -> None:
    """ICT-050: each address is served, its original the one of its field, and nothing else of the JSON says where it is."""
    model, payload, originals = ANSWERS[kind]
    answer = model.model_validate(payload)
    for wire in (answer.model_dump(mode="json"), json.loads(answer.model_dump_json())):
        found = dict(_address_fields(wire))
        assert {place: stored_icon(value) for place, value in found.items()} == originals
        assert not [place for place, value in found.items() if '"http' in json.dumps(value)]
        text = json.dumps(wire)
        assert not [address for address in originals.values() if address and address in text]
        assert model.model_validate(wire).model_dump(mode="json") == wire


def _log_entries(icon: str | None) -> list[dict[str, Any]]:
    """The three kinds of line of ``scheduler_jobs.jsonl``, as they are on disk since before PV-I3: the address as stored."""
    of_an_asset = {"asset_id": 3, "name": "Fund", "icon_url": icon}
    entry = {"ts": NOW.isoformat(), "duration_s": 1.0, "status": "ok", "retry_at": None}
    history = {"assets_ok": 1, "assets_err": 0, "fx_ok": 0, "fx_err": 0}
    return [
        {**entry, "job": "current_price", "summary": {"ok": 1, "err": 0}, "items": [{**of_an_asset, "ok": True}]},
        {**entry, "job": "history_sync", "summary": history, "assets": [{**of_an_asset, "status": "ok"}], "fx": []},
        {**entry, "job": "profile_read", "summary": {"ok": 1}, "items": [{**of_an_asset, "status": "ok"}]},
    ]


def test_an_old_line_of_the_job_log_is_read_served() -> None:
    """ICT-051: the log on disk is not rewritten: the model that reads it serves the addresses."""
    wire = SchedulerLogResponse.model_validate({"entries": _log_entries(_of("fund"))}).model_dump(mode="json")
    found = dict(_address_fields(wire))
    assert {place: stored_icon(value) for place, value in found.items()} == {".entries[0].items[0].icon_url": _of("fund"), ".entries[1].assets[0].icon_url": _of("fund"), ".entries[2].items[0].icon_url": _of("fund")}


def test_a_line_without_an_icon_has_none() -> None:
    """ICT-052."""
    wire = SchedulerLogResponse.model_validate({"entries": _log_entries(None)}).model_dump(mode="json")
    assert set(dict(_address_fields(wire)).values()) == {None}


def test_after_a_restore_the_same_line_has_a_new_signature(monkeypatch: pytest.MonkeyPatch) -> None:
    """ICT-053: a restore may bring another instance key: that is why no signed address is kept. The line read again is signed
    with the new key; the old form, sent back by a page still open, still gives the original."""

    def read() -> str:
        wire = SchedulerLogResponse.model_validate({"entries": _log_entries(_of("fund"))[:1]}).model_dump(mode="json")
        return wire["entries"][0]["items"][0]["icon_url"]

    before = read()
    monkeypatch.setenv("LIBREFOLIO_INSTANCE_KEY", "another-instance-key-after-a-restore-0002")
    signing.signing_key.cache_clear()
    after = read()
    assert before != after, "the same signature with two keys, or no signature"
    assert [stored_icon(value) for value in (before, after)] == [_of("fund")] * 2
    assert signing.address_of_token(after.removeprefix(SERVED_ICON_PREFIX)) == _of("fund")
    assert signing.address_of_token(before.removeprefix(SERVED_ICON_PREFIX)) is None
    assert [BRUpdateItem(icon_url=value).icon_url for value in (before, after)] == [_of("fund")] * 2


def test_the_catalogue_of_the_enrichers_carries_no_address_of_another_site(monkeypatch: pytest.MonkeyPatch) -> None:
    """ICT-054: what ``GET /assets/enrichers`` answers, with every enricher active: a lane's server is given
    ``LIBREFOLIO_ENRICHERS_ENABLED=mockenrich``, so ICA-006 (``test_api/test_icons_api.py``) never sees a real one."""
    monkeypatch.delenv("LIBREFOLIO_ENRICHERS_ENABLED", raising=False)
    declared = {code: EnricherRegistry.get_plugin_instance(code).icon for code in EnricherRegistry.list_plugin_codes() if not EnricherRegistry.get_plugin(code).test_only}
    assert any(is_external(icon) for icon in declared.values()), f"barrier: no enricher declares an icon on another site: {declared}"

    wire = json.loads(enrichers_catalogue().model_dump_json())

    listed = {row["code"]: stored_icon(row["icon"]) for row in wire["enrichers"] if row["code"] in declared}
    assert listed == declared
    assert not [place for place, icon in _address_fields(wire) if is_external(icon)]
