"""The coupon calendar of the portfolio report (PF-C5): every bond of the scope, its coupons «per te» and collected.

A section of ``get_report`` (PF-D28): the engine never runs a second time. The calendar needs no price and no value, only
the bonds' quantities and interest incomes: they come from the scope's transactions the report already read for its
cache key (every date, up to today: what happened after «a» is known too, PF-D25), each at its broker's share.

- **Which bonds** (PF-D30): those held, in the chosen brokers, on at least one day from «da» to today.
- **Which payments**: the calendar of ``services/assets/coupons.py`` from the first day the bond was held (PF-D44; the
  matching sees the coupons before «da» too), then only those from «da» on.
- **The holder's figures** are ``financial_math/coupon_calendar.py``'s (``holder_calendar``, ``payment_lines`` and the
  totals) and ``holding_window``'s (the nominal at the start of a day, PF-D50; the one held since the issue, which the
  loyalty bonus is paid on, PF-C8; the stretches held).
- **Currencies**: an income at the rate of its day, into the bond's currency and the report's, and the taxes linked to it
  at the same rate, whatever their own day and currency (PF-H2); an expected amount at the rate of «a» (PF-D17). One
  ``convert_bulk`` for all; a missing rate leaves the amount empty and names its pair: without a tax's, the income has its
  gross and no net.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, AssetEvent, AssetType, Transaction, TransactionType
from backend.app.schemas.common import Currency
from backend.app.schemas.portfolio.coupon_calendar import (
    PortfolioCouponBond,
    PortfolioCouponCalendar,
    PortfolioCouponCollected,
    PortfolioCouponHeldSpan,
    PortfolioCouponMonth,
    PortfolioCouponNextMonths,
    PortfolioCouponPart,
    PortfolioCouponPaymentDay,
    PortfolioCouponRatePeriod,
    PortfolioCouponRedemption,
    PortfolioCouponWithoutCalendar,
)
from backend.app.services.assets.coupons import coupon_calendars
from backend.app.services.financial_math.coupon_calendar import (
    CouponRule,
    HolderCalendar,
    HolderPaymentDay,
    IncomeRecord,
    LineAmounts,
    PaymentLine,
    RatePeriod,
    collected_between,
    expected_next_12_months,
    holder_calendar,
    linked_taxes,
    monthly_totals,
    net_of_taxes,
    payment_lines,
    rate_periods,
)
from backend.app.services.financial_math.holding_window import HoldingSpan, QuantityMove, holding_spans, quantity_moves
from backend.app.services.financial_math.native_cash import cash_movement_from_transaction
from backend.app.services.fx.conversion import convert_bulk

_ZERO = Decimal(0)
_ONE = Decimal(1)
#: The quote base under which a bond's quantity is its nominal (PF-D54): quoted per 100 of nominal
NOMINAL_QUOTE_BASE = 100
#: In ``amounts_missing``: the interest start date, which the loyalty bonus alone lacks (PF-C8). Not the voice's own key,
#: because the coupons are counted without it.
LOYALTY_START_MISSING = "loyalty_interest_start"


@dataclass
class _Conversions:
    """Every conversion of the section, sent to ``convert_bulk`` once. Each ask has an index; its answer is None when
    no rate exists, and its pair is named. An amount already in the target currency is answered as it is."""

    asks: list[tuple[Currency, str, date]] = field(default_factory=list)
    answers: list[Decimal | None] = field(default_factory=list)
    missing: set[str] = field(default_factory=set)

    def ask(self, amount: Decimal | None, source: str, target: str, day: date) -> int | None:
        if amount is None:
            return None
        self.asks.append((Currency(code=source, amount=amount), target, day))
        return len(self.asks) - 1

    async def run(self, db: AsyncSession) -> None:
        results, _errors = await convert_bulk(db, self.asks, raise_on_error=False) if self.asks else ([], [])
        for (amount, target, _day), result in zip(self.asks, results, strict=True):
            if result is None:
                self.missing.add(f"{amount.code}/{target}")
            self.answers.append(None if result is None else result[0].amount)

    def answer(self, index: int | None) -> Decimal | None:
        return None if index is None else self.answers[index]

    def failed(self, index: int | None) -> bool:
        return index is not None and self.answers[index] is None


@dataclass
class _AmountAsks:
    """The conversions of one income to one currency: its gross, its gross less the taxes in its own currency, and each
    linked tax in another one."""

    gross: int | None
    net_of_own: int | None
    other_taxes: list[int | None]


@dataclass
class _Income:
    """One interest income at the holder's share: its day, the day of the event it is linked to, its gross in its own
    currency, and the asks of its conversions to the bond's currency and to the report's."""

    day: date
    event_day: date | None
    gross: Decimal
    bond: _AmountAsks
    report: _AmountAsks


@dataclass
class _Bond:
    """One bond on its way to the answer: its holder's calendar and the asks of its expected amounts' conversions."""

    asset: Asset
    holder: HolderCalendar
    spans: list[HoldingSpan]
    calendar_rule: CouponRule
    past_known: bool
    amounts_missing: list[str]
    periods: tuple[RatePeriod, ...]
    incomes: dict[int, _Income]
    day_asks: list[int | None] = field(default_factory=list)
    part_asks: list[list[int | None]] = field(default_factory=list)
    redemption_ask: int | None = None


async def linked_event_days(db: AsyncSession, transactions: Sequence[Transaction]) -> dict[int, date]:
    """The day of the asset event each linked transaction points to (``asset_event_id``), by transaction id, in one
    query: the matching's first rule (PF-D34), and a part of the report's cache key (a link set, moved or removed, or an
    event moved, changes it)."""
    links = {tx.id: tx.asset_event_id for tx in transactions if tx.id is not None and tx.asset_event_id is not None}
    if not links:
        return {}
    rows = await db.execute(select(AssetEvent.id, AssetEvent.date).where(AssetEvent.id.in_(sorted(set(links.values())))))
    event_day = dict(rows.tuples().all())
    return {tx_id: event_day[event_id] for tx_id, event_id in links.items() if event_id in event_day}


def _moves(transactions: Sequence[Transaction], shares: Mapping[int, Decimal]) -> list[QuantityMove]:
    """The bond's quantity stream over every broker of the scope, each at its share, in replay order."""
    by_broker: dict[int, list[Transaction]] = {}
    for tx in transactions:
        if tx.quantity:
            by_broker.setdefault(tx.broker_id, []).append(tx)
    moves = [move for broker_id, txs in by_broker.items() for move in quantity_moves(txs, (), shares.get(broker_id, _ONE))]
    return sorted(moves, key=lambda move: (move.date, move.order))


