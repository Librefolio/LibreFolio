"""While other processes compute the held assets' indicators, the AI Export builds the sections that do not wait for them.

``ai_export/build_ahead.py`` changes when a section is built, never what comes out: the same sections, the same error, the
same diagnostics as an export built in one row. Here the sections are stand-ins and the series are a promise the test
keeps when it wants; real processes and a real database are in ``test_ai_export_processes.py``, and which real sections
wait for the series is checked in ``test_ai_export_components_portfolio_broker_integration.py``.

Isolation: PURE. No database, no process, no network.
"""

from __future__ import annotations

import asyncio
import itertools
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

import pytest
from pydantic import BaseModel
from structlog.testing import capture_logs

from backend.app.services.ai_export import build_ahead
from backend.app.services.ai_export.build_ahead import sections_built_ahead
from backend.app.services.ai_export.components.registry import ComponentRegistry
from backend.app.services.ai_export.components.spec import ComponentSpec
from backend.app.services.ai_export.components.types import BuildScope, DetailLevel, Domain, PeriodBehavior, ResourceKey
from backend.app.services.ai_export.composer import Composer
from backend.app.services.ai_export.datasets.spec import DatasetSpec
from backend.app.services.ai_export.dependencies import BuildContext, RequiredComponentBuildError, build_bucket_plan_for_scope
from backend.test_scripts.test_services.test_ai_export_runtime_service import _analysis, _portfolio_analysis_request, _service, _session_with_accessible_brokers

GUARD_SECONDS = 5.0
_SERIES = ResourceKey("test.series", str)


class _Payload(BaseModel):
    text: str


@dataclass(frozen=True)
class _Section:
    name: str
    waits: bool = False
    required: bool = True
    works: bool = True
    needs: tuple[str, ...] = ()


@dataclass
class _Export:
    """The stand-in for one export: its sections, and the series other processes compute."""

    built: list[str] = field(default_factory=list)
    start_ended_by: str | None = None
    #: What it did before the first section: «start» the processes, «read» the rows.
    steps: list[str] = field(default_factory=list)
    series_ended_by: str | None = None
    ready: asyncio.Event = field(default_factory=asyncio.Event)
    read_works: bool = True
    shared_out: bool = True
    starts_early: bool = True
    start_works: bool = True

    async def start(self, context: BuildContext) -> asyncio.Task[None] | None:
        """The processes that start meanwhile: they take longer than any test, unless somebody ends them."""

        async def _starting() -> None:
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                self.start_ended_by = "cancelled"
                raise

        def _moved() -> int:
            raise RuntimeError("the assets moved cannot be counted") from OSError("the disk cannot be read")

        self.steps.append("start")
        if not self.start_works:
            await context.resource(ResourceKey("test.assets_moved", int), _moved)
        starting = asyncio.create_task(_starting()) if self.starts_early else None
        await asyncio.sleep(0)
        return starting

    async def read(self, _context: BuildContext) -> bool:
        self.steps.append("read")
        if not self.read_works:
            raise RuntimeError("the rows cannot be read")
        return self.shared_out

    async def series(self, context: BuildContext) -> str:
        async def _computed() -> str:
            if not self.read_works:
                raise RuntimeError("the rows cannot be read")
            try:
                await self.ready.wait()
            except asyncio.CancelledError:
                self.series_ended_by = "cancelled"
                raise
            self.series_ended_by = "itself"
            return "series"

        return await context.resource(_SERIES, _computed)

    def spec(self, section: _Section) -> ComponentSpec:
        async def _build(context, dependencies) -> _Payload:
            self.built.append(section.name)
            series = await self.series(context) if section.waits else ""
            if not section.works:
                raise RuntimeError(f"{section.name} failed")
            return _Payload(text=" ".join([section.name, series, *(envelope.payload["text"] for envelope in dependencies.values())]))

        return ComponentSpec(
            component_id=f"portfolio.{section.name}",
            version=1,
            domains=frozenset({Domain.PORTFOLIO}),
            output_model=_Payload,
            builder=_build,
            dependencies=tuple(f"portfolio.{name}" for name in section.needs),
            period_behavior=PeriodBehavior.WINDOWED,
            reads_held_series=section.waits,
        )


