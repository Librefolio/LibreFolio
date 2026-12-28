"""
Test Suite: the eToro plugin — ``broker_etoro``, the charges linked to their position (plugin 1.5.0)

The export names the position of a row in the ``Position ID`` column. This module pins how the plugin uses it:

- a charge (a FEE, e.g. an ``Overnight fee``, or a TAX, the ``SDRT``) with a ``Position ID`` names as its parent the one
  ``Open Position`` row (the BUY) of the same file with that id, wherever the two rows are in the file. It gets
  ``parent_ref``, the BUY's broker and, when it has no asset of its own, the BUY's asset. Nothing else changes: amounts,
  dates, descriptions and order of the rows are the ones of the file;
- the charge stays free, with the asset it has today, when no ``Open Position`` has the id (a ``Position closed`` row
  does not count), when two or more have it, when the id is ``-`` or empty, when the file has no ``Position ID``
  column, and when the ``SDRT`` names another instrument than the BUY;
- an ``Overnight refund`` is an INTEREST, not a charge: never linked, no asset;
- against the previous version (snapshot taken at HEAD 381bdc5b6, plugin 1.4.0) only the names and the asset of the two
  overnight fees change, and reimporting the sample over its rows adds nothing. The version itself is pinned in
  ``test_brim_row_skips.py``;
- a row that ends before its ``Units`` is left out and listed (the plain cases are in ``test_brim_broken_rows.py``), but a short
  ``Withdraw Request`` is still a second candidate for the fee of its second; one that lacks only what follows is imported.

PURE: the sample of ``sample_reports/`` or a file written in ``tmp_path`` (invented values). The reimport opens a private
in-memory SQLite and disposes it: no server, no shared database.
"""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import List, Optional, Sequence

import pytest

from backend.app.db.models import TransactionType
from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.test_scripts.brim_charge_links import (
    RowKey,
    assert_charge_link_structure,
    assert_expected_charge_links,
    assert_sample_reimport_adds_nothing,
    changes_besides_links,
    load_previous_snapshot,
)
from backend.test_scripts.brim_left_out import assert_left_out
from backend.test_scripts.brim_samples import SampleDir

PLUGIN_CODE = "broker_etoro"
SAMPLE = "etoro-export.csv"
SAMPLE_DIR = SampleDir()
# Not 1: every row must carry the broker parse was given, and the snapshot is rebuilt on the same one.
BROKER_ID = 7

POSITION_COLUMN = "Position ID"
COLUMNS = ("Date", "Type", "Details", "Amount", "Units", "Realized Equity Change", "Realized Equity", "Balance", POSITION_COLUMN, "Asset type", "NWA")


def _key(tx_type: str, day: str, amount: str, symbol: Optional[str] = None, currency: str = "USD") -> RowKey:
    return (tx_type, day, amount, currency, symbol)


def _line(day: str, kind: str, details: str, amount: str, position: str, units: str = "-") -> dict[str, str]:
    """One eToro row, by column name; ``day`` as the file writes it (``DD/MM/YYYY``)."""
    return {"Date": f"{day} 10:00:00", "Type": kind, "Details": details, "Amount": amount, "Units": units, POSITION_COLUMN: position, "Asset type": "CFD"}


def _plugin() -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _parse(tmp_path: Path, rows: Sequence[dict[str, str]], columns: Sequence[str] = COLUMNS) -> BRIMParseOutput:
    """The plugin's parse of ``rows`` under ``columns``; every row must be accepted, or a charge could be free by chance."""
    path = tmp_path / "etoro-linked.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    out = _plugin().parse(path, BROKER_ID)
    assert out.validation_issues == [], out.validation_issues
    assert len(out.transactions) == len(rows), [(tx.type.value, tx.date) for tx in out.transactions]
    return out


# The rows of the free cases: each is one BUY (or more) and one charge the rules leave alone.
_BUY = _line("15/03/2021", "Open Position", "ACME/USD", "100.00", "900001", units="2")
_FEE = _line("16/03/2021", "Overnight fee", "Daily", "(0.11)", "900001")
_FEE_KEY = _key("FEE", "2021-03-16", "-0.11")

