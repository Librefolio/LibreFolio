"""FX rate endpoints (``/fx/currencies``): provider sync, manual upsert and delete, bulk conversion."""

import asyncio
import re
from datetime import date, timedelta
from decimal import Decimal
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.auth import get_current_user
from backend.app.db.models import User
from backend.app.db.session import get_session_generator
from backend.app.logging_config import get_logger
from backend.app.schemas.common import BackwardFillInfo, Currency, DateRangeModel, FxConversionIssue, period_changes_request_refusal
from backend.app.schemas.fx import (
    FXBulkDeleteResponse,
    FXBulkUpsertResponse,
    FXConversionRequest,
    FXConversionResult,
    FXConversionSample,
    FXConvertResponse,
    FXDeleteItem,
    FXDeleteResult,
    FXPeriodChangesRequest,
    FXPeriodChangesResponse,
    FXRateRejection,
    FXSampleBounds,
    FXSignalQueryResult,
    FXUpsertItem,
    FXUpsertResult,
)
from backend.app.schemas.refresh import FXSyncBulkResponse, FXSyncPairRequest
from backend.app.schemas.signals.inputs import SignalExecutionContext, SignalPricePoint
from backend.app.schemas.signals.vocabulary import SignalCadence, SignalDomain
from backend.app.services.assets.price_sampling import SampleReferenceError, resolve_sample_references, sample_reference_detail
from backend.app.services.financial_math.fx_rates import fx_days_back, inverse_rate
from backend.app.services.financial_math.significant_digits import round_to_significant
from backend.app.services.fx.base import FXServiceError
from backend.app.services.fx.conversion import convert_bulk, resolve_min_start_ranges, unit_rate_steps
from backend.app.services.fx.conversion_issues import split_fx_issues
from backend.app.services.fx.period_changes import get_fx_period_changes_bulk
from backend.app.services.fx.sampling import plan_conversion_samples
from backend.app.services.fx.storage import FXRateNotStorableError, delete_all_rates, delete_rates_bulk, fx_rate_refusal, normalize_storable_rate, upsert_rates_bulk
from backend.app.services.fx.stretch_conversion import convert_by_stretch
from backend.app.services.fx.sync import sync_pairs_bulk
from backend.app.services.fx.sync_claims import FxSyncBusy, claim_pairs
from backend.app.services.platform import data_mark
from backend.app.services.signals.planning import SignalExecutionPlan, SignalRequestValidationError
from backend.app.services.signals.sampling import sample_signal_result
from backend.app.services.signals.service import SignalService
from backend.app.utils.date_range_limits import MAX_BULK_ITEM_DAYS, MAX_BULK_ITEMS, MAX_BULK_WRITE_ITEMS, bulk_too_many_days_detail, bulk_too_many_items_detail, date_out_of_range_detail, latest_stored_date, range_span_floor
from backend.app.utils.datetime_utils import latest_range_end

logger = get_logger(__name__)

router_currencies = APIRouter(prefix="/currencies", tags=["FX Currencies"])


