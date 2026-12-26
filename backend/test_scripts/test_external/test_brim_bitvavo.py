"""
Test Suite: the Bitvavo plugin — ``broker_bitvavo`` 1.3.0: a trade's fee counted once, and linked to its operation

Bitvavo's «Received / Paid Amount» already includes the fee, and the plugin books the fee as a FEE row of its own. The
rest of Bitvavo (staking rewards, statuses) is pinned in ``test_brim_rewards.py``.

What is pinned:

- the operation's own cash of a buy or sell is the broker's cash of the row (money out negative) plus the fee, when the
  fee is in that currency: operation + FEE = the broker's figure. The result keeps every decimal place it has (a figure of
  more than 15 significant digits is rounded at the 15th, ROUND_HALF_EVEN, DF-8); the FEE stays as read, never rounded
  (so with an 8-decimal fee the two add up to the figure exactly);
- the row stays as it was when the result would change sign or be zero, when the fiat fee is in another currency, on a
  fiat deposit or withdrawal (their cash is the «Amount» column) and for a crypto fee (an ADJUSTMENT);
- the FEE names the operation of its own row (BUY, SELL, DEPOSIT, WITHDRAWAL) and takes its asset, also when the row
  stays as it was; the fee of a row whose operation is no parent (REWARD, ADJUSTMENT) or was refused stays free;
- a sale whose fee exceeds its proceeds has a negative «Received / Paid Amount»: the sale is still that figure plus the
  fee, so the two rows sum to it;
- a cash figure whose sign is not its type's, and that the fee cannot explain, is never turned round (question 8, the
  developer, 15/12/2026): a buy of money in, a sale of money out (its fee no larger than the loss), a fiat deposit of
  money out, a fiat withdrawal of money in. The row is left out under ``rows_not_recognized`` («<TYPE> with an unexpected
  sign»), with no asset and no fee of its own. Crypto quantities keep today's reading;
- the rows it leaves out are in the shared notices (``RowSkips``): a type or a status it does not know is not recognised,
  a row without its date, coin, cash or quantity is unreadable; an empty file has the coded ``no_valid_transactions``.

RED before the code change: the version, the ``split-*`` amounts, the sample's trade amounts and links, every case of
``test_the_fee_names_the_operation_of_its_row``. Guards, green before and after: the ``keep-*`` amounts, the free fees,
the sample's other rows and its fee amounts.

Every input is the sample of ``sample_reports/`` or a file written in ``tmp_path`` (invented values). No server, no
database.
"""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.test_scripts.brim_charge_links import RowKey, assert_charge_link_structure, assert_expected_charge_links
from backend.test_scripts.brim_left_out import assert_left_out
from backend.test_scripts.brim_samples import SampleDir

PLUGIN_CODE = "broker_bitvavo"
PLUGIN_VERSION = "1.3.0"
SAMPLE = SampleDir() / "bitvavo-export.csv"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
DAY = "2025-04-01"

HEADER = ["Timezone", "Date", "Time", "Type", "Currency", "Amount", "Quote Currency", "Quote Price", "Received / Paid Currency", "Received / Paid Amount", "Fee currency", "Fee amount", "Status", "Transaction ID", "Address"]

#: A row of an output: (type, quantity, cash amount or None, cash currency or None).
Shape = Tuple[str, Decimal, Optional[Decimal], Optional[str]]


def _plugin() -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _parse(path: Path) -> BRIMParseOutput:
    return _plugin().parse(path, BROKER_ID)


def _row(kind: str, currency: str, amount: str, *, paid: str = "", fee: str = "", fee_currency: str = "EUR", status: str = "Completed") -> Dict[str, str]:
    """A Bitvavo row; a trade pays or receives ``paid`` EUR."""
    return {
        "Timezone": "Europe/Amsterdam",
        "Date": DAY,
        "Time": "10:00:00",
        "Type": kind,
        "Currency": currency,
        "Amount": amount,
        "Quote Currency": "EUR" if paid else "",
        "Received / Paid Currency": "EUR" if paid else "",
        "Received / Paid Amount": paid,
        "Fee currency": fee_currency if fee else "",
        "Fee amount": fee,
        "Status": status,
    }


