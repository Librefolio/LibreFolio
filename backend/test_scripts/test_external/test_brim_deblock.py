"""
Test Suite: the Deblock plugin — ``broker_deblock`` 1.0.1, the monthly «crypto transactions» CSV export

Deblock's real export has not been seen: only its header and the row types, from the developer's transcription of
October 2026. The sample ``deblock-crypto-transactions.csv`` is synthetic (invented ids, amounts and hashes), and every
other input is a file written in ``tmp_path`` with invented values. What the plugin promises (its docstring) is pinned:

- **detection** by the header (comma or semicolon), ``.csv`` only; it claims no other plugin's sample and no other plugin
  claims its sample;
- ``Deposit`` + ``crypto transfer in`` (no currency sent, a coin received) → an incoming ADJUSTMENT of that coin: no cash,
  the quantity is Amount Received verbatim, the asset is the coin's placeholder;
- ``Trade`` + ``onramp`` (a fiat currency sent, a coin received) → BUY: quantity = Amount Received, cash = −Amount Sent
  in the sent currency; a non-zero, non-negative Processing Fee or Gas Fee, in the sent currency (or with a blank
  currency, read as the sent one), is a FEE that names the trade of its row as its parent. «SOL» is also an old ISO 4217
  code: it is always the coin, received or deposited, and never a currency sent;
- **left out, ``rows_not_recognized``** (a warning with ``report_issue``): any other type or description (withdrawal,
  offramp, staking, metals…), a fee in another currency than the one sent, a fee on a deposit;
- **left out, ``rows_unreadable``**: an amount that is not a plain dot-decimal number, a timestamp or a Timezone that
  cannot be read, a day after ``server_today()``, a missing or non-positive Amount Received, a missing or non-positive
  Amount Sent on an onramp;
- **the day**: the timestamp's day in the Timezone column's zone (``UTC`` keeps the UTC day, ``Europe/Paris`` moves 23:30Z
  to the next day); blank lines are ignored without a word; the External ID is in the description.

A file of invented rows always holds one good onramp (``dbk-good``) beside the row under test: «no transaction from the
bad row» is then never satisfied by an empty parse. A row is found by its External ID or by its file line, never by its
position in the output.

What the review of 1.0.0 added (the plugin is not released yet, so no version bump): a row after an empty line is listed
under its own file line (``reader.line_num``: ``csv.DictReader`` skips an empty line without yielding it); a blank
Timezone is unreadable, never UTC by default; a received code must be a coin — a fiat or metal ISO 4217 code (XAU, USD)
is not, except the declared collision SOL — so an onramp to XAU or USD is not recognised; the currency sent must be fiat
and not SOL, so an onramp paid in SOL is not recognised (no validation issue); a negative fee is unreadable.

PURE: the sample and files in ``tmp_path``; no server, no database, no network. ``server_today`` is patched on the
plugin module for every test (the module never reads the clock).
"""

from __future__ import annotations

import csv
import io
import shutil
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.brim_providers import _brim_io as brim_io
from backend.app.services.brim_providers.broker_deblock import plugin as deblock_module
from backend.test_scripts.brim_charge_links import RowKey, assert_charge_link_structure, assert_expected_charge_links
from backend.test_scripts.brim_samples import SampleDir

PLUGIN_CODE = "broker_deblock"
PLUGIN_VERSION = "1.0.1"  # lane K3c G1: the whole-file warning is the coded no_valid_transactions
SAMPLE_DIR = SampleDir()
SAMPLE = "deblock-crypto-transactions.csv"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
# After every invented date of this module: the clock is never read.
FIXED_TODAY = date(2026, 11, 30)

ROWS_NOT_RECOGNIZED = brim_io.ROWS_NOT_RECOGNIZED
ROWS_UNREADABLE = brim_io.ROWS_UNREADABLE

COLUMNS = [
    "External ID",
    "Transaction Timestamp",
    "Timezone",
    "Transaction Type",
    "Transaction Description",
    "Amount Sent",
    "Currency Sent",
    "Amount Received",
    "Currency Received",
    "Gas Fee Amount",
    "Gas Fee Currency",
    "Processing Fee Amount",
    "Processing Fee Currency",
    "Source Address",
    "Transaction Hash",
]