@router_currencies.post(
    "/sync",
    response_model=FXSyncBulkResponse,
    responses={409: {"description": "A pair of the request is already being synced (``detail.code`` ``fx_sync_in_progress``, ``detail.pairs`` the busy pairs with ``started_at``)."}},
)
async def sync_rates(
    body: FXSyncPairRequest,
    session: AsyncSession = Depends(get_session_generator),
    _current_user: User = Depends(get_current_user),
):
    """
    Synchronize FX rates for specified currency pairs and date range.

    **Pair-based sync** — accepts explicit pair slugs (e.g. ['EUR-USD', 'CHF-CNY']).
    Each pair is synced independently using configured routes from
    fx_conversion_routes table, supporting both direct and chain conversions.

    Pairs are normalized to alphabetical order (USD-EUR → EUR-USD).

    **Status per pair:**
    - `ok` — provider returned data, inserted/updated in DB
    - `partial` — provider returned empty or incomplete data
    - `failed` — all providers for this pair failed
    - `skipped` — pair is MANUAL-only, nothing to sync

    **One sync per pair at a time** (81 U35): a request for a pair that is already being synced is refused whole with
    409, ``detail`` ``{"code": "fx_sync_in_progress", "pairs": [{"pair", "started_at"}]}`` naming the busy pairs and when
    their sync began; none of its pairs is synced. The wait is the caller's: nothing is queued.

    Args:
        body: FXSyncPairRequest with pairs list and date range

    Returns:
        FXSyncBulkResponse with per-pair results and summary
    """
    # Validate date range
    if isinstance(body.start, date) and body.start > body.end:
        raise HTTPException(status_code=400, detail="Start date must be before or equal to end date")
    if body.end > date.today():
        raise HTTPException(status_code=400, detail="End date cannot be in the future")

    try:
        with claim_pairs(body.pairs):
            result = await sync_pairs_bulk(
                session,
                pairs=body.pairs,
                date_range=(body.start, body.end),
            )
        return result

    except FxSyncBusy as busy:
        raise HTTPException(
            status_code=409,
            detail={"code": "fx_sync_in_progress", "pairs": [{"pair": pair, "started_at": started.isoformat()} for pair, started in busy.busy.items()]},
        ) from busy
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except FXServiceError as e:
        raise HTTPException(status_code=502, detail=f"Failed to sync rates: {e!s}") from e
    except Exception as e:
        # Catch-all to prevent hanging — always return a response; logged, never echoed (X-R74)
        logger.exception(f"Unexpected error while syncing rates: {e}")
        raise HTTPException(status_code=500, detail="Internal error while syncing rates") from e


@router_currencies.post("/rate", response_model=FXBulkUpsertResponse, status_code=200)
async def upsert_rates_endpoint(
    rates: List[FXUpsertItem],
    session: AsyncSession = Depends(get_session_generator),
    _current_user: User = Depends(get_current_user),
):
    """
    Manually insert or update one or more FX rates (bulk operation).

    This endpoint accepts a list of rates to insert/update.

    Uses UPSERT logic: if a rate for the same date/base/quote exists, it will be updated.
    Automatic alphabetical ordering and rate inversion is applied.

    Args:
        rates: List of rates to insert/update
        session: Database session

    Returns:
        Operation results with action taken (inserted/updated) for each rate

    Limit (MF-SEC9a): at most ``MAX_BULK_WRITE_ITEMS`` rates (422 ``bulk_too_many_items``, before any write): the FX
    page saves a CSV import in one request.

    A date after ``latest_stored_date()`` (tomorrow) refuses the whole request with 422
    ``date_out_of_range``, before anything is written (X-R65, N83).

    An item refused on its own is left out, the others written: ``rejected`` names it (index, date, reason) and
    ``errors`` says it as a sentence. Every item refused: 400 with ``detail`` ``{code: "fx_rates_refused", message,
    rejected}`` (X-R46).
    """
    if len(rates) > MAX_BULK_WRITE_ITEMS:
        raise HTTPException(status_code=422, detail=bulk_too_many_items_detail(len(rates), MAX_BULK_WRITE_ITEMS))
    latest = latest_stored_date()
    out_of_range = [{"index": idx, "date": item.rate_date.isoformat()} for idx, item in enumerate(rates) if item.rate_date > latest]
    if out_of_range:
        raise HTTPException(status_code=422, detail=date_out_of_range_detail(out_of_range, len(out_of_range), latest))

    results = []
    errors = []
    rejected: list[FXRateRejection] = []

    for idx, rate_item in enumerate(rates):
        base = rate_item.base.upper()
        quote = rate_item.quote.upper()

        # Validate currencies are different
        if base == quote:
            error_msg = f"Rate {idx}: Base and quote must be different (got {base})"
            errors.append(error_msg)
            rejected.append(FXRateRejection(index=idx, date=rate_item.rate_date, reason="same_currency"))
            continue

        try:
            # Alphabetical ordering (base < quote), the rate inverted: inside the item's try, since the inverse of a tiny
            # rate overflows (1 / 1E-1000000) and a rate fx_rates.rate cannot keep is the item's error, never a 500 (X-R38)
            normalized = normalize_storable_rate(base, quote, rate_item.rate)
            if normalized is None:
                raise FXRateNotStorableError(fx_rate_refusal(base, quote, rate_item.rate_date))
            base, quote, rate_value = normalized

            # Use bulk service function
            rate_results = await upsert_rates_bulk(session, [(rate_item.rate_date, base, quote, rate_value, rate_item.source)])

            success, action = rate_results[0]

            results.append(
                FXUpsertResult(
                    success=success,
                    action=action,
                    rate=rate_value,
                    date=rate_item.rate_date.isoformat(),
                    base=base,
                    quote=quote,
                )
            )

        except ValueError as e:
            error_msg = f"Rate {idx}: Validation error: {e!s}"
            errors.append(error_msg)
            reason = "rate_not_storable" if isinstance(e, FXRateNotStorableError) else "invalid_rate"
            rejected.append(FXRateRejection(index=idx, date=rate_item.rate_date, reason=reason))
        except Exception:
            # MF-SEC9a: the log keeps the error; the answer never echoes it
            logger.exception("FX rate upsert failed", item=idx)
            errors.append(f"Rate {idx}: Failed: internal error")
            rejected.append(FXRateRejection(index=idx, date=rate_item.rate_date, reason="internal_error"))

    if results:
        # After the last commit: each item commits on its own
        await asyncio.to_thread(data_mark.mark_changed)

    # If all rates failed, return 400: the same sentence, and which items with their reasons (X-R46)
    if errors and not results:
        raise HTTPException(
            status_code=400,
            detail={"code": "fx_rates_refused", "message": f"All rates failed: {'; '.join(errors)}", "rejected": [item.model_dump(mode="json") for item in rejected]},
        )

    return FXBulkUpsertResponse(results=results, success_count=len(results), errors=errors, rejected=rejected)