async def build_coupon_calendar(
    db: AsyncSession,
    *,
    scope_transactions: Sequence[Transaction],
    shares: Mapping[int, Decimal],
    event_days: Mapping[int, date],
    date_from: date | None,
    date_to: date,
    today: date,
    report_currency: str,
) -> PortfolioCouponCalendar:
    """The section for the scope: ``scope_transactions`` are every transaction of the chosen brokers (any date),
    ``shares`` the share each broker counts (``native_cash.broker_shares``), ``event_days`` the day of the asset event each
    linked transaction points to, by transaction id (``linked_event_days``). «da» is ``date_from`` (None: the whole history), «a» ``date_to``."""
    known = [tx for tx in scope_transactions if tx.date <= today]
    start = date_from or date.min
    held = await _held_bonds(db, known, shares=shares, start=start, today=today)
    taxes = linked_taxes(known, shares)
    bonds, by_bond, moves_of, spans_of = held.assets, held.transactions, held.moves, held.spans
    selected = sorted(moves_of, key=lambda bond_id: (bonds[bond_id].display_name, bond_id))
    # From the first day held (PF-D44): the matching sees the coupons before «da» too; those are dropped below
    answers = {answer.asset_id: answer for answer in await coupon_calendars(db, selected, today=today, reference=date_to, known_since={bond_id: spans_of[bond_id][0].start for bond_id in selected})}

    conversions = _Conversions()
    plans: list[_Bond] = []
    without: list[PortfolioCouponWithoutCalendar] = []
    for bond_id in selected:
        asset, answer = bonds[bond_id], answers[bond_id]
        if answer.calendar is None or answer.rule is None:
            without.append(PortfolioCouponWithoutCalendar(asset_id=bond_id, name=asset.display_name, missing=list(answer.missing)))
            continue
        incomes = _incomes(by_bond[bond_id], shares=shares, taxes=taxes, event_days=event_days, conversions=conversions, bond_currency=asset.currency, report_currency=report_currency)
        nominal_known = asset.quote_base_quantity == NOMINAL_QUOTE_BASE
        records = [IncomeRecord(id=income_id, day=income.day, amount=income.gross, event_day=income.event_day) for income_id, income in incomes.items()]
        holder = holder_calendar(answer.calendar, moves_of[bond_id], records, today=today, interest_start=answer.rule.interest_start, nominal_known=nominal_known)
        plan = _Bond(
            asset=asset,
            holder=holder,
            spans=spans_of[bond_id],
            calendar_rule=answer.rule,
            past_known=answer.calendar.past_known,
            amounts_missing=[*answer.calendar.amounts_missing, *([] if nominal_known else ["nominal"]), *([LOYALTY_START_MISSING] if holder.loyalty_start_missing else [])],
            periods=rate_periods(answer.calendar),
            incomes=incomes,
        )
        # An expected amount at the rate of «a», the end of the page's period (PF-D17)
        plan.day_asks = [conversions.ask(day.expected, asset.currency, report_currency, date_to) for day in holder.days]
        plan.part_asks = [[conversions.ask(part.expected, asset.currency, report_currency, date_to) for part in day.parts] for day in holder.days]
        if holder.redemption is not None:
            plan.redemption_ask = conversions.ask(holder.redemption.expected, asset.currency, report_currency, date_to)
        plans.append(plan)
    await conversions.run(db)

    shown_bonds: list[PortfolioCouponBond] = []
    all_lines: list[PaymentLine] = []
    foreign_lines: list[PaymentLine] = []
    unmatched = 0
    for plan in plans:
        bond, lines = _bond_answer(plan, conversions, start=start)
        shown_bonds.append(bond)
        all_lines.extend(lines)
        if plan.asset.currency != report_currency:
            foreign_lines.extend(lines)
        unmatched += sum(1 for income_id in plan.holder.unmatched if start <= plan.incomes[income_id].day <= today)

    collected = collected_between(all_lines, start, date_to)
    next_months = expected_next_12_months(all_lines, date_to)
    last_maturity = max((bond.maturity_date for bond in shown_bonds), default=None)
    return PortfolioCouponCalendar(
        period_from=date_from,
        period_to=date_to,
        today=today,
        currency=report_currency,
        bonds=shown_bonds,
        months=_months(all_lines, foreign_lines, date_from, last_maturity),
        period_collected=PortfolioCouponCollected(gross=collected.gross, net=collected.net),
        next_12_months=PortfolioCouponNextMonths(expected=next_months.expected, collected=next_months.collected, unknown=next_months.unknown),
        without_calendar=without,
        unmatched_income=unmatched,
        missing_fx_pairs=sorted(conversions.missing),
    )