# INVENTED rows (ids, amounts and dates made up), as {column: value}; a column not named is empty.
GOOD_ID = "dbk-good"
GOOD_ROW = {
    "External ID": GOOD_ID,
    "Transaction Timestamp": "2026-10-02T09:00:00Z",
    "Timezone": "UTC",
    "Transaction Type": "Trade",
    "Transaction Description": "onramp",
    "Amount Sent": "10.00",
    "Currency Sent": "EUR",
    "Amount Received": "0.0001",
    "Currency Received": "BTC",
}
ONRAMP = {
    "External ID": "dbk-test",
    "Transaction Timestamp": "2026-10-07T10:15:00Z",
    "Timezone": "UTC",
    "Transaction Type": "Trade",
    "Transaction Description": "onramp",
    "Amount Sent": "40.00",
    "Currency Sent": "EUR",
    "Amount Received": "0.012",
    "Currency Received": "ETH",
}
DEPOSIT = {
    "External ID": "dbk-test",
    "Transaction Timestamp": "2026-10-07T10:15:00Z",
    "Timezone": "UTC",
    "Transaction Type": "Deposit",
    "Transaction Description": "crypto transfer in",
    "Amount Received": "0.000012345678",
    "Currency Received": "BTC",
    "Source Address": "spark@example.invalid",
}


# The sample's links: each fee names the onramp of its own line; the SOL onramp has a processing fee and a gas fee.
SAMPLE_LINKED: List[Tuple[RowKey, RowKey]] = [
    (("FEE", "2026-10-05", "-1.00", "EUR", "BTC"), ("BUY", "2026-10-05", "-100.00", "EUR", "BTC")),
    (("FEE", "2026-10-05", "-0.50", "EUR", "ETH"), ("BUY", "2026-10-05", "-50.00", "EUR", "ETH")),
    (("FEE", "2026-10-05", "-0.25", "EUR", "SOL"), ("BUY", "2026-10-05", "-25.00", "EUR", "SOL")),
    (("FEE", "2026-10-05", "-0.02", "EUR", "SOL"), ("BUY", "2026-10-05", "-25.00", "EUR", "SOL")),
]
# The sample's output, in file order: (type, day, quantity, cash, coin, External ID).
SAMPLE_ROWS = [
    ("ADJUSTMENT", "2026-10-01", "0.00125", None, "BTC", "dbk-0001"),
    ("BUY", "2026-10-05", "0.00098765", "-100.00 EUR", "BTC", "dbk-0002"),
    ("FEE", "2026-10-05", "0", "-1.00 EUR", "BTC", "dbk-0002"),
    ("BUY", "2026-10-05", "0.0201", "-50.00 EUR", "ETH", "dbk-0003"),
    ("FEE", "2026-10-05", "0", "-0.50 EUR", "ETH", "dbk-0003"),
    ("BUY", "2026-10-05", "0.1789", "-25.00 EUR", "SOL", "dbk-0004"),
    ("FEE", "2026-10-05", "0", "-0.25 EUR", "SOL", "dbk-0004"),
    ("FEE", "2026-10-05", "0", "-0.02 EUR", "SOL", "dbk-0004"),
]
SAMPLE_WITHDRAWAL_LINE = 6


# =============================================================================
# HELPERS
# =============================================================================


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> None:
    """The plugin's today, fixed: it imports ``server_today`` by name, so it is patched on the plugin module."""
    monkeypatch.setattr(deblock_module, "server_today", lambda: FIXED_TODAY)


def _set_today(monkeypatch: pytest.MonkeyPatch, today: date) -> None:
    monkeypatch.setattr(deblock_module, "server_today", lambda: today)


def _plugin() -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _line(row: Mapping[str, str], delimiter: str = ",") -> str:
    """One CSV line of ``row`` laid out under ``COLUMNS`` (quoted where the csv module quotes)."""
    buffer = io.StringIO()
    csv.writer(buffer, delimiter=delimiter, lineterminator="\n").writerow([row.get(column, "") for column in COLUMNS])
    return buffer.getvalue().rstrip("\n")


def _write(tmp_path: Path, lines: Sequence[str], name: str = "deblock-invented.csv", header: Optional[str] = None) -> Path:
    path = tmp_path / name
    path.write_text("\n".join([header if header is not None else ",".join(COLUMNS), *lines]) + "\n", encoding="utf-8")
    return path


def _parse_rows(tmp_path: Path, *rows: Mapping[str, str]) -> BRIMParseOutput:
    """The good onramp (line 2) and ``rows`` (from line 3 on), parsed; the good row's import is the presence barrier."""
    out = _plugin().parse(_write(tmp_path, [_line(GOOD_ROW), *(_line(row) for row in rows)]), BROKER_ID)
    assert _by_id(out, GOOD_ID), f"presence barrier: the good onramp gave no transaction: {_summary(out)}"
    return out


def _symbol(out: BRIMParseOutput, tx: TXCreateItem) -> Optional[str]:
    info = out.extracted_assets.get(tx.asset_id) if tx.asset_id is not None else None
    return info.extracted_symbol if info else None


