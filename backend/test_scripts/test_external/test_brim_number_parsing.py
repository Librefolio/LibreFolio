"""
Test Suite: what each BRIM plugin's text-to-Decimal parser reads

Written ahead of the move to one common number parser, so that the move cannot change a number silently. Every number
here is invented.

Two kinds of rows:

- **Characterisation**: what each parser does today. Above all what a LONE ``,`` or ``.`` means, which is each broker's
  own and must survive; then the signs, symbols and spaces each one reads or refuses.
- **Two separators**: one rule for all of them. With both ``,`` and ``.``, the last of the two is the decimal mark.

``_number`` of the Trade Republic export is the one parser that raises ``ValueError`` on a text it cannot read; all the
others return ``None``.

PURE: pure functions on literals; no file, no database, no server.
"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal

import pytest

from backend.app.services.brim_providers import _brim_io
from backend.app.services.brim_providers.broker_avanza import plugin as avanza
from backend.app.services.brim_providers.broker_bitvavo import plugin as bitvavo
from backend.app.services.brim_providers.broker_bux import plugin as bux
from backend.app.services.brim_providers.broker_coinbase import plugin as coinbase
from backend.app.services.brim_providers.broker_cointracking import plugin as cointracking
from backend.app.services.brim_providers.broker_danske_bank import plugin as danske_bank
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
from backend.app.services.brim_providers.broker_revolut import plugin as revolut
from backend.app.services.brim_providers.broker_saxo import plugin as saxo
from backend.app.services.brim_providers.broker_schwab import plugin as schwab
from backend.app.services.brim_providers.broker_swissquote import plugin as swissquote
from backend.app.services.brim_providers.broker_traderepublic import _transactions_export as traderepublic_export
from backend.app.services.brim_providers.broker_traderepublic import plugin as traderepublic
from backend.app.services.brim_providers.broker_trading212 import plugin as trading212
from backend.app.services.brim_providers.broker_xtb import _workbook as xtb_workbook
from backend.app.services.brim_providers.broker_xtb import plugin as xtb

# id -> the number the parser reads. The two Revolut parsers that also name a currency give their number here; their
# currency is pinned by the tuple tables below.
PARSERS = {
    "avanza": avanza._parse_avanza_number,
    "bitvavo": bitvavo._parse_bitvavo_number,
    "bux": bux._parse_bux_number,
    "coinbase": coinbase._parse_coinbase_amount,
    "cointracking": cointracking._parse_cointracking_number,
    "cryptocom": _brim_io.to_decimal_symbols,
    "danske_bank": danske_bank._to_decimal,
    "delta": delta._parse_delta_number,
    "directa": directa._parse_directa_number,
    "disnat": disnat._parse_disnat_number,
    "etoro": etoro._parse_etoro_number,
    "fineco": fineco._parse_fineco_number,
    "finpension": finpension._parse_finpension_number,
    "freetrade": freetrade._parse_freetrade_number,
    "generic_csv": generic_csv.parse_decimal,
    "ibkr": ibkr._parse_ibkr_number,
    "investengine": investengine._parse_investengine_number,
    "investimental": investimental._parse_investimental_number,
    "parqet": parqet._parse_parqet_number,
    "rabobank": rabobank._parse_rabobank_number,
    "relai": _brim_io.to_decimal_symbols,
    "revolut_amount": lambda text: revolut._parse_revolut_amount(text)[0],
    "revolut_quantity": revolut._parse_revolut_quantity,
    "revolut_money": lambda text: revolut._parse_revolut_money_with_currency(text)[0],
    "saxo": saxo._parse_saxo_number,
    "schwab": schwab._parse_schwab_amount,
    "swissquote": swissquote._parse_swissquote_number,
    "traderepublic": traderepublic._parse_traderepublic_number,
    "traderepublic_export": traderepublic_export._number,
    "trading212": trading212._parse_trading212_number,
    "xtb": xtb._parse_xtb_number,
    "xtb_cell": xtb_workbook.cell_decimal,
    "io_italian": _brim_io.to_decimal_it,
    "io_plain": _brim_io.to_decimal_plain,
}

# The parsers that raise ValueError where the others return None.
RAISING = frozenset({"traderepublic_export"})


def assert_reads(parser_id: str, value: object, expected: str | None) -> None:
    """``value`` read by the parser is exactly ``expected`` (``None``: unreadable, or ValueError for a raising one)."""
    parse = PARSERS[parser_id]
    if expected is None and parser_id in RAISING and str(value).strip():
        with pytest.raises(ValueError):
            parse(value)
        return
    result = parse(value)
    if expected is None:
        assert result is None
        return
    assert isinstance(result, Decimal), f"{parser_id}({value!r}) -> {result!r}"
    assert result == Decimal(expected), f"{parser_id}({value!r}) -> {result}"


# ---------------------------------------------------------------------------
# Characterisation: what a lone separator means
# ---------------------------------------------------------------------------

# class -> (its parsers, its (text, expected) rows)
LONE_SEPARATOR = {
    "comma_groups": (
        ("bux", "coinbase", "cointracking", "delta", "investimental", "investengine", "schwab", "trading212", "io_plain"),
        (("1,234", "1234"), ("1.234", "1.234"), ("12,5", "125"), ("1,99", "199"), ("12.5", "12.5"), ("1,234,567", "1234567"), ("1.234.567", None)),
    ),
    "comma_is_decimal": (
        (
            "avanza",
            "bitvavo",
            "cryptocom",
            "relai",
            "danske_bank",
            "directa",
            "disnat",
            "fineco",
            "xtb",
            "xtb_cell",
            "saxo",
            "traderepublic",
            "traderepublic_export",
            "revolut_amount",
            "revolut_quantity",
            "revolut_money",
        ),
        (("1,234", "1.234"), ("1.234", "1.234"), ("12,5", "12.5"), ("12.5", "12.5"), ("12,", "12"), ("1,234,567", None), ("1.234.567", None)),
    ),
    "italian_dot_groups": (
        ("parqet", "rabobank", "io_italian"),
        (("1,234", "1.234"), ("1.234", "1234"), ("1,99", "1.99"), ("1.990", "1990"), ("12.5", "125"), ("1.234.567", "1234567"), ("1,234,567", None)),
    ),
    "comma_unreadable": (
        ("finpension", "freetrade", "ibkr", "swissquote"),
        (("1,234", None), ("1.234", "1.234"), ("12,5", None), ("12.5", "12.5"), ("12,", None), ("1,234,567", None), ("1.234.567", None)),
    ),
    # A single comma followed by at most 2 digits is the decimal mark, otherwise commas group.
    "etoro": (
        ("etoro",),
        (("1,234", "1234"), ("1.234", "1.234"), ("12,5", "12.5"), ("12,34", "12.34"), ("1,2345", "12345"), ("12,", "12"), ("1,234,567", "1234567"), ("1.234.567", None)),
    ),
    # A single comma followed by exactly 3 digits groups, otherwise it is the decimal mark.
    "generic_csv": (
        ("generic_csv",),
        (("1,234", "1234"), ("1.234", "1.234"), ("12,5", "12.5"), ("12,34", "12.34"), ("1,2345", "1.2345"), ("12,", "12"), ("1,234,567", None), ("1.234.567", None)),
    ),
}


@pytest.mark.parametrize(
    ("parser_id", "text", "expected"),
    [pytest.param(parser_id, text, expected, id=f"{parser_id}-{text}") for parser_ids, rows in LONE_SEPARATOR.values() for parser_id in parser_ids for text, expected in rows],
)
def test_lone_separator(parser_id: str, text: str, expected: str | None) -> None:
    assert_reads(parser_id, text, expected)


def test_every_parser_has_one_lone_separator_class() -> None:
    assert Counter(parser_id for parser_ids, _rows in LONE_SEPARATOR.values() for parser_id in parser_ids) == Counter(PARSERS.keys())


# ---------------------------------------------------------------------------
# Characterisation: empty, sign, symbols, spaces, quotes, non-finite
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("text", "expected"), [("", None), ("   ", None), ("-12", "-12"), (" 12 ", "12"), ("+12", "12"), ("1E-7", "0.0000001")], ids=["empty", "blank", "minus", "padded", "plus", "exponent"])
@pytest.mark.parametrize("parser_id", PARSERS)
def test_read_by_every_parser(parser_id: str, text: str, expected: str | None) -> None:
    assert_reads(parser_id, text, expected)


_STRIPS_EURO_DOLLAR_POUND = {"bitvavo", "coinbase", "cryptocom", "relai", "etoro", "generic_csv", "investengine", "trading212", "io_italian", "io_plain"}

# name -> (text, what it reads as, the only parsers that read it). Every other parser finds it unreadable.
DRESSED = {
    "euro_before": ("€12", "12", _STRIPS_EURO_DOLLAR_POUND | {"rabobank", "traderepublic", "revolut_amount", "revolut_money"}),
    "dollar_before": ("$12", "12", _STRIPS_EURO_DOLLAR_POUND | {"schwab", "revolut_amount", "revolut_money"}),
    "pound_before": ("£12", "12", _STRIPS_EURO_DOLLAR_POUND | {"revolut_amount", "revolut_money"}),
    "euro_after": ("12 €", "12", _STRIPS_EURO_DOLLAR_POUND | {"rabobank", "traderepublic"}),
    "percent": ("12%", "12", {"io_italian", "io_plain"}),
    "space": ("1 234", "1234", {"avanza", "bitvavo", "cryptocom", "relai", "danske_bank", "disnat", "etoro", "generic_csv", "rabobank", "saxo", "swissquote", "traderepublic", "io_italian", "io_plain"}),
    "no_break_space": ("1 234", "1234", {"bitvavo", "cryptocom", "relai", "danske_bank", "etoro", "generic_csv", "rabobank", "traderepublic", "io_italian", "io_plain"}),
    "narrow_no_break_space": ("1 234", "1234", {"bitvavo", "cryptocom", "relai", "danske_bank", "etoro", "rabobank", "traderepublic"}),
    "apostrophe": ("1'234", "1234", {"swissquote", "io_italian", "io_plain"}),
    "quoted": ('"12"', "12", {"ibkr", "saxo", "schwab", "swissquote", "trading212", "revolut_money"}),
    "parentheses": ("(12)", "-12", {"etoro", "generic_csv", "io_italian", "io_plain"}),
    "unicode_minus": ("−12", "-12", {"danske_bank"}),
    # ``Decimal`` reads these; no broker writes one as a number, and one of them used to make the whole file fail.
    "nan": ("NaN", None, set()),
    "signed_nan": ("-nan", None, set()),
    "infinity": ("Infinity", None, set()),
    "minus_inf": ("-inf", None, set()),
    "hyphen": ("-", None, set()),
    "en_dash": ("–", None, set()),
    "em_dash": ("—", None, set()),
    "words": ("abc", None, set()),
}


@pytest.mark.parametrize("dressing", DRESSED)
@pytest.mark.parametrize("parser_id", PARSERS)
def test_dressed_number(parser_id: str, dressing: str) -> None:
    text, expected, readers = DRESSED[dressing]
    assert_reads(parser_id, text, expected if parser_id in readers else None)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), Decimal("NaN"), Decimal("Infinity")], ids=["nan", "inf", "minus_inf", "decimal_nan", "decimal_infinity"])
@pytest.mark.parametrize("parser_id", ["directa", "xtb_cell", "io_italian", "io_plain"])
def test_a_native_cell_that_is_no_number(parser_id: str, value: object) -> None:
    """The readers that also take a workbook's own numbers."""
    assert_reads(parser_id, value, None)


