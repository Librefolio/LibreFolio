"""
Test Suite: what each BRIM plugin's text-to-date parser reads

Written ahead of a refactor of the date parsers, so that it cannot change a date silently. Every date here is invented,
with a day that differs from the month: a day/month swap shows as a wrong value.

Characterisation only: each row is what the parser does today, the lenient readings included. For each parser: every
format it accepts, what its own pre-processing lets through or stops, what it refuses (another broker's format among
them) and an impossible date. The result type is pinned too: ``date``, or ``datetime`` for the parsers that keep the time.

PURE: pure functions on literals; no file, no database, no server.
"""

from __future__ import annotations

from datetime import date, datetime

import pytest

from backend.app.services.brim_providers import _brim_io
from backend.app.services.brim_providers.broker_avanza import plugin as avanza
from backend.app.services.brim_providers.broker_bitvavo import plugin as bitvavo
from backend.app.services.brim_providers.broker_bux import plugin as bux
from backend.app.services.brim_providers.broker_coinbase import plugin as coinbase
from backend.app.services.brim_providers.broker_cointracking import plugin as cointracking
from backend.app.services.brim_providers.broker_cryptocom import plugin as cryptocom
from backend.app.services.brim_providers.broker_degiro import plugin as degiro
from backend.app.services.brim_providers.broker_delta import plugin as delta
from backend.app.services.brim_providers.broker_directa import plugin as directa
from backend.app.services.brim_providers.broker_disnat import plugin as disnat
from backend.app.services.brim_providers.broker_etoro import plugin as etoro
from backend.app.services.brim_providers.broker_fineco import plugin as fineco
from backend.app.services.brim_providers.broker_finpension import plugin as finpension
from backend.app.services.brim_providers.broker_freetrade import plugin as freetrade
from backend.app.services.brim_providers.broker_generic_csv import plugin as generic_csv
from backend.app.services.brim_providers.broker_ibkr import plugin as ibkr
from backend.app.services.brim_providers.broker_investengine import plugin as investengine
from backend.app.services.brim_providers.broker_investimental import plugin as investimental
from backend.app.services.brim_providers.broker_parqet import plugin as parqet
from backend.app.services.brim_providers.broker_rabobank import plugin as rabobank
from backend.app.services.brim_providers.broker_relai import plugin as relai
from backend.app.services.brim_providers.broker_revolut import plugin as revolut
from backend.app.services.brim_providers.broker_saxo import plugin as saxo
from backend.app.services.brim_providers.broker_schwab import plugin as schwab
from backend.app.services.brim_providers.broker_swissquote import plugin as swissquote
from backend.app.services.brim_providers.broker_traderepublic import plugin as traderepublic
from backend.app.services.brim_providers.broker_trading212 import plugin as trading212
from backend.app.services.brim_providers.broker_xtb import _workbook as xtb_workbook

# id -> the parser. Bitvavo reads two columns, so its "text" is the (date, time) pair.
PARSERS = {
    "avanza": avanza._parse_avanza_date,
    "bitvavo": lambda pair: bitvavo._parse_bitvavo_datetime(*pair),
    "bux": bux._parse_bux_datetime,
    "coinbase": coinbase._parse_coinbase_datetime,
    "cointracking": cointracking._parse_cointracking_date,
    "cryptocom": cryptocom._parse_cryptocom_datetime,
    "degiro": degiro._parse_degiro_date,
    "delta": delta._parse_delta_date,
    "directa": directa._parse_directa_date,
    "disnat": disnat._parse_disnat_date,
    "etoro": etoro._parse_etoro_date,
    "fineco": fineco._parse_fineco_date,
    "finpension": finpension._parse_finpension_date,
    "freetrade": freetrade._parse_freetrade_datetime,
    "generic_csv": generic_csv.parse_date,
    "ibkr": ibkr._parse_ibkr_date,
    "investengine": investengine._parse_investengine_date,
    "investimental": investimental._parse_investimental_date,
    "investimental_datetime": investimental._parse_investimental_datetime,
    "parqet": parqet._parse_parqet_date,
    "rabobank": rabobank._parse_rabobank_date,
    "relai": relai._parse_relai_datetime,
    "revolut": revolut._parse_revolut_datetime,
    "revolut_crypto": revolut._parse_revolut_crypto_moment,
    "saxo": saxo._parse_saxo_date,
    "schwab": schwab._parse_schwab_date,
    "swissquote": swissquote._parse_swissquote_date,
    "traderepublic": traderepublic._parse_traderepublic_date,
    "trading212": trading212._parse_trading212_datetime,
    "trading212_timestamp": trading212._parse_trading212_timestamp,
    "xtb_cell": xtb_workbook.cell_datetime,
    "io": _brim_io.to_date,
}

