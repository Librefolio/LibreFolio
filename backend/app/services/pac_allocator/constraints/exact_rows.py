"""Rows a plan can meet exactly, whatever their size (PN-MARGINE of release 1.5, plan §9.71).

SCIP lets a linear row be broken by a millionth of its side: on 1 550 000 cents, by a cent and a half, which the exact replay
refuses. A margin against it leaves the best plan out whenever that plan meets the limit exactly, by up to one share of an
Asset, and the worse one is then proven. So no row here has a margin: a large one is written on more than one digit instead.

    value ≤ M · K + r    becomes    r − M ≤ value − M · k ≤ r,    k whole, k ≤ K

``k`` counts packets of ``M`` steps and has an exact bound, the row's side is smaller than ``M``, and so is what SCIP lets
through. Every value up to the side has its ``k`` and no other has one: the plans are the same, and so is the relaxation.

A side is not the only large number a row can hold. SCIP reads a decision as whole within a millionth, and where one share is
worth 21 000 000 steps that millionth is worth 21 of them. So a sum of decisions (``add_decision_rows``) is written digit by digit,
as a sum in column is: every weight and the side in base 1 000, a carry from each column to the next, no number above 1 000.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from backend.app.services.pac_allocator.numeric import ExactRatio

if TYPE_CHECKING:  # pragma: no cover - typing only, avoids a hard pyscipopt import for readers
    from pyscipopt import Constraint, Model, Variable

    from backend.app.services.pac_allocator.constraints.facts import LinearTerm

#: SCIP's relative tolerance on a row (``numerics/feastol``), as a count: a side of this many steps can miss one.
STEPS_WITH_RELATIVE_SLACK = 10**6
# The most packets a row counts: few enough that ``k`` itself is compared exactly.
_PACKETS = 10**5
# The base of the digits: a decision a millionth away from whole moves a column by a thousandth of a step.
_DIGIT = 10**3


def add_at_most(model: Model, value: LinearTerm, side: float, *, name: str, step: float = 1.0) -> Constraint:
    """``value ≤ side``, where the values that count are ``step`` apart: as it is while SCIP's tolerance is below a step, on
    two digits above. ``value`` may hold constants, which SCIP moves to the side and which count in its size."""
    row = model.addCons(value <= side, name=name)
    seen = model.getRhs(row)
    if abs(seen) <= STEPS_WITH_RELATIVE_SLACK * step:
        return row
    model.delCons(row)
    return _on_two_digits(model, value, side, seen, name)


def add_at_least(model: Model, value: LinearTerm, side: float, *, name: str, step: float = 1.0) -> Constraint:
    """``value ≥ side``, as ``add_at_most``."""
    row = model.addCons(value >= side, name=name)
    seen = model.getLhs(row)
    if abs(seen) <= STEPS_WITH_RELATIVE_SLACK * step:
        return row
    model.delCons(row)
    return _on_two_digits(model, -1.0 * value, -side, -seen, name)


def add_decision_rows(model: Model, terms: list[tuple[ExactRatio, Variable]], *, most: ExactRatio | None = None, least: ExactRatio | None = None, name_most: str = "", name_least: str = "") -> None:
    """A sum of whole decisions, each worth its exact amount, between two exact bounds: counted on the amounts' common measure,
    so every value is whole and so are the bounds (floor of the largest, ceil of the least)."""
    measure = common_measure([abs(worth) for worth, _variable in terms])
    counted = [((worth / measure).numerator, variable) for worth, variable in terms]
    if most is not None:
        count = most / measure
        _add_count_row(model, counted, count.numerator // count.denominator, name_most)
    if least is not None:
        count = -least / measure
        _add_count_row(model, [(-weight, variable) for weight, variable in counted], count.numerator // count.denominator, name_least)


def _add_count_row(model: Model, terms: list[tuple[int, Variable]], side: int, name: str) -> None:
    """``Σ weight · decision ≤ side``, all whole: one row while its numbers are small, one row a digit above.

    Column by column, ``Σ digit · decision + carry in − base · carry out`` lies in the ``base`` whole numbers up to the side's
    digit. So the carry out is what is left over that digit, rounded up, and the last column, with no carry out, is the row.

    The plain sum stands beside the columns: they already say it, exactly, so it leaves no plan out. SCIP needs it to search:
    without it, two amounts on 60 000 EUR took 53 000 nodes to find no plan, and a tenth of a second with it."""
    if max(abs(side), *(abs(weight) for weight, _variable in terms)) <= STEPS_WITH_RELATIVE_SLACK:
        model.addCons(_weighted(terms) <= side, name=name)
        return
    model.addCons(_weighted(terms) <= side, name=f"{name}:whole")
    carried: LinearTerm = 0.0
    column = 0
    while max(abs(side), *(abs(weight) for weight, _variable in terms)) > _DIGIT:
        side, digit = divmod(side, _DIGIT)
        carry = model.addVar(vtype="I", lb=None, ub=None, name=f"carry:{column}:{name}")
        row = model.addCons(_weighted([(weight % _DIGIT, variable) for weight, variable in terms]) + carried - _DIGIT * carry <= digit, name=f"{name}:{column}")
        model.chgLhs(row, digit - _DIGIT + 1)
        terms = [(weight // _DIGIT, variable) for weight, variable in terms]
        carried = carry
        column += 1
    model.addCons(_weighted(terms) + carried <= side, name=name)


def _weighted(terms: list[tuple[int, Variable]]) -> LinearTerm:
    return sum((float(weight) * variable for weight, variable in terms if weight), 0.0)


def common_measure(values: list[ExactRatio]) -> ExactRatio:
    """The largest amount every one of ``values`` is a whole multiple of."""
    return ExactRatio(math.gcd(*(value.numerator for value in values)), math.lcm(*(value.denominator for value in values)))


def packets_of(amount: float) -> tuple[int, int]:
    """The size of a packet for an amount this large, and the whole packets in it."""
    packet = max(1, math.ceil(abs(amount) / _PACKETS))
    return packet, math.floor(amount / packet)


def _on_two_digits(model: Model, value: LinearTerm, side: float, seen: float, name: str) -> Constraint:
    """``value ≤ side``; ``seen`` is ``side`` without the constants of ``value``: the variables alone are at most that. The row
    is closed on both sides, or presolve would set ``k`` to its bound and put the large number back on the side."""
    packet, most = packets_of(seen)
    rest = seen - packet * most
    lowest = _lowest(value)
    least = None if lowest is None else min(most, math.ceil((lowest - rest) / packet))
    packets = model.addVar(vtype="I", lb=least, ub=most, name=f"packets:{name}")
    row = model.addCons(value - packet * packets <= side - packet * most, name=name)
    model.chgLhs(row, rest - packet)
    return row


def _lowest(value: LinearTerm) -> float | None:
    """The least the variables of ``value`` can add up to inside their bounds; ``None`` where one has no bound."""
    total = 0.0
    for term, factor in value.terms.items():
        if not term.vartuple or factor == 0:
            continue
        (variable,) = term.vartuple
        bound = variable.getLbOriginal() if factor > 0 else variable.getUbOriginal()
        if abs(bound) >= 1e20:
            return None
        total += factor * bound
    return total