def _file(folder: Path, *rows: Dict[str, str]) -> Path:
    path = folder / "bitvavo.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows({column: row.get(column, "") for column in HEADER} for row in rows)
    return path


def _shape(out: BRIMParseOutput) -> List[Shape]:
    return [(tx.type.value, tx.quantity, tx.cash.amount if tx.cash else None, tx.cash.code if tx.cash else None) for tx in out.transactions]


def _expected(*rows: Tuple[str, str, Optional[str], Optional[str]]) -> List[Shape]:
    return [(kind, Decimal(quantity), Decimal(amount) if amount is not None else None, currency) for kind, quantity, amount, currency in rows]


def _assert_rows(out: BRIMParseOutput, expected: Sequence[Tuple[str, str, Optional[str], Optional[str]]]) -> None:
    assert out.validation_issues == [], f"no row may be refused: {out.validation_issues}"
    assert _shape(out) == _expected(*expected)


# =============================================================================
# THE CASES — one row each: (the row, the operation expected, its asset, the FEE expected as (amount, currency))
# =============================================================================

Operation = Tuple[str, str, str, str]  # type, quantity, cash amount, cash currency
Case = Tuple[Dict[str, str], Operation, Optional[str], Tuple[str, str]]


def _buy(paid: str, fee: str, own: str, *, fee_currency: str = "EUR") -> Case:
    return _row("buy", "ETH", "0.005", paid=paid, fee=fee, fee_currency=fee_currency), ("BUY", "0.005", own, "EUR"), "ETH", (f"-{fee}", fee_currency)


def _sell(paid: str, fee: str, own: str) -> Case:
    return _row("sell", "BTC", "-0.5", paid=paid, fee=fee), ("SELL", "-0.5", own, "EUR"), "BTC", (f"-{fee}", "EUR")


#: The fee comes out of the operation.
SPLIT_CASES = [
    pytest.param(*_buy("-10.00", "0.026", "-9.974"), id="split-buy"),
    pytest.param(*_sell("995.00", "5.00", "1000.00"), id="split-sell"),
    pytest.param(*_buy("-10.00", "0.02600996", "-9.97399004"), id="split-buy-fee-of-8-decimals"),
    # -9.999999999999985 has 16 significant digits: the 15th is 8, even, so it stays (half-up would give -9.99999999999999).
    pytest.param(*_buy("-10.00", "0.000000000000015", "-9.99999999999998"), id="split-tie-stays-even"),
    # -9.999999999999975 has 16 significant digits: the 15th is 7, odd, so it goes to the even one (truncation would give -9.99999999999997).
    pytest.param(*_buy("-10.00", "0.000000000000025", "-9.99999999999998"), id="split-tie-rounds-to-even"),
    # The fee took more than the sale brought in: -0.50 = 0.25 - 0.75. RED: the sign is forced, so it is a sale of 1.25.
    pytest.param(*_sell("-0.50", "0.75", "0.25"), id="split-sale-below-its-fee"),
    # DF-8: -1 + 0.9999999 = -0.0000001 is no longer rounded to zero at 6 decimals, so the tiny own cash is kept and split.
    pytest.param(*_buy("-1.00", "0.9999999", "-0.0000001"), id="split-tiny-own-cash-is-kept"),
]