def _by_id(out: BRIMParseOutput, external_id: str) -> List[TXCreateItem]:
    """The transactions of one row of the file, by its External ID (written at the end of the description)."""
    return [tx for tx in out.transactions if tx.description and tx.description.endswith(f"({external_id})")]


def _summary(out: BRIMParseOutput) -> List[Tuple[str, str, str, Optional[str], Optional[str]]]:
    return [(tx.type.value, tx.date.isoformat(), str(tx.quantity), f"{tx.cash.amount} {tx.cash.code}" if tx.cash else None, _symbol(out, tx)) for tx in out.transactions]


def _listed(out: BRIMParseOutput, code: str) -> List[int]:
    """Every file line the notices of ``code`` list, sorted."""
    return sorted(number for notice in out.warnings if notice.code == code for evidence in notice.evidence for number in evidence.row_numbers)


def _notice(out: BRIMParseOutput, code: str):
    found = [notice for notice in out.warnings if notice.code == code]
    assert len(found) == 1, f"{len(found)} notice(s) {code}: {[(n.code, _listed(out, n.code)) for n in out.warnings]}"
    return found[0]


def _assert_left_out(out: BRIMParseOutput, code: str, line: int = 3, external_id: str = "dbk-test") -> None:
    """The row on ``line`` is listed under ``code`` (and nowhere else), as a warning asking for a report, and gives nothing."""
    other = ROWS_UNREADABLE if code == ROWS_NOT_RECOGNIZED else ROWS_NOT_RECOGNIZED
    assert (_listed(out, code), _listed(out, other)) == ([line], []), f"listed lines {code}={_listed(out, code)} {other}={_listed(out, other)}"
    notice = _notice(out, code)
    assert notice.severity == "warning" and (notice.context or {}).get("report_issue") is True, (notice.severity, notice.context)
    assert _by_id(out, external_id) == [], f"the row left out gave {_summary(out)}"
    assert out.validation_issues == [], out.validation_issues


# =============================================================================
# DETECTION
# =============================================================================


class TestDetection:
    def test_the_sample_is_detected_as_deblock(self):
        assert BRIMProviderRegistry.auto_detect_plugin(SAMPLE_DIR / SAMPLE) == PLUGIN_CODE

    def test_no_other_plugin_claims_the_deblock_sample(self):
        BRIMProviderRegistry.auto_discover()
        codes = sorted(BRIMProviderRegistry._providers)
        assert PLUGIN_CODE in codes and len(codes) > 20, f"presence barrier: {codes}"

        claiming = [code for code in codes if code != PLUGIN_CODE and BRIMProviderRegistry.get_provider_instance(code).can_parse(SAMPLE_DIR / SAMPLE)]

        assert claiming == []

    def test_deblock_claims_no_other_sample(self):
        samples = sorted(path for path in SAMPLE_DIR.iterdir() if path.is_file() and path.suffix.lower() in (".csv", ".xlsx"))
        names = [path.name for path in samples]
        assert SAMPLE in names and len(samples) > 30, f"presence barrier: {len(samples)} samples"

        claimed = [path.name for path in samples if _plugin().can_parse(path)]

        assert claimed == [SAMPLE]

    def test_a_semicolon_export_is_detected_and_parsed_as_the_comma_one(self, tmp_path: Path):
        rows = list(csv.reader((SAMPLE_DIR / SAMPLE).read_text(encoding="utf-8").splitlines()))
        buffer = io.StringIO()
        csv.writer(buffer, delimiter=";", lineterminator="\n").writerows(rows)
        path = tmp_path / "deblock-semicolon.csv"
        path.write_text(buffer.getvalue(), encoding="utf-8")

        assert _plugin().can_parse(path)
        comma, semicolon = _plugin().parse(SAMPLE_DIR / SAMPLE, BROKER_ID), _plugin().parse(path, BROKER_ID)
        assert _summary(semicolon) == _summary(comma) and len(comma.transactions) == len(SAMPLE_ROWS)
        assert _listed(semicolon, ROWS_NOT_RECOGNIZED) == [SAMPLE_WITHDRAWAL_LINE]

    @pytest.mark.parametrize("suffix", [".txt", ".xlsx", ".tsv"])
    def test_only_a_csv_file_is_deblock(self, tmp_path: Path, suffix: str):
        same = tmp_path / "deblock-copy.csv"
        other = tmp_path / f"deblock-copy{suffix}"
        shutil.copyfile(SAMPLE_DIR / SAMPLE, same)
        shutil.copyfile(SAMPLE_DIR / SAMPLE, other)

        assert (_plugin().can_parse(same), _plugin().can_parse(other)) == (True, False)

    @pytest.mark.parametrize("column", ["Timezone", "Transaction Type", "Amount Received", "Processing Fee Amount"])
    def test_a_header_without_one_of_its_columns_is_not_deblock(self, tmp_path: Path, column: str):
        header = ",".join(name for name in COLUMNS if name != column)
        complete = _write(tmp_path, [_line(GOOD_ROW)], name="deblock-complete.csv")
        lacking = _write(tmp_path, [_line(GOOD_ROW)], name="deblock-lacking.csv", header=header)

        assert (_plugin().can_parse(complete), _plugin().can_parse(lacking)) == (True, False)