@dataclass
class _HeldBonds:
    """The bonds of the scope held on at least one day from «da» to today (PF-D30): the asset, its transactions, its
    quantity stream at the share and the stretches it is held (PF-D56), by id."""

    assets: dict[int, Asset]
    transactions: dict[int, list[Transaction]]
    moves: dict[int, list[QuantityMove]]
    spans: dict[int, list[HoldingSpan]]


async def _held_bonds(db: AsyncSession, known: Sequence[Transaction], *, shares: Mapping[int, Decimal], start: date, today: date) -> _HeldBonds:
    asset_ids = {tx.asset_id for tx in known if tx.asset_id is not None}
    if not asset_ids:
        return _HeldBonds({}, {}, {}, {})
    bonds = {asset.id: asset for asset in (await db.execute(select(Asset).where(Asset.id.in_(asset_ids)).where(Asset.asset_type == AssetType.BOND))).scalars()}
    held = _HeldBonds({}, {}, {}, {})
    by_bond: dict[int, list[Transaction]] = {}
    for tx in known:
        if tx.asset_id in bonds:
            by_bond.setdefault(tx.asset_id, []).append(tx)
    for bond_id, txs in by_bond.items():
        moves = _moves(txs, shares)
        spans = holding_spans(moves)
        if any(span.start <= today and (span.through is None or span.through >= start) for span in spans):
            held.assets[bond_id], held.transactions[bond_id], held.moves[bond_id], held.spans[bond_id] = bonds[bond_id], txs, moves, spans
    return held