@pytest.fixture
def exports(monkeypatch: pytest.MonkeyPatch) -> Callable[..., _Export]:
    """A new export, whose series other processes compute unless the test says otherwise."""

    def _new(processes: int = 3, **changes) -> _Export:
        export = _Export(**changes)
        monkeypatch.setattr(build_ahead, "processes_for", lambda _assets: processes)
        monkeypatch.setattr(build_ahead, "get_the_processes_ready", export.start)
        monkeypatch.setattr(build_ahead, "read_held_series", export.read)
        monkeypatch.setattr(build_ahead, "load_held_series", export.series)
        return export

    return _new


def _dataset(name: str, sections: tuple[_Section, ...], detail_levels: frozenset[DetailLevel] = frozenset(DetailLevel)) -> DatasetSpec:
    ids = {section.name: f"portfolio.{section.name}" for section in sections}
    return DatasetSpec(
        dataset_id=f"portfolio.{name}",
        version=1,
        domain=Domain.PORTFOLIO,
        display_i18n_key=f"aiExport.dataset.portfolio.{name}.display",
        description_i18n_key=f"aiExport.dataset.portfolio.{name}.description",
        icon="database",
        applicability_code="always_applicable",
        applicable_pages=(Domain.PORTFOLIO.value,),
        required_component_ids=tuple(ids[section.name] for section in sections if section.required),
        optional_component_ids=tuple(ids[section.name] for section in sections if not section.required),
        section_order=tuple(ids.values()),
        technical_requirements=(),
        period_semantics=PeriodBehavior.WINDOWED,
        supported_detail_levels=detail_levels,
    )


def _registry(export: _Export, *sections: _Section) -> ComponentRegistry:
    return ComponentRegistry([export.spec(section) for section in {section.name: section for section in sections}.values()])


def _context(registry: ComponentRegistry) -> BuildContext:
    scope = BuildScope(
        request_id="ahead",
        user_id=1,
        domain=Domain.PORTFOLIO,
        detail_level=DetailLevel.STANDARD,
        period_start=date(2026, 1, 1),
        period_end=date(2026, 3, 31),
        target_currency="EUR",
        broker_scope=(1,),
    )
    return BuildContext(registry, request_id=scope.request_id, scope=scope, bucket_plan=build_bucket_plan_for_scope(scope))


async def _composed(context: BuildContext, datasets: list[DatasetSpec]) -> list:
    """What an export makes of these datasets: its sections, or the error it ends with, and its diagnostics."""
    composer, sections = Composer(), []
    try:
        for dataset in datasets:
            composition = await composer.compose_dataset(dataset, context, detail_level=DetailLevel.STANDARD)
            sections += [(envelope.component_id, envelope.payload["text"]) for envelope in composition.sections]
    except RequiredComponentBuildError as error:
        sections = [error.component_id, str(error)]
    return [sections, [(diagnostic.component_id, diagnostic.reason) for diagnostic in context.diagnostics]]


async def _until(condition: Callable[[], object]) -> None:
    async with asyncio.timeout(GUARD_SECONDS):
        while not condition():
            await asyncio.sleep(0)


# =============================================================================
# THE SAME ANSWER
# =============================================================================


@pytest.mark.asyncio
async def test_whatever_fails_the_answer_is_the_one_of_an_export_built_in_one_row(exports):
    """Three sections, each of them one that waits for the series or not, required or not, working or not: 512 exports."""
    failed = 0
    for kinds in itertools.product(itertools.product((True, False), repeat=3), repeat=3):
        sections = tuple(_Section(name, *kind) for name, kind in zip(("first", "second", "third"), kinds, strict=True))
        told = []
        for processes in (1, 3):
            export = exports(processes)
            export.ready.set()
            context, dataset = _context(_registry(export, *sections)), _dataset("one", sections)
            async with asyncio.timeout(GUARD_SECONDS), sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
                told.append(await _composed(context, [dataset]))
            assert len(export.built) == len(set(export.built)), "a section was built twice"
        assert told[0] == told[1], sections
        failed += isinstance(told[0][0][0], str) if told[0][0] else 0
    assert failed > 100, "barrier: many of them ended with an error"


