"""The allocation parts of a position (plan 68): an asset's classification by country and sector as steps, and the
share of a day's value each voice gets.

Lane K8 of 1.5 cut it out of ``daily_state.py``, bodies unchanged.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date as date_type
from decimal import Decimal
from typing import NamedTuple

from backend.app.services.financial_math.series_steps import value_at

#: The profile voices of an asset's countries and sectors (plan 68, D2), the two dimensions of the allocation it splits.
GEOGRAPHY_VOICE = "geography"


SECTOR_VOICE = "sector"


#: The bucket of a value with no country or sector: no profile, a voice emptied on purpose, or the country «Other».
_UNKNOWN = "Unknown"


@dataclass(frozen=True, slots=True)
class ClassificationStep:
    """One stretch of an asset's countries or sectors (plan 68, D2): from ``date`` to ``through``, both included, the
    value splits by ``weights`` (key → fraction, summing to 1). ``None``: the voice emptied on purpose, read as unknown."""

    date: date_type
    through: date_type
    weights: Mapping[str, Decimal] | None


#: An asset's classification: voice (``GEOGRAPHY_VOICE``, ``SECTOR_VOICE``) → its steps, in ascending order.
AssetClassification = Mapping[str, Sequence[ClassificationStep]]


def _weights_on(steps: Sequence[ClassificationStep], day: date_type) -> Mapping[str, Decimal] | None:
    """The weights of ``day``: the step holding it; before the first step the first (the replay starts before the range
    the steps were read for, plan I18), after the last the last."""
    step = value_at(steps, day)
    if step is None:
        step = steps[0] if day < steps[0].date else steps[-1]
    return step.weights


class AllocationParts(NamedTuple):
    """How one asset's value splits on one day (lane 80, B1a): the whole value under its type, and ordered ``(key,
    amount)`` pairs for its sectors and its countries. A key can repeat (the country «Other» is named ``Unknown`` beside
    a real ``Unknown``): a caller adds every pair, in order. A named tuple: built for every held position on every
    computed day, it costs what a tuple costs."""

    type_key: str
    sector: tuple[tuple[str, Decimal], ...]
    geography: tuple[tuple[str, Decimal], ...]


def _voice_parts(steps: Sequence[ClassificationStep] | None, voice: str, day: date_type, value: Decimal) -> tuple[tuple[str, Decimal], ...]:
    """The pairs of one voice: ``value * weight`` per key of the day's weights, in their order; no weights → all
    ``Unknown``. In geography the country «Other» (a source's «rest of the world») is ``Unknown`` too."""
    weights = _weights_on(steps, day) if steps else None
    if not weights:
        return ((_UNKNOWN, value),)
    if voice == GEOGRAPHY_VOICE:
        return tuple([(_UNKNOWN if name == "Other" else name, value * weight) for name, weight in weights.items()])
    return tuple([(name, value * weight) for name, weight in weights.items()])


def allocation_parts(asset_type: str, classification: AssetClassification | None, day: date_type, value: Decimal) -> AllocationParts:
    """The allocation parts of ``value`` held in one asset on ``day``: by its type, and by the countries and sectors its
    profile has on that day (plan 68, D2). No profile, a voice absent or emptied on purpose: the whole value is unknown
    in that dimension. The one home of this split: the daily replay and the filtered views of the «Allocazione» tab
    both read it."""
    voices = classification or {}
    return AllocationParts(
        type_key=asset_type,
        sector=_voice_parts(voices.get(SECTOR_VOICE), SECTOR_VOICE, day, value),
        geography=_voice_parts(voices.get(GEOGRAPHY_VOICE), GEOGRAPHY_VOICE, day, value),
    )


def allocation_voice_parts(classification: AssetClassification | None, voice: str, day: date_type, value: Decimal) -> tuple[tuple[str, Decimal], ...]:
    """One voice of :func:`allocation_parts` (``SECTOR_VOICE`` or ``GEOGRAPHY_VOICE``), the same pairs: for a reader of
    one dimension, which need not split the other on every day of a history (the «Allocazione» tab)."""
    return _voice_parts((classification or {}).get(voice), voice, day, value)


def _classification_change_days(classifications: Mapping[int, AssetClassification | None]) -> set[date_type]:
    """The first day of every step whose weights differ from the step before it, for any asset and voice: the days the
    allocation changes with nothing else moving. A step that only changes source (same weights) is not one."""
    days: set[date_type] = set()
    for voices in classifications.values():
        for steps in (voices or {}).values():
            days.update(step.date for previous, step in zip(steps, steps[1:], strict=False) if step.weights != previous.weights)
    return days