#: A cash figure whose sign is not its type's, and that the fee cannot explain: left out, never turned round (question 8,
#: 15/12/2026). RED before the change: each was imported with its sign forced. The row and its type.
WRONG_SIGN_CASES = [
    pytest.param(_row("buy", "ETH", "0.005", paid="10.00", fee="0.50"), "BUY", id="buy-of-money-in"),
    pytest.param(_row("sell", "BTC", "-0.5", paid="-0.50"), "SELL", id="sale-of-money-out"),
    pytest.param(_row("sell", "BTC", "-0.5", paid="-0.50", fee="0.50"), "SELL", id="sale-loss-equal-to-fee"),
    pytest.param(_row("sell", "BTC", "-0.5", paid="-0.50", fee="0.75", fee_currency="USD"), "SELL", id="sale-fee-in-another-currency"),
    pytest.param(_row("deposit", "EUR", "-100"), "DEPOSIT", id="fiat-deposit-of-money-out"),
    pytest.param(_row("withdrawal", "EUR", "50", fee="1.00"), "WITHDRAWAL", id="fiat-withdrawal-of-money-in"),
]

#: Rows left out, by shared code: (row, code, reason). RED before the change: they were «Row N: … skipping» strings.
SKIP_CASES = [
    pytest.param(_row("airdrop", "ETH", "1"), "rows_not_recognized", "unknown type: 'airdrop'", id="unknown-type"),
    pytest.param(_row("buy", "ETH", "0.005", paid="-10.00", status="Canceled"), "rows_not_recognized", "status not settled: 'Canceled'", id="status-not-settled"),
    pytest.param({**_row("buy", "ETH", "0.005", paid="-10.00"), "Date": "not a date"}, "rows_unreadable", "invalid date", id="invalid-date"),
    pytest.param(_row("buy", "", "0.005", paid="-10.00"), "rows_unreadable", "buy without a coin", id="buy-without-a-coin"),
    pytest.param(_row("buy", "ETH", "0.005"), "rows_unreadable", "buy without its cash amount", id="buy-without-cash"),
    pytest.param(_row("deposit", "", "10"), "rows_unreadable", "deposit without a currency", id="deposit-without-a-currency"),
    pytest.param(_row("deposit", "EUR", "0"), "rows_unreadable", "deposit of zero", id="fiat-deposit-of-zero"),
    pytest.param(_row("withdrawal", "ETH", "0"), "rows_unreadable", "withdrawal of zero", id="crypto-withdrawal-of-zero"),
    pytest.param(_row("staking", "", "0.1", status="Distributed"), "rows_unreadable", "staking without a coin", id="staking-without-a-coin"),
    pytest.param(_row("staking", "ETH", "0", status="Distributed"), "rows_unreadable", "staking of zero", id="staking-of-zero"),
    pytest.param(_row("", "ETH", "0.005", paid="-10.00"), "rows_unreadable", "empty transaction type", id="no-type"),
    pytest.param({**_row("  ", "ETH", "0.005"), "Status": ""}, "rows_unreadable", "empty transaction type", id="no-type-nor-status"),
]
#: The operation keeps the broker's cash; the FEE names it all the same.
KEPT_AND_LINKED_CASES = [
    pytest.param(*_buy("-10.00", "0.50", "-10.00", fee_currency="USD"), id="keep-buy-fee-in-another-currency"),
    pytest.param(_row("deposit", "EUR", "100", fee="1.00"), ("DEPOSIT", "0", "100", "EUR"), None, ("-1.00", "EUR"), id="keep-deposit"),
    pytest.param(_row("withdrawal", "EUR", "-50", fee="1.00"), ("WITHDRAWAL", "0", "-50", "EUR"), None, ("-1.00", "EUR"), id="keep-withdrawal"),
]
#: The split would change the sign or give zero: the amounts stay, and the FEE names the operation all the same.
SIGN_GUARD_CASES = [
    pytest.param(*_buy("-1.00", "1.00", "-1.00"), id="keep-fee-equals-cash"),
    pytest.param(*_buy("-1.00", "1.50", "-1.00"), id="keep-fee-above-cash"),
]


class TestIdentity:
    def test_the_version_is_bumped(self):
        """RED before the change: the same file gives other amounts and links."""
        assert _plugin().plugin_version == PLUGIN_VERSION


