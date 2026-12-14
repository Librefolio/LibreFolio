"""Signal annotations as discrete events: conversion, detail-owned selection and the bucketed payload."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from backend.app.schemas.signals.result import SignalResult
from backend.app.schemas.signals.vocabulary import SignalStatus
from backend.app.services.ai_export.components.technical_payloads import (
    TechnicalEventBucket,
    TechnicalEventPayload,
    TechnicalEventSelectionSummary,
    TechnicalEventsPayload,
    TechnicalNumericBounds,
)
from backend.app.services.ai_export.components.technical_shared.bundles import HistoryPublication
from backend.app.services.ai_export.components.types import DetailLevel
from backend.app.services.ai_export.dependencies import (
    BuildContext,
)
from backend.app.services.ai_export.temporal.aggregators import (
    assign_discrete_events,
)
from backend.app.services.ai_export.temporal.points import (
    DiscreteEvent,
)
from backend.app.services.ai_export.temporal.policy import (
    BucketDetailLevel,
    EventSelectionPolicy,
)
from backend.app.services.signals.registry import SignalPluginRegistry

EVENT_SELECTION_MINIMUM_LATEST = 20
EVENT_SELECTION_RECENT_WINDOW_DAYS = 30


def _annotation_semantic_description(signal_code: str, annotation) -> str:
    plugin_class = SignalPluginRegistry.get_plugin(signal_code)
    base_description = plugin_class.describe_for_ai().semantic_description if plugin_class is not None else signal_code
    return f"{base_description} ({annotation.annotation_type}: {annotation.key})"


def _source_numeric_bounds(
    source: object,
    result_by_instance: Mapping[str, SignalResult],
) -> TechnicalNumericBounds | None:
    if not isinstance(source, Mapping) or source.get("kind") not in {"signal", "band"}:
        return None
    instance_id = source.get("instance_id")
    series_key = source.get("series_key")
    if not isinstance(instance_id, str) or not isinstance(series_key, str):
        return None
    result = result_by_instance.get(instance_id)
    if result is None:
        return None
    plugin_class = SignalPluginRegistry.get_plugin(result.signal_code)
    if plugin_class is None:
        return None
    output_spec = next((spec for spec in plugin_class.output_specs if spec.key == series_key), None)
    if output_spec is None or (output_spec.axis.minimum is None and output_spec.axis.maximum is None):
        return None
    return TechnicalNumericBounds(
        minimum=output_spec.axis.minimum,
        maximum=output_spec.axis.maximum,
    )


def _annotation_value_bounds(
    annotation,
    result_by_instance: Mapping[str, SignalResult],
) -> dict[str, TechnicalNumericBounds]:
    metadata = annotation.metadata
    if annotation.annotation_type == "line_crossover":
        pairs = (("left", metadata.get("left")), ("right", metadata.get("right")))
    elif annotation.annotation_type == "threshold_crossing":
        source = metadata.get("source")
        pairs = (("value", source), ("threshold", source))
    else:
        pairs = ()
    return {key: bounds for key, source in pairs if (bounds := _source_numeric_bounds(source, result_by_instance)) is not None}


def signal_results_to_discrete_events(
    results: Sequence[SignalResult],
    *,
    entity_id: str,
    asset_id: int | None = None,
    publication: HistoryPublication | None = None,
) -> tuple[DiscreteEvent, ...]:
    """Converts every OK/PARTIAL result's preserved annotations into `DiscreteEvent`s, verbatim.

    Dedup key is ``(entity_id, instance_id, annotation_key, date)`` -
    deterministic and stable across rebuilds of the same request; never
    averages/merges/limits (requirement 4). With a ``publication`` (a history
    component), only the instances it lists give events; the value bounds still
    read every result.
    """
    events: list[DiscreteEvent] = []
    result_by_instance = {result.instance_id: result for result in results}
    for result in results:
        if result.status not in (SignalStatus.OK, SignalStatus.PARTIAL):
            continue
        if publication is not None and not publication.lists(result.instance_id):
            continue
        for annotation in result.annotations:
            payload: dict[str, object] = {
                "entity_id": entity_id,
                "key": annotation.key,
                "annotation_type": annotation.annotation_type,
                "signal_code": result.signal_code,
                "semantic_description": _annotation_semantic_description(result.signal_code, annotation),
                "direction": annotation.direction.value if annotation.direction is not None else None,
                "values": {key: float(value) for key, value in annotation.values.items()},
                "value_bounds": {
                    key: bounds.model_dump(mode="json", exclude_none=True)
                    for key, bounds in _annotation_value_bounds(
                        annotation,
                        result_by_instance,
                    ).items()
                },
            }
            if asset_id is not None:
                payload["asset_id"] = asset_id
            dedup_key = (
                entity_id,
                result.instance_id,
                annotation.key,
                annotation.date.isoformat(),
            )
            events.append(DiscreteEvent(date=annotation.date, dedup_key=dedup_key, payload=payload))
    return tuple(events)


@dataclass(frozen=True, slots=True)
class SelectedTechnicalEvents:
    events: tuple[DiscreteEvent, ...]
    summaries: tuple[TechnicalEventSelectionSummary, ...]
    detected_count: int


def select_technical_events(
    events: Sequence[DiscreteEvent],
    *,
    snapshot_as_of: date,
    detail_level: DetailLevel = DetailLevel.FULL,
) -> SelectedTechnicalEvents:
    """Apply the detail-owned complete-recent-window/minimum-latest policy."""
    event_policy = EventSelectionPolicy.for_detail_level(BucketDetailLevel(detail_level.value))
    deduplicated: dict[object, DiscreteEvent] = {}
    for event in events:
        deduplicated.setdefault(event.dedup_key, event)

    grouped: dict[tuple[str, str], list[DiscreteEvent]] = {}
    for event in deduplicated.values():
        if not isinstance(event.payload, Mapping):
            raise TypeError("technical event payload must be a mapping")
        entity_id = event.payload.get("entity_id")
        annotation_key = event.payload.get("key")
        if not isinstance(entity_id, str) or not entity_id:
            raise ValueError("technical event payload requires entity_id")
        if not isinstance(annotation_key, str) or not annotation_key:
            raise ValueError("technical event payload requires annotation key")
        grouped.setdefault((entity_id, annotation_key), []).append(event)

    recent_boundary = snapshot_as_of - timedelta(days=event_policy.complete_recent_window_days)
    selected: list[DiscreteEvent] = []
    summaries: list[TechnicalEventSelectionSummary] = []
    for entity_id, annotation_key in sorted(grouped):
        detected = sorted(
            grouped[(entity_id, annotation_key)],
            key=lambda event: (event.date, repr(event.dedup_key)),
            reverse=True,
        )
        recent_count = sum(event.date >= recent_boundary for event in detected)
        exported_count = min(
            len(detected),
            max(event_policy.minimum_latest_events_per_annotation, recent_count),
        )
        exported = detected[:exported_count]
        selected.extend(exported)
        directions = Counter(event.payload.get("direction") for event in detected if isinstance(event.payload, Mapping))
        summaries.append(
            TechnicalEventSelectionSummary(
                entity_id=entity_id,
                annotation_key=annotation_key,
                detected_count=len(detected),
                recent_window_count=recent_count,
                exported_count=exported_count,
                selection_applied=exported_count < len(detected),
                oldest_detected_event_date=detected[-1].date,
                newest_detected_event_date=detected[0].date,
                oldest_exported_event_date=exported[-1].date,
                newest_exported_event_date=exported[0].date,
                upward_count=directions["up"],
                downward_count=directions["down"],
            )
        )

    selected.sort(
        key=lambda event: (
            event.date,
            str(event.payload.get("entity_id")),
            str(event.payload.get("key")),
            repr(event.dedup_key),
        )
    )
    return SelectedTechnicalEvents(
        events=tuple(selected),
        summaries=tuple(summaries),
        detected_count=len(deduplicated),
    )


def build_events_payload(
    events: Sequence[DiscreteEvent],
    context: BuildContext,
    *,
    publication: HistoryPublication | None = None,
) -> TechnicalEventsPayload:
    plan = context.bucket_plan
    if plan is None:
        raise ValueError("event payload construction requires bucket_plan")
    selection = select_technical_events(
        events,
        snapshot_as_of=plan.end,
        detail_level=context.scope.detail_level if context.scope is not None else DetailLevel.FULL,
    )
    assignments = assign_discrete_events(selection.events, plan)
    buckets: list[TechnicalEventBucket] = []
    exported_total = 0
    for assignment in assignments:
        event_payloads = tuple(TechnicalEventPayload(date=event.date, **event.payload) for event in assignment.events)
        buckets.append(
            TechnicalEventBucket(
                start_date=assignment.bucket.start_date,
                end_date=assignment.bucket.end_date,
                calendar_days=assignment.bucket.day_count,
                events=event_payloads,
                event_count=assignment.event_count,
            )
        )
        exported_total += assignment.event_count
    context.register_event_selection()
    return TechnicalEventsPayload(
        buckets=tuple(buckets),
        detected_event_count=selection.detected_count,
        exported_event_count=exported_total,
        selection_summaries=selection.summaries,
        compact_unlisted_event_instance_ids=publication.compact_unlisted_event_instance_ids if publication is not None else None,
    )