FREE_CASES = {
    "only a closed position has the id": (
        [_line("15/03/2021", "Open Position", "ACME/USD", "100.00", "900002", units="2"), _line("17/03/2021", "Position closed", "ACME/USD", "110.00", "900001", units="2"), _FEE],
        _FEE_KEY,
    ),
    "two open positions share the id": ([_BUY, _line("17/03/2021", "Open Position", "ACME/USD", "200.00", "900001", units="4"), _FEE], _FEE_KEY),
    "the id is a dash": ([{**_BUY, POSITION_COLUMN: "-"}, {**_FEE, POSITION_COLUMN: "-"}], _FEE_KEY),
    "the id is empty": ([{**_BUY, POSITION_COLUMN: ""}, {**_FEE, POSITION_COLUMN: ""}], _FEE_KEY),
    "the SDRT names another instrument": ([_BUY, _line("18/03/2021", "SDRT", "ZETA/USD", "(0.75)", "900001")], _key("TAX", "2021-03-18", "-0.75", "ZETA")),
}


class TestEtoroLinkedCharges:
    def test_each_overnight_fee_of_the_sample_names_its_open_position(self):
        """RED before 1.5.0. The two overnight fees take the NKE asset of their position; the withdrawal conversion fee
        names its withdrawal (same second); the SDRT (an id with no ``Open Position``) stays free."""
        out = _plugin().parse(SAMPLE_DIR / SAMPLE, BROKER_ID)

        assert out.validation_issues == [], out.validation_issues
        assert_expected_charge_links(
            out,
            f"{PLUGIN_CODE} [{SAMPLE}]",
            linked=[
                (_key("FEE", "2020-04-15", "-0.10", "NKE"), _key("BUY", "2020-04-14", "-100.00", "NKE")),
                (_key("FEE", "2020-05-19", "-0.31", "NKE"), _key("BUY", "2020-05-18", "-200.00", "NKE")),
                (_key("FEE", "2024-01-03", "-1.36"), _key("WITHDRAWAL", "2024-01-03", "-100.11")),
            ],
            free=[_key("TAX", "2025-07-10", "-6.97", "HNKE")],
        )

    def test_a_charge_names_its_open_position_wherever_the_file_lists_them(self, tmp_path: Path):
        """RED before 1.5.0. A fee above its ``Open Position`` and one below it, an ``SDRT`` of the position's own
        instrument, a fee in the file's currency on a EUR position; the closed position of the same id is not the parent,
        the refund is not a charge."""
        out = _parse(
            tmp_path,
            [
                _FEE,
                _BUY,
                _line("17/03/2021", "Overnight fee", "Daily", "(0.12)", "900001"),
                _line("18/03/2021", "SDRT", "ZETA/EUR", "(0.75)", "900003"),
                _line("19/03/2021", "Open Position", "ZETA/EUR", "150.00", "900003", units="3"),
                _line("20/03/2021", "Overnight fee", "Daily", "(0.13)", "900003"),
                _line("21/03/2021", "Position closed", "ACME/USD", "110.00", "900001", units="2"),
                _line("22/03/2021", "Overnight refund", "Daily", "0.05", "900001"),
            ],
        )

        # Order, dates, quantities and amounts are the file's: the link moves nothing.
        assert [(tx.type, tx.date, tx.quantity, tx.cash.amount, tx.cash.code) for tx in out.transactions] == [
            (TransactionType.FEE, date(2021, 3, 16), Decimal("0"), Decimal("-0.11"), "USD"),
            (TransactionType.BUY, date(2021, 3, 15), Decimal("2"), Decimal("-100.00"), "USD"),
            (TransactionType.FEE, date(2021, 3, 17), Decimal("0"), Decimal("-0.12"), "USD"),
            (TransactionType.TAX, date(2021, 3, 18), Decimal("0"), Decimal("-0.75"), "EUR"),
            (TransactionType.BUY, date(2021, 3, 19), Decimal("3"), Decimal("-150.00"), "EUR"),
            (TransactionType.FEE, date(2021, 3, 20), Decimal("0"), Decimal("-0.13"), "USD"),
            (TransactionType.SELL, date(2021, 3, 21), Decimal("-2"), Decimal("110.00"), "USD"),
            (TransactionType.INTEREST, date(2021, 3, 22), Decimal("0"), Decimal("0.05"), "USD"),
        ]
        assert [tx.description for tx in out.transactions if tx.type == TransactionType.FEE] == ["overnight fee: Daily"] * 3
        assert [tx.asset_id for tx in out.transactions if tx.type == TransactionType.INTEREST] == [None], "a refund has no asset"

        acme_buy = _key("BUY", "2021-03-15", "-100.00", "ACME")
        zeta_buy = _key("BUY", "2021-03-19", "-150.00", "ZETA", currency="EUR")
        assert_expected_charge_links(
            out,
            f"{PLUGIN_CODE}: charges around their positions",
            linked=[
                (_key("FEE", "2021-03-16", "-0.11", "ACME"), acme_buy),
                (_key("FEE", "2021-03-17", "-0.12", "ACME"), acme_buy),
                (_key("TAX", "2021-03-18", "-0.75", "ZETA", currency="EUR"), zeta_buy),
                (_key("FEE", "2021-03-20", "-0.13", "ZETA"), zeta_buy),
            ],
            free=[],
        )
        assert_charge_link_structure(out, f"{PLUGIN_CODE}: charges around their positions")

    @pytest.mark.parametrize("case", FREE_CASES)
    def test_a_charge_without_its_one_open_position_stays_free(self, tmp_path: Path, case: str):
        """Guard: no ``parent_ref``, and the asset the charge has today (the ``RowKey`` names it)."""
        rows, charge = FREE_CASES[case]

        out = _parse(tmp_path, rows)

        assert_expected_charge_links(out, f"{PLUGIN_CODE}: {case}", linked=[], free=[charge])

    def test_a_file_without_the_position_column_links_nothing(self, tmp_path: Path):
        """Guard: an export with no ``Position ID`` column parses, and its charges stay free."""
        out = _parse(tmp_path, [_BUY, _FEE], columns=[name for name in COLUMNS if name != POSITION_COLUMN])

        assert_expected_charge_links(out, f"{PLUGIN_CODE}: no position column", linked=[], free=[_FEE_KEY])