def _incomes(
    transactions: Sequence[Transaction],
    *,
    shares: Mapping[int, Decimal],
    taxes: Mapping[int, Mapping[str, Decimal]],
    event_days: Mapping[int, date],
    conversions: _Conversions,
    bond_currency: str,
    report_currency: str,
) -> dict[int, _Income]:
    """The bond's INTEREST rows at their broker's share, by id, with the asks of their conversions and their linked
    taxes': all at the rate of the income's day, into the bond's currency and into the report's (PF-D17, PF-H2)."""
    incomes: dict[int, _Income] = {}
    for tx in transactions:
        if tx.type != TransactionType.INTEREST or tx.id is None:
            continue
        movement = cash_movement_from_transaction(tx, share=shares.get(tx.broker_id, _ONE))
        if movement is None:
            continue
        gross, others = movement.native, dict(taxes.get(tx.id, {}))
        net_of_own = net_of_taxes(gross, [others.pop(movement.currency, _ZERO)])
        bond, report = (
            _AmountAsks(
                gross=conversions.ask(gross, movement.currency, target, tx.date),
                net_of_own=conversions.ask(net_of_own, movement.currency, target, tx.date),
                other_taxes=[conversions.ask(amount, currency, target, tx.date) for currency, amount in others.items()],
            )
            for target in (bond_currency, report_currency)
        )
        incomes[tx.id] = _Income(day=tx.date, event_day=event_days.get(tx.id), gross=gross, bond=bond, report=report)
    return incomes


def _bond_answer(plan: _Bond, conversions: _Conversions, *, start: date) -> tuple[PortfolioCouponBond, list[PaymentLine]]:
    """A bond of the answer, its payment days from «da», and its lines in the report's currency for the totals."""
    holder = plan.holder
    in_report = {income_id: _line_amounts(conversions, income.report) for income_id, income in plan.incomes.items()}
    in_bond = {income_id: _line_amounts(conversions, income.bond) for income_id, income in plan.incomes.items()}
    unconverted = {index for index, ask in enumerate(plan.day_asks) if conversions.failed(ask)}
    report_lines = {line.pay_date: line for line in payment_lines(holder, expected=[conversions.answer(ask) for ask in plan.day_asks], unconverted=unconverted, incomes=in_report)[0]}
    bond_lines = {line.pay_date: line for line in payment_lines(holder, expected=[day.expected for day in holder.days], unconverted=(), incomes=in_bond)[0]}
    days = [_payment_day(day, plan, conversions, index=index, bond_line=bond_lines.get(day.pay_date), report_line=report_lines.get(day.pay_date)) for index, day in enumerate(holder.days) if day.pay_date >= start]
    rule, redemption = plan.calendar_rule, holder.redemption
    bond = PortfolioCouponBond(
        asset_id=plan.asset.id,
        name=plan.asset.display_name,
        currency=plan.asset.currency,
        interest_start_date=rule.interest_start,
        maturity_date=rule.maturity,
        coupon_frequency=rule.frequency,
        coupon_type=rule.coupon_type,
        past_known=plan.past_known,
        amounts_missing=plan.amounts_missing,
        rate_periods=[PortfolioCouponRatePeriod(start=period.start, end=period.end, annual_rate=period.annual_rate) for period in plan.periods],
        held=[PortfolioCouponHeldSpan(start=span.start, through=span.through, nominal=span.quantity) for span in plan.spans],
        payment_days=days,
        redemption=(
            PortfolioCouponRedemption(
                pay_date=redemption.pay_date,
                amount_per_100=redemption.amount_per_100,
                expected=redemption.expected,
                expected_report=conversions.answer(plan.redemption_ask),
                is_past=redemption.is_past,
            )
            if redemption is not None and redemption.pay_date >= start
            else None
        ),
    )
    return bond, [line for pay_date, line in sorted(report_lines.items()) if pay_date >= start]