# Behaviour of one body only.
OWN_QUIRKS = [
    ("etoro", "(€1.234,56)", "-1234.56"),
    ("etoro", "€(12)", None),  # parentheses are looked for before the symbols are stripped
    ("generic_csv", "€(12)", "-12"),  # here the symbols are stripped first
    ("generic_csv", "(1.234,56)", "-1234.56"),
    ("disnat", " - ", None),
    ("xtb", "-.", None),
    ("xtb", "-,", None),
    ("saxo", '"1 234,56"', "1234.56"),
    ("schwab", '"$1,234.56"', "1234.56"),
    ("swissquote", '"1\'234.56"', "1234.56"),
    ("trading212", '"€1,234.56"', "1234.56"),
    ("rabobank", "€ 1.234,56", "1234.56"),
    ("traderepublic", "1.234,56 €", "1234.56"),
    ("danske_bank", "−1 234,50", "-1234.50"),
    ("io_italian", "(1.234,56 €)", "-1234.56"),
    ("io_plain", "(1,234.56)", "-1234.56"),
]


@pytest.mark.parametrize(("parser_id", "text", "expected"), [pytest.param(*row, id=f"{row[0]}-{row[1]}") for row in OWN_QUIRKS])
def test_own_quirk(parser_id: str, text: str, expected: str | None) -> None:
    assert_reads(parser_id, text, expected)


