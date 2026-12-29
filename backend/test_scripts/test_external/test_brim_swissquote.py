"""
Test Suite: the Swissquote plugin — ``broker_swissquote`` 1.5.0: the costs are a linked FEE, debit interest is a FEE

Swissquote's «Net Amount» is the cash that moved, «Costs» already inside it. The plugin gives the costs their own FEE row
and no longer writes them in the operation's description. The rest of Swissquote is in ``test_brim_row_skips.py`` and
``test_brim_economic_rows.py`` (forex pairs).

What is pinned:

- on a BUY, SELL, DEPOSIT (``Credit``) or WITHDRAWAL (``Debit``) with costs that are not zero: the operation's own cash is
  the Net Amount without them, every decimal place kept (a figure of more than 15 significant digits is rounded at the 15th,
  ROUND_HALF_EVEN, DF-8), and a FEE of ``-|costs|`` in the row's currency,
  read as is, names it and takes its asset. The accrued interest stays in the operation;
- when that would change sign or give zero the operation keeps the Net Amount, and the FEE is emitted and linked all the
  same;
- the description loses «costs CCY X» whenever the FEE is emitted, and keeps «accrued interest CCY Y»;
- interest the file charges («Interests» with a negative Net Amount) is a FEE of that amount, not an INTEREST;
- a sale or a deposit whose costs exceed it has a negative Net Amount: the operation is still the Net Amount plus the
  costs, so the two rows sum to the file's figure;
- a Net Amount whose sign is not its type's, and that the costs cannot explain, is never turned round (question 8, the
  developer, 15/12/2026): a sale, a dividend or a deposit of money out, a buy or a fee of money in (a refund too). The row
  is left out under ``rows_not_recognized`` («<TYPE> with an unexpected sign»), with no asset of its own;
- DIVIDEND, INTEREST received, FEE and TAX rows stay as they were, with no new row, their description still naming the costs; the
  forex pairs are unchanged; a row left out leaves no FEE behind;
- a forex leg that ends too early takes its partner out with it (the other short rows: ``test_brim_broken_rows.py``).

RED before the code change: the version, the ``split-*`` and ``keep-*`` amounts and links (no FEE row exists yet), their
descriptions, the sample's twelve rows with costs. Guards, green before and after: the rows that stay as they were.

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

PLUGIN_CODE = "broker_swissquote"
PLUGIN_VERSION = "1.5.0"
SAMPLE = SampleDir() / "swissquote-export.csv"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
DAY = "2025-04-01"
ISIN = "XS0000000001"
NAME = "ACME CORP"

HEADER = ["Date", "Order #", "Transaction", "Symbol", "Name", "ISIN", "Quantity", "Unit price", "Costs", "Accrued Interest", "Net Amount", "Balance", "Currency"]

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


def _row(transaction: str, net: str, costs: str, *, security: bool = True, quantity: str = "1.0", accrued: str = "0.00", currency: str = "CHF", order: str = "00000000") -> Dict[str, str]:
    """A Swissquote row; ``security`` fills the symbol, the name and the ISIN."""
    return {
        "Date": "01-04-2025 10:00:00",
        "Order #": order,
        "Transaction": transaction,
        "Symbol": "ACME" if security else "",
        "Name": NAME if security else "",
        "ISIN": ISIN if security else "",
        "Quantity": quantity,
        "Costs": costs,
        "Accrued Interest": accrued,
        "Net Amount": net,
        "Balance": "1000.00",
        "Currency": currency,
    }


def _file(folder: Path, *rows: Dict[str, str]) -> Path:
    path = folder / "swissquote.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADER, delimiter=";")
        writer.writeheader()
        writer.writerows({column: row.get(column, "") for column in HEADER} for row in rows)
    return path


def _shape(out: BRIMParseOutput) -> List[Shape]:
    return [(tx.type.value, tx.quantity, tx.cash.amount if tx.cash else None, tx.cash.code if tx.cash else None) for tx in out.transactions]


def _expected(*rows: Tuple[str, str, str, str]) -> List[Shape]:
    return [(kind, Decimal(quantity), Decimal(amount), currency) for kind, quantity, amount, currency in rows]


def _assert_rows(out: BRIMParseOutput, expected: Sequence[Tuple[str, str, str, str]]) -> None:
    assert out.validation_issues == [], f"no row may be refused: {out.validation_issues}"
    assert _shape(out) == _expected(*expected)


# =============================================================================
# THE CASES — the row, its operation as (type, quantity, own cash), its asset, the costs' FEE, the description left
# =============================================================================


def _case(case_id: str, transaction: str, net: str, costs: str, tx_type: str, quantity: str, own: str, fee: str, *, accrued: str = "0.00"):
    security = tx_type in ("BUY", "SELL")
    row = _row(transaction, net, costs, security=security, quantity=quantity.lstrip("-") if security else "1.0", accrued=accrued)
    description = "; ".join([transaction, *([NAME] if security else []), *([f"accrued interest CHF {accrued}"] if accrued != "0.00" else [])])
    return pytest.param(row, (tx_type, quantity, own, "CHF"), ISIN if security else None, fee, description, id=case_id)


SPLIT_CASES = [
    _case("split-buy", "Buy", "-1005.00", "5.00", "BUY", "10", "-1000.00", "-5.00"),
    _case("split-sell", "Sell", "995.00", "5.00", "SELL", "-10", "1000.00", "-5.00"),
    _case("split-deposit", "Credit", "975.00", "25.00", "DEPOSIT", "0", "1000.00", "-25.00"),
    _case("split-withdrawal", "Debit", "-1025.00", "25.00", "WITHDRAWAL", "0", "-1000.00", "-25.00"),
    _case("split-buy-with-accrued-interest", "Buy", "-1006.50", "5.00", "BUY", "10", "-1001.50", "-5.00", accrued="1.50"),
    # The costs written negative: their magnitude counts.
    _case("split-costs-written-negative", "Buy", "-1005.00", "-5.00", "BUY", "10", "-1000.00", "-5.00"),
    # -9.999999999999985 has 16 significant digits: the 15th is 8, even, so it stays (half-up would give -9.99999999999999).
    _case("split-tie-stays-even", "Buy", "-10.00", "0.000000000000015", "BUY", "1", "-9.99999999999998", "-0.000000000000015"),
    # -9.999999999999975 has 16 significant digits: the 15th is 7, odd, so it goes to the even one (truncation would give -9.99999999999997).
    _case("split-tie-rounds-to-even", "Buy", "-10.00", "0.000000000000025", "BUY", "1", "-9.99999999999998", "-0.000000000000025"),
    # DF-8: -1 + 0.9999999 = -0.0000001 is no longer rounded to zero at 6 decimals, so the tiny own cash is kept and split.
    _case("split-tiny-own-cash-is-kept", "Buy", "-1.00", "0.9999999", "BUY", "1", "-0.0000001", "-0.9999999"),
    # The costs took more than came in: -5 = 10 - 15, -2 = 3 - 5. RED: the sign is forced before the costs come out.
    _case("split-sale-below-its-costs", "Sell", "-5.00", "15.00", "SELL", "-2", "10.00", "-15.00"),
    _case("split-deposit-below-its-costs", "Credit", "-2.00", "5.00", "DEPOSIT", "0", "3.00", "-5.00"),
]

#: A Net Amount whose sign is not its type's, and that the costs cannot explain: left out, never turned round (question 8,
#: 15/12/2026). RED before the change: each was imported with its sign forced. The row and its type.
WRONG_SIGN_CASES = [
    pytest.param(_row("Buy", "1005.00", "5.00", quantity="10"), "BUY", id="buy-of-money-in"),
    pytest.param(_row("Sell", "-5.00", "0.00", quantity="2"), "SELL", id="sale-of-money-out"),
    pytest.param(_row("Sell", "-15.00", "15.00", quantity="2"), "SELL", id="sale-loss-equal-to-costs"),
    pytest.param(_row("Dividend", "-8.00", "0.00"), "DIVIDEND", id="dividend-of-money-out"),
    pytest.param(_row("Dividend", "-8.00", "10.00"), "DIVIDEND", id="dividend-costs-never-explain"),
    pytest.param(_row("Credit", "-100.00", "", security=False), "DEPOSIT", id="deposit-of-money-out"),
    pytest.param(_row("Debit", "100.00", "", security=False), "WITHDRAWAL", id="withdrawal-of-money-in"),
    pytest.param(_row("Custody Fees", "53.85", "", security=False), "FEE", id="fee-given-back"),
    pytest.param(_row("Withholding Tax", "2.00", "", security=False), "TAX", id="tax-given-back"),
]
#: Taking the costs out would give zero or change sign: the operation keeps the Net Amount, the FEE names it all the same.
SIGN_GUARD_CASES = [
    _case("keep-costs-equal-cash", "Buy", "-5.00", "5.00", "BUY", "1", "-5.00", "-5.00"),
    _case("keep-costs-above-cash", "Buy", "-5.00", "7.00", "BUY", "1", "-5.00", "-7.00"),
    _case("keep-withdrawal-of-the-costs-alone", "Debit", "-2.00", "2.00", "WITHDRAWAL", "0", "-2.00", "-2.00"),
]

#: Rows that stay as they were, with no new row: the row, its one output row and its description.
UNCHANGED_CASES = [
    pytest.param(_row("Dividend", "10.00", "1.00"), ("DIVIDEND", "0", "10.00", "CHF"), f"Dividend; {NAME}; costs CHF 1.00", id="dividend"),
    pytest.param(_row("Interests", "1.00", "0.25", security=False), ("INTEREST", "0", "1.00", "CHF"), "Interests; costs CHF 0.25", id="interest"),
    pytest.param(_row("Custody Fees", "-53.85", "3.85", security=False), ("FEE", "0", "-53.85", "CHF"), "Custody Fees; costs CHF 3.85", id="fee"),
    pytest.param(_row("Withholding Tax", "-2.00", "0.50", security=False), ("TAX", "0", "-2.00", "CHF"), "Withholding Tax; costs CHF 0.50", id="tax"),
    pytest.param(_row("Buy", "-1005.00", "0.00", quantity="10"), ("BUY", "10", "-1005.00", "CHF"), f"Buy; {NAME}", id="buy-with-zero-costs"),
    pytest.param(_row("Debit", "-100.00", "", security=False), ("WITHDRAWAL", "0", "-100.00", "CHF"), "Debit", id="debit-with-no-costs"),
]


class TestIdentity:
    def test_the_version_is_bumped(self):
        """RED before the change: the same file gives other amounts and links."""
        assert _plugin().plugin_version == PLUGIN_VERSION


class TestOwnCash:
    @pytest.mark.parametrize(("row", "operation", "isin", "fee", "description"), [*SPLIT_CASES, *SIGN_GUARD_CASES])
    def test_the_operation_and_its_costs(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str], isin: Optional[str], fee: str, description: str):
        """RED before the change."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [operation, ("FEE", "0", fee, "CHF")])

    @pytest.mark.parametrize(("row", "operation", "isin", "fee", "description"), [*SPLIT_CASES, *SIGN_GUARD_CASES])
    def test_the_description_no_longer_names_the_costs(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str], isin: Optional[str], fee: str, description: str):
        """RED before the change: the costs are a row of their own; the name and the accrued interest stay."""
        out = _parse(_file(tmp_path, row))

        (found,) = [tx.description for tx in out.transactions if tx.type.value == operation[0]]
        assert found == description

    @pytest.mark.parametrize(("row", "operation", "description"), UNCHANGED_CASES)
    def test_a_row_that_is_not_split_stays_as_it_was(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str], description: str):
        """Guard: one row, the Net Amount's, its description unchanged."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [operation])
        assert out.transactions[0].description == description

    def test_a_forex_pair_gets_no_fee(self, tmp_path: Path):
        """Guard: two linked conversion legs, as before."""
        out = _parse(_file(tmp_path, _row("Forex credit", "150.00", "0.00", security=False, currency="EUR", order="900000001"), _row("Forex debit", "-160.00", "0.00", security=False, currency="USD", order="900000001")))

        _assert_rows(out, [("FX_CONVERSION", "0", "150.00", "EUR"), ("FX_CONVERSION", "0", "-160.00", "USD")])

    def test_a_forex_leg_with_costs_is_still_left_out(self, tmp_path: Path):
        """Guard: no leg is imported and no FEE is made of its costs."""
        out = _parse(_file(tmp_path, _row("Forex credit", "150.00", "1.00", security=False, currency="EUR", order="900000002"), _row("Forex debit", "-160.00", "0.00", security=False, currency="USD", order="900000002")))

        assert out.transactions == []

    def test_a_row_left_out_leaves_no_fee_behind(self, tmp_path: Path):
        """Guard: a buy of quantity 0 is left out, costs and all."""
        out = _parse(_file(tmp_path, _row("Buy", "-20.00", "0.11", quantity="0")))

        assert out.transactions == []


class TestShortForexLeg:
    @pytest.mark.parametrize("cells", range(HEADER.index("Transaction") + 1, len(HEADER)))
    @pytest.mark.parametrize("cut", ["credit", "debit"])
    def test_a_leg_that_ends_too_early_takes_its_partner_out_with_it(self, tmp_path: Path, cut: str, cells: int):
        """RED before the change: the file was refused. Whole, the two legs are a pair (``test_a_forex_pair_gets_no_fee``)."""
        legs = {
            "credit": _row("Forex credit", "150.00", "0.00", security=False, currency="EUR", order="900000003"),
            "debit": _row("Forex debit", "-160.00", "0.00", security=False, currency="USD", order="900000003"),
        }
        path = _file(tmp_path, legs["credit"], legs["debit"], _row("Buy", "-100.00", "0.00"))
        lines = path.read_text(encoding="utf-8").splitlines()
        line = 2 if cut == "credit" else 3
        lines[line - 1] = ";".join(lines[line - 1].split(";")[:cells])
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        out = _parse(path)

        _assert_rows(out, [("BUY", "1", "-100.00", "CHF")])
        assert_left_out(out, {2: "forex leg not imported: 'Forex credit'", 3: "forex leg not imported: 'Forex debit'"})
        assert [notice.code for notice in out.warnings] == ["rows_not_recognized"]


class TestLinkedFees:
    @pytest.mark.parametrize(("row", "operation", "isin", "fee", "description"), [*SPLIT_CASES, *SIGN_GUARD_CASES])
    def test_the_fee_names_the_operation_of_its_row(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str], isin: Optional[str], fee: str, description: str):
        """RED before the change."""
        kind, _, own, currency = operation

        out = _parse(_file(tmp_path, row))

        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(("FEE", DAY, fee, "CHF", isin), (kind, DAY, own, currency, isin))], free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_two_trades_of_one_day_and_security_each_keep_their_own_costs(self, tmp_path: Path):
        """RED before the change: each FEE names the trade of its own row, not the other one."""
        out = _parse(_file(tmp_path, _row("Buy", "-101.00", "1.00"), _row("Buy", "-202.00", "2.00", quantity="2.0")))

        linked: List[Tuple[RowKey, RowKey]] = [
            (("FEE", DAY, "-1.00", "CHF", ISIN), ("BUY", DAY, "-100.00", "CHF", ISIN)),
            (("FEE", DAY, "-2.00", "CHF", ISIN), ("BUY", DAY, "-200.00", "CHF", ISIN)),
        ]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=linked, free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)


class TestWrongSign:
    @pytest.mark.parametrize(("row", "tx_type"), WRONG_SIGN_CASES)
    def test_a_sign_nothing_explains_leaves_the_row_out(self, tmp_path: Path, row: Dict[str, str], tx_type: str):
        """RED before the change: the row was imported with its sign forced."""
        out = _parse(_file(tmp_path, row))

        assert out.transactions == [], _shape(out)
        assert out.extracted_assets == {}
        assert_left_out(out, {2: f"{tx_type} with an unexpected sign"})

    def test_the_other_rows_are_imported(self, tmp_path: Path):
        """RED before the change. The good buy is imported; the wrong dividend leaves no FEE behind."""
        out = _parse(_file(tmp_path, _row("Buy", "-100.00", "0.00"), _row("Dividend", "-8.00", "1.00")))

        _assert_rows(out, [("BUY", "1", "-100.00", "CHF")])
        assert_left_out(out, {3: "DIVIDEND with an unexpected sign"})


class TestInterestCharged:
    def test_interest_charged_is_a_fee_not_an_income(self, tmp_path: Path):
        """RED before the change: it is imported as an INTEREST of +0.01."""
        out = _parse(_file(tmp_path, _row("Interests", "-0.01", "0.00", security=False)))

        _assert_rows(out, [("FEE", "0", "-0.01", "CHF")])
        assert_expected_charge_links(out, PLUGIN_CODE, linked=[], free=[("FEE", DAY, "-0.01", "CHF", None)])


class TestSamples:
    #: The twelve rows of the sample that are split: (day, type, security, currency, FEE, own cash).
    PAID = [
        ("2022-08-24", "WITHDRAWAL", None, "CHF", "-2.00", "-2000.00"),
        ("2022-08-10", "BUY", "US8863645383", "USD", "-5.96", "-3970.00"),
        ("2022-08-09", "BUY", "IE00BM67HQ30", "CHF", "-44.35", "-20003.20"),
        ("2022-08-09", "BUY", "IE000EBFYWX3", "CHF", "-5.70", "-3477.00"),
        ("2022-08-09", "BUY", "IE000EBFYWX3", "CHF", "-46.10", "-8344.80"),
        ("2022-08-09", "BUY", "IE00BJ5JP105", "USD", "-43.64", "-19526.10"),
        ("2022-08-09", "SELL", "IE00B3VVMM84", "USD", "-180.91", "30042.47"),
        ("2022-08-09", "SELL", "IE00B3RBWM25", "USD", "-318.45", "85066.24"),
        ("2022-07-06", "WITHDRAWAL", None, "CHF", "-2.00", "-4000.00"),
        ("2022-06-16", "SELL", "IE00B945VV12", "USD", "-115.28", "22950.33"),
        ("2022-05-10", "SELL", "IE00BCBJG560", "USD", "-157.39", "31591.36"),
        ("2022-05-10", "SELL", "IE00BCBJG560", "USD", "-26.62", "516.54"),
    ]

    def test_the_rows_of_the_sample_with_costs_are_split(self):
        """The custody fee of the sample keeps its amount and stays free; so does its debit interest, a FEE (RED before
        that change)."""
        out = _parse(SAMPLE)

        linked: List[Tuple[RowKey, RowKey]] = [(("FEE", day, fee, currency, isin), (kind, day, own, currency, isin)) for day, kind, isin, currency, fee, own in self.PAID]
        free: List[RowKey] = [("FEE", "2022-06-30", "-53.85", "CHF", None), ("FEE", "2022-01-01", "-0.01", "CHF", None)]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=linked, free=free)
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_the_sample_holds_no_interest_income(self):
        """RED before the change: the sample's one «Interests» row is money charged."""
        out = _parse(SAMPLE)

        assert [(tx.date.isoformat(), tx.cash.amount) for tx in out.transactions if tx.type.value == "INTEREST"] == []
