"""The coupon calendar of a list of assets (FA, PF-C2): ``POST /assets/coupons/query``.

The calendar is computed on every read from the rule the profile holds today (PF-D39), by
``financial_math/coupon_calendar.py`` through ``services/assets/coupons.py``: nothing is stored. Amounts are per 100
of nominal, in the asset's currency; the frontend counts nothing (the next payment and the days come from here).
"""

from __future__ import annotations

from datetime import date
from typing import List, Optional, Union

from pydantic import Field

from backend.app.schemas.common import DateRangeModel, MinStartDateRangeModel, SafeDecimal, StrictModel
from backend.app.services.financial_math.coupon_calendar import CouponCertainty, PaymentKind


class FACouponQueryRequest(StrictModel):
    """The assets whose calendar is asked, and the page's period.

    ``date_range`` is the page's period («da» … «a», PF-D40/D41): «a» (``end``, or ``start`` for one day) is the day the
    next payment and the days of every row are counted from. Without it, «a» is today. Every occurrence is answered,
    whatever ``start``: the page chooses what it shows.
    """

    asset_ids: List[int] = Field(..., min_length=1, description="The assets, answered in this order (at most MAX_BULK_ITEMS: 422 bulk_too_many_items)")
    date_range: Optional[Union[DateRangeModel, MinStartDateRangeModel]] = Field(None, description="The page's period; its last day is the reference «a»")


class FACouponOccurrence(StrictModel):
    """One payment: a coupon, the loyalty bonus or the redemption (on the maturity, in that order)."""

    pay_date: date
    period_start: Optional[date] = Field(None, description="First day of the coupon's period (None for the bonus and the redemption)")
    period_end: Optional[date] = Field(None, description="Last day of the coupon's period, its payment day")
    amount_per_100: Optional[SafeDecimal] = Field(None, description="Amount per 100 of nominal; None when not known (certainty date_only)")
    annual_rate: Optional[SafeDecimal] = Field(None, description="The annual rate of a coupon, as a fraction (0.035 = 3.5 %)")
    certainty: CouponCertainty
    kind: PaymentKind
    is_past: bool = Field(..., description="The payment day is before today")
    days_from_reference: int = Field(..., description="Days from «a» to the payment day: negative when it is before «a»")


class FACouponRule(StrictModel):
    """The voices of the profile the calendar was counted from, as they are today."""

    maturity_date: Optional[date] = None
    coupon_frequency: Optional[str] = None
    coupon_type: Optional[str] = None
    interest_start_date: Optional[date] = None
    day_count: Optional[str] = None


class FACouponCalendar(StrictModel):
    """The calendar of one asset."""

    occurrences: List[FACouponOccurrence] = Field(..., description="Every payment, in date order")
    next_payment: Optional[date] = Field(None, description="The first payment on or after «a»")
    remaining: int = Field(..., description="How many payment days are on or after «a»")
    past_known: bool = Field(..., description="No past coupon is missing: the profile has an interest start date, or the bond pays no periodic coupon")
    listed_from_first_price: Optional[date] = Field(None, description="Without an interest start date: the day of the first stored price, when the coupons are listed from it")
    amounts_missing: List[str] = Field(default_factory=list, description="The voices whose absence leaves the amounts unknown (PF-D45)")
    rule: FACouponRule


class FACouponQueryResult(StrictModel):
    """One asset: its calendar, or why it has none (``missing``: the voices to fill in), or ``error`` when it does not
    exist."""

    asset_id: int
    calendar: Optional[FACouponCalendar] = None
    missing: List[str] = Field(default_factory=list, description="The voices the calendar needs and the profile lacks")
    error: Optional[str] = None


class FACouponQueryResponse(StrictModel):
    """The calendars, in the request's order, with the two days they were counted on."""

    today: date = Field(..., description="The day that decides what is past")
    reference: date = Field(..., description="«a»: the day the next payment and the days are counted from")
    items: List[FACouponQueryResult]
