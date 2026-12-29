"""
Test Suite: the Coinbase plugin — ``broker_coinbase`` 1.2.0: a trade's fee counted once, and linked to its operation

Coinbase's «Total (inclusive of fees and/or spread)» already includes the fee, and the plugin books «Fees and/or Spread»
as a FEE row of its own. The rest of Coinbase (rewards in kind) is pinned in ``test_brim_rewards.py``.

What is pinned:

- the operation's own cash of a buy or sell is the Total (money out negative) plus the fee: operation + FEE =
  the Total. The result keeps every decimal place it has (a figure of more than 15
  significant digits is rounded at the 15th, ROUND_HALF_EVEN, DF-8); the FEE stays as read;
- the row stays as it was when the result would change sign or be zero, and when there is no fee above zero;
- the FEE names the operation of its own row, also when the row stays as it was; the fee of a REWARD (no cash, no
  parent type) or of a refused row stays free. The plugin produces no DIVIDEND, INTEREST, DEPOSIT or WITHDRAWAL, so BUY
  and SELL are the parents to test;
- a row that ends too early stays quiet when it is a Send, a Receive or a row with an empty type (the others:
  ``test_brim_broken_rows.py``).

RED before the code change: the version, the ``split-*`` amounts, the ``split-*`` and ``keep-*`` links, the samples'
buy and sale. Guards, green before and after: the ``keep-*`` amounts, a reward and its free fee, the rows without a
fee.

Every input is a sample of ``sample_reports/`` or a file written in ``tmp_path`` (invented values). No server, no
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
from backend.test_scripts.brim_samples import SampleDir

PLUGIN_CODE = "broker_coinbase"
PLUGIN_VERSION = "1.3.0"
SAMPLE = SampleDir() / "coinbase-export.csv"
SELL_SAMPLE = SampleDir() / "coinbase-export-sell.csv"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
DAY = "2025-04-01"
CONVERT_REASON = "convert between assets not imported"

HEADER = ["ID", "Timestamp", "Transaction Type", "Asset", "Quantity Transacted", "Price Currency", "Price at Transaction", "Subtotal", "Total (inclusive of fees and/or spread)", "Fees and/or Spread", "Notes"]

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


def _row(kind: str, quantity: str, total: str, fee: str, *, asset: str = "BTC", subtotal: str = "") -> Dict[str, str]:
    """A Coinbase row in EUR, its money cells written with the symbol as the export does."""
    return {
        "ID": "synthetic",
        "Timestamp": f"{DAY} 10:00:00 UTC",
        "Transaction Type": kind,
        "Asset": asset,
        "Quantity Transacted": quantity,
        "Price Currency": "EUR",
        "Price at Transaction": "€1.00",
        "Subtotal": f"€{subtotal}" if subtotal else "",
        "Total (inclusive of fees and/or spread)": f"€{total}",
        "Fees and/or Spread": fee,
    }


def _file(folder: Path, *rows: Dict[str, str]) -> Path:
    path = folder / "coinbase.csv"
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
# THE CASES — (row type, total, fee) → (operation type, quantity, own cash)
# =============================================================================

SPLIT_CASES = [
    pytest.param("Buy", "70.00", "2.99", "BUY", "0.5", "-67.01", id="split-buy"),
    pytest.param("Sell", "995.00", "5.00", "SELL", "-0.5", "1000.00", id="split-sell"),
    # -9.999999999999985 has 16 significant digits: the 15th is 8, even, so it stays (half-up would give -9.99999999999999).
    pytest.param("Buy", "10.00", "0.000000000000015", "BUY", "0.5", "-9.99999999999998", id="split-tie-stays-even"),
    # -9.999999999999975 has 16 significant digits: the 15th is 7, odd, so it goes to the even one (truncation would give -9.99999999999997).
    pytest.param("Buy", "10.00", "0.000000000000025", "BUY", "0.5", "-9.99999999999998", id="split-tie-rounds-to-even"),
    # DF-8: -1 + 0.9999999 = -0.0000001 is no longer rounded to zero at 6 decimals, so the tiny own cash is kept and split.
    pytest.param("Buy", "1.00", "0.9999999", "BUY", "0.5", "-0.0000001", id="split-tiny-own-cash-is-kept"),
]
SIGN_GUARD_CASES = [
    pytest.param("Buy", "1.00", "1.00", "BUY", "0.5", "-1.00", id="keep-fee-equals-cash"),
    pytest.param("Buy", "1.00", "1.50", "BUY", "0.5", "-1.00", id="keep-fee-above-cash"),
]


class TestIdentity:
    def test_the_version_is_bumped(self):
        """RED before the change: the same file gives other amounts and links."""
        assert _plugin().plugin_version == PLUGIN_VERSION


class TestOwnCash:
    @pytest.mark.parametrize(("kind", "total", "fee", "tx_type", "quantity", "own"), [*SPLIT_CASES, *SIGN_GUARD_CASES])
    def test_the_operation_and_its_fee(self, tmp_path: Path, kind: str, total: str, fee: str, tx_type: str, quantity: str, own: str):
        """RED for ``split-*``; guard for ``keep-*``. The FEE is the file's figure."""
        out = _parse(_file(tmp_path, _row(kind, "0.5", total, f"€{fee}")))

        _assert_rows(out, [(tx_type, quantity, own, "EUR"), ("FEE", "0", f"-{fee}", "EUR")])

    @pytest.mark.parametrize("fee", ["€0.00", "", "-€1.00"], ids=["zero", "empty", "negative"])
    def test_a_row_without_a_fee_above_zero_keeps_the_total(self, tmp_path: Path, fee: str):
        """Guard: no FEE, and the trade is the Total."""
        out = _parse(_file(tmp_path, _row("Buy", "0.5", "70.00", fee)))

        _assert_rows(out, [("BUY", "0.5", "-70.00", "EUR")])