def _stamped(stamp: str, kind: str, details: str, amount: str, position: str = "-") -> dict[str, str]:
    """One row with the exact date cell the file writes, ``DD/MM/YYYY HH:MM:SS`` (the withdrawal link matches the whole cell)."""
    return {"Date": stamp, "Type": kind, "Details": details, "Amount": amount, "Units": "-", POSITION_COLUMN: position, "Asset type": ""}


_WD_FEE = _stamped("03/01/2024 13:09:09", "Withdrawal Conversion Fee", "-", "-1.36")
_WD_REQUEST = _stamped("03/01/2024 13:09:09", "Withdraw Request", "-", "-100.11")


class TestEtoroWithdrawalFee:
    """The fee of a withdrawal is linked to the ``Withdraw Request`` written at the very same second, when it is the only one."""

    @staticmethod
    def _links(out: BRIMParseOutput) -> list[Optional[str]]:
        """``parent_ref`` of each FEE of the output, in order."""
        return [tx.parent_ref for tx in out.transactions if tx.type == TransactionType.FEE]

    def test_unique_withdrawal_of_the_same_instant_is_the_parent(self, tmp_path: Path):
        out = _parse(tmp_path, [_WD_FEE, _WD_REQUEST])

        assert_expected_charge_links(out, f"{PLUGIN_CODE}: withdrawal fee", linked=[(_key("FEE", "2024-01-03", "-1.36"), _key("WITHDRAWAL", "2024-01-03", "-100.11"))], free=[])
        assert_charge_link_structure(out, f"{PLUGIN_CODE}: withdrawal fee")

    def test_fee_below_its_request_is_linked_too(self, tmp_path: Path):
        out = _parse(tmp_path, [_WD_REQUEST, {**_WD_FEE, "Type": "Withdraw Fee", "Amount": "2.50"}])

        assert_expected_charge_links(out, f"{PLUGIN_CODE}: fee after request", linked=[(_key("FEE", "2024-01-03", "-2.50"), _key("WITHDRAWAL", "2024-01-03", "-100.11"))], free=[])

    def test_two_requests_at_the_same_instant_leave_the_fee_free(self, tmp_path: Path):
        out = _parse(tmp_path, [_WD_FEE, _WD_REQUEST, {**_WD_REQUEST, "Amount": "-50.00"}])

        assert self._links(out) == [None]

    def test_a_request_one_second_later_leaves_the_fee_free(self, tmp_path: Path):
        out = _parse(tmp_path, [_WD_FEE, {**_WD_REQUEST, "Date": "03/01/2024 13:09:10"}])

        assert self._links(out) == [None]

    def test_no_request_leaves_the_fee_free(self, tmp_path: Path):
        out = _parse(tmp_path, [_WD_FEE])

        assert self._links(out) == [None]

    def test_a_zero_fee_makes_no_row(self, tmp_path: Path):
        path = tmp_path / "etoro-zero.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows([{**_WD_FEE, "Amount": "0.00"}, _WD_REQUEST])
        out = _plugin().parse(path, BROKER_ID)

        assert [tx.type for tx in out.transactions] == [TransactionType.WITHDRAWAL]


