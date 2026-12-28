"""
Test Suite: the helpers several BRIM plugins share

Recognising a file (``first_line_has``, ``header_has``), the cash sign and the asset rules of a row type, the fake ID of
a coin, and, for report sets, the order and the reading of a combined file. Every value here is invented.

Also pinned, per plugin, the labels its ``can_parse`` asks for: they are written out here, never read from the plugin, so
that a later edit of a label list is noticed.

PURE: literals and files in ``tmp_path``; no database, no server.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import BRIMNotice, BRIMParseOutput
from backend.app.schemas.transactions.type_metadata import TX_TYPE_METADATA
from backend.app.services.brim import brim_report_set_core as core
from backend.app.services.brim.brim_provider import BRIMParseError
from backend.app.services.brim_providers import _brim_io
from backend.app.services.brim_providers.broker_avanza.plugin import AvanzaBrokerProvider
from backend.app.services.brim_providers.broker_bitvavo.plugin import BitvavoBrokerProvider
from backend.app.services.brim_providers.broker_bux.plugin import BUXBrokerProvider
from backend.app.services.brim_providers.broker_coinbase.plugin import CoinbaseBrokerProvider
from backend.app.services.brim_providers.broker_cryptocom.plugin import CryptoComBrokerProvider
from backend.app.services.brim_providers.broker_degiro import plugin as degiro
from backend.app.services.brim_providers.broker_delta.plugin import DeltaBrokerProvider
from backend.app.services.brim_providers.broker_disnat import plugin as disnat
from backend.app.services.brim_providers.broker_disnat.plugin import DisnatBrokerProvider
from backend.app.services.brim_providers.broker_etoro.plugin import EtoroBrokerProvider
from backend.app.services.brim_providers.broker_finpension.plugin import FinpensionBrokerProvider
from backend.app.services.brim_providers.broker_freetrade.plugin import FreetradeBrokerProvider
from backend.app.services.brim_providers.broker_ibkr.plugin import IBKRBrokerProvider
from backend.app.services.brim_providers.broker_investimental.plugin import InvestimentalBrokerProvider
from backend.app.services.brim_providers.broker_parqet import plugin as parqet
from backend.app.services.brim_providers.broker_relai import plugin as relai
from backend.app.services.brim_providers.broker_relai.plugin import RelaiBrokerProvider
from backend.app.services.brim_providers.broker_schwab.plugin import SchwabBrokerProvider
from backend.app.services.brim_providers.broker_trading212.plugin import Trading212BrokerProvider


def _file(folder: Path, text: str, name: str = "export.csv", encoding: str = "utf-8") -> Path:
    path = folder / name
    path.write_text(text, encoding=encoding)
    return path


def _unreadable(folder: Path) -> Path:
    """A ``.csv`` path that cannot be opened as a file, whoever runs the test."""
    path = folder / "folder.csv"
    path.mkdir()
    return path


# =============================================================================
# first_line_has / header_has
# =============================================================================

LABELS = ("trade day", "régime", "units")


@pytest.mark.parametrize(
    "name, text, expected",
    [
        ("export.csv", "Trade Day,Régime,Units\n1,2,3\n", True),
        ("EXPORT.CSV", "TRADE DAY;RÉGIME;UNITS\n", True),
        ("export.csv", "my trade days | the régime | units held", True),  # found anywhere in the line, no splitting
        ("export.csv", "Trade Day,Units\n", False),
        ("export.csv", "Trade Day,Units\nrégime,2\n", False),  # only the first line counts
        ("export.csv", "\nTrade Day,Régime,Units\n", False),
        ("export.csv", "", False),
        ("export.txt", "Trade Day,Régime,Units\n", False),
        ("export.xlsx", "Trade Day,Régime,Units\n", False),
    ],
)
def test_first_line_has(tmp_path: Path, name: str, text: str, expected: bool):
    assert _brim_io.first_line_has(_file(tmp_path, text, name), LABELS) is expected


@pytest.mark.parametrize("encoding", ["utf-8-sig", "cp1252"])
def test_first_line_has_reads_other_encodings(tmp_path: Path, encoding: str):
    assert _brim_io.first_line_has(_file(tmp_path, "Trade Day,Régime,Units\n", encoding=encoding), LABELS) is True


@pytest.mark.parametrize("helper", [_brim_io.first_line_has, _brim_io.header_has])
def test_missing_or_unreadable_file_is_not_recognised(tmp_path: Path, helper):
    assert helper(tmp_path / "absent.csv", ("units",)) is False
    assert helper(_unreadable(tmp_path), ("units",)) is False


COLUMNS = ("Trade day", "Régime", "Units")


@pytest.mark.parametrize(
    "name, text, expected",
    [
        ("export.csv", "Trade day,Régime,Units\n1,2,3\n", True),
        ("EXPORT.CSV", "Units,Extra,Régime,Trade day\n", True),  # order and other columns do not matter
        ("export.csv", '"Trade day","Régime","Units"\n', True),
        ("export.csv", '"Trade day","Régime","Units, net"\n', False),  # read as CSV: one quoted cell, not two
        ("export.csv", "trade day,régime,units\n", False),  # exact case
        ("export.csv", "Trade day ,Régime,Units\n", False),  # exact spaces
        ("export.csv", "Trade day,Régime,Units held\n", False),  # whole cell, not a part of it
        ("export.csv", "Trade day;Régime;Units\n", False),  # comma-separated only
        ("export.csv", "Trade day,Régime\nUnits\n", False),
        ("export.csv", "", False),
        ("export.tsv", "Trade day,Régime,Units\n", False),
    ],
)
def test_header_has(tmp_path: Path, name: str, text: str, expected: bool):
    assert _brim_io.header_has(_file(tmp_path, text, name), COLUMNS) is expected


def test_header_has_ignores_a_bom(tmp_path: Path):
    assert _brim_io.header_has(_file(tmp_path, "Trade day,Régime,Units\n", encoding="utf-8-sig"), COLUMNS) is True


# =============================================================================
# What each plugin's can_parse asks for
# =============================================================================

# code -> (provider, name of the shared helper it calls, delimiter of the test header, labels as the plugin asks for them)
PLUGINS = {
    "avanza": (AvanzaBrokerProvider, "first_line_has", ";", ("datum", "typ av transaktion", "värdepapper/beskrivning", "transaktionsvaluta", "courtage (sek)", "isin")),
    "bitvavo": (BitvavoBrokerProvider, "first_line_has", ",", ("timezone", "date", "time", "type", "currency", "amount", "quote currency", "received / paid amount")),
    "bux": (BUXBrokerProvider, "first_line_has", ",", ("transaction time (cet)", "transaction category", "transaction type", "asset id", "asset quantity", "dividend net amount")),
    "coinbase": (CoinbaseBrokerProvider, "first_line_has", ",", ("timestamp", "transaction type", "asset", "quantity transacted", "price currency")),
    "cryptocom": (CryptoComBrokerProvider, "first_line_has", ",", ("timestamp (utc)", "transaction description", "native currency", "transaction kind")),
    "delta": (DeltaBrokerProvider, "header_has", ",", ("Date", "Way", "Base amount", "Base currency (name)", "Base type", "Quote amount", "Quote currency", "Fee amount", "Fee currency (name)", "Notes")),
    "disnat": (DisnatBrokerProvider, "first_line_has", ",", ("date de transaction", "date de règlement", "type de transaction", "classe d'actif", "montant de l'opération", "devise du compte")),
    "etoro": (EtoroBrokerProvider, "first_line_has", ",", ("date", "type", "details", "amount", "units", "realized equity")),
    # ";" is a label too: see test_can_parse_of_finpension_needs_the_semicolon.
    "finpension": (FinpensionBrokerProvider, "first_line_has", ";", (";", "date", "category", "asset name", "isin", "number of shares", "cash flow")),
    "freetrade": (FreetradeBrokerProvider, "first_line_has", ",", ("title", "type", "timestamp", "account currency", "buy / sell", "isin", "stamp duty")),
    # IBKR's labels carry their quotes.
    "ibkr": (IBKRBrokerProvider, "first_line_has", ",", ('"buy/sell"', '"tradedate"', '"isin"', '"ibcommission"')),
    "investimental": (
        InvestimentalBrokerProvider,
        "header_has",
        ",",
        ("Order ID", "Order Number", "Side", "Exchange", "Symbol", "Market", "Price", "Volume", "Value", "Fee", "Account Name", "Last Trade ID", "Status", "Update Type", "Update Time", "Request Status"),
    ),
    "relai": (RelaiBrokerProvider, "first_line_has", ",", ("transaction type", "btc amount", "currency pair", "fiat amount (excl. fees)", "fiat currency")),
    "schwab": (SchwabBrokerProvider, "first_line_has", ",", ("date", "action", "symbol", "description", "quantity", "fees & comm", "amount")),
    "trading212": (Trading212BrokerProvider, "first_line_has", ",", ("action", "time", "isin", "ticker", "no. of shares")),
}

# Labels that another label of the same plugin already contains: leaving their column out changes nothing.
# Today's behaviour, not a wish: "time" is inside "timezone", "currency" inside "quote currency", and so on.
ACCEPTED_WITHOUT = {"bitvavo": {"time", "currency", "amount"}}


def _header(labels, delimiter: str) -> str:
    """A header line holding ``labels`` as its columns (";" is the delimiter, not a column)."""
    return delimiter.join(label for label in labels if label != ";") + "\n"


@pytest.mark.parametrize("code", sorted(PLUGINS))
def test_can_parse_accepts_its_header_and_refuses_it_with_a_label_removed(tmp_path: Path, code: str):
    provider, _, delimiter, labels = PLUGINS[code]
    plugin = provider()
    assert plugin.can_parse(_file(tmp_path, _header(labels, delimiter))) is True

    accepted_without = set()
    for label in labels:
        if label == ";":
            continue
        rest = [other for other in labels if other != label]
        if plugin.can_parse(_file(tmp_path, _header(rest, delimiter))):
            accepted_without.add(label)
    assert accepted_without == ACCEPTED_WITHOUT.get(code, set())


def test_can_parse_of_finpension_needs_the_semicolon(tmp_path: Path):
    provider, _, _, labels = PLUGINS["finpension"]
    assert provider().can_parse(_file(tmp_path, _header(labels, ","))) is False


@pytest.mark.parametrize("code", sorted(PLUGINS))
def test_can_parse_asks_for_exactly_these_labels(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str):
    """An added label, or a removed one that another label implies, changes no answer above: pin the list itself."""
    provider, helper, _, labels = PLUGINS[code]
    asked = []
    monkeypatch.setattr(_brim_io, helper, lambda _path, wanted: asked.append(tuple(wanted)) or True)

    assert provider().can_parse(tmp_path / "export.csv") is True
    assert asked == [labels]


# =============================================================================
# Cash sign and asset rules of a row type
# =============================================================================

# type -> (cash direction: -1 out, +1 in, 0 as written), requires an asset, may link one
ROW_TYPES = {
    TransactionType.BUY: (-1, True, False),
    TransactionType.SELL: (1, True, False),
    TransactionType.DIVIDEND: (1, True, False),
    TransactionType.INTEREST: (1, False, True),
    TransactionType.DEPOSIT: (1, False, False),
    TransactionType.WITHDRAWAL: (-1, False, False),
    TransactionType.FEE: (-1, False, True),
    TransactionType.TAX: (-1, False, True),
    TransactionType.TRANSFER: (0, False, False),
    TransactionType.ADJUSTMENT: (0, False, False),
    TransactionType.FX_CONVERSION: (0, False, False),
    TransactionType.CASH_TRANSFER: (0, False, False),
    TransactionType.REWARD: (0, False, False),
}


def test_every_transaction_type_is_covered():
    assert set(ROW_TYPES) == set(TransactionType)


@pytest.mark.parametrize("tx_type", list(TransactionType))
def test_row_type_rules(tx_type: TransactionType):
    direction, requires, may_link = ROW_TYPES[tx_type]

    for written in (Decimal("12.34"), Decimal("-12.34")):
        expected = direction * Decimal("12.34") if direction else written
        assert _brim_io.normalize_cash_sign(tx_type, written) == expected
    assert _brim_io.normalize_cash_sign(tx_type, None) is None
    zero = Decimal("0.00")
    assert _brim_io.normalize_cash_sign(tx_type, zero) is zero

    assert _brim_io.requires_asset(tx_type) is requires
    assert _brim_io.may_link_asset(tx_type) is may_link


def test_row_type_rules_without_a_type():
    written = Decimal("-12.34")
    assert _brim_io.normalize_cash_sign(None, written) is written
    assert _brim_io.requires_asset(None) is False
    assert _brim_io.may_link_asset(None) is False


# =============================================================================
# The fake asset ID of a coin
# =============================================================================


def test_crypto_asset_id_creates_a_coin_once_and_counts_down():
    ids: dict = {}
    assets: dict = {}

    assert _brim_io.crypto_asset_id("AAA", ids, assets, 900) == (900, 899)
    first = assets[900]
    assert (first.extracted_symbol, first.extracted_isin, first.extracted_name, first.notices) == ("AAA", None, "AAA (Crypto)", [])

    assert _brim_io.crypto_asset_id("BBB", ids, assets, 899) == (899, 898)
    assert _brim_io.crypto_asset_id("AAA", ids, assets, 898) == (900, 898)

    assert ids == {"AAA": 900, "BBB": 899}
    assert sorted(assets) == [899, 900]
    assert assets[900] is first


# =============================================================================
# Order of the lines of a combined file
# =============================================================================


def test_combined_lines_order():
    monday, tuesday = date(2030, 1, 7), date(2030, 1, 8)
    expected = [
        core.data_key(None, 1, 0, 5),  # a line without a day comes first
        core.data_key(monday, 0, 0, 9),  # then by day, role rank, file, row
        core.data_key(monday, 0, 1, 2),
        core.data_key(monday, 0, 1, 3),
        core.data_key(monday, 1, 0, 1),
        core.truth_key(monday, 0, ""),  # the truths of a day after all its data lines, by rank and detail
        core.truth_key(monday, 1, "Alpha"),
        core.truth_key(monday, 1, "Beta"),
        core.truth_key(monday, 2, ""),
        core.data_key(tuesday, 0, 0, 1),
    ]
    scrambled = expected[5:] + expected[:5]
    assert sorted(scrambled) == expected


# =============================================================================
# Reading a combined file
# =============================================================================

HEADERS = ["kind", "day", "note"]
REFUSAL = {"message": "Not an invented combined file", "code": "invented_columns_missing"}


def test_read_combined_lines(tmp_path: Path):
    text = "\n".join(
        [
            " note ;extra; kind ;﻿day",  # line 1: spaces and a BOM in the header, its own order, one column more
            "first; x ;a;2030-01-07",
            "",
            ";;;",
            "  ; ;",
            ' padded ;x;"b;c"',  # line 6: short row, quoted delimiter, spaces of a value kept
            "",
            ";x",  # line 8: only the extra column is filled: still a line
        ]
    )
    path = _file(tmp_path, text + "\n", encoding="utf-8-sig")

    assert core.read_combined_lines(path, HEADERS, **REFUSAL) == [
        (2, {"kind": "a", "day": "2030-01-07", "note": "first"}),
        (6, {"kind": "b;c", "day": "", "note": " padded "}),
        (8, {"kind": "", "day": "", "note": ""}),
    ]


@pytest.mark.parametrize(
    "text, missing",
    [
        ("day;extra\n2030-01-07;x\n", ["kind", "note"]),
        ("kind,day,note\n", HEADERS),  # ";" is the only delimiter
        ("", HEADERS),
    ],
)
def test_read_combined_lines_refuses_a_missing_column(tmp_path: Path, text: str, missing: list):
    with pytest.raises(BRIMParseError) as refusal:
        core.read_combined_lines(_file(tmp_path, text), HEADERS, **REFUSAL)

    assert refusal.value.message == REFUSAL["message"]
    assert refusal.value.details == {"missing": missing, "code": REFUSAL["code"], "context": {"missing": ", ".join(missing)}}


# =============================================================================
# coded: a warning with a stable code and the values its wording interpolates
# =============================================================================


def test_coded_builds_a_warning_with_its_code_message_and_context():
    notice = _brim_io.coded("row_unknown_type", "Row 5: unknown type 'X', skipping", row=5, type="X")

    assert isinstance(notice, BRIMNotice)
    assert notice.severity == "warning"
    assert notice.code == "row_unknown_type"
    assert notice.message == "Row 5: unknown type 'X', skipping"  # verbatim: the English fallback
    assert notice.context == {"row": 5, "type": "X"}
    assert notice.evidence == []


def test_coded_keeps_an_int_as_an_int():
    context = _brim_io.coded("c", "m", row=7, zero=0, negative=-3).context

    assert context == {"row": 7, "zero": 0, "negative": -3}
    assert all(type(value) is int for value in context.values())


@pytest.mark.parametrize("flag", [True, False])
def test_coded_keeps_a_bool_as_a_bool(flag):
    """Lot L10: the wizard tests ``report_issue === true`` and ``beta === true``, so a bool is not turned into the text ``"True"``; it is not an int either."""
    context = _brim_io.coded("c", "m", flag=flag, row=3).context

    assert context == {"flag": flag, "row": 3}
    assert type(context["flag"]) is bool
    assert type(context["row"]) is int


def test_coded_keeps_a_bool_as_a_bool_through_json():
    notice = _brim_io.coded("c", "m", flag=True, other=False)

    back = BRIMParseOutput.model_validate_json(BRIMParseOutput(warnings=[notice]).model_dump_json()).warnings[0]

    assert back.context == {"flag": True, "other": False}
    assert json.loads(json.dumps(notice.context)) == {"flag": True, "other": False}


@pytest.mark.parametrize(
    "value, expected",
    [
        ("abc", "abc"),
        ("", ""),
        (Decimal("1.50"), "1.50"),  # the written figure, not a float
        (TransactionType.DIVIDEND, "DIVIDEND"),
        (None, ""),
        (2.5, "2.5"),
    ],
)
def test_coded_turns_everything_else_into_a_string(value, expected):
    context = _brim_io.coded("c", "m", value=value).context

    assert context == {"value": expected}
    assert type(context["value"]) is str


def test_coded_without_a_context_has_none():
    assert _brim_io.coded("no_valid_transactions", "No valid transactions found in file").context is None


def test_coded_does_not_touch_the_message():
    message = "  Row 5: invalid date 'a\tb', skipping\n"

    assert _brim_io.coded("c", message, row=5).message == message


def test_coded_round_trips_through_the_parse_output_unchanged():
    notices = [
        _brim_io.coded("row_unknown_type", "Row 5: unknown type 'X', skipping", row=5, type="X"),
        _brim_io.coded("no_valid_transactions", "No valid transactions found in file"),
    ]

    out = BRIMParseOutput(warnings=notices)

    assert out.warnings == notices
    assert [w.code for w in out.warnings] == ["row_unknown_type", "no_valid_transactions"]
    assert "legacy" not in {w.code for w in out.warnings}  # a bare string is the only thing coerced to ``legacy``
    assert BRIMParseOutput.model_validate_json(out.model_dump_json()).warnings == notices  # context is JSON as it is
    json.dumps(out.warnings[0].context)


# -- cash_sign_fits (K3b, question 8 of 15/12/2026): a sign the type and the charge do not explain is never turned round ---------


@pytest.mark.parametrize(
    ("tx_type", "file_cash", "charge", "expected"),
    [
        pytest.param(TransactionType.BUY, Decimal("-10"), None, True, id="buy-out"),
        pytest.param(TransactionType.BUY, Decimal("10"), None, False, id="buy-in"),
        pytest.param(TransactionType.BUY, Decimal("10"), Decimal("15"), False, id="buy-in-a-charge-never-explains"),
        pytest.param(TransactionType.SELL, Decimal("5"), None, True, id="sell-in"),
        pytest.param(TransactionType.SELL, Decimal("-5"), None, False, id="sell-out"),
        pytest.param(TransactionType.SELL, Decimal("-5"), Decimal("15"), True, id="sell-out-charge-above-it"),
        pytest.param(TransactionType.SELL, Decimal("-5"), Decimal("5"), False, id="sell-out-charge-equal"),
        pytest.param(TransactionType.SELL, Decimal("-5"), Decimal("3"), False, id="sell-out-charge-below"),
        pytest.param(TransactionType.DIVIDEND, Decimal("-8"), None, False, id="dividend-out"),
        pytest.param(TransactionType.INTEREST, Decimal("-1"), None, False, id="interest-out"),
        pytest.param(TransactionType.DEPOSIT, Decimal("-100"), None, False, id="deposit-out"),
        pytest.param(TransactionType.WITHDRAWAL, Decimal("100"), None, False, id="withdrawal-in"),
        pytest.param(TransactionType.FEE, Decimal("1.24"), None, False, id="fee-refund"),
        pytest.param(TransactionType.TAX, Decimal("2"), None, False, id="tax-refund"),
        pytest.param(TransactionType.TAX, Decimal("-2"), None, True, id="tax-out"),
        pytest.param(TransactionType.ADJUSTMENT, None, None, True, id="no-cash"),
        pytest.param(TransactionType.SELL, Decimal("0"), None, True, id="zero"),
        pytest.param(TransactionType.SELL, None, None, True, id="no-figure"),
    ],
)
def test_cash_sign_fits(tx_type: TransactionType, file_cash, charge, expected: bool):
    assert _brim_io.cash_sign_fits(tx_type, file_cash, charge) is expected


def test_cash_sign_fits_reads_the_sign_from_the_type_metadata():
    """Every type whose cash has one sign is judged; any other type fits whatever its figure (no table of its own)."""
    for tx_type, meta in TX_TYPE_METADATA.items():
        if meta.cash_sign == "positive":
            assert _brim_io.cash_sign_fits(tx_type, Decimal("1")) and not _brim_io.cash_sign_fits(tx_type, Decimal("-1")), tx_type
        elif meta.cash_sign == "negative":
            assert _brim_io.cash_sign_fits(tx_type, Decimal("-1")) and not _brim_io.cash_sign_fits(tx_type, Decimal("1")), tx_type
        else:
            assert _brim_io.cash_sign_fits(tx_type, Decimal("1")) and _brim_io.cash_sign_fits(tx_type, Decimal("-1")), tx_type


# --- D0-bis (K3b): one accent fold, one reader of a trailing «Z» -------------------------------------------------


@pytest.mark.parametrize(
    "text, expected",
    [
        ("  Dépôt ", "depot"),
        ("RETRAIT", "retrait"),
        ("Intérêts créditeurs", "interets crediteurs"),
        ("Achat", "achat"),
        ("", ""),
    ],
)
def test_fold_accents_lowers_trims_and_drops_accents(text: str, expected: str):
    assert _brim_io.fold_accents(text) == expected


def test_disnat_and_degiro_fold_with_the_shared_helper():
    """Disnat's own NFD fold and DEGIRO's NFKD fold were the same rule written twice (K3-7): both read the helper."""
    assert not hasattr(disnat, "_normalize_text")
    assert degiro._fold("Dépôt") == _brim_io.fold_accents("Dépôt") == "depot"


@pytest.mark.parametrize("stamp", ["2026-03-04Z", "2026-03-04T10:20:30Z", "2026-03-04T10:20:30.123Z", "2026-03-04T10:20:30.123456789Z"])
def test_relai_and_parqet_read_a_trailing_z_through_the_one_reader(stamp: str):
    """A «Z» is read by ``from_iso_text`` (K9-2), a date alone included, which ``fromisoformat`` refuses."""
    assert relai._parse_relai_datetime(stamp) == date(2026, 3, 4)
    assert parqet._parse_parqet_date(stamp) == date(2026, 3, 4)


def test_read_iso_date_reads_a_z_after_a_date_alone_only_when_asked():
    """Delta refuses ``2024-03-05Z`` (pinned in ``test_brim_date_parsing``); Parqet and Relai ask for it."""
    assert _brim_io.read_iso_date("2024-03-05Z") is None
    assert _brim_io.read_iso_date("2024-03-05Z", date_z=True) == date(2024, 3, 5)


def test_to_decimal_symbols_strips_currency_symbols_and_spaces():
    """The number reader of Bitvavo, Crypto.com and Relai, once three private copies (K3-5)."""
    assert _brim_io.to_decimal_symbols("€ 1 234.50") == Decimal("1234.50")
    assert _brim_io.to_decimal_symbols("-$12.5") == Decimal("-12.5")
    assert _brim_io.to_decimal_symbols("") is None


# --- D0-bis (K3b, K3-7): one header search, one column index --------------------------------------------------------


def test_label_index_keeps_the_first_column_of_a_repeated_label():
    header = ["Data", " Divisa ", "Importo", "Divisa", "", None]
    assert _brim_io.label_index(header) == {"Data": 0, "Divisa": 1, "Importo": 2}
    assert _brim_io.label_index(["Type", "TYPE"], fold_case=True) == {"type": 0}


def test_build_col_index_keeps_the_first_column_and_the_first_candidate():
    header = ["Divisa", "Importo", "divisa", "Amount"]
    assert _brim_io.build_col_index(header, {"ccy": ["divisa"], "amount": ["Amount", "Importo"]}) == {"ccy": 0, "amount": 3}


def test_find_header_row_exact_never_takes_a_label_inside_another():
    """XTB's case: ``"Time"`` is inside ``"Open time"``; the substring match takes row 0, the exact one row 1."""
    rows = [["ID", "Open time", "Transaction type"], ["ID", "Time", "Type"]]
    assert _brim_io.find_header_row(rows, ["Time", "Type"]) == 0
    assert _brim_io.find_header_row(rows, ["Time", "Type"], exact=True) == 1
    assert _brim_io.find_header_row(rows, ["time", "type"], exact=True) is None