class TestOwnCash:
    @pytest.mark.parametrize(("row", "operation", "symbol", "fee"), [*SPLIT_CASES, *KEPT_AND_LINKED_CASES, *SIGN_GUARD_CASES])
    def test_the_operation_and_its_fee(self, tmp_path: Path, row: Dict[str, str], operation: Operation, symbol: Optional[str], fee: Tuple[str, str]):
        """RED for ``split-*``; guard for ``keep-*``. The FEE is the file's figure, never rounded."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [operation, ("FEE", "0", *fee)])


class TestLinkedFees:
    @pytest.mark.parametrize(("row", "operation", "symbol", "fee"), [*SPLIT_CASES, *KEPT_AND_LINKED_CASES, *SIGN_GUARD_CASES])
    def test_the_fee_names_the_operation_of_its_row(self, tmp_path: Path, row: Dict[str, str], operation: Operation, symbol: Optional[str], fee: Tuple[str, str]):
        """RED before the change: the FEE names the operation and carries its asset (none for a cash movement)."""
        kind, _, amount, currency = operation

        out = _parse(_file(tmp_path, row))

        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(("FEE", DAY, fee[0], fee[1], symbol), (kind, DAY, amount, currency, symbol))], free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_two_trades_of_one_day_and_coin_each_keep_their_own_fee(self, tmp_path: Path):
        """RED before the change: each FEE names the trade of its own row, not the other one."""
        out = _parse(_file(tmp_path, _row("buy", "ETH", "0.005", paid="-10.00", fee="0.10"), _row("buy", "ETH", "0.009", paid="-20.00", fee="0.20")))

        linked: List[Tuple[RowKey, RowKey]] = [
            (("FEE", DAY, "-0.10", "EUR", "ETH"), ("BUY", DAY, "-9.90", "EUR", "ETH")),
            (("FEE", DAY, "-0.20", "EUR", "ETH"), ("BUY", DAY, "-19.80", "EUR", "ETH")),
        ]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=linked, free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_the_fee_of_a_refused_trade_stays_free(self, tmp_path: Path):
        """Guard: a buy of quantity 0 is refused, so its fee has no operation; it never names the buy above it."""
        out = _parse(_file(tmp_path, _row("buy", "ETH", "0.005", paid="-10.00", fee="0.10"), _row("buy", "ETH", "0", paid="-20.00", fee="0.11")))

        assert [(issue.row, issue.code) for issue in out.validation_issues] == [(3, "qtyPositive")], out.validation_issues
        assert [tx.type.value for tx in out.transactions] == ["BUY", "FEE", "FEE"]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=[], free=[("FEE", DAY, "-0.11", "EUR", None)], exhaustive=False)

    @pytest.mark.parametrize(
        ("row", "operation"),
        [
            pytest.param(_row("staking", "ETH", "0.5", fee="1.00", status="Distributed"), ("REWARD", "0.5", None, None), id="staking-reward"),
            pytest.param(_row("staking", "ADA", "-0.1", fee="1.00"), ("ADJUSTMENT", "-0.1", None, None), id="staking-taken-back"),
            pytest.param(_row("deposit", "BTC", "0.2", fee="1.00"), ("ADJUSTMENT", "0.2", None, None), id="crypto-deposit"),
        ],
    )
    def test_the_fee_of_a_row_without_a_parent_operation_stays_free(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, Optional[str], Optional[str]]):
        """Guard: a REWARD or an ADJUSTMENT is no parent."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [operation, ("FEE", "0", "-1.00", "EUR")])
        assert_expected_charge_links(out, PLUGIN_CODE, linked=[], free=[("FEE", DAY, "-1.00", "EUR", None)])

    def test_a_crypto_fee_stays_an_adjustment_and_changes_no_amount(self, tmp_path: Path):
        """Guard: a fee paid in crypto is units taken out, not cash: the trade keeps its amount and nothing is linked."""
        out = _parse(_file(tmp_path, _row("buy", "ETH", "0.005", paid="-10.00", fee="0.001", fee_currency="BTC")))

        _assert_rows(out, [("BUY", "0.005", "-10.00", "EUR"), ("ADJUSTMENT", "-0.001", None, None)])
        assert [tx.parent_ref for tx in out.transactions] == [None, None]


