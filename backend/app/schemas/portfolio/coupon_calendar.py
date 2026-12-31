"""The coupon calendar of the portfolio report (PF-C5): ``include_coupon_calendar`` → ``coupon_calendar``.

Every bond of the chosen brokers held on at least one day from «da» to today, with its coupons from «da» to maturity:
what each pays the holder («per te»), what was really collected, and the state. Amounts in the bond's currency and in
the report's: an income at the rate of its day, an expected amount at the rate of «a» (the end of the page's period).
The frontend sums, converts and matches nothing.
"""

from __future__ import annotations

from datetime import date
from typing import List, Optional

from pydantic import Field

from backend.app.schemas.common import SafeDecimal, StrictModel
from backend.app.services.financial_math.coupon_calendar import CouponCertainty, CouponStatus, PaymentKind


class PortfolioCouponPart(StrictModel):
    """One income of a payment day: its coupon or its loyalty bonus."""

    kind: PaymentKind
    certainty: CouponCertainty
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    annual_rate: Optional[SafeDecimal] = Field(None, description="The coupon's annual rate, as a fraction")
    amount_per_100: Optional[SafeDecimal] = Field(None, description="Amount per 100 of nominal; None when not known")
    nominal: Optional[SafeDecimal] = Field(None, description="The loyalty bonus's own nominal: the one held without a break from the issue; None on a coupon, or when it cannot be told")
    expected: Optional[SafeDecimal] = Field(None, description="Expected for the holder, in the bond's currency")
    expected_report: Optional[SafeDecimal] = Field(None, description="Expected for the holder, in the report's currency at the rate of «a»")


class PortfolioCouponPaymentDay(StrictModel):
    """A payment day of a bond for the holder (PF-D55): a row of the table, its coupon and bonus together. The state,
    the collected amounts, the days and «next» are the day's."""

    pay_date: date
    status: CouponStatus
    certainty: CouponCertainty = Field(..., description="certain only when every part's amount is known")
    is_past: bool = Field(..., description="The payment day is before today")
    is_next: bool = Field(..., description="The first payment day on or after «a», collected or not")
    days_from_reference: int = Field(..., description="Days from «a» to the payment day: negative when it is before «a»")
    nominal: Optional[SafeDecimal] = Field(None, description="The nominal held for it: at the start of its day when past, today's when future; None when the quantity is not a nominal")
    expected: Optional[SafeDecimal] = Field(None, description="Expected for the holder (coupon + bonus), in the bond's currency; None when any part is not known. A bonus that lacks the interest start date is left out")
    expected_report: Optional[SafeDecimal] = Field(None, description="The same in the report's currency, at the rate of «a»")
    collected: Optional[SafeDecimal] = Field(None, description="Gross collected (the incomes matched to the day), in the bond's currency")
    collected_net: Optional[SafeDecimal] = Field(None, description="Collected net of the linked taxes, in the bond's currency; None when no tax is linked, or when a tax in another currency has no rate")
    collected_report: Optional[SafeDecimal] = Field(None, description="Gross collected in the report's currency, each income at the rate of its day")
    collected_net_report: Optional[SafeDecimal] = Field(None, description="Net collected in the report's currency")
    parts: List[PortfolioCouponPart] = Field(default_factory=list)


class PortfolioCouponRedemption(StrictModel):
    """The redemption at maturity (PF-D55): never a payment day, never matched, in no total; no state, only past or not."""

    pay_date: date
    amount_per_100: Optional[SafeDecimal] = Field(None, description="100, or None when the capital is not known (PF-D52)")
    expected: Optional[SafeDecimal] = Field(None, description="For the holder's nominal, in the bond's currency; None when not known or not held")
    expected_report: Optional[SafeDecimal] = Field(None, description="The same in the report's currency, at the rate of «a»")
    is_past: bool


class PortfolioCouponHeldSpan(StrictModel):
    """A stretch the bond is the holder's, both days included (``through`` None: still held)."""

    start: date
    through: Optional[date] = None
    nominal: SafeDecimal