@router_currencies.delete("/rate", response_model=FXBulkDeleteResponse)
async def delete_rates_endpoint(  # noqa: C901 — flat bulk loop, per-item validation/dispatch
    deletions: List[FXDeleteItem],
    session: AsyncSession = Depends(get_session_generator),
    _current_user: User = Depends(get_current_user),
):
    """
    Delete one or more FX rates (bulk operation).

    This endpoint accepts a list of deletion requests. Each request can specify a date range
    to delete rates (using DateRangeModel).

    Currency pairs are automatically normalized to alphabetical order in the backend,
    so deleting USD/EUR will delete the stored EUR/USD rate.

    Args:
        deletions: List of deletion requests with date ranges
        session: Database session

    Returns:
        Deletion results with counts (existing vs deleted) for each request

    Example:
        DELETE /fx/rate-set/bulk
        {
            "deletions": [
                {
                    "from": "EUR",
                    "to": "USD",
                    "start_date": "2025-01-01"
                },
                {
                    "from": "GBP",
                    "to": "USD",
                    "start_date": "2025-01-01",
                    "end_date": "2025-01-05"
                }
            ]
        }
    """
    if len(deletions) > MAX_BULK_WRITE_ITEMS:
        raise HTTPException(status_code=422, detail=bulk_too_many_items_detail(len(deletions), MAX_BULK_WRITE_ITEMS))
    results = []
    errors = []
    total_deleted = 0

    # Separate "delete_all" requests from date-range requests
    bulk_deletions = []
    deletion_metadata = []

    for idx, delete_req in enumerate(deletions):
        from_cur = delete_req.from_currency.upper()
        to_cur = delete_req.to_currency.upper()

        # Validate currencies are different
        if from_cur == to_cur:
            error_msg = f"Deletion {idx}: from and to currencies must be different (got {from_cur})"
            errors.append(error_msg)
            continue

        # Normalize to alphabetical order
        if from_cur > to_cur:
            base, quote = to_cur, from_cur
        else:
            base, quote = from_cur, to_cur

        if delete_req.delete_all:
            # Delete ALL rates for this pair (no date filter)
            try:
                # Count, delete and drop the portfolio caches, like a date-range deletion
                existing_count, deleted_count = await delete_all_rates(session, base, quote)

                message = None if deleted_count > 0 else f"No rates found for {base}/{quote}"

                results.append(
                    FXDeleteResult(
                        success=True,
                        base=base,
                        quote=quote,
                        date_range=DateRangeModel(start=date.today()),  # placeholder
                        existing_count=existing_count,
                        deleted_count=deleted_count,
                        message=message,
                    )
                )
                total_deleted += deleted_count
            except Exception:
                # MF-SEC9a: the log keeps the error; the answer never echoes it
                logger.exception("FX delete-all failed", pair=f"{base}/{quote}")
                errors.append(f"Delete all for {base}/{quote} failed: internal error")
        else:
            # Date-range deletion — collect for bulk service call
            start_date = delete_req.date_range.start
            end_date = delete_req.date_range.end

            bulk_deletions.append((from_cur, to_cur, start_date, end_date))
            deletion_metadata.append(
                {
                    "original_idx": idx,
                    "from_currency": from_cur,
                    "to_currency": to_cur,
                    "start_date": start_date,
                    "end_date": end_date,
                }
            )

    # Execute bulk deletions if any valid
    if bulk_deletions:
        try:
            # Call backend service (normalizes and executes)
            delete_results = await delete_rates_bulk(session, bulk_deletions)

            # Process results
            for metadata, (success, existing_count, deleted_count, message) in zip(deletion_metadata, delete_results, strict=True):
                # Backend normalized the pair, we need to figure out what it became
                # For display, we'll show the normalized version
                from_cur = metadata["from_currency"]
                to_cur = metadata["to_currency"]

                # Normalize for display (same logic as backend)
                if from_cur > to_cur:
                    base, quote = to_cur, from_cur
                else:
                    base, quote = from_cur, to_cur

                results.append(
                    FXDeleteResult(
                        success=success,
                        base=base,
                        quote=quote,
                        date_range=DateRangeModel(
                            start=metadata["start_date"],
                            end=metadata["end_date"] if metadata["end_date"] else None,
                        ),
                        existing_count=existing_count,
                        deleted_count=deleted_count,
                        message=message,
                    )
                )

                total_deleted += deleted_count

        except Exception as e:
            # If entire bulk operation failed, return 500; MF-SEC9a: the log keeps the error, the answer never echoes it
            logger.exception("FX bulk deletion failed")
            await asyncio.to_thread(data_mark.mark_changed)  # the «delete all» requests above have their own commits
            raise HTTPException(status_code=500, detail="Internal error while deleting rates") from e

    if total_deleted:
        await asyncio.to_thread(data_mark.mark_changed)

    # If all deletions failed validation, return 400
    if errors and not results:
        raise HTTPException(status_code=400, detail=f"All deletions failed validation: {'; '.join(errors)}")

    return FXBulkDeleteResponse(
        results=results,
        success_count=len([r for r in results if r.success]),
        total_deleted=total_deleted,
        errors=errors,
    )