@pytest.mark.asyncio
async def test_two_datasets_that_share_a_section_give_the_same_answer(exports):
    shared = _Section("shared", required=False, works=False)
    first = (_Section("summary"), shared, _Section("prices", waits=True))
    second = (shared, _Section("lots", needs=("summary",)), _Section("snapshot", needs=("prices",)))
    told, built = [], []
    for processes in (1, 3):
        export = exports(processes)
        export.ready.set()
        context, datasets = _context(_registry(export, *first, *second)), [_dataset("one", first), _dataset("two", second)]
        async with sections_built_ahead(context, datasets, detail_level=DetailLevel.STANDARD):
            told.append(await _composed(context, datasets))
        built.append(export.built)
    assert told[0] == told[1]
    assert told[0][1] == [("portfolio.shared", "shared failed")], "told once, by the composition"
    assert built == [["summary", "shared", "prices", "lots", "snapshot"], ["summary", "shared", "lots", "prices", "snapshot"]]


@pytest.mark.asyncio
async def test_rows_that_cannot_be_read_are_the_error_of_the_section_that_needs_them(exports):
    sections = (_Section("summary"), _Section("prices", waits=True), _Section("lots"))
    told, built = [], []
    for processes in (1, 3):
        export = exports(processes, read_works=False)
        context, dataset = _context(_registry(export, *sections)), _dataset("one", sections)
        async with sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
            told.append(await _composed(context, [dataset]))
        built.append(export.built)
    assert told[0] == told[1] and told[0][0][0] == "portfolio.prices"
    assert built[0] == built[1] == ["summary", "prices"], "nothing after the section that failed"


@pytest.mark.asyncio
async def test_a_start_that_fails_costs_the_time_it_would_have_saved_and_nothing_else(exports):
    sections = (_Section("prices", waits=True), _Section("summary"))
    export = exports(start_works=False)
    export.ready.set()
    context, dataset = _context(_registry(export, *sections)), _dataset("one", sections)
    with capture_logs() as said:
        async with sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
            assert export.steps == ["start", "read"] and export.built == ["summary"], "the rest goes on as if it had not been tried"
            assert await _composed(context, [dataset]) == [[("portfolio.prices", "prices series"), ("portfolio.summary", "summary ")], []]
    [line] = said
    assert (line["log_level"], line["error_type"]) == ("warning", "OSError"), "the failure, not its wrapper"
    assert str(line["exc_info"]) == "the assets moved cannot be counted"


# =============================================================================
# MEANWHILE
# =============================================================================


@pytest.mark.asyncio
async def test_the_sections_that_do_not_wait_are_built_while_the_series_are_computed(exports):
    sections = (_Section("prices", waits=True), _Section("summary"), _Section("snapshot", needs=("prices",)), _Section("lots", required=False, works=False), _Section("risk"))
    export = exports()
    context, dataset = _context(_registry(export, *sections)), _dataset("one", sections)
    async with asyncio.timeout(GUARD_SECONDS), sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
        assert export.built == ["summary", "lots", "risk"], "in the order of the text, past the optional one that failed"
        assert export.steps == ["start", "read"], "the processes first: they start while the rows are read"
        assert export.series_ended_by is None and context.diagnostics == []
        composing = asyncio.create_task(_composed(context, [dataset]))
        await _until(lambda: export.built[-1] == "prices")
        export.ready.set()
        composed, _ = await composing
    assert [component_id for component_id, _ in composed] == ["portfolio.prices", "portfolio.summary", "portfolio.snapshot", "portfolio.risk"]


@pytest.mark.asyncio
async def test_the_building_stops_at_the_first_section_the_export_cannot_do_without(exports):
    sections = (_Section("prices", waits=True), _Section("summary", works=False), _Section("lots"))
    export = exports()
    context, dataset = _context(_registry(export, *sections)), _dataset("one", sections)
    async with sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
        assert export.built == ["summary"]