# =============================================================================
# THE SAMPLE
# =============================================================================


class TestSample:
    def test_the_sample_gives_its_rows_in_file_order(self):
        out = _plugin().parse(SAMPLE_DIR / SAMPLE, BROKER_ID)

        got = [(*row, tx.description.rsplit("(", 1)[-1].rstrip(")")) for row, tx in zip(_summary(out), out.transactions, strict=True)]
        assert got == SAMPLE_ROWS
        assert out.validation_issues == []
        assert {tx.broker_id for tx in out.transactions} == {BROKER_ID}

    def test_each_fee_names_the_onramp_of_its_line(self):
        out = _plugin().parse(SAMPLE_DIR / SAMPLE, BROKER_ID)

        assert_expected_charge_links(out, f"{PLUGIN_CODE} [{SAMPLE}]", linked=SAMPLE_LINKED, free=[])
        assert_charge_link_structure(out, f"{PLUGIN_CODE} [{SAMPLE}]")

    def test_the_withdrawal_is_listed_as_not_recognized(self):
        out = _plugin().parse(SAMPLE_DIR / SAMPLE, BROKER_ID)
        lines = (SAMPLE_DIR / SAMPLE).read_text(encoding="utf-8").splitlines()
        assert "Withdrawal" in lines[SAMPLE_WITHDRAWAL_LINE - 1]

        assert (_listed(out, ROWS_NOT_RECOGNIZED), _listed(out, ROWS_UNREADABLE)) == ([SAMPLE_WITHDRAWAL_LINE], [])
        assert [notice.code for notice in out.warnings] == [ROWS_NOT_RECOGNIZED]
        assert _by_id(out, "dbk-0005") == []

    def test_one_placeholder_per_coin_shared_by_its_rows(self):
        out = _plugin().parse(SAMPLE_DIR / SAMPLE, BROKER_ID)

        assert sorted(info.extracted_symbol for info in out.extracted_assets.values()) == ["BTC", "ETH", "SOL"]
        assert all(info.extracted_isin is None for info in out.extracted_assets.values())
        btc = {tx.asset_id for tx in out.transactions if _symbol(out, tx) == "BTC"}
        assert len(btc) == 1 and len(_by_id(out, "dbk-0001") + _by_id(out, "dbk-0002")) == 3


# =============================================================================
# DEPOSIT → ADJUSTMENT
# =============================================================================


class TestDeposit:
    def test_a_crypto_transfer_in_is_an_incoming_adjustment_without_cash(self, tmp_path: Path):
        out = _parse_rows(tmp_path, DEPOSIT)

        [tx] = _by_id(out, "dbk-test")
        assert (tx.type.value, tx.date, tx.quantity, tx.cash, _symbol(out, tx)) == ("ADJUSTMENT", date(2026, 10, 7), Decimal("0.000012345678"), None, "BTC")
        assert str(tx.quantity) == "0.000012345678"
        assert tx.parent_ref is None and tx.broker_id == BROKER_ID
        assert out.warnings == []

    def test_a_deposit_of_sol_is_a_coin_received(self, tmp_path: Path):
        out = _parse_rows(tmp_path, {**DEPOSIT, "Currency Received": "SOL", "Amount Received": "2.5"})

        [tx] = _by_id(out, "dbk-test")
        assert (tx.type.value, str(tx.quantity), tx.cash, _symbol(out, tx)) == ("ADJUSTMENT", "2.5", None, "SOL")

    def test_a_deposit_without_external_id_has_a_plain_description(self, tmp_path: Path):
        out = _parse_rows(tmp_path, {**DEPOSIT, "External ID": "", "Currency Received": "ETH"})

        assert [tx.description for tx in out.transactions if tx.type.value == "ADJUSTMENT"] == ["crypto transfer in: ETH"]

    def test_a_zero_fee_on_a_deposit_is_no_fee(self, tmp_path: Path):
        out = _parse_rows(tmp_path, {**DEPOSIT, "Processing Fee Amount": "0", "Processing Fee Currency": "EUR"})

        assert [tx.type.value for tx in _by_id(out, "dbk-test")] == ["ADJUSTMENT"]
        assert out.warnings == []

    @pytest.mark.parametrize(
        "fee",
        [
            {"Processing Fee Amount": "0.10", "Processing Fee Currency": "EUR"},
            {"Gas Fee Amount": "0.00001", "Gas Fee Currency": "BTC"},
            {"Gas Fee Amount": "0.30"},
        ],
        ids=["processing-fee-eur", "gas-fee-btc", "gas-fee-blank-currency"],
    )
    def test_a_fee_on_a_deposit_is_not_recognized(self, tmp_path: Path, fee: Dict[str, str]):
        _assert_left_out(_parse_rows(tmp_path, {**DEPOSIT, **fee}), ROWS_NOT_RECOGNIZED)

    @pytest.mark.parametrize(
        "change",
        [
            {"Currency Sent": "EUR"},
            {"Currency Received": ""},
            {"Transaction Description": "crypto transfer out"},
            {"Transaction Description": "bank transfer in", "Currency Received": "EUR"},
            {"Currency Received": "EUR"},
            {"Currency Received": "XAU"},
        ],
        ids=["a-currency-sent", "no-coin-received", "transfer-out", "bank-transfer", "fiat-received", "gold-received"],
    )
    def test_a_deposit_that_is_not_a_coin_received_is_not_recognized(self, tmp_path: Path, change: Dict[str, str]):
        _assert_left_out(_parse_rows(tmp_path, {**DEPOSIT, **change}), ROWS_NOT_RECOGNIZED)