def test_find_header_row_scans_every_row_without_a_limit():
    rows = [["summary"]] * 80 + [["Ticker", "Category", "Volume"]]
    assert _brim_io.find_header_row(rows, ["Ticker"], exact=True) is None
    assert _brim_io.find_header_row(rows, ["Ticker"], exact=True, max_scan=None) == 80


# =============================================================================
# A row the plugin cannot read
# =============================================================================


@pytest.mark.parametrize(
    ("number", "expected"),
    [(None, None), (Decimal("NaN"), None), (Decimal("sNaN"), None), (Decimal("Infinity"), None), (Decimal("-Infinity"), None), (Decimal("0"), Decimal("0")), (Decimal("-1.50"), Decimal("-1.50"))],
)
def test_finite_keeps_only_a_number(number, expected):
    assert _brim_io.finite(number) == expected


@pytest.mark.parametrize(("text", "expected"), [("", ""), (None, ""), (" eur ", "EUR"), ("btc", "BTC"), ("NaN", ""), (" nan ", ""), ("NANO", "NANO")])
def test_read_code(text, expected: str):
    assert _brim_io.read_code(text) == expected


@pytest.mark.parametrize(
    ("code", "unknown"),
    [
        *[(code, False) for code in ("EUR", "eur", " EUR ", "CHF", "ALL")],
        *[(code, True) for code in ("ZZZ", "NaN", "BTC", "USDT", "12", "CAN", "$")],
        *[(code, True) for code in ("XXX", "XTS", "EURO", "978")],
    ],
)
def test_unknown_currency_takes_only_the_three_letters_of_a_currency(code: str, unknown: bool):
    """Stricter than ``Currency``, which also takes «no currency» (XXX), the test code (XTS), a name and a number: RED before the change
    for the last four, when the two gave the same answer."""
    assert _brim_io.unknown_currency(code) is unknown