@pytest.mark.asyncio
@pytest.mark.parametrize("ended_by", ["an error", "a cancel while composing", "a cancel while building ahead"])
async def test_an_export_that_ends_before_the_series_ends_them(ended_by: str, exports, monkeypatch):
    export = exports()
    held = asyncio.Event()

    async def _held(_component_id: str) -> bool:
        await held.wait()
        return True

    sections = (_Section("summary", works=ended_by != "an error"), _Section("prices", waits=True))
    context, dataset = _context(_registry(export, *sections)), _dataset("one", sections)
    if ended_by == "a cancel while building ahead":
        monkeypatch.setattr(context, "built", _held)

    async def _whole() -> list:
        async with sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
            return await _composed(context, [dataset])

    whole = asyncio.create_task(_whole())
    if ended_by == "an error":
        assert (await whole)[0][0] == "portfolio.summary"
    else:
        await _until(lambda: _SERIES.name in context._resolving_resources)
        whole.cancel()
        with pytest.raises(asyncio.CancelledError):
            await whole
    assert export.series_ended_by in ("cancelled", None) and export.start_ended_by == "cancelled" and not export.ready.is_set()
    assert len(asyncio.all_tasks()) == 1, "nothing of the export is left at work"


# =============================================================================
# WHEN THERE IS NOTHING TO GAIN
# =============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "processes, waits, shared_out, detail_levels, steps",
    [
        pytest.param(1, True, True, frozenset(DetailLevel), [], id="the-server-alone"),
        pytest.param(3, False, True, frozenset(DetailLevel), [], id="nobody-reads-the-series"),
        pytest.param(3, True, False, frozenset(DetailLevel), ["start", "read"], id="too-few-assets"),
        pytest.param(3, True, True, frozenset({DetailLevel.FULL}), [], id="a-detail-the-composition-refuses"),
    ],
)
async def test_nothing_is_built_ahead(processes: int, waits: bool, shared_out: bool, detail_levels, steps: list[str], exports):
    sections = (_Section("prices", waits=waits), _Section("summary"))
    export = exports(processes, shared_out=shared_out)
    context, dataset = _context(_registry(export, *sections)), _dataset("one", sections, detail_levels)
    async with sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
        assert export.built == [] and export.steps == steps
        assert export.start_ended_by == ("cancelled" if steps else None), "processes that started for nothing are ended before the composition"


@pytest.mark.asyncio
@pytest.mark.parametrize("read_works", [True, False])
async def test_an_export_whose_processes_do_not_start_early_is_built_the_same(read_works: bool, exports):
    sections = (_Section("prices", waits=True), _Section("summary"))
    export = exports(starts_early=False, read_works=read_works)
    context, dataset = _context(_registry(export, *sections)), _dataset("one", sections)
    async with sections_built_ahead(context, [dataset], detail_level=DetailLevel.STANDARD):
        assert export.built == (["summary"] if read_works else [])


# =============================================================================
# IN THE EXPORT
# =============================================================================


@pytest.mark.asyncio
async def test_an_analysis_builds_ahead_the_datasets_it_cannot_do_without(exports):
    """The service's own road: the lots of a second dataset are built while the prices of the first are computed."""
    first, second = (_Section("summary"), _Section("prices", waits=True)), (_Section("lots"),)
    export = exports()
    components = tuple(export.spec(section) for section in (*first, *second))
    datasets = (_dataset("overview_and_history", first), _dataset("fifo", second))
    analysis = _analysis("portfolio.review", Domain.PORTFOLIO, tuple(dataset.dataset_id for dataset in datasets))
    service = _service(_session_with_accessible_brokers([1]), components, datasets, (analysis,))
    building = asyncio.create_task(service.build_snapshot(1, _portfolio_analysis_request()))
    try:
        await _until(lambda: "lots" in export.built or building.done())
        assert not building.done() and "prices" not in export.built[: export.built.index("lots")]
        export.ready.set()
        async with asyncio.timeout(GUARD_SECONDS):
            snapshot = await building
    finally:
        building.cancel()
    assert [section.component_id for section in snapshot.sections] == ["portfolio.summary", "portfolio.prices", "portfolio.lots"]