class TestConvert:
    def test_a_convert_is_left_out_and_its_coin_is_not_extracted(self, tmp_path: Path):
        """L13: the Buy imports; the Convert (XRP received, no cash) does not, and a coin seen only in it is no extracted asset."""
        out = _parse(_file(tmp_path, _row("Buy", "0.5", "70.00", ""), _row("Convert", "300", "0.00", "", asset="XRP")))

        _assert_rows(out, [("BUY", "0.5", "-70.00", "EUR")])
        assert sorted(info.extracted_symbol for info in out.extracted_assets.values()) == ["BTC"]
        notice = next(n for n in out.warnings if getattr(n, "code", None) == "rows_not_recognized")
        assert notice.context["count"] == 1 and notice.evidence[0].row_numbers == [3]
        assert notice.evidence[0].rows[0][-1] == CONVERT_REASON


class TestShortRows:
    """A row that ends too early is listed (``test_brim_broken_rows.py``), but for the rows that are quiet when they are whole."""

    @pytest.mark.parametrize("line", ["id,2025-04-01 10:00:00 UTC,Send", "id,2025-04-01 10:00:00 UTC,Receive,ETH,0.5", "id,2025-04-01 10:00:00 UTC,", "id,2025-04-01 10:00:00 UTC,,ETH"], ids=["send", "receive", "empty-type", "empty-type-and-a-coin"])
    def test_a_short_row_that_is_quiet_when_whole_says_nothing(self, tmp_path: Path, line: str):
        """Guard, green before and after."""
        path = _file(tmp_path, _row("Buy", "0.5", "70.00", ""), _row("Buy", "0.9", "20.00", ""))
        first, second, third = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join([first, second, line, third]) + "\n", encoding="utf-8")

        out = _parse(path)

        _assert_rows(out, [("BUY", "0.5", "-70.00", "EUR"), ("BUY", "0.9", "-20.00", "EUR")])
        assert out.warnings == []