@pytest.mark.parametrize("code", ["", "  ", None])
def test_an_empty_cell_is_no_unknown_currency(code):
    assert _brim_io.unknown_currency(code) is False


def test_invalid_currency_lists_the_row_with_its_code():
    skips = _brim_io.RowSkips(["Date", "Currency"])

    assert skips.invalid_currency(2, ["2025-04-10", "EUR"], "EUR") is False
    assert skips.invalid_currency(3, ["2025-04-10", ""], "") is False
    assert skips.notices() == []
    assert skips.invalid_currency(4, ["2025-04-10", "zzz"], "zzz") is True
    [notice] = skips.notices()
    assert (notice.code, notice.evidence[0].row_numbers) == (_brim_io.ROWS_UNREADABLE, [4])
    assert notice.evidence[0].rows[0][-1] == "invalid currency: 'ZZZ'"


def test_invalid_symbol_lists_a_code_that_is_neither_a_coin_nor_money():
    """The twin of ``invalid_currency`` for a crypto report, where a code no currency has is a coin. RED before the change: no such method."""
    skips = _brim_io.RowSkips(["Date", "Currency"])
    assert hasattr(skips, "invalid_symbol"), "RowSkips has no invalid_symbol"

    for good in ("BTC", "EUR", "SOL", ""):
        assert skips.invalid_symbol(2, ["2025-04-10", good], good) is False, good
    assert skips.notices() == []
    for number, bad in enumerate(("EURO", "978", "XXX"), start=3):
        assert skips.invalid_symbol(number, ["2025-04-10", bad], bad) is True, bad
    [notice] = skips.notices()
    assert (notice.code, notice.evidence[0].row_numbers) == (_brim_io.ROWS_UNREADABLE, [3, 4, 5])
    assert [cells[-1] for cells in notice.evidence[0].rows] == ["invalid currency: 'EURO'", "invalid currency: '978'", "invalid currency: 'XXX'"]


