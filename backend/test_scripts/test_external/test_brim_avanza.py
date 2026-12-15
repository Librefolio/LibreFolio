"""
Test Suite: the Avanza plugin — ``broker_avanza`` 1.3.0: the courtage is a linked FEE, debit interest is a FEE

Avanza's «Belopp» is the cash that moved, the courtage already inside it, and the «Courtage (SEK)» column says how much
of it that was. The plugin gives the courtage its own FEE row. The rest of Avanza is in ``test_brim_providers.py``.

What is pinned:

- on a BUY, SELL, DIVIDEND, INTEREST, DEPOSIT or WITHDRAWAL whose «Transaktionsvaluta» is SEK and whose courtage is not
  zero: the operation's own cash is the signed Belopp plus the courtage's magnitude, kept with every decimal place it has
  (a figure of more than 15 significant digits is rounded at the 15th, ROUND_HALF_EVEN, DF-8), and a FEE of ``-|courtage|`` SEK, read as is, names it and takes its asset;
- when that would change sign or give zero the operation keeps the Belopp, and the FEE is emitted and linked all the same;
- the row stays as it was, with no FEE: an empty or zero courtage, a row in another currency (the courtage is in SEK, it
  cannot be taken out), a FEE or a TAX row (no parent types);
- the FEE of a refused row never names another operation;
- interest the file charges (a «Ränta» with a negative Belopp) is a FEE of that amount, not an INTEREST; interest received
  stays an INTEREST;
- a sale whose courtage exceeds its proceeds has a negative Belopp: the sale is still the Belopp plus the courtage, so the
  two rows sum to the file's figure;
- a Belopp whose sign is not its type's, and that the courtage cannot explain, is never turned round (question 8, the
  developer, 15/12/2026): a sale or a dividend of money out, a buy or a fee of money in (a refund too), a sale whose loss
  is as large as its courtage or larger. The row is left out under ``rows_not_recognized`` («<TYPE> with an unexpected
  sign»), with no asset of its own; the other rows are imported.

RED before the code change: the version, the ``split-*`` and ``keep-*-cash`` amounts and links (no FEE row exists yet),
the sample's two buys. Guards, green before and after: the rows that stay as they were.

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

PLUGIN_CODE = "broker_avanza"
PLUGIN_VERSION = "1.4.0"
SAMPLE = SampleDir() / "avanza-export.csv"
# Not 1: every row must carry the broker parse was given.
BROKER_ID = 7
DAY = "2025-04-01"
ISIN = "SE0000000001"

HEADER = ["Datum", "Konto", "Typ av transaktion", "Värdepapper/beskrivning", "Antal", "Kurs", "Belopp", "Transaktionsvaluta", "Courtage (SEK)", "Valutakurs", "Instrumentvaluta", "ISIN", "Resultat"]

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


def _row(kind: str, amount: str, courtage: str, *, currency: str = "SEK", isin: str = ISIN, quantity: str = "") -> Dict[str, str]:
    """An Avanza row, its numbers written with the export's decimal comma."""
    return {"Datum": DAY, "Konto": "Synthetic", "Typ av transaktion": kind, "Värdepapper/beskrivning": "Synthetic movement", "Antal": quantity, "Belopp": amount, "Transaktionsvaluta": currency, "Courtage (SEK)": courtage, "ISIN": isin}


def _file(folder: Path, *rows: Dict[str, str]) -> Path:
    path = folder / "avanza.csv"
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
# THE CASES — the row, its operation as (type, quantity, own cash), its asset, the courtage's FEE
# =============================================================================


def _case(case_id: str, kind: str, amount: str, courtage: str, tx_type: str, quantity: str, own: str, fee: str, *, isin: str = ISIN):
    row = _row(kind, amount, courtage, isin=isin, quantity=quantity if tx_type in ("BUY", "SELL") else "")
    return pytest.param(row, (tx_type, quantity, own, "SEK"), isin or None, fee, id=case_id)