_CONVERSION_ERROR_INDEX_RE = re.compile(r"^Conversion (\d+)(?::| failed:)")


def _issue_detail_text(issue: FxConversionIssue) -> str:
    """One missing-rate issue as the sentence of an HTTP error detail: the pair in the direction of the conversion and the days it failed on."""
    pair = f"{issue.from_currency}/{issue.to_currency}"
    if issue.count == 1:
        return f"No FX rate found for {pair} on or before {issue.first_date}. Please sync rates using POST /api/v1/fx/currencies/sync"
    return f"No FX rate found for {pair} ({issue.count} dates: {issue.first_date} … {issue.last_date}). Please sync rates using POST /api/v1/fx/currencies/sync"


def _convert_errors_for_kind(
    errors: list[str],
    metadata: list[dict],
    kind: str,
) -> list[str]:
    selected: list[str] = []
    for error in errors:
        match = _CONVERSION_ERROR_INDEX_RE.match(error)
        if not match:
            if kind == "daily":
                selected.append(error)
            continue
        index = int(match.group(1))
        if index < len(metadata) and metadata[index]["kind"] == kind:
            selected.append(error)
    return selected


@router_currencies.post("/convert", response_model=FXConvertResponse)
async def convert_currency_bulk(  # noqa: C901 — sequential bulk pipeline: expand, convert, map results
    request: List[FXConversionRequest],
    session: AsyncSession = Depends(get_session_generator),
    _current_user: User = Depends(get_current_user),
):
    """
    Convert one or more amounts between currencies (bulk operation).

    This endpoint accepts a list of conversions to perform. Each conversion can specify:
    - A single date (start_date only) for single-day conversion
    - A date range (start_date + end_date) for multi-day conversion

    When a date range is specified, the conversion is automatically expanded to process
    each day in the range individually (both start_date and end_date are inclusive).

    Uses unlimited backward-fill logic: if rate for exact date is not available,
    uses the most recent rate before the requested date.

    Limits: each range ends at ``latest_range_end()`` and spans 100 years at most (X-R55); at most ``MAX_BULK_ITEMS``
    conversions (422 ``bulk_too_many_items``) and at most ``MAX_BULK_ITEM_DAYS`` daily and signal items over the whole
    request (422 ``bulk_too_many_days``), both refused before any item is built (Z-25).

    Sampling (Z-29fx): a conversion with ``max_points``, ``resolution`` or ``sample_like`` is computed day by day, then
    keeps the daily results of the last day of each week or month only (``services/fx/sampling.py``, the price query's
    rule), its signals reduced onto those dates (``signals/sampling.py``); ``samples`` says each conversion's step and, sampled,
    its first and last results. A ``sample_like`` that cannot be followed is a 422 ``sample_reference``, before anything runs.

    Args:
        request: List of conversions to perform
        session: Database session

    Returns:
        Conversion results with rate information for each conversion (one result per day)
    """

    if len(request) > MAX_BULK_ITEMS:
        raise HTTPException(status_code=422, detail=bulk_too_many_items_detail(len(request), MAX_BULK_ITEMS))
    try:
        references = resolve_sample_references(request)
    except SampleReferenceError as error:
        raise HTTPException(status_code=422, detail=sample_reference_detail(error)) from error
    # FB-7b: a start of "min" is the day of the pair's first stored rate; from here every range holds real days
    request = await resolve_min_start_ranges(session, request)

    signal_service = SignalService()
    signal_plans: dict[int, SignalExecutionPlan] = {}
    bulk_conversions = []
    conversion_metadata: list[dict] = []

    latest_end = latest_range_end()
    served_ranges: dict[int, DateRangeModel] = {}
    # Z-29fx: the end of each conversion's fill, the cut range's end, for the ones with days to convert.
    fill_ends: dict[int, date] = {}
    # Z-25: every block of days is planned and counted first, and built only once the whole request is within the
    # budget, so a request over it is refused before a single item is built.
    day_blocks: list[tuple[str, int, FXConversionRequest, Currency, date, date]] = []
    item_days = 0
    for conv_idx, conversion in enumerate(request):
        # X-R55: the range ends at latest_range_end() and spans RANGE_SPAN_LIMIT_DAYS at most; a conversion entirely
        # after that end asks nothing, and its signals run on an empty series.
        requested_end = min(conversion.date_range.end or conversion.date_range.start, latest_end)
        visible_start = max(conversion.date_range.start, range_span_floor(requested_end))
        in_range = visible_start <= requested_end
        if in_range and (visible_start, requested_end) != (conversion.date_range.start, conversion.date_range.end or conversion.date_range.start):
            conversion = conversion.model_copy(update={"date_range": DateRangeModel(start=visible_start, end=requested_end)})
        served_ranges[conv_idx] = conversion.date_range
        if in_range:
            # X-R41: a zero amount is converted as one unit, as the signals are: the result keeps the unit's rate, and 0
            daily_amount = conversion.from_amount if conversion.from_amount.amount != 0 else Currency(code=conversion.from_amount.code, amount=Decimal("1"))
            day_blocks.append(("daily", conv_idx, conversion, daily_amount, visible_start, requested_end))
            fill_ends[conv_idx] = requested_end
            item_days += (requested_end - visible_start).days + 1

        if conversion.signals:
            context = SignalExecutionContext(
                domain=SignalDomain.FX,
                requested_range=conversion.date_range,
                cadence=SignalCadence.DAILY,
                source_reference=(f"fx:{conversion.from_amount.code}/{conversion.to_currency}"),
            )
            try:
                plan = signal_service.prepare_plan(
                    conversion.signals,
                    context,
                    conversion.annotation_requests,
                )
            except SignalRequestValidationError as e:
                raise HTTPException(status_code=422, detail=str(e)) from e
            warmup_days = min(
                plan.max_history_days_before_visible,
                (conversion.date_range.start - date.min).days,
            )
            signal_start = max(conversion.date_range.start - timedelta(days=warmup_days), range_span_floor(requested_end))
            signal_plans[conv_idx] = plan
            if in_range:
                signal_amount = Currency(
                    code=conversion.from_amount.code,
                    amount=Decimal("1"),
                )
                day_blocks.append(("signal", conv_idx, conversion, signal_amount, signal_start, requested_end))
                item_days += (requested_end - signal_start).days + 1

        if item_days > MAX_BULK_ITEM_DAYS:
            raise HTTPException(status_code=422, detail=bulk_too_many_days_detail(item_days, MAX_BULK_ITEM_DAYS, at_least=True))

    for kind, original_idx, block_conversion, amount, first_day, last_day in day_blocks:
        current_date = first_day
        while current_date <= last_day:
            bulk_conversions.append(
                (
                    amount,
                    block_conversion.to_currency,
                    current_date,
                )
            )
            conversion_metadata.append(
                {
                    "kind": kind,
                    "original_idx": original_idx,
                    "conversion": block_conversion,
                    "date": current_date,
                }
            )
            current_date += timedelta(days=1)

    # X-Q3: one conversion for each stretch of days on which the rate row is the same, the results of every day as if each
    # had been converted (``convert_by_stretch``)
    unit_rates: dict[int, Decimal] = {}
    bulk_results, bulk_errors = await convert_by_stretch(
        session,
        bulk_conversions,
        convert=convert_bulk,
        steps=unit_rate_steps,
        unit_rates=unit_rates,
    )

    results = []
    signal_points: dict[int, list[SignalPricePoint]] = {index: [] for index in signal_plans}

    for position, (metadata, bulk_result) in enumerate(
        zip(
            conversion_metadata,
            bulk_results,
            strict=True,
        )
    ):
        if bulk_result is None:
            continue

        converted_currency, actual_rate_date, backward_fill_applied = bulk_result
        conversion = metadata["conversion"]
        on_date = metadata["date"]
        from_cur = conversion.from_amount.code
        to_cur = conversion.to_currency

        backward_fill_info = None
        if backward_fill_applied:
            backward_fill_info = BackwardFillInfo(
                actual_rate_date=actual_rate_date,
                days_back=fx_days_back(on_date, actual_rate_date),
            )

        if metadata["kind"] == "signal":
            close = Decimal("1") if from_cur == to_cur else converted_currency.amount
            signal_points[metadata["original_idx"]].append(
                SignalPricePoint(
                    date=on_date,
                    close=close,
                    backward_fill_info=backward_fill_info,
                )
            )
            continue

        rate = None
        if conversion.from_amount.amount == 0:
            # X-R41: converted as one unit (the daily blocks above), so no 0/0: the rate is that unit's step, the
            # result is zero
            if from_cur != to_cur:
                rate = unit_rates.get(position, converted_currency.amount)
            converted_currency = Currency(code=converted_currency.code, amount=Decimal("0"))
        elif from_cur != to_cur:
            # MF-A13: the unit rate of the day's step, never ``to / from`` (a rounded quotient divided again)
            rate = unit_rates.get(position, converted_currency.amount / conversion.from_amount.amount)
        results.append(
            FXConversionResult(
                from_amount=conversion.from_amount,
                to_amount=converted_currency,
                conversion_date=on_date.isoformat(),
                # DF-8h-7: the rate at 15 significant digits half-even, as every computed value (DF-8): read the other way it
                # is one over the stored rate, 28 digits, which a reader would cut to a float's 17. The amount stays exact.
                rate=round_to_significant(rate)[0] if rate is not None else None,
                # DF-8h-7: the opposite direction, computed here once, from the exact rate, so the frontend never divides
                inverse_rate=inverse_rate(rate) if rate else None,
                backward_fill_info=backward_fill_info,
                request_index=metadata["original_idx"],
            )
        )

    # Z-29fx: a sampled conversion keeps its daily results on its plan's dates; every conversion says its step.
    firsts: dict[int, date] = {}
    for result in results:
        if result.request_index not in firsts or result.conversion_date < firsts[result.request_index]:
            firsts[result.request_index] = result.conversion_date
    sample_plans = plan_conversion_samples(request, firsts, fill_ends, references)
    by_day = {(result.request_index, result.conversion_date): result for result in results}
    kept_dates = {index: set(plan.dates) for index, plan in sample_plans.items()}
    results = [result for result in results if result.request_index not in kept_dates or result.conversion_date in kept_dates[result.request_index]]
    samples = []
    for index in range(len(request)):
        plan = sample_plans.get(index)
        bounds = None
        if plan is not None and plan.resolution != "daily" and plan.dates:
            first, last = by_day.get((index, plan.first)), by_day.get((index, plan.dates[-1]))
            bounds = FXSampleBounds(first=first, last=last) if first is not None and last is not None else None
        samples.append(FXConversionSample(request_index=index, resolution=plan.resolution if plan is not None else "daily", sample_bounds=bounds))

    signal_results = []
    for request_index, plan in signal_plans.items():
        conversion = request[request_index]
        signals = await signal_service.execute(
            plan,
            signal_points[request_index],
            events_loaded=False,
        )
        sample_plan = sample_plans.get(request_index)
        if sample_plan is not None and sample_plan.resolution != "daily":
            # Z-29fx: computed every day, each series reduced onto the conversion's dates (Z-29s, O1).
            signals = [sample_signal_result(signal, sample_plan.resolution, sample_plan.dates) for signal in signals]
        signal_results.append(
            FXSignalQueryResult(
                request_index=request_index,
                from_currency=conversion.from_amount.code,
                to_currency=conversion.to_currency,
                date_range=served_ranges[request_index],
                signals=signals,
            )
        )

    daily_errors = _convert_errors_for_kind(
        bulk_errors,
        conversion_metadata,
        "daily",
    )
    plain_errors, fx_issues = split_fx_issues(daily_errors)

    if daily_errors and not results and not signal_results:
        raise HTTPException(
            status_code=404,
            detail=(f"All conversions failed: {'; '.join([*(_issue_detail_text(issue) for issue in fx_issues), *plain_errors])}"),
        )

    return FXConvertResponse(
        results=results,
        success_count=len([result for result in results if result.to_amount is not None]),
        errors=plain_errors,
        fx_issues=fx_issues,
        signal_results=signal_results,
        samples=samples,
    )


@router_currencies.post("/period-changes", response_model=FXPeriodChangesResponse)
async def query_fx_period_changes_bulk(
    requests: List[FXPeriodChangesRequest],
    session: AsyncSession = Depends(get_session_generator),
    _current_user: User = Depends(get_current_user),
):
    """The FX table's fixed-period changes (1D … 5Y) of several pairs, up to each one's ``as_of``, in both orientations,
    and the change over the whole range the page shows when ``range_start`` is given (X-R59).

    The rate on a day is the conversion of 1 base on that day, as ``POST /currencies/convert`` gives it. Each change is a
    fraction, null without a rate on either day. Limits (``period_changes_request_refusal``): at most ``MAX_BULK_ITEMS``
    pairs (422 ``bulk_too_many_items``, as the conversions) and ``PERIOD_CHANGES_MAX_AS_OF_DAYS`` distinct ``as_of`` and
    ``range_start`` days (422 ``period_changes_too_many_days``).
    """
    refusal = period_changes_request_refusal(requests)
    if refusal is not None:
        raise HTTPException(status_code=422, detail=refusal)
    return FXPeriodChangesResponse(items=await get_fx_period_changes_bulk(requests, session))