class TestWrongSign:
    @pytest.mark.parametrize(("row", "tx_type"), WRONG_SIGN_CASES)
    def test_a_sign_nothing_explains_leaves_the_row_out(self, tmp_path: Path, row: Dict[str, str], tx_type: str):
        """RED before the change: the row was imported with its sign forced. Its fee, if any, goes with it."""
        out = _parse(_file(tmp_path, row))

        assert out.transactions == [], _shape(out)
        assert out.extracted_assets == {}
        assert_left_out(out, {2: f"{tx_type} with an unexpected sign"})

    def test_the_other_rows_are_imported(self, tmp_path: Path):
        """RED before the change. The good buy is imported; the wrong sale has no asset of its own."""
        out = _parse(_file(tmp_path, _row("buy", "ETH", "0.005", paid="-10.00"), _row("sell", "BTC", "-0.5", paid="-0.50")))

        _assert_rows(out, [("BUY", "0.005", "-10.00", "EUR")])
        assert [info.extracted_symbol for info in out.extracted_assets.values()] == ["ETH"]
        assert_left_out(out, {3: "SELL with an unexpected sign"})


class TestRowsLeftOut:
    @pytest.mark.parametrize(("row", "code", "reason"), SKIP_CASES)
    def test_a_row_left_out_is_in_its_shared_notice(self, tmp_path: Path, row: Dict[str, str], code: str, reason: str):
        """RED before the change: one shared notice lists the row, its reason in the last column; no string warning."""
        out = _parse(_file(tmp_path, row))

        assert out.transactions == []
        assert_left_out(out, {2: reason}, code)
        assert [notice.message for notice in out.warnings if notice.code == "generic"] == []

    def test_a_row_of_empty_cells_gives_no_notice(self, tmp_path: Path):
        """Guard: it says nothing, so there is nothing to list."""
        out = _parse(_file(tmp_path, _row("deposit", "EUR", "10"), {}))

        _assert_rows(out, [("DEPOSIT", "0", "10", "EUR")])
        assert out.warnings == []

    def test_a_row_of_commas_longer_than_the_header_gives_no_notice(self, tmp_path: Path):
        """Guard: the reader keeps the cells past the header apart, in a list; empty ones say nothing either."""
        path = _file(tmp_path, _row("deposit", "EUR", "10"))
        path.write_text(path.read_text(encoding="utf-8") + "," * (len(HEADER) + 1) + "\n", encoding="utf-8")

        assert _parse(path).warnings == []

    def test_an_empty_file_has_the_coded_notice(self, tmp_path: Path):
        """RED before the change: a plain string."""
        out = _parse(_file(tmp_path))

        assert [(notice.code, notice.message) for notice in out.warnings] == [("no_valid_transactions", "No valid transactions found in file")]


# =============================================================================
# THE SAMPLE
# =============================================================================