SPLIT_CASES = [
    _case("split-buy", "Köp", "-1800", "19", "BUY", "2", "-1781", "-19"),
    _case("split-buy-with-decimals", "Köp", "-7104,41", "21,45", "BUY", "2", "-7082.96", "-21.45"),
    _case("split-sell", "Sälj", "995", "5", "SELL", "-10", "1000", "-5"),
    _case("split-dividend", "Utdelning", "285,00", "3", "DIVIDEND", "0", "288", "-3"),
    _case("split-interest", "Ränta", "1,00", "0,25", "INTEREST", "0", "1.25", "-0.25", isin=""),
    _case("split-deposit", "Insättning", "975", "25", "DEPOSIT", "0", "1000", "-25", isin=""),
    _case("split-withdrawal", "Uttag", "-1025", "25", "WITHDRAWAL", "0", "-1000", "-25", isin=""),
    # The courtage written negative: its magnitude counts.
    _case("split-courtage-written-negative", "Köp", "-1005", "-5", "BUY", "10", "-1000", "-5"),
    # -9.999999999999985 has 16 significant digits: the 15th is 8, even, so it stays (half-up would give -9.99999999999999).
    _case("split-tie-stays-even", "Köp", "-10,00", "0,000000000000015", "BUY", "1", "-9.99999999999998", "-0.000000000000015"),
    # -9.999999999999975 has 16 significant digits: the 15th is 7, odd, so it goes to the even one (truncation would give -9.99999999999997).
    _case("split-tie-rounds-to-even", "Köp", "-10,00", "0,000000000000025", "BUY", "1", "-9.99999999999998", "-0.000000000000025"),
    # The courtage took more than the sale brought in: -5 = 10 - 15. RED: the sign is forced, so it is a sale of 20.
    _case("split-sale-below-its-courtage", "Sälj", "-5,00", "15", "SELL", "-2", "10", "-15"),
    # DF-8: -1 + 0.9999999 = -0.0000001 is no longer rounded to zero at 6 decimals, so the tiny own cash is kept and split.
    _case("split-tiny-own-cash-is-kept", "Köp", "-1", "0,9999999", "BUY", "1", "-0.0000001", "-0.9999999"),
]
#: Taking the courtage out would give zero or change sign: the operation keeps the Belopp, the FEE names it all the same.
SIGN_GUARD_CASES = [
    _case("keep-courtage-equals-cash", "Köp", "-19", "19", "BUY", "1", "-19", "-19"),
    _case("keep-courtage-above-cash", "Köp", "-10", "19", "BUY", "1", "-10", "-19"),
    _case("keep-withdrawal-of-the-courtage-alone", "Uttag", "-25", "25", "WITHDRAWAL", "0", "-25", "-25", isin=""),
]

#: A Belopp whose sign is not its type's, and that the courtage cannot explain: left out, never turned round (question 8,
#: 15/12/2026). RED before the change: each was imported with its sign forced. The row and its type.
WRONG_SIGN_CASES = [
    pytest.param(_row("Sälj", "-20", "15", quantity="-2"), "SELL", id="sale-loss-larger-than-courtage"),
    pytest.param(_row("Sälj", "-15", "15", quantity="-2"), "SELL", id="sale-loss-equal-to-courtage"),
    pytest.param(_row("Sälj", "-5", "", quantity="-2"), "SELL", id="sale-of-money-out"),
    pytest.param(_row("Köp", "1800", "19", quantity="2"), "BUY", id="buy-of-money-in"),
    pytest.param(_row("Utdelning", "-8", ""), "DIVIDEND", id="dividend-of-money-out"),
    pytest.param(_row("Insättning", "-100", "", isin=""), "DEPOSIT", id="deposit-of-money-out"),
    pytest.param(_row("Uttag", "100", "", isin=""), "WITHDRAWAL", id="withdrawal-of-money-in"),
    pytest.param(_row("Avgift", "1,24", "", isin=""), "FEE", id="fee-given-back"),
    pytest.param(_row("Utländsk källskatt", "2", ""), "TAX", id="tax-given-back"),
]

#: Rows that stay as they were, with no FEE: the row and its one output row.
UNCHANGED_CASES = [
    pytest.param(_row("Köp", "-1800", "", quantity="2"), ("BUY", "2", "-1800", "SEK"), id="empty-courtage"),
    pytest.param(_row("Köp", "-1800", "0", quantity="2"), ("BUY", "2", "-1800", "SEK"), id="zero-courtage"),
    pytest.param(_row("Köp", "-100", "19", currency="USD", quantity="2"), ("BUY", "2", "-100", "USD"), id="buy-in-another-currency"),
    pytest.param(_row("Utdelning", "285,38", "3", currency="EUR"), ("DIVIDEND", "0", "285.38", "EUR"), id="dividend-in-another-currency"),
    pytest.param(_row("Utländsk källskatt", "-16,49", "1"), ("TAX", "0", "-16.49", "SEK"), id="tax-row"),
    pytest.param(_row("Courtage", "-19", "19"), ("FEE", "0", "-19", "SEK"), id="fee-row"),
    pytest.param(_row("Ränta", "0,84", "", isin=""), ("INTEREST", "0", "0.84", "SEK"), id="interest-received"),
]


class TestIdentity:
    def test_the_version_is_bumped(self):
        """RED before the change: the same file gives other amounts and links."""
        assert _plugin().plugin_version == PLUGIN_VERSION