class TestLinkedFees:
    @pytest.mark.parametrize(("kind", "total", "fee", "tx_type", "quantity", "own"), [*SPLIT_CASES, *SIGN_GUARD_CASES])
    def test_the_fee_names_the_operation_of_its_row(self, tmp_path: Path, kind: str, total: str, fee: str, tx_type: str, quantity: str, own: str):
        """RED before the change."""
        out = _parse(_file(tmp_path, _row(kind, "0.5", total, f"€{fee}")))

        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(("FEE", DAY, f"-{fee}", "EUR", "BTC"), (tx_type, DAY, own, "EUR", "BTC"))], free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_two_trades_of_one_day_and_coin_each_keep_their_own_fee(self, tmp_path: Path):
        """RED before the change: each FEE names the trade of its own row, not the other one."""
        out = _parse(_file(tmp_path, _row("Buy", "0.5", "10.00", "€0.10"), _row("Buy", "0.9", "20.00", "€0.20")))

        linked: List[Tuple[RowKey, RowKey]] = [
            (("FEE", DAY, "-0.10", "EUR", "BTC"), ("BUY", DAY, "-9.90", "EUR", "BTC")),
            (("FEE", DAY, "-0.20", "EUR", "BTC"), ("BUY", DAY, "-19.80", "EUR", "BTC")),
        ]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=linked, free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_the_fee_of_a_refused_trade_stays_free(self, tmp_path: Path):
        """Guard: a buy of quantity 0 is refused, so its fee has no operation; it never names the buy above it."""
        out = _parse(_file(tmp_path, _row("Buy", "0.5", "10.00", "€0.10"), _row("Buy", "0", "20.00", "€0.11")))

        assert [(issue.row, issue.code) for issue in out.validation_issues] == [(3, "qtyPositive")], out.validation_issues
        assert [tx.type.value for tx in out.transactions] == ["BUY", "FEE", "FEE"]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=[], free=[("FEE", DAY, "-0.11", "EUR", "BTC")], exhaustive=False)

    def test_a_reward_keeps_its_value_and_its_fee_is_linked_to_it(self, tmp_path: Path):
        """IP-7a (RED before): a REWARD moves no cash, so nothing comes out of it; it is a parent, so the fee of its row
        names it and carries its asset."""
        out = _parse(_file(tmp_path, _row("Staking Income", "0.5", "10.25", "€0.25", asset="ETH", subtotal="10.00")))

        _assert_rows(out, [("REWARD", "0.5", None, None), ("FEE", "0", "-0.25", "EUR")])
        reward, fee = out.transactions
        assert reward.cost_basis_override.amount == Decimal("20"), "Subtotal ÷ quantity, untouched by the fee"
        assert reward.ref is not None and fee.parent_ref == reward.ref, (fee.parent_ref, reward.ref)
        assert fee.asset_id == reward.asset_id
        assert_charge_link_structure(out, PLUGIN_CODE)


class TestSamples:
    def test_the_buy_of_the_sample_is_its_total_without_the_fee(self):
        """RED before the change: 70.00 paid, 2.99 of fee, so the buy is 67.01."""
        out = _parse(SAMPLE)

        buys = {(tx.date.isoformat(), tx.cash.amount) for tx in out.transactions if tx.type.value == "BUY" and tx.date.year == 2022}
        assert buys == {("2022-03-25", Decimal("-67.01"))}

    def test_the_converts_of_the_sample_are_left_out_with_their_reason(self):
        """L13: the sample's two Convert rows are no transaction; each is a row of the ``rows_not_recognized`` notice."""
        out = _parse(SAMPLE)

        assert not [tx for tx in out.transactions if (tx.description or "").startswith("convert")]
        notice = next(n for n in out.warnings if getattr(n, "code", None) == "rows_not_recognized")
        evidence = notice.evidence[0]
        assert len(evidence.rows) == 2 and notice.context["count"] == 2
        assert [row[-1] for row in evidence.rows] == [CONVERT_REASON, CONVERT_REASON]

    def test_the_fee_of_the_buy_names_it(self):
        """RED before the change."""
        out = _parse(SAMPLE)

        assert_expected_charge_links(out, f"{PLUGIN_CODE} [{SAMPLE.name}]", linked=[(("FEE", "2022-03-25", "-2.99", "EUR", "BTC"), ("BUY", "2022-03-25", "-67.01", "EUR", "BTC"))], free=[])
        assert_charge_link_structure(out, f"{PLUGIN_CODE} [{SAMPLE.name}]")

    def test_the_sale_of_the_sample_is_gross_and_its_fee_names_it(self):
        """RED before the change: 995 received after a fee of 5, so the sale is 1000."""
        out = _parse(SELL_SAMPLE)

        _assert_rows(out, [("SELL", "-0.01", "1000.00", "EUR"), ("FEE", "0", "-5.00", "EUR")])
        assert_expected_charge_links(out, f"{PLUGIN_CODE} [{SELL_SAMPLE.name}]", linked=[(("FEE", "2025-02-01", "-5.00", "EUR", "BTC"), ("SELL", "2025-02-01", "1000.00", "EUR", "BTC"))], free=[])
        assert_charge_link_structure(out, f"{PLUGIN_CODE} [{SELL_SAMPLE.name}]")