DAY = date(2024, 3, 5)
MOMENT = datetime(2024, 3, 5, 10, 11, 12)
MIDNIGHT = datetime(2024, 3, 5)


def day(*texts: object) -> list:
    """Rows for texts that all read as ``DAY``."""
    return [(text, DAY) for text in texts]


# id -> the (text, expected) rows it reads. The first row is also read with surrounding spaces.
READS = {
    "avanza": day("2024-03-05"),
    "bitvavo": day(("2024-03-05", "10:11:12.123456"), ("2024-03-05", "10:11:12"), ("2024-03-05", ""), ("2024-03-05 10:11:12", "")),
    # Cut to 26 characters: a seventh fraction digit and a tail after six are dropped.
    "bux": day("2024-03-05 10:11:12.123456", "2024-03-05 10:11:12", "2024-03-05", "2024-03-05 10:11:12.1234567", "2024-03-05 10:11:12.123456 tail"),
    # " UTC" is removed wherever it stands.
    "coinbase": day("2024-03-05 10:11:12 UTC", "2024-03-05 10:11:12", "2024-03-05", "2024-03-05 UTC", "2024-03-05 UTC 10:11:12"),
    "cointracking": day("05.03.2024 10:11:12", "2024-03-05 10:11:12", "2024-03-05"),
    "cryptocom": day("2024-03-05 10:11:12", "2024-03-05"),
    "degiro": day("05-03-2024"),
    # The written local date, never shifted to UTC. ``2024-3-5`` is read by the strptime fallback only.
    "delta": day(
        "2024-03-05",
        "2024-03-05 10:11:12",
        "2024-03-05 10:11:12.123456",
        "2024-03-05T10:11:12Z",
        "2024-03-05 10:11:12+0200",
        "2024-03-05T23:30:00-05:00",
        "2024-03-05T00:30:00+05:00",
        "20240305",
        "2024-3-5",
    ),
    "directa": day("05-03-2024"),
    "disnat": day("2024-03-05"),
    "etoro": day("05/03/2024 10:11:12", "05/03/2024"),
    "fineco": day("05/03/2024"),
    "finpension": day("2024-03-05"),
    # "Z" is removed, then the text is cut to 26 characters: an offset after six fraction digits is dropped.
    "freetrade": day(
        "2024-03-05T10:11:12.123456Z",
        "2024-03-05T10:11:12Z",
        "2024-03-05T10:11:12",
        "2024-03-05",
        "2024-03-05Z",
        "2024-03-05T10:11:12.1234567Z",
        "2024-03-05T10:11:12.123456+02:00",
    ),
    # The nine formats of the default order; the month-first one only when the day-first one cannot read.
    "generic_csv": [*day("2024-03-05", "05/03/2024", "05-03-2024", "2024/03/05", "05.03.2024", "20240305", "5 Mar 2024", "5 March 2024"), ("03/25/2024", date(2024, 3, 25))],
    # Double quotes are removed; %Y%m%d also takes one-digit months and days.
    "ibkr": day("20240305", '"20240305"', "2024035", "202435"),
    "investengine": day("05/03/24 10:11:12", "05/03/24", "05/03/2024 10:11:12", "05/03/2024"),
    "investimental": day("2024-03-05 10:11:12", "2024-03-05"),
    "investimental_datetime": [("2024-03-05 10:11:12", MOMENT)],
    "parqet": day(
        "2024-03-05T10:11:12Z",
        "2024-03-05",
        "2024-03-05Z",
        "2024-03-05 10:11:12",
        "2024-03-05T10:11:12.1234567Z",
        "2024-03-05T23:30:00-05:00",
        "2024-03-05T00:30:00+05:00",
        "20240305",
    ),
    "rabobank": day("05-03-2024"),
    "relai": day(
        "2024-03-05T10:11:12Z",
        "2024-03-05",
        "2024-03-05Z",
        "2024-03-05 10:11:12",
        "2024-03-05T10:11:12.1234567Z",
        "2024-03-05T23:30:00-05:00",
        "2024-03-05T00:30:00+05:00",
        "20240305",
    ),
    "revolut": day(
        "2024-03-05T10:11:12.123456Z",
        "2024-03-05T10:11:12Z",
        "2024-03-05T10:11:12",
        "2024-03-05",
        "2024-03-05Z",
        "2024-03-05T10:11:12.123456789Z",
        "2024-03-05T10:11:12.123456+02:00",
    ),
    # Four formats; outer quotes removed, inner whitespace collapsed, "Sept " read as "Sep ".
    "revolut_crypto": [
        ("Mar 5, 2024, 1:11:12 PM", datetime(2024, 3, 5, 13, 11, 12)),
        ("March 5, 2024, 10:11:12 AM", MOMENT),
        ("5 Mar 2024, 10:11:12", MOMENT),
        ("5 March 2024, 10:11:12", MOMENT),
        ("5 Sept 2024, 10:11:12", datetime(2024, 9, 5, 10, 11, 12)),
        ("Sept 5, 2024, 10:11:12 AM", datetime(2024, 9, 5, 10, 11, 12)),
        ("5 September 2024, 10:11:12", datetime(2024, 9, 5, 10, 11, 12)),
        ('"Mar 5, 2024, 10:11:12 AM"', MOMENT),
        (' " 5 Mar 2024, 10:11:12 " ', MOMENT),
        ("5  Mar   2024,  10:11:12", MOMENT),
    ],
    "saxo": day("05-Mar-2024", "05-March-2024", "5-mar-2024"),
    # Month first. What follows " as of " is never read.
    "schwab": [*day("03/05/2024", "03/05/2024 as of 03/01/2024", "03/05/2024  as of 03/01/2024", "03/05/2024 as of 99/99/9999"), ("05/03/2024", date(2024, 5, 3))],
    "swissquote": day("05-03-2024 10:11:12", "05-03-2024"),
    # Cut to 19 characters: whatever follows the seconds is dropped.
    "traderepublic": day("2024-03-05", "2024-03-05T10:11:12", "2024-03-05 10:11:12", "2024-03-05T10:11:12.123Z", "2024-03-05T10:11:12+02:00", "2024-03-05 10:11:12 tail"),
    "trading212": day("2024-03-05 10:11:12.123456", "2024-03-05 10:11:12", "2024-03-05", "2024-03-05 10:11:12.1234567", "2024-03-05 10:11:12.123456 tail"),
    "trading212_timestamp": [
        ("2024-03-05 10:11:12.123456", MOMENT.replace(microsecond=123456)),
        ("2024-03-05 10:11:12", MOMENT),
        ("2024-03-05 10:11:12.5", MOMENT.replace(microsecond=500000)),
        ("2024-03-05 10:11:12.1234567", MOMENT.replace(microsecond=123456)),
        ("2024-03-05 10:11:12.123456 tail", MOMENT.replace(microsecond=123456)),
    ],
    "xtb_cell": [
        ("2024-03-05 10:11:12.5", MOMENT.replace(microsecond=500000)),
        ("2024-03-05 10:11:12", MOMENT),
        ("2024-03-05", MIDNIGHT),
        ("05.03.2024 10:11:12", MOMENT),
        ("05.03.2024", MIDNIGHT),
    ],
    "io": day("05/03/2024", "05.03.2024", "2024-03-05", "05-03-2024", "05/03/24", "05.03.24"),
}