# =============================================================================
# ONRAMP → BUY + linked FEEs
# =============================================================================


class TestOnramp:
    def test_an_onramp_is_a_buy_of_amount_received_for_amount_sent(self, tmp_path: Path):
        out = _parse_rows(tmp_path, ONRAMP)

        [tx] = _by_id(out, "dbk-test")
        assert (tx.type.value, tx.date, str(tx.quantity), tx.cash.code, tx.cash.amount, _symbol(out, tx)) == ("BUY", date(2026, 10, 7), "0.012", "EUR", Decimal("-40.00"), "ETH")
        assert tx.description == "onramp: ETH (dbk-test)"
        assert out.warnings == [] and out.validation_issues == []

    def test_an_onramp_in_another_fiat_currency_keeps_it(self, tmp_path: Path):
        out = _parse_rows(tmp_path, {**ONRAMP, "Currency Sent": "USD", "Processing Fee Amount": "0.40"})

        assert _summary(out)[1:] == [("BUY", "2026-10-07", "0.012", "-40.00 USD", "ETH"), ("FEE", "2026-10-07", "0", "-0.40 USD", "ETH")]

    def test_sol_received_is_a_coin_although_sol_is_an_iso_4217_code(self, tmp_path: Path):
        out = _parse_rows(tmp_path, {**ONRAMP, "Currency Received": "SOL", "Amount Received": "0.31"})

        [tx] = _by_id(out, "dbk-test")
        assert (tx.type.value, str(tx.quantity), _symbol(out, tx), f"{tx.cash.amount} {tx.cash.code}") == ("BUY", "0.31", "SOL", "-40.00 EUR")

    def test_both_fees_name_the_onramp_of_their_row(self, tmp_path: Path):
        row = {**ONRAMP, "Gas Fee Amount": "0.07", "Gas Fee Currency": "EUR", "Processing Fee Amount": "0.40", "Processing Fee Currency": "EUR"}
        out = _parse_rows(tmp_path, row)

        parent = ("BUY", "2026-10-07", "-40.00", "EUR", "ETH")
        assert_expected_charge_links(out, "invented onramp", linked=[(("FEE", "2026-10-07", "-0.40", "EUR", "ETH"), parent), (("FEE", "2026-10-07", "-0.07", "EUR", "ETH"), parent)], free=[])
        assert_charge_link_structure(out, "invented onramp")
        assert [tx.description for tx in _by_id(out, "dbk-test")] == ["onramp: ETH (dbk-test)", "processing fee: ETH (dbk-test)", "gas fee: ETH (dbk-test)"]
        assert all(tx.quantity == 0 for tx in _by_id(out, "dbk-test") if tx.type.value == "FEE")

    def test_a_fee_with_a_blank_currency_is_in_the_currency_sent(self, tmp_path: Path):
        out = _parse_rows(tmp_path, {**ONRAMP, "Currency Sent": "USD", "Gas Fee Amount": "0.07", "Processing Fee Amount": "0.40"})

        parent = ("BUY", "2026-10-07", "-40.00", "USD", "ETH")
        assert_expected_charge_links(out, "blank fee currency", linked=[(("FEE", "2026-10-07", "-0.40", "USD", "ETH"), parent), (("FEE", "2026-10-07", "-0.07", "USD", "ETH"), parent)], free=[])

    def test_a_zero_fee_in_another_currency_is_no_fee(self, tmp_path: Path):
        out = _parse_rows(tmp_path, {**ONRAMP, "Gas Fee Amount": "0", "Gas Fee Currency": "ETH", "Processing Fee Amount": "0.00", "Processing Fee Currency": "USD"})

        assert [tx.type.value for tx in _by_id(out, "dbk-test")] == ["BUY"]
        assert out.warnings == []

    @pytest.mark.parametrize(
        "fee",
        [
            {"Gas Fee Amount": "0.0004", "Gas Fee Currency": "ETH"},
            {"Processing Fee Amount": "0.40", "Processing Fee Currency": "USD"},
            {"Processing Fee Amount": "0.40", "Processing Fee Currency": "EUR", "Gas Fee Amount": "0.0004", "Gas Fee Currency": "SOL"},
        ],
        ids=["gas-in-a-coin", "processing-in-another-fiat", "one-of-two-in-another-currency"],
    )
    def test_a_fee_in_another_currency_than_the_one_sent_is_not_recognized(self, tmp_path: Path, fee: Dict[str, str]):
        """The whole row is left out (the BUY too): half a row is never imported."""
        _assert_left_out(_parse_rows(tmp_path, {**ONRAMP, **fee}), ROWS_NOT_RECOGNIZED)

    @pytest.mark.parametrize(
        "change",
        [
            {"Currency Sent": "USDC"},
            {"Currency Sent": "SOL", "Amount Sent": "1.5"},
            {"Currency Sent": ""},
            {"Currency Received": "EUR"},
            {"Currency Received": "USD"},
            {"Currency Received": "XAU"},
            {"Currency Received": "XAG"},
            {"Currency Received": ""},
        ],
        ids=["a-coin-sent", "sol-sent", "nothing-sent", "same-currency-received", "fiat-received", "gold-received", "silver-received", "nothing-received"],
    )
    def test_an_onramp_that_is_not_fiat_to_coin_is_not_recognized(self, tmp_path: Path, change: Dict[str, str]):
        _assert_left_out(_parse_rows(tmp_path, {**ONRAMP, **change}), ROWS_NOT_RECOGNIZED)