class PortfolioCouponRatePeriod(StrictModel):
    """A stretch of coupon periods paid at one annual rate."""

    start: date
    end: date
    annual_rate: SafeDecimal


class PortfolioCouponBond(StrictModel):
    """One bond of the calendar."""

    asset_id: int
    name: str
    currency: str
    interest_start_date: Optional[date] = None
    maturity_date: date
    coupon_frequency: Optional[str] = None
    coupon_type: Optional[str] = None
    past_known: bool
    amounts_missing: List[str] = Field(default_factory=list, description="Why amounts are missing: profile voices (coupon_type, coupon_rate…), 'nominal' (PF-D54) or 'loyalty_interest_start' (PF-C8: the loyalty bonus lacks the interest start date)")
    rate_periods: List[PortfolioCouponRatePeriod] = Field(default_factory=list)
    held: List[PortfolioCouponHeldSpan] = Field(default_factory=list, description="The stretches the bond is the holder's")
    payment_days: List[PortfolioCouponPaymentDay] = Field(default_factory=list, description="From «da» to maturity, in date order")
    redemption: Optional[PortfolioCouponRedemption] = None


class PortfolioCouponMonth(StrictModel):
    """One month of the bars, in the report's currency: collected, still to come (expected, and how many are to be fixed),
    and past with no income found (not recorded, and how many of those have no known amount). What is past is decided on
    the true today, never on «a» (PF-D64)."""

    year: int
    month: int
    collected: SafeDecimal
    expected: SafeDecimal = Field(..., description="Expected on the days not collected from today on")
    unknown: int = Field(..., description="How many of the days from today on have no known amount")
    not_recorded: SafeDecimal = Field(..., description="Expected on the past days with no income found")
    not_recorded_unknown: int = Field(..., description="How many of the past days with no income found have no known amount")
    total: SafeDecimal = Field(..., description="Collected, expected and not recorded together: a part of the whole when a day has no known amount")
    other_currencies_collected: SafeDecimal = Field(..., description="The part of collected from bonds in another currency")
    other_currencies_expected: SafeDecimal = Field(..., description="The part of expected from bonds in another currency")
    other_currencies_not_recorded: SafeDecimal = Field(..., description="The part of not_recorded from bonds in another currency")


class PortfolioCouponCollected(StrictModel):
    """«Incassato nel periodo» (PF-D48): incomes matched to payment days from «da» to «a»."""

    gross: SafeDecimal
    net: Optional[SafeDecimal] = Field(None, description="Net of the linked taxes; None when a tax in another currency has no rate")


class PortfolioCouponNextMonths(StrictModel):
    """«Attesi nei prossimi 12 mesi» after «a» (PF-D48)."""

    expected: SafeDecimal
    collected: SafeDecimal
    unknown: int


class PortfolioCouponWithoutCalendar(StrictModel):
    """A bond held in the period whose calendar cannot be counted: the voices its profile lacks (PF-D18)."""

    asset_id: int
    name: str
    missing: List[str]


class PortfolioCouponCalendar(StrictModel):
    """The section ``coupon_calendar`` of the report."""

    period_from: Optional[date] = Field(None, description="«da»: None for the whole history")
    period_to: date = Field(..., description="«a»")
    today: date
    currency: str = Field(..., description="The report's currency")
    bonds: List[PortfolioCouponBond] = Field(default_factory=list)
    months: List[PortfolioCouponMonth] = Field(default_factory=list, description="Every month from the month of «da» to the last maturity")
    period_collected: PortfolioCouponCollected
    next_12_months: PortfolioCouponNextMonths
    without_calendar: List[PortfolioCouponWithoutCalendar] = Field(default_factory=list)
    unmatched_income: int = Field(0, description="Positive interest incomes from «da» to today that found no payment day (PF-D34)")
    missing_fx_pairs: List[str] = Field(default_factory=list, description="Pairs without a rate: the payment days they touch are left out of the totals; a day that lacks only the rate of a linked tax keeps its gross and has no net")