#: The 12 buys and sells of the sample: Transaction ID → (type, day, coin, own cash, fee). The own cash is «Received / Paid
#: Amount» + «Fee amount», every decimal place kept; on every row it is also «Amount» × «Quote Price».
SAMPLE_TRADES: Dict[str, Tuple[str, str, str, str, str]] = {
    "953ddfc4-3127-4210-9654-4edb61dcc851": ("BUY", "2023-11-30", "ETH", "-9.97399004", "-0.02600996"),
    "1fda028d-726f-4d48-ad18-e814c2dc9d9a": ("BUY", "2023-11-30", "ETH", "-4.82211468", "-0.00788532"),
    "9844e9b6-d22f-4175-b821-56e152dcee9a": ("BUY", "2023-11-30", "ETH", "-5.16291327", "-0.01708673"),
    "c302fd2c-ad10-444a-8d2c-0972d447f350": ("BUY", "2023-11-30", "BTC", "-18.9923734", "-0.0376266"),
    "d905ab8b-b5fb-4ba1-b571-d4a8fa1dc06f": ("BUY", "2023-11-30", "BTC", "-5.94640416", "-0.01359584"),
    "4578d26a-eab0-48b5-bd09-32a2a004f31a": ("BUY", "2023-05-19", "BTC", "-24.937506", "-0.062494"),
    "cb9eef6f-178f-4593-8b84-1c106bc281ac": ("BUY", "2023-02-20", "BTC", "-12.41880211", "-0.03119789"),
    "59dcec17-45e5-4acc-95ea-ed39cc1b7280": ("SELL", "2023-02-20", "ETH", "12.482880975", "-0.032880975"),
    "3a1270d4-c086-4796-a36e-4c616268f741": ("BUY", "2023-02-20", "ETH", "-12.468815757", "-0.031184243"),
    "d9f54a35-baff-4056-8d89-9718c98792ce": ("BUY", "2023-02-20", "BTC", "-12.46881366", "-0.03118634"),
    "1aadd126-2b25-4257-87f9-57ceafaed70b": ("SELL", "2023-01-30", "XLM", "24.69376806", "-0.06376806"),
    "810752da-c633-41ae-9c61-9fb13ed6e742": ("BUY", "2023-01-09", "USDT", "-29.9251869444", "-0.0748130556"),
}


def _sample_amounts(out: BRIMParseOutput, types: Sequence[str]) -> Dict[str, Decimal]:
    """Transaction ID → cash of the sample's row of one of ``types`` (the description carries the ID)."""
    found: Dict[str, Decimal] = {}
    for tx_id in SAMPLE_TRADES:
        matches = [tx for tx in out.transactions if tx.type.value in types and f"({tx_id})" in (tx.description or "")]
        assert len(matches) == 1, f"{tx_id}: {len(matches)} {types} row(s)"
        found[tx_id] = matches[0].cash.amount
    return found


class TestSample:
    def test_each_trade_keeps_its_own_cash_without_the_fee(self):
        """RED before the change: the 12 trades' amounts, without the fee the FEE row carries."""
        out = _parse(SAMPLE)

        assert out.validation_issues == [], out.validation_issues
        assert _sample_amounts(out, ("BUY", "SELL")) == {tx_id: Decimal(own) for tx_id, (_, _, _, own, _) in SAMPLE_TRADES.items()}

    def test_each_fee_is_the_figure_of_the_file(self):
        """Guard: the FEE rows are read as written, up to 10 decimals, one per trade and no other."""
        out = _parse(SAMPLE)

        assert _sample_amounts(out, ("FEE",)) == {tx_id: Decimal(fee) for tx_id, (_, _, _, _, fee) in SAMPLE_TRADES.items()}
        assert [tx.type.value for tx in out.transactions].count("FEE") == len(SAMPLE_TRADES)

    def test_each_fee_names_its_trade(self):
        """RED before the change."""
        out = _parse(SAMPLE)

        linked = [(("FEE", day, fee, "EUR", coin), (kind, day, own, "EUR", coin)) for kind, day, coin, own, fee in SAMPLE_TRADES.values()]
        assert_expected_charge_links(out, f"{PLUGIN_CODE} [{SAMPLE.name}]", linked=linked, free=[])
        assert_charge_link_structure(out, f"{PLUGIN_CODE} [{SAMPLE.name}]")

    def test_the_cash_movements_and_the_crypto_rows_are_unchanged(self):
        """Guard: the fiat deposits and withdrawal keep their «Amount»; no ADJUSTMENT carries cash."""
        out = _parse(SAMPLE)

        cash = sorted(tx.cash.amount for tx in out.transactions if tx.type.value in ("DEPOSIT", "WITHDRAWAL"))
        assert cash == [Decimal(value) for value in ("-24.63", "10", "10", "25", "25", "25", "30")]
        adjustments = [tx for tx in out.transactions if tx.type.value == "ADJUSTMENT"]
        assert adjustments and all(tx.cash is None and tx.parent_ref is None for tx in adjustments)