# id -> texts it refuses, the empty and blank ones aside.
REFUSES = {
    "avanza": ["05.03.2024", "2024-03-05 10:11:12"],
    # Never cut: a seventh fraction digit is refused.
    "bitvavo": [("05/03/2024", "10:11:12"), ("2024-03-05", "10:11"), ("2024-03-05", "10:11:12.1234567"), ("2024-03-05", "10:11:12Z"), ("", "10:11:12")],
    "bux": ["2024-03-05 10:11:12Z", "2024-03-05T10:11:12", "05-03-2024"],
    # Not stripped again after " UTC" is removed: a second space stays.
    "coinbase": ["2024-03-05 10:11:12  UTC", "2024-03-05T10:11:12Z", "2024-03-05 10:11:12.5 UTC", "2024-03-05 10:11:12 tail"],
    "cointracking": ["05.03.2024", "05/03/2024 10:11:12", "2024-03-05 10:11:12.5", "2024-03-05 10:11:12 tail"],
    "cryptocom": ["2024-03-05 10:11:12 UTC", "2024-03-05T10:11:12", "05/03/2024", "2024-03-05 10:11:12.123456", "2024-03-05 10:11:12 tail"],
    "degiro": ["05/03/2024", "2024-03-05", "05-03-2024 10:11", "05-03-2024 10:11:12"],
    "delta": ["05/03/2024", "2024-03-05Z", "2024-03-05 10:11:12 UTC"],
    "directa": ["05/03/2024", "2024-03-05", "05-03-2024 10:11:12"],
    "disnat": ["-", " - ", "05/03/2024", "2024-03-05 10:11:12"],
    "etoro": ["2024-03-05", "05-03-2024", "05/03/2024 10:11", "05/03/24"],
    "fineco": ["05.03.2024", "05/03/24", "05/03/2024 10:11:12"],
    "finpension": ["05.03.2024", "2024-03-05 10:11:12"],
    "freetrade": ["2024-03-05T10:11:12+02:00", "2024-03-05 10:11:12", "05/03/2024", "2024-03-05T10:11:12 Z"],
    "generic_csv": ["05/03/24", "Mar 5, 2024", "2024-03-05 10:11:12"],
    # Stripped before the quotes are removed: spaces inside the quotes stay.
    "ibkr": ["2024-03-05", '" 20240305 "', "20240305;101112"],
    "investengine": ["2024-03-05", "05-03-2024"],
    "investimental": ["05.03.2024", "2024-03-05T10:11:12", "2024-03-05 10:11:12.5", "2024-03-05 10:11:12 tail", "2024-03-05 10:11:12 UTC"],
    "investimental_datetime": ["2024-03-05", "2024-03-05T10:11:12", "2024-03-05 10:11:12.5"],
    "parqet": ["05.03.2024", "2024-3-5", "2024-03-05 10:11:12 UTC"],
    "rabobank": ["05/03/2024", "2024-03-05", "05-03-2024 10:11:12"],
    "relai": ["05.03.2024", "2024-3-5", "2024-03-05 10:11:12 UTC"],
    "revolut": ["2024-03-05T10:11:12+02:00", "2024-03-05 10:11:12", "05/03/2024", "2024-03-05T10:11:12 Z"],
    "revolut_crypto": ["2024-03-05 10:11:12", "5 Mar 2024", "5 Mar 2024, 1:11:12 PM", "05-Mar-2024"],
    "saxo": ["05 Mar 2024", "05-03-2024", "05-Sept-2024"],
    "schwab": ["25/03/2024", "2024-03-05", "03/05/2024 AS OF 03/01/2024", "as of 03/05/2024"],
    "swissquote": ["05/03/2024", "05-03-2024 10:11", "05-03-2024 10:11:12 tail"],
    "traderepublic": ["2024-03-05Z", "2024-03-05 tail", "2024-03-05T10:11Z", "05.03.2024"],
    "trading212": ["2024-03-05 10:11:12Z", "2024-03-05T10:11:12", "05/03/2024"],
    "trading212_timestamp": ["2024-03-05", "2024-03-05 10:11:12Z", "2024-03-05T10:11:12"],
    "xtb_cell": ["05/03/2024", "2024-03-05T10:11:12", "2024-03-05 10:11:12Z", "2024-03-05 10:11:12.1234567", "2024-03-05 10:11:12.123456 tail"],
    "io": ["05-03-24", "05/03/2024 10:11", "20240305"],
}

