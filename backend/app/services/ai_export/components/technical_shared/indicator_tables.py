"""One row-oriented table per available curated signal instance."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal

from backend.app.schemas.signals.outputs import SignalAreaSeries, SignalBandSeries, SignalBarSeries, SignalLineSeries
from backend.app.schemas.signals.result import SignalResult
from backend.app.schemas.signals.vocabulary import SignalBandComponent, SignalStatus
from backend.app.services.ai_export.components.technical_payloads import (
    IndicatorBucketRow,
    IndicatorOutputColumn,
    IndicatorTablePayload,
    TechnicalDatedValue,
    TechnicalIndicatorCell,
    TechnicalRangeValueCell,
    TechnicalSingleValueCell,
)
from backend.app.services.ai_export.dependencies import (
    BuildContext,
    build_indicator_bucket_plan_for_scope,
)
from backend.app.services.ai_export.temporal.aggregators import (
    BandBucketStatistics,
    DatedValue,
    ScalarBucketStatistics,
    aggregate_scalar_statistics,
    aggregate_signal_buckets,
)
from backend.app.services.ai_export.temporal.plan import Bucket, BucketPlan
from backend.app.services.ai_export.temporal.points import (
    BandObservedPoint,
    ObservedPoint,
)
from backend.app.services.ai_export.temporal.policy import (
    BucketDetailLevel,
    indicator_history_row_limit,
)
from backend.app.services.signals.registry import SignalPluginRegistry


def _technical_dated_value(value: DatedValue | None) -> TechnicalDatedValue | None:
    if value is None:
        return None
    return TechnicalDatedValue(value=float(value.value), date=value.observed_date)


def _technical_cell(
    statistics: ScalarBucketStatistics,
) -> TechnicalSingleValueCell | TechnicalRangeValueCell | None:
    if statistics.observation_count == 0:
        return None
    if statistics.observation_count == 1:
        assert statistics.last is not None
        return TechnicalSingleValueCell(
            value=float(statistics.last.value),
            date=statistics.last.observed_date,
        )
    assert statistics.first is not None
    assert statistics.minimum is not None
    assert statistics.maximum is not None
    assert statistics.last is not None
    return TechnicalRangeValueCell(
        observation_count=statistics.observation_count,
        first=_technical_dated_value(statistics.first),
        min=_technical_dated_value(statistics.minimum),
        max=_technical_dated_value(statistics.maximum),
        last=_technical_dated_value(statistics.last),
    )


def _bucket_index_by_date(plan: BucketPlan) -> dict[date, int]:
    result: dict[date, int] = {}
    for bucket in plan.buckets:
        current = bucket.start_date
        while current <= bucket.end_date:
            result[current] = bucket.index
            current += timedelta(days=1)
    return result


def _latest_observed_value(points: Sequence[ObservedPoint]) -> TechnicalDatedValue | None:
    if not points:
        return None
    latest = max(points, key=lambda point: point.date)
    return TechnicalDatedValue(value=float(latest.value), date=latest.date)


def _scalar_series_points(
    series: SignalLineSeries | SignalAreaSeries | SignalBarSeries,
) -> tuple[ObservedPoint, ...]:
    return tuple(ObservedPoint(date=point.date, value=Decimal(str(point.value))) for point in series.points if point.value is not None)


def _band_series_points(series: SignalBandSeries) -> tuple[BandObservedPoint, ...]:
    return tuple(
        BandObservedPoint(
            date=point.date,
            lower=(Decimal(str(point.lower)) if point.lower is not None else None),
            middle=(Decimal(str(point.middle)) if point.middle is not None else None),
            upper=(Decimal(str(point.upper)) if point.upper is not None else None),
        )
        for point in series.points
        if any(value is not None for value in (point.lower, point.middle, point.upper))
    )


def build_indicator_table_payloads(  # noqa: C901 — flat payload packing, per-series-type dispatch
    results: Sequence[SignalResult],
    context: BuildContext,
) -> tuple[IndicatorTablePayload, ...]:
    """Build one row-oriented table per available curated signal instance.

    Only `OK`/`PARTIAL` results with at least one series are surfaced.
    Each plugin resolves its own AI Export temporal class from normalized
    parameters. Multi-output signals share one row per class/detail bucket;
    band components become independent lower/middle/upper columns with
    truthful dated stats. Full-period summary/latest values are computed before
    temporal reduction and therefore do not change with detail/class density.
    `UNAVAILABLE`/`FAILED` results are silently omitted (requirement 7,
    "partial success"), never replaced with a placeholder.
    """

    scope = context.scope
    if scope is None:
        raise ValueError("indicator table construction requires BuildContext.scope")
    payloads: list[IndicatorTablePayload] = []
    for result in results:
        if result.status not in (SignalStatus.OK, SignalStatus.PARTIAL) or not result.series:
            continue
        plugin_class = SignalPluginRegistry.get_plugin(result.signal_code)
        if plugin_class is None:
            raise ValueError(f"unknown signal plugin in AI Export result: {result.signal_code}")
        temporal_class = plugin_class.resolve_ai_export_temporal_class(result.normalized_params)
        plan = build_indicator_bucket_plan_for_scope(scope, temporal_class)
        date_to_bucket = _bucket_index_by_date(plan)
        summary_plan = BucketPlan(
            start=plan.start,
            end=plan.end,
            policy=plan.policy,
            buckets=(
                Bucket(
                    index=0,
                    start_date=plan.start,
                    end_date=plan.end,
                ),
            ),
        )
        ai_description = plugin_class.describe_for_ai()
        output_specs = {output.key: output for output in plugin_class.output_specs}
        output_descriptions = {output.key: output for output in ai_description.outputs}
        columns: list[IndicatorOutputColumn] = []
        period_summary: dict[str, TechnicalIndicatorCell | None] = {}
        cells_by_bucket: list[dict[str, object]] = [{} for _bucket in plan.buckets]
        observed_dates_by_bucket: list[set[date]] = [set() for _bucket in plan.buckets]

        for series in result.series:
            output_spec = output_specs.get(series.key)
            output_description = output_descriptions.get(series.key)
            if output_spec is None or output_description is None:
                raise ValueError(f"{result.signal_code}.{series.key} is missing plugin-owned output metadata")
            if isinstance(series, SignalBandSeries):
                points = _band_series_points(series)
                aggregates = aggregate_signal_buckets(
                    output_spec.aggregation_profile,
                    points,
                    plan,
                )
                if any(not isinstance(aggregate, BandBucketStatistics) for aggregate in aggregates):
                    raise TypeError("band aggregation returned a non-band result")
                for point in points:
                    observed_dates_by_bucket[date_to_bucket[point.date]].add(point.date)
                for component in SignalBandComponent:
                    component_points = tuple(
                        ObservedPoint(
                            date=point.date,
                            value=value,
                        )
                        for point in points
                        if (value := getattr(point, component.value)) is not None
                    )
                    column_key = f"{series.key}.{component.value}"
                    columns.append(
                        IndicatorOutputColumn(
                            column_key=column_key,
                            output_key=series.key,
                            component=component,
                            semantic_id=output_description.semantic_id,
                            semantic_description=output_description.semantic_description,
                            unit=output_description.unit.value,
                            kind=series.kind,
                            aggregation_profile=output_spec.aggregation_profile,
                            minimum=output_spec.axis.minimum,
                            maximum=output_spec.axis.maximum,
                            latest=_latest_observed_value(component_points),
                        )
                    )
                    period_summary[column_key] = _technical_cell(
                        aggregate_scalar_statistics(
                            component_points,
                            summary_plan,
                        )[0]
                    )
                    for index, aggregate in enumerate(aggregates):
                        cells_by_bucket[index][column_key] = _technical_cell(getattr(aggregate, component.value))
            elif isinstance(series, (SignalLineSeries, SignalAreaSeries, SignalBarSeries)):
                points = _scalar_series_points(series)
                aggregates = aggregate_signal_buckets(
                    output_spec.aggregation_profile,
                    points,
                    plan,
                )
                if any(not isinstance(aggregate, ScalarBucketStatistics) for aggregate in aggregates):
                    raise TypeError("scalar aggregation returned a non-scalar result")
                for point in points:
                    observed_dates_by_bucket[date_to_bucket[point.date]].add(point.date)
                column_key = series.key
                columns.append(
                    IndicatorOutputColumn(
                        column_key=column_key,
                        output_key=series.key,
                        semantic_id=output_description.semantic_id,
                        semantic_description=output_description.semantic_description,
                        unit=output_description.unit.value,
                        kind=series.kind,
                        aggregation_profile=output_spec.aggregation_profile,
                        minimum=output_spec.axis.minimum,
                        maximum=output_spec.axis.maximum,
                        latest=_latest_observed_value(points),
                    )
                )
                period_summary[column_key] = _technical_cell(aggregate_scalar_statistics(points, summary_plan)[0])
                for index, aggregate in enumerate(aggregates):
                    cells_by_bucket[index][column_key] = _technical_cell(aggregate)
            else:
                raise TypeError(f"unsupported SignalSeries type for AI Export: {type(series).__name__}")

        if not columns:
            continue
        source_rows = tuple(
            IndicatorBucketRow(
                start_date=bucket.start_date,
                end_date=bucket.end_date,
                calendar_days=bucket.day_count,
                observation_count=len(observed_dates_by_bucket[index]),
                cells=cells_by_bucket[index],
            )
            for index, bucket in enumerate(plan.buckets)
        )
        nonempty_rows = tuple(row for row in source_rows if row.observation_count > 0)
        history_limit = indicator_history_row_limit(BucketDetailLevel(scope.detail_level.value))
        rows = _uniform_sample_rows(nonempty_rows, history_limit)
        payloads.append(
            IndicatorTablePayload(
                instance_id=result.instance_id,
                signal_code=result.signal_code,
                temporal_class=temporal_class,
                semantic_id=ai_description.semantic_id,
                semantic_description=ai_description.semantic_description,
                category=ai_description.category.value,
                result_status=result.status,
                partial_reason_code=(result.availability.reason_code.value if result.status == SignalStatus.PARTIAL and result.availability is not None and result.availability.reason_code is not None else None),
                columns=tuple(columns),
                period_summary=period_summary,
                source_bucket_count=len(source_rows),
                source_nonempty_row_count=len(nonempty_rows),
                rows=rows,
            )
        )
        context.register_indicator_sampling(
            signal_instance_id=result.instance_id,
            signal_code=result.signal_code,
            temporal_class=temporal_class,
            bucket_plan=plan,
        )
    return tuple(payloads)


def _uniform_sample_rows(
    rows: Sequence[IndicatorBucketRow],
    limit: int | None,
) -> tuple[IndicatorBucketRow, ...]:
    if limit is None or len(rows) <= limit:
        return tuple(rows)
    indexes = {(2 * index * (len(rows) - 1) + (limit - 1)) // (2 * (limit - 1)) for index in range(limit)}
    return tuple(rows[index] for index in sorted(indexes))