@pytest.mark.parametrize(
    ("code", "coins", "unreadable"),
    [
        ("ETH", True, False),
        ("ETH", False, True),
        ("EUR", False, False),
        ("", False, False),
        ("NaN", True, True),
        # RED before the change: a currency written by its name or its number, and the codes of no money
        *[(code, coins, True) for code in ("EURO", "978", "XXX", "XTS") for coins in (True, False)],
    ],
)
def test_a_fee_in_a_coin_is_read_only_where_a_fee_may_be_in_a_coin(code: str, coins: bool, unreadable: bool):
    assert _brim_io.fee_is_unreadable("1.5", Decimal("1.5"), code, coins=coins) is unreadable
    assert _brim_io.fee_is_unreadable("0", Decimal("0"), code, coins=coins) is False


def test_lacks_a_cell_reads_only_the_columns_it_is_given():
    row = {"Date": "2025-04-10", "Amount": None, "Notes": None}  # what ``csv.DictReader`` gives for a row of one cell

    assert _brim_io.lacks_a_cell(row, ("Date", "Amount")) is True
    assert _brim_io.lacks_a_cell(row, ("Date",)) is False
    assert _brim_io.lacks_a_cell(row, ("Date", "Fee")) is False, "a column the file does not have is not a short row"
    assert _brim_io.lacks_a_cell({"Date": "", "Amount": ""}, ("Date", "Amount")) is False, "an empty cell is there"


