"""
Test Suite: the generic CSV plugin — ``broker_generic_csv``, its linked charges (plugin 1.2.0)

Four headers more, no alias, matched like the others (trimmed, any case): ``fee``, ``tax``, ``ref``, ``parent_ref``.

- ``fee`` / ``tax`` on an operation row: each non-zero cell is one FEE / TAX right after the operation (FEE first), with
  its date, currency, asset and description, quantity 0, cash minus the absolute value, linked to it. ``amount`` stays
  the operation alone. A REWARD, an ADJUSTMENT or a refused operation is no parent: the charge is created free;
- ``ref`` on the operation and ``parent_ref`` on a row of type fee or tax link the two, in any order. The user's text is
  only the matching key, never the batch name of a row;
- three notices, asserted by ``code`` and ``context`` only: ``cost_unreadable`` (a cell that is no number),
  ``cost_column_not_read`` (a non-zero cell on a fee or tax row), ``cost_ref_unlinked`` (a ``parent_ref`` left free);
- the samples of the plugin give what version 1.1.0 gave (snapshot taken at HEAD e8ec9981d) and reimport adds nothing.

Every file but the samples is written in ``tmp_path`` with invented values, so its whole output is asserted: type, day,
cash, currency, asset and the position of the row it is linked to — never the generated ``ref`` itself.

PURE: samples and ``tmp_path`` files. The reimport opens a private in-memory SQLite and disposes it.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any, List, Optional, Tuple

import pytest

from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.test_scripts.brim_charge_links import (
    assert_charge_link_structure,
    assert_sample_reimport_adds_nothing,
    changes_besides_links,
    load_previous_snapshot,
    version_tuple,
)
from backend.test_scripts.brim_samples import SampleDir

PLUGIN_CODE = "broker_generic_csv"
NEW_VERSION = "1.2.0"  # the linked charges; lane K3b-L codes its row errors and «no valid transactions» inside it (one bump per release, P5a)
# Not 1: every row must carry the broker parse was given, and the snapshot is rebuilt on the same one.
BROKER_ID = 7

UNLINKED = "cost_ref_unlinked"
UNREADABLE = "cost_unreadable"
NOT_READ = "cost_column_not_read"
COST_CODES = (UNLINKED, UNREADABLE, NOT_READ)

# The two examples of the user guide, verbatim.
GUIDE_COLUMNS = """date,type,quantity,amount,currency,asset,fee,tax,description
2025-01-02,BUY,10,-1000.00,EUR,AAPL,2.00,1.00,Buy with its costs
2025-03-15,DIVIDEND,,20.00,EUR,AAPL,,5.20,Dividend with its withholding
"""
GUIDE_REFS = """date,type,quantity,amount,currency,asset,ref,parent_ref,description
2025-01-02,BUY,5,-500.00,USD,MSFT,order-1,,Buy
2025-01-03,FEE,,-1.50,EUR,,,order-1,Order fee billed the next day
"""

HEADER = "date,type,quantity,amount,currency,asset,ref,parent_ref"

#: One output row: type, ISO day, cash amount, cash currency, asset identifier, position of its parent in the output.
Row = Tuple[str, str, Optional[Decimal], Optional[str], Optional[str], Optional[int]]


def _row(kind: str, day: str, amount: Optional[str] = None, asset: Optional[str] = None, parent: Optional[int] = None, currency: str = "EUR") -> Row:
    return (kind, day, None if amount is None else Decimal(amount), None if amount is None else currency, asset, parent)


def _plugin() -> BRIMProvider:
    """The registered plugin; a missing one fails the test with its code."""
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _parse(tmp_path: Path, text: str) -> BRIMParseOutput:
    path = tmp_path / "generic-linked.csv"
    path.write_text(text, encoding="utf-8")
    return _plugin().parse(path, BROKER_ID)


def _csv(header: str, *lines: str) -> str:
    return "\n".join((header, *lines)) + "\n"


def _identifier(out: BRIMParseOutput, asset_id: Optional[int]) -> Optional[str]:
    if asset_id is None:
        return None
    info = out.extracted_assets[asset_id]
    return info.extracted_isin or info.extracted_symbol or info.extracted_name


def _rows(out: BRIMParseOutput) -> List[Row]:
    """The whole output as ``Row``s, after the structure of its links was checked."""
    assert_charge_link_structure(out, PLUGIN_CODE)
    assert {tx.broker_id for tx in out.transactions} <= {BROKER_ID}
    position = {tx.ref: index for index, tx in enumerate(out.transactions) if tx.ref}
    return [
        (
            tx.type.value,
            tx.date.isoformat(),
            tx.cash.amount if tx.cash else None,
            tx.cash.code if tx.cash else None,
            _identifier(out, tx.asset_id),
            position[tx.parent_ref] if tx.parent_ref else None,
        )
        for tx in out.transactions
    ]


def _cost_notices(out: BRIMParseOutput) -> List[Tuple[str, Optional[dict[str, Any]]]]:
    """The notices about costs, by row and column: ``(code, context)``. Each one is a warning; the message is not read."""
    found = [notice for notice in out.warnings if notice.code in COST_CODES]
    assert [notice.severity for notice in found] == ["warning"] * len(found)
    assert all(notice.context and "row" in notice.context for notice in found), [(notice.code, notice.context) for notice in found]
    return sorted(((notice.code, notice.context) for notice in found), key=lambda item: (item[1]["row"], str(item[1].get("column"))))


def _todos(out: BRIMParseOutput) -> List[Tuple[int, str, str, str]]:
    return [(todo.tx_index, todo.field, todo.severity, todo.reason_code) for todo in out.field_todos]


def _assert_no_user_ref(out: BRIMParseOutput, *texts: str) -> None:
    names = {name for tx in out.transactions for name in (tx.ref, tx.parent_ref) if name}
    assert not names & set(texts), f"the user's ref text became a batch name: {sorted(names & set(texts))}"


class TestVersion:
    def test_the_version_is_bumped(self):
        previous = load_previous_snapshot(PLUGIN_CODE, "generic_simple.csv", BROKER_ID).plugin_version
        assert version_tuple(_plugin().plugin_version) > version_tuple(previous)
        assert _plugin().plugin_version == NEW_VERSION


class TestFeeAndTaxColumns:
    def test_the_guide_example(self, tmp_path: Path):
        out = _parse(tmp_path, GUIDE_COLUMNS)

        assert _rows(out) == [
            _row("BUY", "2025-01-02", "-1000.00", "AAPL"),
            _row("FEE", "2025-01-02", "-2.00", "AAPL", parent=0),
            _row("TAX", "2025-01-02", "-1.00", "AAPL", parent=0),
            _row("DIVIDEND", "2025-03-15", "20.00", "AAPL"),
            _row("TAX", "2025-03-15", "-5.20", "AAPL", parent=3),
        ]
        assert (out.validation_issues, _cost_notices(out), out.field_todos) == ([], [], [])
        buy, fee, tax, dividend, withholding = out.transactions
        for charge, parent in ((fee, buy), (tax, buy), (withholding, dividend)):
            assert (charge.quantity, charge.description, charge.tags, charge.asset_id) == (Decimal("0"), parent.description, ["import", "csv"], parent.asset_id)

    def test_the_sign_written_in_the_cell_is_ignored_and_the_currency_is_the_row_s(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv("date,type,quantity,amount,currency,asset,fee,tax", "2025-01-02,BUY,1,-100.00,USD,AAPL,-2.50,(1.25)", '2025-01-03,SELL,-1,120.00,CHF,AAPL,"0,75",€0.30'),
        )

        assert _rows(out) == [
            _row("BUY", "2025-01-02", "-100.00", "AAPL", currency="USD"),
            _row("FEE", "2025-01-02", "-2.50", "AAPL", parent=0, currency="USD"),
            _row("TAX", "2025-01-02", "-1.25", "AAPL", parent=0, currency="USD"),
            _row("SELL", "2025-01-03", "120.00", "AAPL", currency="CHF"),
            _row("FEE", "2025-01-03", "-0.75", "AAPL", parent=3, currency="CHF"),
            _row("TAX", "2025-01-03", "-0.30", "AAPL", parent=3, currency="CHF"),
        ]
        assert (out.validation_issues, _cost_notices(out)) == ([], [])

    def test_without_currency_and_asset_columns_the_charge_is_in_eur_with_no_asset(self, tmp_path: Path):
        out = _parse(tmp_path, _csv("date,type,amount,fee,tax", "2025-02-01,DEPOSIT,500.00,1.50,", "2025-02-02,WITHDRAWAL,-200.00,2.00,", "2025-02-03,INTEREST,10.00,,2.60"))

        assert _rows(out) == [
            _row("DEPOSIT", "2025-02-01", "500.00"),
            _row("FEE", "2025-02-01", "-1.50", parent=0),
            _row("WITHDRAWAL", "2025-02-02", "-200.00"),
            _row("FEE", "2025-02-02", "-2.00", parent=2),
            _row("INTEREST", "2025-02-03", "10.00"),
            _row("TAX", "2025-02-03", "-2.60", parent=4),
        ]
        assert [tx.description for tx in out.transactions] == [None] * 6

    def test_an_empty_or_zero_cell_gives_no_charge(self, tmp_path: Path):
        """The last row is the control: the column is read, so only the empty and zero cells give nothing."""
        out = _parse(
            tmp_path,
            _csv("date,type,amount,fee,tax", "2025-02-01,DEPOSIT,10.00,,", "2025-02-02,DEPOSIT,20.00,0,0.00", "2025-02-03,DEPOSIT,30.00,-0.00,  ", "2025-02-04,DEPOSIT,40.00,1.00,0"),
        )

        assert _rows(out) == [
            _row("DEPOSIT", "2025-02-01", "10.00"),
            _row("DEPOSIT", "2025-02-02", "20.00"),
            _row("DEPOSIT", "2025-02-03", "30.00"),
            _row("DEPOSIT", "2025-02-04", "40.00"),
            _row("FEE", "2025-02-04", "-1.00", parent=3),
        ]
        assert (out.validation_issues, _cost_notices(out)) == ([], [])

    @pytest.mark.parametrize("cell", ["abc", "n/a", "nan", "inf"])
    def test_an_unreadable_cell_leaves_the_operation_and_says_so(self, tmp_path: Path, cell: str):
        """``nan`` and ``inf`` are read as numbers by ``Decimal`` but are no cost: not finite is unreadable."""
        out = _parse(tmp_path, _csv("date,type,quantity,amount,asset,fee,tax", f"2025-01-02,BUY,1,-10.00,AAPL,{cell},1.00", f"2025-01-03,DIVIDEND,,5.00,AAPL,,{cell}"))

        assert _rows(out) == [
            _row("BUY", "2025-01-02", "-10.00", "AAPL"),
            _row("TAX", "2025-01-02", "-1.00", "AAPL", parent=0),
            _row("DIVIDEND", "2025-01-03", "5.00", "AAPL"),
        ]
        assert out.validation_issues == []
        assert _cost_notices(out) == [
            (UNREADABLE, {"row": 2, "column": "fee", "value": cell}),
            (UNREADABLE, {"row": 3, "column": "tax", "value": cell}),
        ]

    def test_a_fee_or_tax_row_does_not_read_the_columns(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,asset,fee,tax",
                "2025-01-02,FEE,,-5.00,AAPL,1.00,2.00",
                "2025-01-03,TAX,,-3.00,AAPL,4.00,",
                "2025-01-04,FEE,,-1.00,AAPL,0,",
                "2025-01-05,BUY,1,-10.00,AAPL,,0.50",
            ),
        )

        assert _rows(out) == [
            _row("FEE", "2025-01-02", "-5.00", "AAPL"),
            _row("TAX", "2025-01-03", "-3.00", "AAPL"),
            _row("FEE", "2025-01-04", "-1.00", "AAPL"),
            _row("BUY", "2025-01-05", "-10.00", "AAPL"),
            _row("TAX", "2025-01-05", "-0.50", "AAPL", parent=3),
        ]
        assert out.validation_issues == []
        assert _cost_notices(out) == [
            (NOT_READ, {"row": 2, "column": "fee"}),
            (NOT_READ, {"row": 2, "column": "tax"}),
            (NOT_READ, {"row": 3, "column": "fee"}),
        ]

    # A REWARD is a parent since IP-7a: its charges are linked (test_several_todos_with_charges_between_them).
    @pytest.mark.parametrize(("kind", "quantity", "reason"), [("adjustment", "3", "corporate_action")])
    def test_on_a_row_that_is_no_parent_the_charges_are_free_and_the_todo_stays_on_the_operation(self, tmp_path: Path, kind: str, quantity: str, reason: str):
        out = _parse(tmp_path, _csv("date,type,quantity,asset,fee,tax", f"2025-03-01,{kind},{quantity},ACME,0.40,0.10"))

        assert _rows(out) == [
            _row(kind.upper(), "2025-03-01", None, "ACME"),
            _row("FEE", "2025-03-01", "-0.40", "ACME"),
            _row("TAX", "2025-03-01", "-0.10", "ACME"),
        ]
        assert _todos(out) == [(0, "cost_basis_override", "blocker", reason)]
        assert (out.validation_issues, _cost_notices(out)) == ([], [])

    def test_several_todos_with_charges_between_them(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,asset,fee,tax",
                "2025-03-01,adjustment,3,,ACME,1.00,",
                "2025-03-02,buy,1,-10.00,ACME,,0.20",
                "2025-03-03,reward,2,,ETH,0.40,0.10",
                "2025-03-04,adjustment,-1,,ACME,0.30,",
                "2025-03-05,airdrop,5,,SOL,,0.05",
            ),
        )

        assert _rows(out) == [
            _row("ADJUSTMENT", "2025-03-01", None, "ACME"),
            _row("FEE", "2025-03-01", "-1.00", "ACME"),
            _row("BUY", "2025-03-02", "-10.00", "ACME"),
            _row("TAX", "2025-03-02", "-0.20", "ACME", parent=2),
            _row("REWARD", "2025-03-03", None, "ETH"),
            _row("FEE", "2025-03-03", "-0.40", "ETH", parent=4),
            _row("TAX", "2025-03-03", "-0.10", "ETH", parent=4),
            _row("ADJUSTMENT", "2025-03-04", None, "ACME"),
            _row("FEE", "2025-03-04", "-0.30", "ACME"),
            _row("REWARD", "2025-03-05", None, "SOL"),
            _row("TAX", "2025-03-05", "-0.05", "SOL", parent=9),
        ]
        assert [(todo.tx_index, todo.reason_code) for todo in out.field_todos] == [(0, "corporate_action"), (4, "reward_value"), (9, "reward_value")]
        assert [todo.message.split(":")[0] for todo in out.field_todos[1:]] == ["Line 4", "Line 6"]

    def test_a_refused_operation_leaves_its_charges_free(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv("date,type,quantity,amount,asset,fee,tax", "2025-01-02,BUY,10,,AAPL,2.00,1.00", "2025-01-03,BUY,1,-10.00,AAPL,0.50,"),
        )

        assert _rows(out) == [
            _row("FEE", "2025-01-02", "-2.00", "AAPL"),
            _row("TAX", "2025-01-02", "-1.00", "AAPL"),
            _row("BUY", "2025-01-03", "-10.00", "AAPL"),
            _row("FEE", "2025-01-03", "-0.50", "AAPL", parent=2),
        ]
        assert {issue.row for issue in out.validation_issues} == {2}, out.validation_issues
        assert (out.field_todos, _cost_notices(out)) == ([], [])


class TestRefAndParentRef:
    def test_the_guide_example(self, tmp_path: Path):
        out = _parse(tmp_path, GUIDE_REFS)

        assert _rows(out) == [
            _row("BUY", "2025-01-02", "-500.00", "MSFT", currency="USD"),
            _row("FEE", "2025-01-03", "-1.50", "MSFT", parent=0),
        ]
        buy, fee = out.transactions
        assert (fee.asset_id, fee.description) == (buy.asset_id, "Order fee billed the next day")
        assert (out.validation_issues, _cost_notices(out)) == ([], [])
        _assert_no_user_ref(out, "order-1")

    def test_a_charge_listed_first_and_a_ref_longer_than_a_batch_name(self, tmp_path: Path):
        """``r1`` is a user text too: it names the SELL that carries it, whatever its place in the file."""
        long_ref = "order-" + "x" * 50
        out = _parse(
            tmp_path,
            _csv(
                HEADER,
                f"2025-01-09,FEE,,-1.00,EUR,,,{long_ref}",
                f"2025-01-01,TAX,,-0.50,USD,AAPL,,{long_ref}",
                f"2025-01-02,BUY,5,-500.00,USD,AAPL,{long_ref},",
                "2025-01-05,SELL,-1,120.00,USD,AAPL,r1,",
                "2025-01-06,FEE,,-0.70,USD,,,r1",
            ),
        )

        assert _rows(out) == [
            _row("FEE", "2025-01-09", "-1.00", "AAPL", parent=2),
            _row("TAX", "2025-01-01", "-0.50", "AAPL", parent=2, currency="USD"),
            _row("BUY", "2025-01-02", "-500.00", "AAPL", currency="USD"),
            _row("SELL", "2025-01-05", "120.00", "AAPL", currency="USD"),
            _row("FEE", "2025-01-06", "-0.70", "AAPL", parent=3, currency="USD"),
        ]
        assert (out.validation_issues, _cost_notices(out)) == ([], [])
        _assert_no_user_ref(out, long_ref)

    def test_both_ways_link_to_the_same_operation(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv("date,type,quantity,amount,asset,fee,tax,ref,parent_ref", "2025-01-02,BUY,1,-10.00,AAPL,2.00,1.00,k-1,", "2025-01-03,FEE,,-0.30,,,,,k-1"),
        )

        assert _rows(out) == [
            _row("BUY", "2025-01-02", "-10.00", "AAPL"),
            _row("FEE", "2025-01-02", "-2.00", "AAPL", parent=0),
            _row("TAX", "2025-01-02", "-1.00", "AAPL", parent=0),
            _row("FEE", "2025-01-03", "-0.30", "AAPL", parent=0),
        ]
        assert (out.validation_issues, _cost_notices(out)) == ([], [])
        _assert_no_user_ref(out, "k-1")

    def test_the_headers_are_trimmed_and_case_insensitive(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv("Date,Type,Amount, Fee ,TAX,Ref , Parent_Ref", "2025-01-02,DEPOSIT,10.00,1.00,0.50,k-1,", "2025-01-03,FEE,-0.30,,,,k-1"),
        )

        assert _rows(out) == [
            _row("DEPOSIT", "2025-01-02", "10.00"),
            _row("FEE", "2025-01-02", "-1.00", parent=0),
            _row("TAX", "2025-01-02", "-0.50", parent=0),
            _row("FEE", "2025-01-03", "-0.30", parent=0),
        ]

    def test_no_alias_of_the_four_headers_is_read(self, tmp_path: Path):
        """Guard, green before 1.2.0 too."""
        out = _parse(
            tmp_path,
            _csv("date,type,amount,fees,taxes,reference,parent", "2025-01-02,DEPOSIT,10.00,1.00,0.50,k-1,", "2025-01-03,FEE,-0.30,,,,k-1"),
        )

        assert _rows(out) == [_row("DEPOSIT", "2025-01-02", "10.00"), _row("FEE", "2025-01-03", "-0.30")]
        assert _cost_notices(out) == []

    def test_a_parent_ref_on_a_row_that_is_no_charge_is_ignored(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(HEADER, "2025-01-02,BUY,5,-50.00,EUR,AAPL,k-1,", "2025-01-03,SELL,-1,12.00,EUR,AAPL,,k-1", "2025-01-04,DIVIDEND,,3.00,EUR,AAPL,,missing", "2025-01-05,FEE,,-1.00,EUR,,,k-1"),
        )

        assert _rows(out) == [
            _row("BUY", "2025-01-02", "-50.00", "AAPL"),
            _row("SELL", "2025-01-03", "12.00", "AAPL"),
            _row("DIVIDEND", "2025-01-04", "3.00", "AAPL"),
            _row("FEE", "2025-01-05", "-1.00", "AAPL", parent=0),
        ]
        assert (out.validation_issues, _cost_notices(out)) == ([], [])

    def test_each_unlinked_row_has_its_own_notice(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                HEADER,
                "2025-01-02,BUY,1,-10.00,EUR,AAPL,twice,",
                "2025-01-03,BUY,2,-20.00,EUR,AAPL,twice,",
                "2025-01-04,FEE,,-1.00,EUR,AAPL,,twice",
                "2025-01-05,TAX,,-0.50,EUR,AAPL,,twice",
                "2025-01-06,FEE,,-0.20,EUR,AAPL,,nobody",
            ),
        )

        assert [row[-1] for row in _rows(out)] == [None] * 5
        assert _cost_notices(out) == [
            (UNLINKED, {"row": 4, "value": "twice"}),
            (UNLINKED, {"row": 5, "value": "twice"}),
            (UNLINKED, {"row": 6, "value": "nobody"}),
        ]


# Each case: the rows of a file whose LAST row is a charge naming ``k-1`` (or ``nobody``) that cannot be linked, and the
# same rows with that one defect removed, where it is linked to the row at ``parent`` of the output.
_BUY = "2025-01-02,BUY,1,-10.00,EUR,AAPL,k-1,"
_FEE = "2025-01-09,FEE,,-1.00,EUR,,,k-1"

UNLINKED_CASES = {
    "no row has the ref": ([_BUY, "2025-01-09,FEE,,-1.00,EUR,,,nobody"], [_BUY, _FEE], 0),
    "two rows have the ref": ([_BUY, "2025-01-03,BUY,2,-20.00,EUR,AAPL,k-1,", _FEE], [_BUY, "2025-01-03,BUY,2,-20.00,EUR,AAPL,k-2,", _FEE], 0),
    "a row of an unknown type has it too": ([_BUY, "2025-01-03,mystery,2,-20.00,EUR,AAPL,k-1,", _FEE], [_BUY, "2025-01-03,mystery,2,-20.00,EUR,AAPL,k-2,", _FEE], 0),
    "a row with a bad date has it too": ([_BUY, "2025-02-31,BUY,2,-20.00,EUR,AAPL,k-1,", _FEE], [_BUY, "2025-02-31,BUY,2,-20.00,EUR,AAPL,k-2,", _FEE], 0),
    "the named operation was refused": (["2025-01-02,BUY,1,,EUR,AAPL,k-1,", _FEE], [_BUY, _FEE], 0),
    "the named row is a fee": (["2025-01-02,FEE,,-10.00,EUR,AAPL,k-1,", _FEE], [_BUY, _FEE], 0),
    "the named row is an adjustment": (["2025-01-02,adjustment,1,,,AAPL,k-1,", _FEE], [_BUY, _FEE], 0),
    "the charge names another asset": ([_BUY, "2025-01-09,FEE,,-1.00,EUR,MSFT,,k-1"], [_BUY, "2025-01-09,FEE,,-1.00,EUR,AAPL,,k-1"], 0),
}


class TestUnlinkedParentRef:
    @pytest.mark.parametrize("case", UNLINKED_CASES)
    def test_the_charge_stays_free_and_says_so(self, tmp_path: Path, case: str):
        lines = UNLINKED_CASES[case][0]
        out = _parse(tmp_path, _csv(HEADER, *lines))

        charge = _rows(out)[-1]
        own_asset = lines[-1].split(",")[5] or None
        assert (charge[0], charge[1], charge[4], charge[5]) == ("FEE", "2025-01-09", own_asset, None)
        assert [tx.parent_ref for tx in out.transactions] == [None] * len(out.transactions)
        assert _cost_notices(out) == [(UNLINKED, {"row": len(lines) + 1, "value": lines[-1].split(",")[7]})]

    @pytest.mark.parametrize("case", UNLINKED_CASES)
    def test_the_same_file_without_the_defect_links_it(self, tmp_path: Path, case: str):
        """The control of the case above: without it, «free» would hold on a plugin that links nothing."""
        _, lines, parent = UNLINKED_CASES[case]
        out = _parse(tmp_path, _csv(HEADER, *lines))

        charge = _rows(out)[-1]
        assert (charge[0], charge[4], charge[5]) == ("FEE", "AAPL", parent)
        assert _cost_notices(out) == []
        _assert_no_user_ref(out, "k-1", "k-2")


# What the samples of the plugin give besides their rows, read at HEAD e8ec9981d: (todos, warnings as (code, row text)).
SAMPLES: dict[str, Tuple[List[Tuple[int, str]], List[Tuple[str, str]]]] = {
    "generic_dates.csv": ([(5, "corporate_action"), (6, "corporate_action")], []),
    "generic_multilang.csv": ([], []),
    "generic_no_asset.csv": ([], []),
    "generic_simple.csv": ([(12, "corporate_action"), (13, "corporate_action")], []),
    "generic_types.csv": ([], []),
    "generic_with_assets.csv": ([], []),
    # Lane K3b-L: rows 5 and 6 were plain strings (``legacy``)
    "generic_with_warnings.csv": ([], [("date_unreadable", "Row 4"), ("generic_type_unknown", "Row 5"), ("generic_date_empty", "Row 6")]),
}


class TestSamplesAreUnchanged:
    """Guards, green before 1.2.0 too: no sample has any of the four headers."""

    @pytest.mark.parametrize("sample", SAMPLES)
    def test_the_sample_gives_what_the_previous_version_gave(self, sample: str):
        todos, warnings = SAMPLES[sample]
        previous = load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID)
        out = _plugin().parse(SampleDir() / sample, BROKER_ID)

        assert previous.transactions, f"presence barrier: the snapshot of {sample} holds no row"
        assert changes_besides_links(previous.transactions, out.transactions) == []
        assert [(tx.ref, tx.parent_ref) for tx in out.transactions] == [(None, None)] * len(previous.transactions)
        assert out.extracted_assets == previous.extracted_assets
        assert out.validation_issues == []
        assert [(todo.tx_index, todo.reason_code) for todo in out.field_todos] == todos
        assert [(notice.code, notice.message.split(":")[0]) for notice in out.warnings] == warnings

    @pytest.mark.asyncio
    @pytest.mark.parametrize("sample", SAMPLES)
    async def test_reimporting_the_sample_adds_nothing(self, sample: str):
        await assert_sample_reimport_adds_nothing(_plugin(), sample)

    def test_the_snapshots_are_of_the_day_before_the_change(self):
        taken = {(load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID).plugin_version, load_previous_snapshot(PLUGIN_CODE, sample, BROKER_ID).source_head) for sample in SAMPLES}
        assert taken == {("1.1.0", "e8ec9981d")}


class TestNoValidTransactions:
    """Lane K3b-L: a file with no row it can import says so with the shared coded notice, never a plain string (``legacy``)."""

    def test_a_file_with_no_valid_row_has_the_coded_notice(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(HEADER, "2025-04-01,Zorglub,0,10.00,EUR,,,"))

        assert out.transactions == []
        found = [notice for notice in out.warnings if notice.code == "no_valid_transactions"]
        assert [(notice.severity, notice.message, notice.context) for notice in found] == [("warning", "No valid transactions found in file", None)], [(n.code, n.message) for n in out.warnings]
        assert [notice.code for notice in out.warnings if notice.code == "legacy"] == []

    def test_a_file_with_a_valid_row_has_none(self, tmp_path: Path):
        """The control: one good row, and the notice is gone."""
        out = _parse(tmp_path, _csv(HEADER, "2025-04-01,DEPOSIT,0,10.00,EUR,,,"))

        assert len(out.transactions) == 1
        assert [notice.code for notice in out.warnings] == []


def test_a_notice_names_the_line_of_the_file_blank_lines_counted(tmp_path: Path):
    """RED before the change: the blank line moved the number of every row after it by one."""
    out = _parse(tmp_path, _csv(HEADER, "2025-03-05,deposit,,10,EUR,,,", "", "31/31/2025,deposit,,10,EUR,,,"))

    assert [(notice.context or {}).get("row") for notice in out.warnings if notice.code == "date_unreadable"] == [4]


class TestACodeThatIsNoCurrency:
    """A row in a code nobody has was already refused with a notice of its own. The strict rule adds ISO 4217's «no currency» (XXX), a
    currency's name and its number. RED before the change for these three: a row in «XXX» was imported in it, the others were validation
    issues that left their security behind."""

    CODES = ("ZZZ", "XXX", "EURO", "978")

    @staticmethod
    def _assert_refused(out: BRIMParseOutput, row: int, code: str) -> None:
        assert out.validation_issues == [], f"a notice, not an issue: {out.validation_issues}"
        [notice] = [notice for notice in out.warnings if notice.code == "generic_row_refused"]
        assert notice.context["row"] == row
        assert code in notice.context["value"], "the reason names the code"
        assert [other.code for other in out.warnings] == ["generic_row_refused"]

    @pytest.mark.parametrize("code", CODES)
    def test_the_currency_of_the_amount(self, tmp_path: Path, code: str):
        out = _parse(tmp_path, _csv(HEADER, "2025-01-02,BUY,1,-10.00,EUR,AAPL,,", f"2025-01-03,BUY,1,-20.00,{code},MSFT,,", "2025-01-04,BUY,1,-30.00,EUR,AAPL,,"))

        assert _rows(out) == [_row("BUY", "2025-01-02", "-10.00", "AAPL"), _row("BUY", "2025-01-04", "-30.00", "AAPL")]
        self._assert_refused(out, 3, code)
        assert [asset.extracted_symbol for asset in out.extracted_assets.values()] == ["AAPL"], "the security of a refused row is not offered"

    @pytest.mark.parametrize("code", CODES)
    def test_the_currency_of_the_cost_basis(self, tmp_path: Path, code: str):
        header = "date,type,quantity,asset,cost_basis,cost_basis_currency"
        out = _parse(tmp_path, _csv(header, "2025-01-02,ADJUSTMENT,1,AAPL,5,EUR", f"2025-01-03,ADJUSTMENT,1,AAPL,5,{code}", "2025-01-04,ADJUSTMENT,1,AAPL,7,EUR"))

        assert [(tx.date.isoformat(), tx.cost_basis_override.code, tx.cost_basis_override.amount) for tx in out.transactions] == [("2025-01-02", "EUR", Decimal("5")), ("2025-01-04", "EUR", Decimal("7"))]
        self._assert_refused(out, 3, code)
