"""The payout text of a step-up BTP (BTP Valore, BTP Più): the rates of its steps and its loyalty bonus.

Borsa Italiana gives them only in words («Descrizione Payout» / «Payout Description»), always in the same form: «Per i
primi 3 anni vi sarà un tasso pari al 4,10% e per i secondi 2 anni un tasso pari al 4,50%», «For the first 3 years there
will be a rate equal to 4.10% and for the following 2 years a rate equal to 4.50%». A text of another form gives nothing:
these rates enter the coupon calendar, so a doubtful one is left for the user to write.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import NamedTuple

from backend.app.services.financial_math.interest import anchored_coupon_date

_HUNDRED = Decimal(100)
_NUMBER = r"(\d+(?:[.,]\d+)?)"
_PERCENT = r"\s*(?:%|per\s+cento\b|per\s?cent\b)"
#: «per i primi 3 anni … un tasso pari al 4,10%», the rate in the same clause as its years.
_STEP = re.compile(
    "|".join(
        (
            rf"\bper\s+(?:i|gli)\s+\w+\s+(\d+)\s+anni\b[^%.,;]*?\btasso\s+pari\s+al?\s+{_NUMBER}{_PERCENT}",
            rf"\bfor\s+the\s+\w+\s+(\d+)\s+years\b[^%.,;]*?\brate\s+equal\s+to\s+{_NUMBER}{_PERCENT}",
        )
    ),
    re.IGNORECASE,
)
#: The path of the years, «(3-2-2)».
_PATH = re.compile(r"\(\s*(\d+(?:\s*-\s*\d+)+)\s*\)")
#: «"Premio Fedeltà" pari al 0,5 per cento lordo sul capitale nominale»: a fixed part of the nominal, nothing else (a
#: BTP Futura's premium follows the GDP).
_BONUS = re.compile(
    "|".join(
        (
            rf"\bpremio\s+fedeltà\W*\s*pari\s+al?\s+{_NUMBER}{_PERCENT}\s+lordo\s+sul\s+capitale\s+nominale\b",
            rf"\bpremium\s+(?:by\s+the\s+MEF\s+)?equal\s+to\s+(?:an?\s+)?{_NUMBER}{_PERCENT}\s+on\s+a\s+pre-tax\s+basis\s+on\s+the\s+(?:non-revalued\s+)?principal\b",
        )
    ),
    re.IGNORECASE,
)
#: A sentence about a premium, and where one ends («… pari al 4%.Gli investitori», never the point of «0.5»).
_BONUS_MENTION = re.compile(r"\b(?:premio|premi|premium|premiums|bonus)\b", re.IGNORECASE)
_SENTENCE_END = re.compile(r"\.(?!\d)|(?<!\d)\.")
_ANY_PERCENT = re.compile(rf"{_NUMBER}{_PERCENT}", re.IGNORECASE)


class PayoutStep(NamedTuple):
    """So many years at an annual rate (a fraction)."""

    years: int
    rate: Decimal


def _rate(number: str) -> Decimal:
    return Decimal(number.replace(",", ".")) / _HUNDRED


def payout_steps(text: str) -> tuple[PayoutStep, ...]:
    """The steps of the text, in order; empty when it names fewer than two, or other years than its path «(3-2)»."""
    steps = tuple(PayoutStep(int(match[1] or match[3]), _rate(match[2] or match[4])) for match in _STEP.finditer(text))
    path = _PATH.search(text)
    if len(steps) < 2 or (path is not None and [int(years) for years in path[1].split("-")] != [step.years for step in steps]):
        return ()
    return steps


def names_steps(text: str) -> bool:
    """Whether the text gives two rates or more, even when they do not add up."""
    return len(_STEP.findall(text)) >= 2


def bonus_sentences(text: str) -> list[str]:
    """The sentences of the text that speak of a premium."""
    return [sentence for sentence in _SENTENCE_END.split(text) if _BONUS_MENTION.search(sentence)]


def loyalty_bonus(sentences: Sequence[str]) -> Decimal | None:
    """The loyalty bonus as a fraction of the nominal, when ``sentences`` hold one percentage only, in the known form
    (PF-D59): a bonus paid in two steps, a range or one tied to an index is no single number."""
    if sum(len(_ANY_PERCENT.findall(sentence)) for sentence in sentences) != 1:
        return None
    match = next((found for sentence in sentences if (found := _BONUS.search(sentence))), None)
    return _rate(match[1] or match[2]) if match is not None else None


def coupon_schedule(steps: Sequence[PayoutStep], start: date, maturity: date, *, annual_rate: Decimal | None, rate_day: date | None) -> list[dict[str, date | Decimal]] | None:
    """The rows of ``coupon_schedule``, each a stretch of accrual (PF-D47): from the day its rate starts to the day
    before the next one's, the last to the maturity.

    None when the steps do not fit the bond: none at all, years that do not fill ``start`` → ``maturity``, or a rate on
    ``rate_day`` other than the page's ``annual_rate`` (not compared when the page lacks either).
    """
    left = sum(step.years for step in steps)
    if not steps or anchored_coupon_date(maturity, -12 * left) != start:
        return None
    starts = []
    for step in steps:
        starts.append(anchored_coupon_date(maturity, -12 * left))
        left -= step.years
    if annual_rate is not None and rate_day is not None:
        in_force = [step.rate for step, first in zip(steps, starts, strict=True) if first <= rate_day] or [steps[0].rate]
        if in_force[-1] != annual_rate:
            return None
    ends = [*(following - timedelta(days=1) for following in starts[1:]), maturity]
    return [{"from": first, "to": end, "rate": step.rate} for step, first, end in zip(steps, starts, ends, strict=True)]