class TestOwnCash:
    @pytest.mark.parametrize(("row", "operation", "isin", "fee"), [*SPLIT_CASES, *SIGN_GUARD_CASES])
    def test_the_operation_and_its_courtage(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str], isin: Optional[str], fee: str):
        """RED before the change."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [operation, ("FEE", "0", fee, "SEK")])

    @pytest.mark.parametrize(("row", "operation"), UNCHANGED_CASES)
    def test_a_row_whose_courtage_cannot_or_must_not_be_split_stays_as_it_was(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str]):
        """Guard: one row, the Belopp's."""
        out = _parse(_file(tmp_path, row))

        _assert_rows(out, [operation])


class TestLinkedFees:
    @pytest.mark.parametrize(("row", "operation", "isin", "fee"), [*SPLIT_CASES, *SIGN_GUARD_CASES])
    def test_the_fee_names_the_operation_of_its_row(self, tmp_path: Path, row: Dict[str, str], operation: Tuple[str, str, str, str], isin: Optional[str], fee: str):
        """RED before the change."""
        kind, _, own, currency = operation

        out = _parse(_file(tmp_path, row))

        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(("FEE", DAY, fee, "SEK", isin), (kind, DAY, own, currency, isin))], free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_two_trades_of_one_day_and_security_each_keep_their_own_courtage(self, tmp_path: Path):
        """RED before the change: each FEE names the trade of its own row, not the other one."""
        out = _parse(_file(tmp_path, _row("Köp", "-101", "1", quantity="1"), _row("Köp", "-202", "2", quantity="2")))

        linked: List[Tuple[RowKey, RowKey]] = [
            (("FEE", DAY, "-1", "SEK", ISIN), ("BUY", DAY, "-100", "SEK", ISIN)),
            (("FEE", DAY, "-2", "SEK", ISIN), ("BUY", DAY, "-200", "SEK", ISIN)),
        ]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=linked, free=[])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_the_courtage_of_a_refused_trade_never_names_another_one(self, tmp_path: Path):
        """RED for the good trade's link. A buy of no quantity is refused: if its FEE is emitted, it stays free."""
        out = _parse(_file(tmp_path, _row("Köp", "-101", "1", quantity="1"), _row("Köp", "-202", "2", quantity="")))

        assert [(issue.row, issue.code) for issue in out.validation_issues] == [(3, "qtyPositive")], out.validation_issues
        assert_expected_charge_links(out, PLUGIN_CODE, linked=[(("FEE", DAY, "-1", "SEK", ISIN), ("BUY", DAY, "-100", "SEK", ISIN))], free=[], exhaustive=False)
        assert [tx.parent_ref for tx in out.transactions if tx.type.value == "FEE" and tx.cash.amount == Decimal("-2")] in ([], [None])


class TestWrongSign:
    @pytest.mark.parametrize(("row", "tx_type"), WRONG_SIGN_CASES)
    def test_a_sign_nothing_explains_leaves_the_row_out(self, tmp_path: Path, row: Dict[str, str], tx_type: str):
        """RED before the change: the row was imported with its sign forced."""
        out = _parse(_file(tmp_path, row))

        assert out.transactions == [], _shape(out)
        assert out.extracted_assets == {}
        assert_left_out(out, {2: f"{tx_type} with an unexpected sign"})

    def test_the_other_rows_are_imported(self, tmp_path: Path):
        """RED before the change. The good buy is imported; the wrong sale has no asset of its own."""
        out = _parse(_file(tmp_path, _row("Köp", "-100", "", quantity="1"), _row("Sälj", "-5", "", isin="SE0000000002", quantity="-1")))

        _assert_rows(out, [("BUY", "1", "-100", "SEK")])
        assert [info.extracted_isin for info in out.extracted_assets.values()] == [ISIN]
        assert_left_out(out, {3: "SELL with an unexpected sign"})


FEE_REFUND = "fee_refunds_as_interest"
REFUND_TEXT = "Återbetalning Total avgift 2024 Synthetic Fund"


def _refund_row(description: str, amount: str, *, kind: str = "Övrigt", isin: str = "") -> Dict[str, str]:
    """An «Övrigt» row (Avanza's «other»), as the export writes a fee it gives back."""
    return {**_row(kind, amount, "", isin=isin), "Värdepapper/beskrivning": description}


def _refund_notice(out: BRIMParseOutput):
    notices = [notice for notice in out.warnings if getattr(notice, "code", None) == FEE_REFUND]
    assert len(notices) <= 1, notices
    return notices[0] if notices else None