# The parsers that also take a cell of a workbook, not only its text.
CELL_PARSERS = ("directa", "xtb_cell", "io_italian", "io_plain")


@pytest.mark.parametrize(
    ("cell", "expected"),
    [(None, None), (True, None), (False, None), (12, "12"), (-12, "-12"), (12.5, "12.5"), (0.1, "0.1"), (Decimal("1.234"), "1.234")],
    ids=["none", "true", "false", "int", "negative_int", "float", "float_shortest_form", "decimal"],
)
@pytest.mark.parametrize("parser_id", CELL_PARSERS)
def test_non_text_cell(parser_id: str, cell: object, expected: str | None) -> None:
    assert_reads(parser_id, cell, expected)


def assert_money(result: tuple, expected: str | None, currency: str | None) -> None:
    amount, got_currency = result
    assert got_currency == currency
    if expected is None:
        assert amount is None
    else:
        assert amount == Decimal(expected)


@pytest.mark.parametrize(
    ("text", "expected", "currency"),
    [
        ("", None, None),
        ("abc", None, None),
        ("12", "12", None),
        ("$12.50", "12.50", "USD"),
        ("€12,50", "12.50", "EUR"),
        ("£12", "12", "GBP"),
        ("-€1.234,56", "-1234.56", "EUR"),
        ("-$1,234.56", "-1234.56", "USD"),
    ],
)
def test_revolut_amount_currency(text: str, expected: str | None, currency: str | None) -> None:
    """The symbol names the currency; without one there is none, and it is never guessed."""
    assert_money(revolut._parse_revolut_amount(text), expected, currency)