def _parse_cut(tmp_path: Path, *rows: tuple[dict[str, str], int]) -> BRIMParseOutput:
    """The parse of rows that really end after their first ``cells`` cells (``_parse`` writes the missing ones empty)."""
    path = tmp_path / "etoro-cut.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle).writerows([COLUMNS, *([row.get(column, "") for column in COLUMNS][:cells] for row, cells in rows)])
    out = _plugin().parse(path, BROKER_ID)
    assert out.validation_issues == [], out.validation_issues
    return out


WHOLE = len(COLUMNS)
NO_POSITION = COLUMNS.index(POSITION_COLUMN)


class TestEtoroShortRows:
    @pytest.mark.parametrize("cells", range(2, COLUMNS.index("Units") + 1))
    @pytest.mark.parametrize("cut_first", [True, False], ids=["cut-first", "whole-first"])
    def test_a_short_request_still_counts_for_the_fee_of_its_second(self, tmp_path: Path, cells: int, cut_first: bool):
        """RED before: the file was refused. Without the short request the fee is linked to the whole one (the presence barrier)."""
        fee, whole, short = (_WD_FEE, WHOLE), (_WD_REQUEST, WHOLE), ({**_WD_REQUEST, "Amount": "-50.00"}, cells)
        assert [bool(tx.parent_ref) for tx in _parse_cut(tmp_path, fee, whole).transactions] == [True, False], "presence barrier"

        out = _parse_cut(tmp_path, fee, *([short, whole] if cut_first else [whole, short]))

        assert_expected_charge_links(out, f"{PLUGIN_CODE}: a short request", linked=[], free=[_key("FEE", "2024-01-03", "-1.36")])
        assert [tx.cash.amount for tx in out.transactions if tx.type == TransactionType.WITHDRAWAL] == [Decimal("-100.11")]
        assert_left_out(out, {3 if cut_first else 4: "insufficient columns"}, "rows_unreadable")

    @pytest.mark.parametrize(("buy_cells", "fee_cells"), [(NO_POSITION, WHOLE), (WHOLE, NO_POSITION)], ids=["the-opening", "the-fee"])
    def test_a_row_without_its_position_is_imported_and_the_charge_stays_free(self, tmp_path: Path, buy_cells: int, fee_cells: int):
        """Guard, green before and after."""
        out = _parse_cut(tmp_path, (_BUY, buy_cells), (_FEE, fee_cells))

        assert [tx.type for tx in out.transactions] == [TransactionType.BUY, TransactionType.FEE]
        assert_expected_charge_links(out, f"{PLUGIN_CODE}: no position", linked=[], free=[_FEE_KEY])
        assert out.warnings == []

    @pytest.mark.parametrize("cells", [2, 4])
    def test_a_short_row_with_an_empty_type_says_nothing(self, tmp_path: Path, cells: int):
        """Guard, green before and after: a row whose type is there and empty is quiet when it is whole too."""
        out = _parse_cut(tmp_path, (_BUY, WHOLE), ({**_BUY, "Type": ""}, cells), (_BUY, WHOLE))

        assert [tx.type for tx in out.transactions] == [TransactionType.BUY] * 2
        assert out.warnings == []


