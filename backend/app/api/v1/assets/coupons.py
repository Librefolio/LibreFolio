"""The coupon calendar of a list of assets (``POST /assets/coupons/query``, PF-C2).

Counted on every read from the rule the profile holds today (``services/assets/coupons.py``, PF-D39): nothing is
stored. A list, like the profile's reads: an asset that does not exist answers ``error`` in its item and does not stop
the others; one whose profile lacks what the calendar needs answers ``missing``.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.auth import get_current_user
from backend.app.db.models import User
from backend.app.db.session import get_session_generator
from backend.app.schemas.assets.coupons import FACouponCalendar, FACouponOccurrence, FACouponQueryRequest, FACouponQueryResponse, FACouponQueryResult, FACouponRule
from backend.app.services.assets.coupons import AssetCoupons, coupon_calendars
from backend.app.services.assets.profile.store import profile_today
from backend.app.utils.date_range_limits import MAX_BULK_ITEMS, bulk_too_many_items_detail
from backend.app.utils.datetime_utils import utcnow

coupon_router = APIRouter()


@coupon_router.post("/coupons/query", response_model=FACouponQueryResponse, tags=["FA Profile"])
async def query_coupons(request: FACouponQueryRequest, session: AsyncSession = Depends(get_session_generator), _current_user: User = Depends(get_current_user)) -> FACouponQueryResponse:
    """The coupon calendar of each asset, in the request's order, seen from «a» (the last day of ``date_range``, or
    today). At most ``MAX_BULK_ITEMS`` assets (422 ``bulk_too_many_items``). Amounts per 100 of nominal; ``days_from_reference`` and ``next_payment`` are counted here, never by the page.
    Without an interest start date the coupons are listed from the asset's first stored price (PF-D60).
    """
    if len(request.asset_ids) > MAX_BULK_ITEMS:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=bulk_too_many_items_detail(len(request.asset_ids), MAX_BULK_ITEMS))
    await session.commit()  # end the login check's read: the profile is read as it is now
    today = await profile_today(session, utcnow())
    period = request.date_range
    reference = today if period is None else (period.end if period.end is not None else period.start)
    answers = await coupon_calendars(session, request.asset_ids, today=today, reference=reference, from_first_price=True)
    return FACouponQueryResponse(today=today, reference=reference, items=[_result(answer) for answer in answers])


def _result(answer: AssetCoupons) -> FACouponQueryResult:
    calendar, rule = answer.calendar, answer.rule
    if calendar is None or rule is None:
        return FACouponQueryResult(asset_id=answer.asset_id, missing=list(answer.missing), error=answer.error)
    occurrences = [
        FACouponOccurrence(
            pay_date=occurrence.pay_date,
            period_start=occurrence.period_start,
            period_end=occurrence.period_end,
            amount_per_100=occurrence.amount_per_100,
            annual_rate=occurrence.annual_rate,
            certainty=occurrence.certainty,
            kind=occurrence.kind,
            is_past=occurrence.is_past,
            days_from_reference=occurrence.days_from_reference,
        )
        for occurrence in calendar.occurrences
    ]
    shown_rule = FACouponRule(maturity_date=rule.maturity, coupon_frequency=rule.frequency, coupon_type=rule.coupon_type, interest_start_date=rule.interest_start, day_count=rule.day_count)
    return FACouponQueryResult(
        asset_id=answer.asset_id,
        calendar=FACouponCalendar(occurrences=occurrences, next_payment=calendar.next_payment, remaining=calendar.remaining, past_known=calendar.past_known, listed_from_first_price=answer.listed_from_first_price, amounts_missing=list(calendar.amounts_missing), rule=shown_rule),
    )