@pytest.mark.parametrize(
    ("text", "expected", "currency"),
    [
        ("", None, None),
        ("abc", None, None),
        ("12", "12", None),
        ("€12", "12", "EUR"),
        ("-$12.50", "-12.50", "USD"),
        ("12,50 eur", "12.50", "EUR"),
        ("12 CHF", "12", "CHF"),
        ('"1,234.56 CHF"', "1234.56", "CHF"),
        ("$12 EUR", "12", "EUR"),  # a trailing code wins over the symbol
        ("1 234,56 EUR", None, "EUR"),  # a space inside the number stays unreadable, the code is still read
    ],
)
def test_revolut_money_with_currency(text: str, expected: str | None, currency: str | None) -> None:
    assert_money(revolut._parse_revolut_money_with_currency(text), expected, currency)


# ---------------------------------------------------------------------------
# Two separators: one rule for every parser
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [("1,234.56", "1234.56"), ("1.234,56", "1234.56"), ("-1,234,567.89", "-1234567.89"), ("-1.234.567,89", "-1234567.89")],
)
@pytest.mark.parametrize("parser_id", PARSERS)
def test_last_of_two_separators_is_the_decimal_mark(parser_id: str, text: str, expected: str) -> None:
    # A raising parser that cannot read the text fails here by raising: that is a failure of the rule.
    result = PARSERS[parser_id](text)
    assert result == Decimal(expected), f"{parser_id}({text!r}) -> {result}"