# =============================================================================
# ROWS LEFT OUT — any other type or description
# =============================================================================

OTHER_ROWS = {
    "withdrawal": {"Transaction Type": "Withdrawal", "Transaction Description": "crypto transfer out", "Amount Sent": "0.0005", "Currency Sent": "BTC", "Amount Received": "", "Currency Received": ""},
    "offramp": {"Transaction Description": "offramp", "Amount Sent": "0.0005", "Currency Sent": "BTC", "Amount Received": "40.00", "Currency Received": "EUR"},
    "staking": {"Transaction Type": "Reward", "Transaction Description": "kamino staking", "Amount Sent": "", "Currency Sent": "", "Currency Received": "USDC"},
    "metals": {"Transaction Description": "gold purchase", "Currency Received": "XAU"},
    "trade-swap": {"Transaction Description": "swap", "Currency Sent": "ETH", "Amount Sent": "0.01", "Currency Received": "SOL"},
    "unknown-type": {"Transaction Type": "Zorglub"},
}


class TestOtherRows:
    @pytest.mark.parametrize("name", sorted(OTHER_ROWS))
    def test_any_other_type_or_description_is_not_recognized(self, tmp_path: Path, name: str):
        out = _parse_rows(tmp_path, {**ONRAMP, **OTHER_ROWS[name]})

        _assert_left_out(out, ROWS_NOT_RECOGNIZED)
        evidence = _notice(out, ROWS_NOT_RECOGNIZED).evidence[0]
        assert evidence.rows[0][-1].strip(), "a row listed without a reason"

    def test_a_coin_met_only_on_a_row_left_out_gets_no_placeholder(self, tmp_path: Path):
        out = _parse_rows(tmp_path, {**ONRAMP, **OTHER_ROWS["withdrawal"], "Currency Sent": "DOGE"})

        assert [info.extracted_symbol for info in out.extracted_assets.values()] == ["BTC"]

    def test_a_file_of_rows_left_out_only_says_so_with_the_coded_notice(self, tmp_path: Path):
        out = _plugin().parse(_write(tmp_path, [_line({**ONRAMP, **OTHER_ROWS["withdrawal"]})]), BROKER_ID)

        assert out.transactions == []
        assert _listed(out, ROWS_NOT_RECOGNIZED) == [2]
        assert [notice for notice in out.warnings if notice.code == "legacy"] == []
        coded = [notice for notice in out.warnings if notice.code == "no_valid_transactions"]
        assert [notice.message for notice in coded] == ["No valid transactions found in file"]
        assert not (coded[0].context or {}).get("report_issue")