# id -> a day that does not exist (30 February), in a format the parser does accept.
IMPOSSIBLE = {
    "avanza": "2024-02-30",
    "bitvavo": ("2024-02-30", "10:11:12"),
    "bux": "2024-02-30 10:11:12",
    "coinbase": "2024-02-30 10:11:12 UTC",
    "cointracking": "30.02.2024 10:11:12",
    "cryptocom": "2024-02-30",
    "degiro": "30-02-2024",
    "delta": "2024-02-30",
    "directa": "30-02-2024",
    "disnat": "2024-02-30",
    "etoro": "30/02/2024",
    "fineco": "30/02/2024",
    "finpension": "2024-02-30",
    "freetrade": "2024-02-30T10:11:12Z",
    "generic_csv": "2024-02-30",
    "ibkr": "20240230",
    "investengine": "30/02/24",
    "investimental": "2024-02-30",
    "investimental_datetime": "2024-02-30 10:11:12",
    "parqet": "2024-02-30T10:11:12Z",
    "rabobank": "30-02-2024",
    "relai": "2024-02-30T10:11:12Z",
    "revolut": "2024-02-30T10:11:12Z",
    "revolut_crypto": "30 Feb 2024, 10:11:12",
    "saxo": "30-Feb-2024",
    "schwab": "02/30/2024",
    "swissquote": "30-02-2024",
    "traderepublic": "2024-02-30",
    "trading212": "2024-02-30",
    "trading212_timestamp": "2024-02-30 10:11:12",
    "xtb_cell": "30.02.2024",
    "io": "30/02/2024",
}