@pytest.mark.parametrize(
    ("amount_cell", "amount", "currency_cell", "expected"),
    [
        ("", None, "", False),
        ("", None, "EUR", False),
        ("0", Decimal("0"), "NaN", False),
        ("1.5", Decimal("1.5"), "EUR", False),
        ("1.5", Decimal("1.5"), "", False),
        ("1.5", Decimal("1.5"), "NaN", True),
        ("NaN", None, "EUR", True),
        ("abc", None, "EUR", True),
        ("-", None, "", False),  # a dash says «no fee», as an empty cell does
        ("—", None, "EUR", False),
    ],
)
def test_fee_is_unreadable(amount_cell, amount, currency_cell, expected: bool):
    assert _brim_io.fee_is_unreadable(amount_cell, amount, currency_cell) is expected


# =============================================================================
# A coin or a currency
# =============================================================================


@pytest.mark.parametrize(
    ("code", "coin", "fiat"),
    [
        ("BTC", True, False),
        ("USDT", True, False),
        ("SOL", True, False),
        ("EUR", False, True),
        ("USD", False, True),
        ("PEN", False, True),
        ("XAU", False, True),
        ("", False, False),
        ("EURO", False, False),
        ("978", False, False),
        ("XXX", False, False),
        ("XTS", False, False),
    ],
)
def test_a_code_is_a_coin_or_a_currency(code: str, coin: bool, fiat: bool):
    """«SOL» is Solana, though pycountry finds the sol of Peru (PEN) by that name, and a metal is no coin. What is written like a currency and is
    none (its name, its number, the codes of no money) is neither: RED before the change, when the last four were money."""
    assert (_brim_io.is_coin(code), _brim_io.is_money(code)) == (coin, fiat)