# =============================================================================
# UNREADABLE ROWS
# =============================================================================

UNREADABLE = {
    # an amount that is not a plain dot-decimal number
    "sent-decimal-comma": {"Amount Sent": "40,00"},
    "sent-thousands-separator": {"Amount Sent": "1,040.00"},
    "sent-currency-sign": {"Amount Sent": "€40.00"},
    "sent-space": {"Amount Sent": "1 040.00"},
    "sent-code-suffix": {"Amount Sent": "40.00 EUR"},
    "received-decimal-comma": {"Amount Received": "0,012"},
    "processing-fee-decimal-comma": {"Processing Fee Amount": "0,40", "Processing Fee Currency": "EUR"},
    "gas-fee-letters": {"Gas Fee Amount": "n/a", "Gas Fee Currency": "EUR"},
    "processing-fee-negative": {"Processing Fee Amount": "-0.40", "Processing Fee Currency": "EUR"},
    "gas-fee-negative-blank-currency": {"Gas Fee Amount": "-0.07"},
    # a timestamp or a zone that cannot be read
    "timestamp-garbage": {"Transaction Timestamp": "yesterday"},
    "timestamp-day-first": {"Transaction Timestamp": "07/10/2026 10:15"},
    "timestamp-without-zone": {"Transaction Timestamp": "2026-10-07T10:15:00"},
    "timestamp-blank": {"Transaction Timestamp": ""},
    "timezone-unknown": {"Timezone": "Mars/Olympus_Mons"},
    "timezone-blank": {"Timezone": ""},
    "timezone-spaces": {"Timezone": "   "},
    # a missing or non-positive amount
    "received-blank": {"Amount Received": ""},
    "received-zero": {"Amount Received": "0"},
    "received-negative": {"Amount Received": "-0.012"},
    "sent-blank": {"Amount Sent": ""},
    "sent-zero": {"Amount Sent": "0.00"},
    "sent-negative": {"Amount Sent": "-40.00"},
}
UNREADABLE_DEPOSITS = {
    "deposit-received-blank": {"Amount Received": ""},
    "deposit-received-zero": {"Amount Received": "0"},
    "deposit-received-decimal-comma": {"Amount Received": "0,0001"},
    "deposit-timezone-unknown": {"Timezone": "Europe/Atlantis"},
    "deposit-timezone-blank": {"Timezone": ""},
}


class TestUnreadableRows:
    @pytest.mark.parametrize("name", sorted(UNREADABLE))
    def test_an_onramp_that_cannot_be_read_is_unreadable(self, tmp_path: Path, name: str):
        out = _parse_rows(tmp_path, {**ONRAMP, **UNREADABLE[name]})

        _assert_left_out(out, ROWS_UNREADABLE)

    @pytest.mark.parametrize("name", sorted(UNREADABLE_DEPOSITS))
    def test_a_deposit_that_cannot_be_read_is_unreadable(self, tmp_path: Path, name: str):
        out = _parse_rows(tmp_path, {**DEPOSIT, **UNREADABLE_DEPOSITS[name]})

        _assert_left_out(out, ROWS_UNREADABLE)

    def test_a_deposit_needs_no_amount_sent(self, tmp_path: Path):
        """Guard for the onramp-only rule: a deposit's blank Amount Sent is what a deposit is."""
        out = _parse_rows(tmp_path, {**DEPOSIT, "Amount Sent": ""})

        assert [tx.type.value for tx in _by_id(out, "dbk-test")] == ["ADJUSTMENT"]


# =============================================================================
# THE DAY
# =============================================================================