def assert_reads(result: object, expected: date | None, context: str) -> None:
    """``result`` is ``expected``, type included: a ``datetime`` is not accepted where a ``date`` is due."""
    assert type(result) is type(expected) and result == expected, f"{context} -> {result!r}, expected {expected!r}"


def padded(value: object) -> object:
    """``value`` with surrounding spaces, both halves of a pair."""
    if isinstance(value, tuple):
        return tuple(padded(part) for part in value)
    return f"  {value} "


def test_every_parser_has_its_rows() -> None:
    assert READS.keys() == REFUSES.keys() == IMPOSSIBLE.keys() == PARSERS.keys()


@pytest.mark.parametrize(("parser_id", "text", "expected"), [pytest.param(parser_id, text, expected, id=f"{parser_id}-{text}") for parser_id, rows in READS.items() for text, expected in rows])
def test_reads(parser_id: str, text: object, expected: date) -> None:
    assert_reads(PARSERS[parser_id](text), expected, f"{parser_id}({text!r})")


@pytest.mark.parametrize("parser_id", PARSERS)
def test_surrounding_spaces(parser_id: str) -> None:
    text, expected = READS[parser_id][0]
    assert_reads(PARSERS[parser_id](padded(text)), expected, f"{parser_id}({padded(text)!r})")


@pytest.mark.parametrize(("parser_id", "text"), [pytest.param(parser_id, text, id=f"{parser_id}-{text}") for parser_id, texts in REFUSES.items() for text in texts])
def test_refuses(parser_id: str, text: object) -> None:
    assert_reads(PARSERS[parser_id](text), None, f"{parser_id}({text!r})")


@pytest.mark.parametrize("parser_id", PARSERS)
def test_refuses_empty_blank_and_impossible(parser_id: str) -> None:
    blank = [("", ""), ("   ", "   ")] if parser_id == "bitvavo" else ["", "   "]
    for text in [*blank, IMPOSSIBLE[parser_id]]:
        assert_reads(PARSERS[parser_id](text), None, f"{parser_id}({text!r})")


# ---------------------------------------------------------------------------
# The generic CSV ``date_order``: which reading wins
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("order", "text", "expected"),
    [
        ("day_first", "05/03/2024", DAY),
        ("day_first", "05/03/24", None),
        ("month_first", "05/03/2024", date(2024, 5, 3)),
        ("month_first", "25/03/2024", date(2024, 3, 25)),
        ("day_first_short", "05/03/24", DAY),
        ("month_first_short", "03/05/24", DAY),
        ("year_first_short", "24/03/05", DAY),
        ("year_first", "2024.03.05", DAY),
        ("not_an_order", "05/03/2024", DAY),
    ],
)
def test_generic_csv_order(order: str, text: str, expected: date | None) -> None:
    assert_reads(generic_csv.parse_date(text, order), expected, f"parse_date({text!r}, {order!r})")


# ---------------------------------------------------------------------------
# No text: None, workbook cells, an explicit formats list
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("parser_id", ["degiro", "disnat", "directa", "io", "xtb_cell"])
def test_none_is_no_date(parser_id: str) -> None:
    assert_reads(PARSERS[parser_id](None), None, f"{parser_id}(None)")


@pytest.mark.parametrize(
    ("parser_id", "cell", "expected"),
    [
        ("directa", DAY, DAY),
        ("directa", MOMENT, DAY),
        ("directa", 20240305, None),
        ("io", DAY, DAY),
        ("io", MOMENT, DAY),
        ("io", 20240305, None),
        ("xtb_cell", MOMENT, MOMENT),
        ("xtb_cell", DAY, MIDNIGHT),  # a plain date goes through its text
        ("xtb_cell", 45356, None),  # a spreadsheet serial number is not converted
        ("xtb_cell", 45356.5, None),
    ],
)
def test_non_text_cell(parser_id: str, cell: object, expected: date | None) -> None:
    assert_reads(PARSERS[parser_id](cell), expected, f"{parser_id}({cell!r})")


@pytest.mark.parametrize(
    ("value", "formats", "expected"),
    [("20240305", ("%Y%m%d",), DAY), ("05/03/2024", ("%Y%m%d",), None), ("05/03/2024", ("%m/%d/%Y", "%d/%m/%Y"), date(2024, 5, 3)), (MOMENT, (), DAY)],
    ids=["own_format", "default_formats_dropped", "first_format_wins", "native_needs_none"],
)
def test_to_date_formats(value: object, formats: tuple, expected: date | None) -> None:
    assert_reads(_brim_io.to_date(value, formats), expected, f"to_date({value!r}, {formats!r})")
