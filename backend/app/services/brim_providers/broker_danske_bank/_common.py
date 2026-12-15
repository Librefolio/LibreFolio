"""Danske Bank importer: the constants, and the text, number and date helpers every other module uses."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

import structlog

from backend.app.db.models import TransactionType
from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim_providers._brim_io import read_decimal

logger = structlog.get_logger(__name__)

HISTORY_TAG = "danske_bank"
# The equity savings cash account is in euro, and the cash statement has no currency column.
CURRENCY = "EUR"
LAG_BUSINESS_DAYS = 5
PROOF_WINDOW_DAYS = 30
MAX_MATCH_CANDIDATES = 8
CENT = core.CENT
ZERO = Decimal("0")

CUSTODY_COLUMNS = ("Kauppapäivä", "Arvopäivä", "Sijoituskohde", "Määrä", "Kurssi", "Palkkio<br/>sis. Alv", "Summa", "H", "Tila", "Toimeksiantotyyppi")
CASH_COLUMNS = ("Pvm", "Saaja/Maksaja", "Määrä", "Saldo", "Tila", "Tarkastus")
LF_COLUMNS = ("lf_row_kind", "lf_zone", "lf_reason", "lf_checkpoint", "lf_source", "lf_match_key", "lf_value", "lf_currency", "lf_proof")
COMBINED_HEADERS = [*LF_COLUMNS, *(f"custody:{column}" for column in CUSTODY_COLUMNS), *(f"cash:{column}" for column in CASH_COLUMNS)]
_COMBINED_MARKERS = ("lf_row_kind", "lf_source", "custody:Toimeksiantotyyppi", "cash:Saaja/Maksaja")

# Normalised header -> column name in the combined file. The account column is read for
# the account check only and is never copied (it is an account number).
_ACCOUNT = "Säilytystili"
_CUSTODY_HEADERS = {
    "kauppapäivä": "Kauppapäivä",
    "arvopäivä": "Arvopäivä",
    "sijoituskohde": "Sijoituskohde",
    "määrä": "Määrä",
    "kurssi": "Kurssi",
    "palkkio sis. alv": "Palkkio<br/>sis. Alv",
    "summa": "Summa",
    "valuutta": "H",
    "tila": "Tila",
    "toimeksiantotyyppi": "Toimeksiantotyyppi",
    "säilytystili": _ACCOUNT,
}
_CUSTODY_REQUIRED = {"Kauppapäivä", "Arvopäivä", "Sijoituskohde", "Määrä", "Kurssi", "Summa", "Tila", "Toimeksiantotyyppi"}
_CASH_HEADERS = {"pvm": "Pvm", "saaja/maksaja": "Saaja/Maksaja", "määrä": "Määrä", "saldo": "Saldo", "tila": "Tila", "tarkastus": "Tarkastus"}
_CASH_REQUIRED = {"Pvm", "Saaja/Maksaja", "Määrä", "Saldo", "Tila"}
_HEADER_SCAN_ROWS = 20

_CUSTODY_BOOKED = "toteutettu"
_CASH_BOOKED = "toteutunut"
_RESERVATION = "varaus"
_ORDER_TYPES = {"rajakurssi", "päivän kurssi", "pikakauppa"}
_INCOME = "tuotto"
_DEMERGER_OLD = "jakautuminen, vanha"
_DEMERGER_NEW = "jakautuminen, uusi"

# First word of a standalone cash label -> (class, sign the amount must have).
_CASH_FAMILIES = {"nosto": ("withdrawal", -1), "vero": ("tax", -1), "korko": ("interest", 1), "hyvityskorko": ("interest", 1)}
_FEE_PREFIX = "palvelumaksu"
_STANDALONE_TYPES = {
    "deposit": TransactionType.DEPOSIT,
    "withdrawal": TransactionType.WITHDRAWAL,
    "tax": TransactionType.TAX,
    "fee": TransactionType.FEE,
    "interest": TransactionType.INTEREST,
}
_PAIRED = ("buy", "sell", "income")
_MOVEMENTS = ("buy", "sell", "demerger_old", "demerger_new")
_TRUTH_KINDS = ("truth_cash", "truth_position", "verification")
_EXCLUDED_ORDER = ("no_counterpart", "ambiguous", "not_yet_settled", "outside_cash_coverage", "status", "reservation", "unknown_type", "invalid", "superseded")
# W-B85, the developer's principle for BRIM plugins (19/10): a row the plugin knows it may leave out goes silently, with a log
# line, and stays in the set's accounting; a row it does not know goes with a warning that asks the user to open an issue
# (`context.report_issue`), so that the plugin learns the case.
_SILENT_EXCLUSIONS = frozenset({"reservation"})
_REPORTED_EXCLUSIONS = frozenset({"status"})
# The cash classes that are no booked movement: the balance chain leaves them out.
_UNBOOKED_CLASSES = frozenset({"status", "reservation", "invalid"})

_SPACES_RE = re.compile(r"\s+")
_DATE_RE = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$")
_REFERENCE_RE = re.compile(r"^(?P<name>.*\S)\s+(?P<ref>\d{10})$")


# =============================================================================
# TEXT, NUMBERS AND DATES
# =============================================================================


def _cell_text(value: Any) -> str:
    """A spreadsheet cell as text: dates as ``dd.mm.yyyy``, numbers in their shortest decimal form."""
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        return value.strftime("%d.%m.%Y")
    if isinstance(value, float):
        return core.plain(Decimal(repr(value)))
    if isinstance(value, Decimal):
        return core.plain(value)
    return str(value).strip()


def _to_date(text: str) -> Optional[date]:
    match = _DATE_RE.match(text.strip())
    if match is None:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _to_decimal(text: str) -> Optional[Decimal]:
    """A Finnish or plain number: spaces (also NBSP) as thousands, comma or dot as decimal, Unicode minus."""
    value = read_decimal(text.replace("\u2212", "-"), comma="decimal", drop=" \xa0\u202f")
    return value if value is not None and value.is_finite() else None