class TestFeeRefund:
    """IP-8: a fee the file declares given back («Återbetalning … avgift») is income, an INTEREST «Fee refund»."""

    def test_a_declared_fee_refund_is_an_interest(self, tmp_path: Path):
        """RED before the change: the row was left out as an unknown type."""
        out = _parse(_file(tmp_path, _refund_row(REFUND_TEXT, "1,24")))

        _assert_rows(out, [("INTEREST", "0", "1.24", "SEK")])
        assert out.transactions[0].description == f"Fee refund: {REFUND_TEXT}"
        assert out.transactions[0].asset_id is None
        assert not [notice for notice in out.warnings if getattr(notice, "code", None) == "rows_not_recognized"]
        notice = _refund_notice(out)
        assert notice is not None and notice.severity == "info"
        assert notice.context == {"count": 1}
        assert notice.evidence[0].row_numbers == [2]

    def test_the_refund_takes_the_security_the_row_names(self, tmp_path: Path):
        """RED before the change."""
        out = _parse(_file(tmp_path, _refund_row(REFUND_TEXT, "3,10", isin=ISIN)))

        _assert_rows(out, [("INTEREST", "0", "3.10", "SEK")])
        assert [info.extracted_isin for info in out.extracted_assets.values()] == [ISIN]
        assert out.transactions[0].asset_id in out.extracted_assets

    @pytest.mark.parametrize(
        ("row", "reason"),
        [
            pytest.param(_refund_row("Avkastningsskatt", "-26"), "unknown type: 'Övrigt'", id="other-without-the-sign"),
            pytest.param(_refund_row(REFUND_TEXT, "-1,24"), "unknown type: 'Övrigt'", id="refund-of-money-out"),
            pytest.param(_refund_row("Återbetalning Synthetic", "5"), "unknown type: 'Övrigt'", id="refund-of-no-fee"),
            pytest.param(_row("Avgift", "1,24", "", isin=""), "FEE with an unexpected sign", id="positive-fee-without-the-sign"),
        ],
    )
    def test_a_row_without_the_declared_refund_stays_out(self, tmp_path: Path, row: Dict[str, str], reason: str):
        """Guard: only the row the file declares a refund becomes one; a correction or a reversal stays for a report."""
        out = _parse(_file(tmp_path, row))

        assert out.transactions == [], _shape(out)
        assert _refund_notice(out) is None
        assert_left_out(out, {2: reason})


class TestInterestCharged:
    def test_interest_charged_is_a_fee_not_an_income(self, tmp_path: Path):
        """RED before the change: it is imported as an INTEREST of +12.50."""
        out = _parse(_file(tmp_path, _row("Ränta", "-12,50", "", isin="")))

        _assert_rows(out, [("FEE", "0", "-12.50", "SEK")])
        assert_expected_charge_links(out, PLUGIN_CODE, linked=[], free=[("FEE", DAY, "-12.50", "SEK", None)])


class TestSamples:
    #: The two buys of the sample that paid a courtage: their (day, security, FEE, own cash).
    PAID = [
        ("2022-09-19", "SE0007126000", "-19", "-1781"),
        ("2023-03-10", "US78409V1044", "-21.45", "-7082.96"),
    ]

    def test_the_two_buys_of_the_sample_with_a_courtage_are_split(self):
        """RED before the change. The sample's one TAX row stays free."""
        out = _parse(SAMPLE)

        linked: List[Tuple[RowKey, RowKey]] = [(("FEE", day, fee, "SEK", isin), ("BUY", day, own, "SEK", isin)) for day, isin, fee, own in self.PAID]
        free: List[RowKey] = [("TAX", "2023-09-13", "-16.49", "SEK", "US78409V1044")]
        assert_expected_charge_links(out, PLUGIN_CODE, linked=linked, free=free)
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_the_two_fee_refunds_of_the_sample_are_interest(self):
        """RED before the change: lines 13 and 14 («Återbetalning Total avgift …») were left out."""
        out = _parse(SAMPLE)

        refunds = sorted((tx.date.isoformat(), tx.cash.amount) for tx in out.transactions if tx.type.value == "INTEREST" and tx.description.startswith("Fee refund: "))
        assert refunds == [("2023-03-29", Decimal("85.97")), ("2024-02-27", Decimal("1.24"))]
        notice = _refund_notice(out)
        assert notice is not None and sorted(notice.evidence[0].row_numbers) == [13, 14]

    def test_the_trades_of_the_sample_without_a_courtage_keep_their_belopp(self):
        """Guard: courtage 0."""
        out = _parse(SAMPLE)

        cash = {(tx.type.value, tx.date.isoformat()): tx.cash.amount for tx in out.transactions if tx.type.value in ("BUY", "SELL")}
        assert cash[("SELL", "2025-01-13")] == Decimal("54447.41")
        assert cash[("BUY", "2019-04-04")] == Decimal("-1214.99")