class TestOperationDate:
    @pytest.mark.parametrize(
        ("timestamp", "zone", "day"),
        [
            ("2026-10-07T23:30:00Z", "UTC", date(2026, 10, 7)),
            ("2026-10-07T23:30:00Z", "Europe/Paris", date(2026, 10, 8)),
            ("2026-10-08T02:00:00Z", "America/New_York", date(2026, 10, 7)),
            ("2026-10-07T00:30:00+02:00", "UTC", date(2026, 10, 6)),
            ("2026-12-31T23:30:00Z", "Europe/Paris", date(2027, 1, 1)),
        ],
        ids=["utc-keeps-the-utc-day", "paris-moves-to-the-next-day", "new-york-moves-to-the-day-before", "an-offset-is-read-then-moved", "paris-new-year"],
    )
    def test_the_day_is_the_timestamp_s_day_in_the_export_s_zone(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, timestamp: str, zone: str, day: date):
        _set_today(monkeypatch, date(2027, 1, 31))
        out = _parse_rows(tmp_path, {**ONRAMP, "Transaction Timestamp": timestamp, "Timezone": zone})

        assert [tx.date for tx in _by_id(out, "dbk-test")] == [day]

    def test_a_day_after_today_is_unreadable_and_today_is_imported(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        _set_today(monkeypatch, date(2026, 10, 7))
        out = _parse_rows(
            tmp_path,
            {**ONRAMP, "External ID": "dbk-today", "Transaction Timestamp": "2026-10-07T23:59:59Z"},
            {**ONRAMP, "External ID": "dbk-tomorrow", "Transaction Timestamp": "2026-10-08T00:00:00Z"},
        )

        assert [tx.date for tx in _by_id(out, "dbk-today")] == [date(2026, 10, 7)]
        assert _by_id(out, "dbk-tomorrow") == []
        assert (_listed(out, ROWS_UNREADABLE), _listed(out, ROWS_NOT_RECOGNIZED)) == ([4], [])

    def test_the_same_moment_is_today_in_utc_and_tomorrow_in_paris(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        _set_today(monkeypatch, date(2026, 10, 7))
        out = _parse_rows(
            tmp_path,
            {**ONRAMP, "External ID": "dbk-utc", "Transaction Timestamp": "2026-10-07T23:30:00Z", "Timezone": "UTC"},
            {**ONRAMP, "External ID": "dbk-paris", "Transaction Timestamp": "2026-10-07T23:30:00Z", "Timezone": "Europe/Paris"},
        )

        assert [tx.date for tx in _by_id(out, "dbk-utc")] == [date(2026, 10, 7)]
        assert _by_id(out, "dbk-paris") == []
        assert _listed(out, ROWS_UNREADABLE) == [4]

    def test_a_future_deposit_is_unreadable_too(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        _set_today(monkeypatch, date(2026, 10, 6))
        out = _parse_rows(tmp_path, DEPOSIT)

        _assert_left_out(out, ROWS_UNREADABLE)


# =============================================================================
# BLANK LINES
# =============================================================================


class TestBlankLines:
    def test_blank_lines_are_ignored_without_a_word(self, tmp_path: Path):
        separators = ",".join([""] * len(COLUMNS))
        plain = _plugin().parse(_write(tmp_path, [_line(GOOD_ROW), _line(DEPOSIT)], name="deblock-plain.csv"), BROKER_ID)
        spaced = _plugin().parse(_write(tmp_path, ["", _line(GOOD_ROW), separators, "", _line(DEPOSIT), "", separators], name="deblock-spaced.csv"), BROKER_ID)

        assert len(plain.transactions) == 2, f"presence barrier: {_summary(plain)}"
        assert _summary(spaced) == _summary(plain)
        assert spaced.warnings == [] and spaced.validation_issues == []

    def test_a_line_of_empty_cells_keeps_the_line_numbers(self, tmp_path: Path):
        separators = ",".join([""] * len(COLUMNS))
        out = _plugin().parse(_write(tmp_path, [_line(GOOD_ROW), separators, _line({**ONRAMP, **OTHER_ROWS["withdrawal"]})]), BROKER_ID)

        assert _listed(out, ROWS_NOT_RECOGNIZED) == [4]

    def test_a_row_after_empty_lines_is_listed_under_its_own_line(self, tmp_path: Path):
        """``csv.DictReader`` skips an empty line without yielding it: the line listed is the file's, not a count of rows."""
        unreadable = {**ONRAMP, "External ID": "dbk-unreadable", "Amount Sent": "40,00"}
        lines = [_line(GOOD_ROW), "", _line({**ONRAMP, **OTHER_ROWS["withdrawal"]}), "", "", _line(unreadable)]
        out = _plugin().parse(_write(tmp_path, lines), BROKER_ID)
        assert _by_id(out, GOOD_ID), "presence barrier: the good onramp gave no transaction"

        assert (_listed(out, ROWS_NOT_RECOGNIZED), _listed(out, ROWS_UNREADABLE)) == ([4], [7])
        assert _by_id(out, "dbk-test") == [] and _by_id(out, "dbk-unreadable") == []


# =============================================================================
# THE PLUGIN
# =============================================================================


class TestPluginMetadata:
    def test_the_plugin_declares_its_version_extension_and_sample_pattern(self):
        plugin = _plugin()

        assert (plugin.plugin_version, plugin.supported_extensions, plugin.test_file_pattern) == (PLUGIN_VERSION, [".csv"], "deblock")