class TestEtoroRowSkips:
    """The rows the plugin leaves out are the two shared notices (RowSkips), not free text."""

    def test_unknown_type_bad_date_and_buy_without_ticker_are_notices(self, tmp_path: Path):
        path = tmp_path / "etoro-skips.csv"
        rows = [
            _line("15/03/2021", "Open Position", "ACME/USD", "100.00", "900001", units="2"),  # line 2: imported
            _line("16/03/2021", "Mystery Move", "-", "5.00", "-"),  # line 3: unknown type
            {**_line("17/03/2021", "Deposit", "-", "50.00", "-"), "Date": "not-a-date"},  # line 4: bad date
            _line("18/03/2021", "Open Position", "-", "10.00", "900009", units="1"),  # line 5: BUY, no ticker
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)

        out = _plugin().parse(path, BROKER_ID)

        assert len(out.transactions) == 1
        assert not [w for w in out.warnings if isinstance(w, str)], out.warnings
        by_code = {n.code: n for n in out.warnings if not isinstance(n, str)}
        assert set(by_code) == {"rows_not_recognized", "rows_unreadable"}
        unknown, unreadable = by_code["rows_not_recognized"], by_code["rows_unreadable"]
        assert unknown.evidence[0].row_numbers == [3]
        assert "mystery move" in unknown.evidence[0].rows[0][-1]
        assert unreadable.evidence[0].row_numbers == [4, 5]
        assert [row[-1] for row in unreadable.evidence[0].rows] == ["invalid date", "BUY requires asset identifier"]
        assert unknown.context["report_issue"] is True and unreadable.context["report_issue"] is True

    def test_an_empty_file_says_no_valid_transactions_with_a_code(self, tmp_path: Path):
        path = tmp_path / "etoro-empty.csv"
        path.write_text(",".join(COLUMNS) + "\n", encoding="utf-8")

        out = _plugin().parse(path, BROKER_ID)

        assert [getattr(w, "code", None) for w in out.warnings] == ["no_valid_transactions"]


class TestEtoroAgainstThePreviousVersion:
    def test_only_the_names_and_the_asset_of_the_overnight_fees_change(self):
        # The withdrawal conversion fee of the sample is now linked to its withdrawal: a ``parent_ref``, which the
        # comparison ignores (the amounts, dates and order stay the snapshot's).
        """RED before 1.5.0. Every row equals the 1.4.0 snapshot's, in order, but for ``ref``/``parent_ref`` and for the
        NKE asset the two overnight fees take from their position."""
        previous = load_previous_snapshot(PLUGIN_CODE, SAMPLE, BROKER_ID)
        out = _plugin().parse(SAMPLE_DIR / SAMPLE, BROKER_ID)

        nke: List[int] = [fake_id for fake_id, info in out.extracted_assets.items() if info.extracted_symbol == "NKE"]
        assert len(nke) == 1, out.extracted_assets
        fee_days = {date(2020, 4, 15), date(2020, 5, 19)}
        expected = [tx.model_copy(update={"asset_id": nke[0]}) if tx.type == TransactionType.FEE and tx.date in fee_days else tx for tx in previous.transactions]

        problems = changes_besides_links(expected, out.transactions)
        assert not problems, f"{SAMPLE} (snapshot HEAD {previous.source_head}):\n  " + "\n  ".join(problems)

    @pytest.mark.asyncio
    async def test_reimport_over_the_previous_version_adds_nothing(self):
        """Guard: a fee that now carries an asset is still recognised as the one saved without it."""
        out = await assert_sample_reimport_adds_nothing(_plugin(), SAMPLE)

        assert out.transactions, f"{SAMPLE}: the criterion ran on an empty output"
