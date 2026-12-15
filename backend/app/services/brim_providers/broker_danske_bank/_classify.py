"""Danske Bank importer: the class of a custody row and of a cash row (S1)."""

from __future__ import annotations

from decimal import Decimal
from typing import Callable, Dict, Tuple

from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim_providers.broker_danske_bank._common import _CASH_BOOKED, _CASH_FAMILIES, _CUSTODY_BOOKED, _DEMERGER_NEW, _DEMERGER_OLD, _FEE_PREFIX, _INCOME, _ORDER_TYPES, _REFERENCE_RE, _RESERVATION, _SPACES_RE
from backend.app.services.brim_providers.broker_danske_bank._rows import _CashRow, _CustodyRow

# =============================================================================
# CLASSES (S1)
# =============================================================================


def _trade_class(row: _CustodyRow) -> str:
    if row.summa is None or row.price is None:
        return "invalid"
    if row.qty > 0 and row.summa < 0:
        return "buy"
    if row.qty < 0 and row.summa > 0:
        return "sell"
    return "invalid"


def _income_class(row: _CustodyRow) -> str:
    return "income" if row.qty > 0 and row.summa is not None and row.summa > 0 else "invalid"


def _old_line_class(row: _CustodyRow) -> str:
    return "demerger_old" if row.qty < 0 and row.summa is None else "invalid"


def _new_line_class(row: _CustodyRow) -> str:
    return "demerger_new" if row.qty > 0 and row.summa is None else "invalid"


_EVENT_CLASSES: Dict[str, Callable[[_CustodyRow], str]] = {_INCOME: _income_class, _DEMERGER_OLD: _old_line_class, _DEMERGER_NEW: _new_line_class}


def _classify_custody(row: _CustodyRow) -> str:
    if core.norm(row.cells["Tila"]) != _CUSTODY_BOOKED:
        return "status"
    if row.trade is None or row.value is None or not row.name or not row.qty or row.value < row.trade:
        return "invalid"
    order_type = core.norm(row.order_type)
    if order_type in _ORDER_TYPES:
        return _trade_class(row)
    classify = _EVENT_CLASSES.get(order_type)
    return classify(row) if classify is not None else "unknown_type"


def _standalone_class(word: str, amount: Decimal) -> Tuple[str, str]:
    family = _CASH_FAMILIES.get(word)
    if family is None and word.startswith(_FEE_PREFIX):
        family = ("fee", -1)
    if family is not None:
        klass, sign = family
        return (klass, "") if (amount > 0) == (sign > 0) else ("unknown_type", "")
    # Only the holder can pay money into an equity savings account.
    return ("deposit", "") if amount > 0 else ("unknown_type", "")


def _cash_label_class(label: str, amount: Decimal) -> Tuple[str, str]:
    """Class and security name of a booked cash row, from its label and its sign."""
    text = _SPACES_RE.sub(" ", label).strip()
    first, _, rest = text.partition(" ")
    word = first.casefold()
    if word == "osto" and rest:
        return ("buy", rest) if amount < 0 else ("unknown_type", "")
    if word == "myynti" and rest:
        return ("sell", rest) if amount > 0 else ("unknown_type", "")
    match = _REFERENCE_RE.match(text)
    if match is not None and amount > 0:
        return "income", match.group("name")
    return _standalone_class(word, amount)


def _classify_cash(row: _CashRow) -> Tuple[str, str]:
    # A reservation is a hold the bank replaces with the booked movement: known, so left out without a notice (W-B85).
    if core.norm(row.label) == _RESERVATION:
        return "reservation", ""
    if core.norm(row.status) != _CASH_BOOKED:
        return "status", ""
    if row.value is None or not row.amount:
        return "invalid", ""
    return _cash_label_class(row.label, row.amount)