def _payment_day(day: HolderPaymentDay, plan: _Bond, conversions: _Conversions, *, index: int, bond_line: PaymentLine | None, report_line: PaymentLine | None) -> PortfolioCouponPaymentDay:
    """A payment day of the answer: the holder's day, its collected amounts in the bond's and the report's currency."""
    return PortfolioCouponPaymentDay(
        pay_date=day.pay_date,
        status=day.status,
        certainty=day.certainty,
        is_past=day.is_past,
        is_next=day.is_next,
        days_from_reference=day.days_from_reference,
        nominal=day.nominal,
        expected=day.expected,
        expected_report=conversions.answer(plan.day_asks[index]),
        collected=bond_line.collected if bond_line is not None else None,
        collected_net=bond_line.collected_net if bond_line is not None else None,
        collected_report=report_line.collected if report_line is not None else None,
        collected_net_report=report_line.collected_net if report_line is not None else None,
        parts=[
            PortfolioCouponPart(
                kind=part.occurrence.kind,
                certainty=part.occurrence.certainty,
                period_start=part.occurrence.period_start,
                period_end=part.occurrence.period_end,
                annual_rate=part.occurrence.annual_rate,
                amount_per_100=part.occurrence.amount_per_100,
                nominal=part.nominal,
                expected=part.expected,
                expected_report=conversions.answer(plan.part_asks[index][part_index]),
            )
            for part_index, part in enumerate(day.parts)
        ],
    )


def _line_amounts(conversions: _Conversions, asks: _AmountAsks) -> LineAmounts | None:
    """An income's converted gross and net, or None when its own conversion failed; no net when a linked tax's did."""
    gross, net_of_own = conversions.answer(asks.gross), conversions.answer(asks.net_of_own)
    if gross is None or net_of_own is None:
        return None
    return LineAmounts(gross=gross, net=net_of_taxes(net_of_own, [conversions.answer(ask) for ask in asks.other_taxes]))


def _months(lines: Sequence[PaymentLine], foreign: Sequence[PaymentLine], date_from: date | None, last_maturity: date | None) -> list[PortfolioCouponMonth]:
    """Every month from the month of «da» (the first line's without it) to the month of the last maturity, the empty
    ones too: ``monthly_totals`` of every line, and of the lines of bonds in another currency."""
    totals = {(month.year, month.month): month for month in monthly_totals(lines)}
    foreign_totals = {(month.year, month.month): month for month in monthly_totals(foreign)}
    first = date_from if date_from is not None else min((line.pay_date for line in lines), default=None)
    if first is None or last_maturity is None:
        return []
    months: list[PortfolioCouponMonth] = []
    year, month = first.year, first.month
    while (year, month) <= (last_maturity.year, last_maturity.month):
        total, other = totals.get((year, month)), foreign_totals.get((year, month))
        months.append(
            PortfolioCouponMonth(
                year=year,
                month=month,
                collected=total.collected if total is not None else _ZERO,
                expected=total.expected if total is not None else _ZERO,
                unknown=total.unknown if total is not None else 0,
                not_recorded=total.not_recorded if total is not None else _ZERO,
                not_recorded_unknown=total.not_recorded_unknown if total is not None else 0,
                total=total.total if total is not None else _ZERO,
                other_currencies_collected=other.collected if other is not None else _ZERO,
                other_currencies_expected=other.expected if other is not None else _ZERO,
                other_currencies_not_recorded=other.not_recorded if other is not None else _ZERO,
            )
        )
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months
