"""
Test Suite: the generic CSV learns the FX_CONVERSION pairs, the tags, the cost basis and the asset columns (PV-X0)

Plugin ``broker_generic_csv``, version stays 1.2.0. Eight headers more, matched like K3's (trimmed, any case, NO alias):
``link``, ``tags``, ``cost_basis``, ``cost_basis_currency``, ``cost_basis_mode``, ``asset_isin``, ``asset_symbol``,
``asset_name``. ``isin``, ``symbol``, ``ticker``, ``name`` stay aliases of the old ``asset`` column, guessed as before.

- FX_CONVERSION rows: two rows with the same ``link`` text are the two legs of one conversion (same ``link_uuid``, a uuid5 of
  the text), a row alone (or a third one, or a leg whose partner failed) is not imported and says so. TRANSFER and
  CASH_TRANSFER rows are pairs between two brokers: they are not imported and the notice says what to do instead;
- ``tags`` (split on ``|`` and ``,``), ``cost_basis`` / ``cost_basis_currency`` / ``cost_basis_mode`` (the per-unit cost an
  incoming ADJUSTMENT or a REWARD carries, so it gets no todo), and ``asset_isin`` / ``asset_symbol`` / ``asset_name`` (the
  identifiers of the asset, without guessing);
- six coded notices (``generic_*``), asserted by ``code`` and ``context``, each worded in EN/IT/FR/ES under
  ``importWizard.brimNotice.<code>`` and carrying the English sentence as its ``message``.
- lane K3b-L (still 1.2.0, one bump per release): the four row errors that were plain strings (code ``legacy``) are coded too: an empty date, an empty type, a type the
  plugin does not know, and any other row it cannot read (``generic_row_refused``, the reason as ``value``). Not ``RowSkips``: the user writes
  this file, so there is no broker to report.

Cases the spec left open, read the simplest way (the lane owner can overrule them):

1. The English catalogue text is the plugin's sentence in its ICU form: an apostrophe that touches a placeholder is doubled
   (``'{link}'`` is ``''{link}''``), as ``dashboard`` already does for ``''{year}``, because ICU reads ``'{`` as an escape and the
   user would see ``{link}`` unfilled. No other change: ``{key}`` stays ``{key}``, nothing is a plural. The translations must
   double it too.
2. A ``cost_basis_mode`` without a ``cost_basis`` imports the row and leaves its todo; what the row's own ``cost_basis_mode``
   field then holds is not pinned.
3. A FEE or TAX row whose ``parent_ref`` names a ``ref`` of an FX_CONVERSION row that was removed (not a pair) stays free
   with the ``cost_ref_unlinked`` notice: it never crashes the parse.
4. A ``link`` on a TRANSFER or CASH_TRANSFER row is not read at all (those rows are not imported): no ``generic_link_ignored``.
5. Two rows share an asset by the first available of ISIN, symbol, name of their DIRECT columns; a row with only the old
   ``asset`` column keeps its identifier string as key. A direct symbol and an old ``asset`` text that look alike are not
   compared.
6. The ISIN is compared after upper-casing (the stored value), the name as written.

Guards, green before the change (marked ``GUARD`` in their docstring): the old ``asset`` column and its guess, the headers
that are NOT aliases, the other types untouched. Every other test is red until the feature exists.

PURE: no server, no database; every file is written in ``tmp_path`` with invented values, except the new sample (written
after the code), which is read from the plugin folder.
"""

from __future__ import annotations

import re
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

from backend.app.config import PROJECT_ROOT  # noqa: F401  (puts the project on sys.path as the other suites do)
from backend.app.db.models import TransactionType
from backend.app.schemas.brim import FAKE_ASSET_ID_BASE, BRIMNotice, BRIMParseOutput
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.test_scripts.brim_charge_links import assert_charge_link_structure, assert_expected_charge_links
from backend.test_scripts.brim_samples import SampleDir
from scripts.i18n_catalog import flatten, load_catalog

PLUGIN_CODE = "broker_generic_csv"
BROKER_ID = 7
UI_LANGUAGES = ("en", "it", "fr", "es")
NEW_SAMPLE = "generic_fx_tags_cost.csv"

PAIR_BETWEEN_BROKERS = "generic_pair_between_brokers"
FX_LINK_MISSING = "generic_fx_link_missing"
FX_NOT_A_PAIR = "generic_fx_link_not_a_pair"
LINK_IGNORED = "generic_link_ignored"
MODE_UNKNOWN = "generic_cost_basis_mode_unknown"
COST_UNREADABLE = "generic_cost_basis_unreadable"
# Lane K3b-L: the row errors that were plain strings
DATE_EMPTY = "generic_date_empty"
TYPE_EMPTY = "generic_type_empty"
TYPE_UNKNOWN = "generic_type_unknown"
ROW_REFUSED = "generic_row_refused"
UNLINKED = "cost_ref_unlinked"
NEW_CODES = (PAIR_BETWEEN_BROKERS, FX_LINK_MISSING, FX_NOT_A_PAIR, LINK_IGNORED, MODE_UNKNOWN, COST_UNREADABLE, DATE_EMPTY, TYPE_EMPTY, TYPE_UNKNOWN, ROW_REFUSED)

#: code -> (the keys of its context, its English sentence as the plugin words it).
NOTICE_TEXT: Dict[str, Tuple[Tuple[str, ...], str]] = {
    PAIR_BETWEEN_BROKERS: (
        ("row", "type"),
        "Row {row}: a {type} is a pair between two brokers, which the Generic CSV does not read. Import it as two single rows (ADJUSTMENT, or WITHDRAWAL and DEPOSIT), one in each broker, and link them afterwards with the suggestions of the bulk transactions.",
    ),
    FX_LINK_MISSING: (("row",), "Row {row}: an FX_CONVERSION row needs a link. Write the same link on its two rows."),
    FX_NOT_A_PAIR: (
        ("link", "count", "rows"),
        "Rows {rows}: the link '{link}' does not name exactly two FX_CONVERSION rows, so none of them is imported. Give the same link to the two rows of one conversion.",
    ),
    LINK_IGNORED: (("row", "type"), "Row {row}: the link column is read only on an FX_CONVERSION row, not on a {type} row; it is ignored."),
    MODE_UNKNOWN: (("row", "value"), "Row {row}: the cost_basis_mode '{value}' is not auto, auto-detail or manual, so the row is not imported."),
    COST_UNREADABLE: (("row", "value"), "Row {row}: the cost_basis '{value}' is not a number, so the row is not imported."),
    DATE_EMPTY: (("row",), "Row {row}: the date is empty, so the row is not imported."),
    TYPE_EMPTY: (("row",), "Row {row}: the type is empty, so the row is not imported."),
    TYPE_UNKNOWN: (("row", "value"), "Row {row}: the type '{value}' is not one the Generic CSV knows, so the row is not imported."),
    ROW_REFUSED: (("row", "value"), "Row {row}: the row cannot be read ({value}), so it is not imported."),
}

FX_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "librefolio:brim:broker_generic_csv:fx-pair")

FX_TYPE_NAMES = ("fx_conversion", "FX_CONVERSION", "fx conversion", "currency exchange", "cambio valuta", "conversion de devises", "cambio de divisas")
CASH_TRANSFER_NAMES = ("cash_transfer", "CASH_TRANSFER", "cash transfer", "trasferimento di contanti", "transfert d'espèces", "transferencia de efectivo")
TRANSFER_NAMES = ("transfer", "trasferimento", "transfer_in", "transfer_out")

FX_HEADER = "date,type,amount,currency,link"
ADJ_HEADER = "date,type,quantity,asset,cost_basis,cost_basis_currency,cost_basis_mode"


def fx_uuid(link: str) -> str:
    return str(uuid.uuid5(FX_NAMESPACE, link))


def _plugin() -> BRIMProvider:
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(PLUGIN_CODE)
    assert plugin is not None, f"no BRIM plugin is registered as {PLUGIN_CODE}"
    return plugin


def _parse(tmp_path: Path, text: str, name: str = "generic-columns.csv") -> BRIMParseOutput:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return _plugin().parse(path, BROKER_ID)


def _csv(header: str, *lines: str) -> str:
    return "\n".join((header, *lines)) + "\n"


def _notices(out: BRIMParseOutput, code: str) -> List[BRIMNotice]:
    return [notice for notice in out.warnings if notice.code == code]


def _contexts(out: BRIMParseOutput, code: str) -> List[Dict[str, Any]]:
    """The contexts of the notices of ``code``, after checking their shape: a warning, no evidence, plain int/str values."""
    found = _notices(out, code)
    for notice in found:
        assert notice.severity == "warning", (code, notice.severity)
        assert notice.evidence == [], (code, notice.evidence)
        assert notice.context, (code, "no context")
        assert all(isinstance(value, (int, str)) for value in notice.context.values()), (code, notice.context)
    return sorted((notice.context or {} for notice in found), key=lambda context: str(context.get("row", context.get("rows", ""))))


def _codes(out: BRIMParseOutput) -> List[str]:
    """Every notice code of the output, sorted: a refused row must be a coded notice, never a bare string (code ``legacy``)."""
    return sorted(notice.code for notice in out.warnings)


def _types(out: BRIMParseOutput) -> List[str]:
    return [tx.type.value for tx in out.transactions]


def _only(out: BRIMParseOutput, kind: TransactionType) -> List[TXCreateItem]:
    return [tx for tx in out.transactions if tx.type == kind]


def _todos(out: BRIMParseOutput) -> List[Tuple[int, str]]:
    return [(todo.tx_index, todo.reason_code) for todo in out.field_todos]


def _info(out: BRIMParseOutput, tx: TXCreateItem) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """The (isin, symbol, name) the output extracted for the asset of ``tx``."""
    assert tx.asset_id is not None, "the row has no asset"
    info = out.extracted_assets[tx.asset_id]
    return info.extracted_isin, info.extracted_symbol, info.extracted_name


def _cost(tx: TXCreateItem) -> Optional[Tuple[str, Decimal]]:
    return None if tx.cost_basis_override is None else (tx.cost_basis_override.code, tx.cost_basis_override.amount)


def _parents(out: BRIMParseOutput) -> List[Optional[int]]:
    """For each transaction, the position of its parent in the output (``None`` for a free one)."""
    position = {tx.ref: index for index, tx in enumerate(out.transactions) if tx.ref}
    return [position[tx.parent_ref] if tx.parent_ref else None for tx in out.transactions]


def _fx_pair(link: str, first: str = "-1000.00,EUR", second: str = "1090.00,USD", kind: str = "FX_CONVERSION", day: str = "2025-04-01") -> List[str]:
    return [f"{day},{kind},{first},{link}", f"{day},{kind},{second},{link}"]


# ─── the type names ───────────────────────────────────────────────────────────────────────────────────────────────────


class TestFxConversionTypeNames:
    @pytest.mark.parametrize("name", FX_TYPE_NAMES)
    def test_every_name_reads_as_an_fx_conversion_pair(self, tmp_path: Path, name: str):
        out = _parse(tmp_path, _csv(FX_HEADER, "2025-03-31,DEPOSIT,5.00,EUR,", *_fx_pair("pair-1", kind=name)))

        assert _types(out) == ["DEPOSIT", "FX_CONVERSION", "FX_CONVERSION"], f"presence barrier: the control and the two legs; warnings: {_codes(out)}"
        assert out.validation_issues == []
        assert _codes(out) == []

    def test_a_row_of_an_unknown_type_is_the_unknown_type_notice(self, tmp_path: Path):
        """A type name that is in no list is not read as an FX conversion: it is the row error ``generic_type_unknown`` (a plain string,
        code ``legacy``, until lane K3b-L)."""
        out = _parse(tmp_path, _csv("date,type,amount,currency", "2025-03-31,DEPOSIT,5.00,EUR", "2025-04-01,fx exchange,-5.00,EUR"))

        assert _types(out) == ["DEPOSIT"]
        assert _codes(out) == [TYPE_UNKNOWN]
        assert _contexts(out, TYPE_UNKNOWN) == [{"row": 3, "value": "fx exchange"}]


class TestPairsBetweenBrokers:
    @pytest.mark.parametrize("name", CASH_TRANSFER_NAMES)
    def test_a_cash_transfer_row_is_not_imported_and_says_what_to_do(self, tmp_path: Path, name: str):
        out = _parse(tmp_path, _csv("date,type,amount,currency", "2025-03-31,DEPOSIT,5.00,EUR", f"2025-04-01,{name},-100.00,EUR", f"2025-04-01,{name},100.00,EUR"))

        assert _types(out) == ["DEPOSIT"], f"presence barrier: the control row is the only one imported; warnings: {_codes(out)}"
        assert _contexts(out, PAIR_BETWEEN_BROKERS) == [{"row": 3, "type": "CASH_TRANSFER"}, {"row": 4, "type": "CASH_TRANSFER"}]
        assert _codes(out) == [PAIR_BETWEEN_BROKERS] * 2

    @pytest.mark.parametrize("name", TRANSFER_NAMES)
    def test_a_transfer_row_is_not_imported_and_says_what_to_do(self, tmp_path: Path, name: str):
        out = _parse(tmp_path, _csv("date,type,quantity,amount,currency,asset", "2025-03-31,BUY,1,-10.00,EUR,AAPL", f"2025-04-01,{name},5,,,AAPL"))

        assert _types(out) == ["BUY"], f"presence barrier: the control row is imported; warnings: {_codes(out)}"
        assert _contexts(out, PAIR_BETWEEN_BROKERS) == [{"row": 3, "type": "TRANSFER"}]
        assert _codes(out) == [PAIR_BETWEEN_BROKERS]

    def test_the_transfer_row_still_leaves_its_asset(self, tmp_path: Path):
        """The rows of a TRANSFER leave their fake asset in ``extracted_assets`` exactly as 1.1.0 did (the order of the checks is
        not changed). The notice is the barrier: this is red until the notice exists, and then pins the asset."""
        out = _parse(tmp_path, _csv("date,type,quantity,amount,currency,asset", "2025-03-31,BUY,1,-10.00,EUR,MSFT", "2025-04-01,transfer,5,,,AAPL"))

        assert _contexts(out, PAIR_BETWEEN_BROKERS) == [{"row": 3, "type": "TRANSFER"}]
        assert sorted(info.extracted_symbol or "" for info in out.extracted_assets.values()) == ["AAPL", "MSFT"]

    def test_the_transfer_asset_is_left_as_before(self, tmp_path: Path):
        """GUARD: green before the change, the asset of a refused TRANSFER row is extracted."""
        out = _parse(tmp_path, _csv("date,type,quantity,amount,currency,asset", "2025-03-31,BUY,1,-10.00,EUR,MSFT", "2025-04-01,transfer,5,,,AAPL"))

        assert sorted(info.extracted_symbol or "" for info in out.extracted_assets.values()) == ["AAPL", "MSFT"]


# ─── FX pairs ─────────────────────────────────────────────────────────────────────────────────────────────────────────


class TestFxPairs:
    def test_two_rows_with_one_link_are_one_conversion(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(FX_HEADER, *_fx_pair("pair-1")))

        legs = _only(out, TransactionType.FX_CONVERSION)
        assert len(legs) == 2, f"presence barrier: both legs are imported; warnings {_codes(out)}"
        assert [(tx.cash.amount, tx.cash.code) for tx in legs if tx.cash] == [(Decimal("-1000.00"), "EUR"), (Decimal("1090.00"), "USD")]
        assert {tx.quantity for tx in legs} == {Decimal("0")}
        assert {tx.asset_id for tx in legs} == {None}
        assert {str(tx.link_uuid) for tx in legs} == {fx_uuid("pair-1")}
        assert {tx.broker_id for tx in legs} == {BROKER_ID}
        assert (out.validation_issues, _codes(out), out.field_todos) == ([], [], [])
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_the_uuid_is_stable_and_follows_the_link_text(self, tmp_path: Path):
        text = _csv(FX_HEADER, *_fx_pair("pair-1"), *_fx_pair("pair-2", day="2025-04-02"))
        first, second = _parse(tmp_path, text, "a.csv"), _parse(tmp_path, text, "b.csv")

        assert [str(tx.link_uuid) for tx in first.transactions] == [str(tx.link_uuid) for tx in second.transactions]
        assert [str(tx.link_uuid) for tx in first.transactions] == [fx_uuid("pair-1")] * 2 + [fx_uuid("pair-2")] * 2
        assert fx_uuid("pair-1") != fx_uuid("pair-2")

    def test_the_link_text_is_stripped_and_case_sensitive(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(FX_HEADER, "2025-04-01,FX_CONVERSION,-10.00,EUR,  Ab ", "2025-04-01,FX_CONVERSION,11.00,USD,Ab", "2025-04-02,FX_CONVERSION,-20.00,EUR,ab", "2025-04-02,FX_CONVERSION,22.00,USD,ab"))

        assert [str(tx.link_uuid) for tx in out.transactions] == [fx_uuid("Ab")] * 2 + [fx_uuid("ab")] * 2, _codes(out)

    def test_the_legs_may_be_apart_and_in_any_order(self, tmp_path: Path):
        out = _parse(tmp_path, _csv("date,type,amount,currency,link", "2025-04-01,fx_conversion,1090.00,USD,k", "2025-04-02,DEPOSIT,5.00,EUR,", "2025-04-03,fx_conversion,-1000.00,EUR,k"))

        assert _types(out) == ["FX_CONVERSION", "DEPOSIT", "FX_CONVERSION"]
        assert {str(tx.link_uuid) for tx in _only(out, TransactionType.FX_CONVERSION)} == {fx_uuid("k")}
        assert _codes(out) == []

    def test_a_pair_beside_a_row_alone_keeps_the_pair(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(FX_HEADER, *_fx_pair("good"), "2025-04-05,FX_CONVERSION,-5.00,EUR,alone"))

        legs = _only(out, TransactionType.FX_CONVERSION)
        assert {str(tx.link_uuid) for tx in legs} == {fx_uuid("good")}, "presence barrier: the good pair survives"
        assert len(legs) == 2
        assert _contexts(out, FX_NOT_A_PAIR) == [{"link": "alone", "count": 1, "rows": "4"}]


class TestFxLinkMissing:
    def test_an_empty_link_cell_refuses_the_row(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(FX_HEADER, "2025-03-31,DEPOSIT,5.00,EUR,", "2025-04-01,FX_CONVERSION,-10.00,EUR,", *_fx_pair("good", day="2025-04-02")))

        assert _types(out) == ["DEPOSIT", "FX_CONVERSION", "FX_CONVERSION"], f"presence barrier: the control and the good pair; warnings {_codes(out)}"
        assert _contexts(out, FX_LINK_MISSING) == [{"row": 3}]
        assert _codes(out) == [FX_LINK_MISSING]

    def test_a_file_without_a_link_column_refuses_every_fx_row(self, tmp_path: Path):
        out = _parse(tmp_path, _csv("date,type,amount,currency", "2025-03-31,DEPOSIT,5.00,EUR", "2025-04-01,FX_CONVERSION,-10.00,EUR", "2025-04-01,FX_CONVERSION,11.00,USD"))

        assert _types(out) == ["DEPOSIT"], f"presence barrier: the control is imported; warnings {_codes(out)}"
        assert _contexts(out, FX_LINK_MISSING) == [{"row": 3}, {"row": 4}]
        assert _codes(out) == [FX_LINK_MISSING] * 2

    def test_a_blank_link_cell_is_an_empty_one(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(FX_HEADER, "2025-03-31,DEPOSIT,5.00,EUR,", "2025-04-01,FX_CONVERSION,-10.00,EUR,   "))

        assert _types(out) == ["DEPOSIT"]
        assert _contexts(out, FX_LINK_MISSING) == [{"row": 3}]


class TestFxLinkNotAPair:
    def test_a_row_alone(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(FX_HEADER, "2025-03-31,DEPOSIT,5.00,EUR,", "2025-04-01,FX_CONVERSION,-10.00,EUR,solo"))

        assert _types(out) == ["DEPOSIT"], f"presence barrier: the control is imported; warnings {_codes(out)}"
        assert _contexts(out, FX_NOT_A_PAIR) == [{"link": "solo", "count": 1, "rows": "3"}]
        assert _codes(out) == [FX_NOT_A_PAIR]

    def test_three_rows_none_is_imported(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(FX_HEADER, "2025-03-31,DEPOSIT,5.00,EUR,", "2025-04-01,FX_CONVERSION,-10.00,EUR,trio", "2025-04-02,DEPOSIT,6.00,EUR,", "2025-04-03,FX_CONVERSION,11.00,USD,trio", "2025-04-04,FX_CONVERSION,1.00,CHF,trio"),
        )

        assert _types(out) == ["DEPOSIT", "DEPOSIT"], f"presence barrier: the controls are imported; warnings {_codes(out)}"
        assert _contexts(out, FX_NOT_A_PAIR) == [{"link": "trio", "count": 3, "rows": "3, 5, 6"}]
        assert _codes(out) == [FX_NOT_A_PAIR]

    def test_the_link_is_reported_as_written_without_its_spaces(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(FX_HEADER, "2025-03-31,DEPOSIT,5.00,EUR,", "2025-04-01,FX_CONVERSION,-10.00,EUR,  Solo X  "))

        assert _contexts(out, FX_NOT_A_PAIR) == [{"link": "Solo X", "count": 1, "rows": "3"}]

    def test_a_pair_whose_other_leg_failed_loses_the_survivor_too(self, tmp_path: Path):
        """The leg with no amount fails its own validation (it keeps that issue); the other one, valid alone, is removed with the
        notice of count 1, because the pair is not whole."""
        out = _parse(tmp_path, _csv(FX_HEADER, "2025-03-31,DEPOSIT,5.00,EUR,", "2025-04-01,FX_CONVERSION,-10.00,EUR,half", "2025-04-01,FX_CONVERSION,,,half"))

        assert _types(out) == ["DEPOSIT"], f"presence barrier: the control is imported; warnings {_codes(out)}, issues {out.validation_issues}"
        assert {issue.row for issue in out.validation_issues} == {4}
        assert _contexts(out, FX_NOT_A_PAIR) == [{"link": "half", "count": 1, "rows": "3"}]
        assert _codes(out) == [FX_NOT_A_PAIR]

    def test_each_wrong_link_has_its_own_notice_and_a_good_pair_survives(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(FX_HEADER, "2025-04-01,FX_CONVERSION,-1.00,EUR,aa", "2025-04-01,FX_CONVERSION,-2.00,EUR,bb", *_fx_pair("good"), "2025-04-02,FX_CONVERSION,3.00,USD,bb", "2025-04-03,FX_CONVERSION,-4.00,EUR,cc", "2025-04-04,FX_CONVERSION,5.00,CHF,bb"),
        )

        assert {str(tx.link_uuid) for tx in out.transactions} == {fx_uuid("good")}, f"presence barrier: only the good pair is left; warnings {_codes(out)}"
        assert len(out.transactions) == 2
        assert _contexts(out, FX_NOT_A_PAIR) == [
            {"link": "aa", "count": 1, "rows": "2"},
            {"link": "bb", "count": 3, "rows": "3, 6, 8"},
            {"link": "cc", "count": 1, "rows": "7"},
        ]


class TestOrphanRemovalKeepsThePositions:
    def test_a_todo_still_points_at_its_own_transaction(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,currency,asset,link",
                "2025-04-01,FX_CONVERSION,,-100.00,EUR,,ok",
                "2025-04-01,FX_CONVERSION,,110.00,USD,,ok",
                "2025-04-02,FX_CONVERSION,,-50.00,EUR,,lone",
                "2025-04-03,ADJUSTMENT,3,,,ACME,",
                "2025-04-04,REWARD,2,,,ETH,",
            ),
        )

        assert _types(out) == ["FX_CONVERSION", "FX_CONVERSION", "ADJUSTMENT", "REWARD"], f"presence barrier: the pair, then the two rows after the removed one; warnings {_codes(out)}"
        assert _contexts(out, FX_NOT_A_PAIR) == [{"link": "lone", "count": 1, "rows": "4"}]
        assert _todos(out) == [(2, "corporate_action"), (3, "reward_value")]
        for todo in out.field_todos:
            assert out.transactions[todo.tx_index].asset_id is not None, "the todo points at a row with an asset"
        assert [out.transactions[todo.tx_index].type for todo in out.field_todos] == [TransactionType.ADJUSTMENT, TransactionType.REWARD]

    def test_a_charge_listed_after_the_removed_row_links_to_its_buy(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,currency,asset,link,ref,parent_ref,fee",
                "2025-04-01,FX_CONVERSION,,-100.00,EUR,,lone,,,",
                "2025-04-02,BUY,5,-500.00,USD,MSFT,,order-1,,1.00",
                "2025-04-03,FEE,,-1.50,USD,,,,order-1,",
            ),
        )

        assert _types(out) == ["BUY", "FEE", "FEE"], f"presence barrier: the BUY and its two charges; warnings {_codes(out)}"
        assert _contexts(out, FX_NOT_A_PAIR) == [{"link": "lone", "count": 1, "rows": "2"}]
        assert_charge_link_structure(out, PLUGIN_CODE)
        assert _parents(out) == [None, 0, 0]
        assert_expected_charge_links(
            out,
            PLUGIN_CODE,
            linked=[(("FEE", "2025-04-02", "-1.00", "USD", "MSFT"), ("BUY", "2025-04-02", "-500.00", "USD", "MSFT")), (("FEE", "2025-04-03", "-1.50", "USD", "MSFT"), ("BUY", "2025-04-02", "-500.00", "USD", "MSFT"))],
            free=[],
        )

    def test_a_fee_naming_a_removed_leg_stays_free_and_says_so(self, tmp_path: Path):
        """Read the simplest way (see the top of the file): no crash, the usual ``cost_ref_unlinked``."""
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,currency,asset,link,ref,parent_ref",
                "2025-04-01,FX_CONVERSION,,-100.00,EUR,,lone,leg-1,",
                "2025-04-02,BUY,5,-500.00,USD,MSFT,,,",
                "2025-04-03,FEE,,-1.50,USD,,,,leg-1",
            ),
        )

        assert _types(out) == ["BUY", "FEE"], f"presence barrier: the BUY and the fee; warnings {_codes(out)}"
        assert _contexts(out, FX_NOT_A_PAIR) == [{"link": "lone", "count": 1, "rows": "2"}]
        assert _contexts(out, UNLINKED) == [{"row": 4, "value": "leg-1"}]
        assert _parents(out) == [None, None]


class TestAChargeOnAnFxLeg:
    def test_a_fee_naming_a_leg_stays_free(self, tmp_path: Path):
        """Rule 8 of ``services/transactions/charges.py``: no charge on a leg of a pair. The legs are whole, the fee stays free."""
        out = _parse(
            tmp_path,
            _csv(
                "date,type,amount,currency,link,ref,parent_ref",
                "2025-04-01,FX_CONVERSION,-1000.00,EUR,pair-1,leg-1,",
                "2025-04-01,FX_CONVERSION,1090.00,USD,pair-1,,",
                "2025-04-02,FEE,-2.00,EUR,,,leg-1",
            ),
        )

        assert _types(out) == ["FX_CONVERSION", "FX_CONVERSION", "FEE"], f"presence barrier: both legs and the fee are there; warnings {_codes(out)}"
        assert {str(tx.link_uuid) for tx in _only(out, TransactionType.FX_CONVERSION)} == {fx_uuid("pair-1")}
        assert [tx.parent_ref for tx in out.transactions] == [None, None, None]
        assert _contexts(out, UNLINKED) == [{"row": 4, "value": "leg-1"}]
        assert _codes(out) == [UNLINKED]
        assert_charge_link_structure(out, PLUGIN_CODE)


# ─── the link column on the other types ───────────────────────────────────────────────────────────────────────────────


class TestLinkOnOtherTypes:
    @pytest.mark.parametrize(("line", "kind"), [("2025-04-02,BUY,1,-10.00,EUR,AAPL,stray", "BUY"), ("2025-04-02,DEPOSIT,,10.00,EUR,,stray", "DEPOSIT"), ("2025-04-02,DIVIDEND,,3.00,EUR,AAPL,stray", "DIVIDEND")])
    def test_the_link_is_ignored_and_the_row_imported(self, tmp_path: Path, line: str, kind: str):
        out = _parse(tmp_path, _csv("date,type,quantity,amount,currency,asset,link", "2025-04-01,DEPOSIT,,5.00,EUR,,", line))

        assert _types(out) == ["DEPOSIT", kind], f"presence barrier: the row with the stray link is imported; warnings {_codes(out)}"
        assert [tx.link_uuid for tx in out.transactions] == [None, None]
        assert _contexts(out, LINK_IGNORED) == [{"row": 3, "type": kind}]
        assert _codes(out) == [LINK_IGNORED]

    def test_a_fee_with_a_stray_link_stays_linkable_by_its_parent_ref(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv("date,type,quantity,amount,currency,asset,ref,parent_ref,link", "2025-04-01,BUY,5,-500.00,USD,MSFT,k-1,,", "2025-04-02,FEE,,-1.50,USD,,,k-1,zzz"),
        )

        assert _types(out) == ["BUY", "FEE"]
        assert _parents(out) == [None, 0]
        assert [tx.link_uuid for tx in out.transactions] == [None, None]
        assert _contexts(out, LINK_IGNORED) == [{"row": 3, "type": "FEE"}]
        assert _codes(out) == [LINK_IGNORED]

    def test_an_empty_link_on_another_type_says_nothing(self, tmp_path: Path):
        out = _parse(tmp_path, _csv("date,type,amount,currency,link", "2025-04-01,DEPOSIT,5.00,EUR,", "2025-04-02,DEPOSIT,6.00,EUR,   ", *_fx_pair("pair-1")))

        assert _types(out) == ["DEPOSIT", "DEPOSIT", "FX_CONVERSION", "FX_CONVERSION"], f"presence barrier: the file is read in full; warnings {_codes(out)}"
        assert _codes(out) == []


# ─── tags ─────────────────────────────────────────────────────────────────────────────────────────────────────────────


class TestTags:
    @pytest.mark.parametrize(
        ("cell", "expected"),
        [
            ("growth|2025", ["growth", "2025"]),
            ('"growth,2025"', ["growth", "2025"]),
            ('" growth | 2025 , tax-free ||,"', ["growth", "2025", "tax-free"]),
            ("csv|growth|import|growth", ["growth"]),
            ("Growth|growth", ["Growth", "growth"]),
            ("", []),
            ('" | , "', []),
        ],
    )
    def test_the_cell_is_split_cleaned_and_appended_to_import_and_csv(self, tmp_path: Path, cell: str, expected: List[str]):
        out = _parse(tmp_path, _csv("date,type,amount,currency,tags", f"2025-04-01,DEPOSIT,5.00,EUR,{cell}", "2025-04-02,DEPOSIT,6.00,EUR,marker"))

        assert len(out.transactions) == 2, f"presence barrier: both rows are imported; warnings {_codes(out)}"
        assert out.transactions[0].tags == ["import", "csv", *expected]
        assert out.transactions[1].tags == ["import", "csv", "marker"], "the control row proves the column is read"

    def test_a_file_without_a_tags_column_is_as_before(self, tmp_path: Path):
        """GUARD: ``["import", "csv"]`` exactly."""
        out = _parse(tmp_path, _csv("date,type,amount,currency", "2025-04-01,DEPOSIT,5.00,EUR"))

        assert [tx.tags for tx in out.transactions] == [["import", "csv"]]

    def test_a_column_named_like_an_alias_is_not_read(self, tmp_path: Path):
        """GUARD: no alias (``tag``, ``labels``, ``categories``): the value stays out."""
        out = _parse(tmp_path, _csv("date,type,amount,currency,tag,labels,categories", "2025-04-01,DEPOSIT,5.00,EUR,a,b,c"))

        assert [tx.tags for tx in out.transactions] == [["import", "csv"]]

    def test_the_charges_of_a_row_carry_its_tags_and_a_charge_row_its_own(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,currency,asset,fee,tax,tags",
                "2025-04-01,BUY,5,-500.00,EUR,AAPL,2.00,1.00,growth|2025",
                "2025-04-02,FEE,,-3.00,EUR,AAPL,,,own",
                "2025-04-03,DIVIDEND,,10.00,EUR,AAPL,,1.50,",
            ),
        )

        assert _types(out) == ["BUY", "FEE", "TAX", "FEE", "DIVIDEND", "TAX"], f"presence barrier: the rows and their charges; warnings {_codes(out)}"
        assert [tx.tags for tx in out.transactions] == [
            ["import", "csv", "growth", "2025"],
            ["import", "csv", "growth", "2025"],
            ["import", "csv", "growth", "2025"],
            ["import", "csv", "own"],
            ["import", "csv"],
            ["import", "csv"],
        ]
        assert_charge_link_structure(out, PLUGIN_CODE)

    def test_the_legs_of_a_pair_carry_their_tags(self, tmp_path: Path):
        out = _parse(tmp_path, _csv("date,type,amount,currency,link,tags", "2025-04-01,FX_CONVERSION,-10.00,EUR,p,travel", "2025-04-01,FX_CONVERSION,11.00,USD,p,travel|fx"))

        assert [tx.tags for tx in out.transactions] == [["import", "csv", "travel"], ["import", "csv", "travel", "fx"]]


# ─── cost basis ───────────────────────────────────────────────────────────────────────────────────────────────────────


class TestCostBasis:
    def test_an_incoming_adjustment_with_a_cost_gets_no_todo(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(ADJ_HEADER, "2025-04-01,ADJUSTMENT,3,ACME,12.5,USD,", "2025-04-02,ADJUSTMENT,4,ACME,,,"))

        assert [_cost(tx) for tx in out.transactions] == [("USD", Decimal("12.5")), None], f"presence barrier: both rows are imported; warnings {_codes(out)}, issues {out.validation_issues}"
        assert _todos(out) == [(1, "corporate_action")], "only the row without a cost is asked for it"
        assert out.validation_issues == []
        assert _codes(out) == []

    def test_a_cost_of_zero_is_a_cost(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(ADJ_HEADER, "2025-04-01,ADJUSTMENT,3,ACME,0,EUR,", "2025-04-02,ADJUSTMENT,3,ACME,0.00,,"))

        assert [_cost(tx) for tx in out.transactions] == [("EUR", Decimal("0")), ("EUR", Decimal("0.00"))]
        assert out.field_todos == []

    def test_the_cost_currency_is_upper_cased_else_the_rows(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,asset,cost_basis,cost_basis_currency,currency",
                "2025-04-01,ADJUSTMENT,1,ACME,10,usd,CHF",
                "2025-04-02,ADJUSTMENT,1,ACME,11,,chf",
            ),
        )

        assert [_cost(tx) for tx in out.transactions] == [("USD", Decimal("10")), ("CHF", Decimal("11"))], f"warnings {_codes(out)}"

    def test_without_a_currency_column_the_cost_is_in_eur(self, tmp_path: Path):
        out = _parse(tmp_path, _csv("date,type,quantity,asset,cost_basis", '2025-04-01,ADJUSTMENT,1,ACME,"12,5"'))

        assert [_cost(tx) for tx in out.transactions] == [("EUR", Decimal("12.5"))], f"the comma is a decimal mark; warnings {_codes(out)}"

    def test_a_reward_with_a_value_gets_no_todo(self, tmp_path: Path):
        out = _parse(tmp_path, _csv("date,type,quantity,asset,cost_basis,cost_basis_currency", "2025-04-01,reward,2,ETH,1850.5,USD", "2025-04-02,airdrop,5,SOL,,"))

        assert [_cost(tx) for tx in out.transactions] == [("USD", Decimal("1850.5")), None], f"presence barrier: both rewards are imported; warnings {_codes(out)}"
        assert _todos(out) == [(1, "reward_value")]

    def test_a_reward_without_a_cost_column_is_asked_as_before(self, tmp_path: Path):
        """GUARD: green before the change."""
        out = _parse(tmp_path, _csv("date,type,quantity,asset", "2025-04-01,reward,2,ETH"))

        assert _todos(out) == [(0, "reward_value")]

    @pytest.mark.parametrize(("written", "stored"), [("auto", "auto"), ("AUTO", "auto"), ("Auto-Detail", "auto-detail"), ("manual", "manual"), (" MANUAL ", "manual")])
    def test_the_mode_is_passed_in_lower_case(self, tmp_path: Path, written: str, stored: str):
        out = _parse(tmp_path, _csv(ADJ_HEADER, f"2025-04-01,ADJUSTMENT,3,ACME,10,EUR,{written}"))

        assert [(tx.cost_basis_mode, _cost(tx)) for tx in out.transactions] == [(stored, ("EUR", Decimal("10")))], f"warnings {_codes(out)}, issues {out.validation_issues}"

    def test_an_absent_or_empty_mode_is_none(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(ADJ_HEADER, "2025-04-01,ADJUSTMENT,3,ACME,10,EUR,", "2025-04-02,ADJUSTMENT,3,ACME,10,EUR,manual"))

        assert [tx.cost_basis_mode for tx in out.transactions] == [None, "manual"], "the second row proves the mode column is read; no automatic manual on the first"

    def test_an_unknown_mode_refuses_the_row(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(ADJ_HEADER, "2025-04-01,ADJUSTMENT,3,ACME,10,EUR,manual", "2025-04-02,ADJUSTMENT,3,ACME,10,EUR,Manuel"))

        assert [tx.cost_basis_mode for tx in out.transactions] == ["manual"], f"presence barrier: the valid row is imported; warnings {_codes(out)}"
        assert _contexts(out, MODE_UNKNOWN) == [{"row": 3, "value": "Manuel"}]
        assert _codes(out) == [MODE_UNKNOWN]
        assert _todos(out) == [], "no todo for a row that is not imported"

    def test_a_mode_without_a_cost_does_not_remove_the_todo(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(ADJ_HEADER, "2025-04-01,ADJUSTMENT,3,ACME,,,manual", "2025-04-02,ADJUSTMENT,3,ACME,5,EUR,auto"))

        assert _types(out) == ["ADJUSTMENT", "ADJUSTMENT"], f"presence barrier: both rows are imported; warnings {_codes(out)}, issues {out.validation_issues}"
        assert out.transactions[1].cost_basis_mode == "auto", "the mode column is read (the second row is the control)"
        assert _cost(out.transactions[0]) is None
        assert _todos(out) == [(0, "corporate_action")]

    @pytest.mark.parametrize("cell", ["abc", "n/a", "nan", "inf"])
    def test_a_cost_that_is_not_a_number_refuses_the_row(self, tmp_path: Path, cell: str):
        out = _parse(tmp_path, _csv(ADJ_HEADER, "2025-04-01,ADJUSTMENT,3,ACME,10,EUR,", f"2025-04-02,ADJUSTMENT,3,ACME,{cell},EUR,"))

        assert [_cost(tx) for tx in out.transactions] == [("EUR", Decimal("10"))], f"presence barrier: the valid row is imported; warnings {_codes(out)}"
        assert _contexts(out, COST_UNREADABLE) == [{"row": 3, "value": cell}]
        assert _codes(out) == [COST_UNREADABLE]
        assert _todos(out) == []

    def test_a_cost_on_a_type_that_takes_none_is_a_validation_issue(self, tmp_path: Path):
        """The transaction's own rule (a BUY has no per-unit cost to override): the row is refused with its issue, no cost notice."""
        out = _parse(tmp_path, _csv("date,type,quantity,amount,currency,asset,cost_basis", "2025-04-01,BUY,1,-10.00,EUR,AAPL,", "2025-04-02,BUY,1,-10.00,EUR,AAPL,8.00"))

        assert _types(out) == ["BUY"], f"presence barrier: the row with no cost is imported; warnings {_codes(out)}"
        assert {issue.row for issue in out.validation_issues} == {3}
        assert _codes(out) == []

    def test_a_cost_currency_alone_is_ignored_in_silence(self, tmp_path: Path):
        out = _parse(tmp_path, _csv(ADJ_HEADER, "2025-04-01,ADJUSTMENT,3,ACME,,USD,", "2025-04-02,ADJUSTMENT,3,ACME,7,USD,"))

        assert [_cost(tx) for tx in out.transactions] == [None, ("USD", Decimal("7"))], f"presence barrier: the column is read on the second row; warnings {_codes(out)}"
        assert _todos(out) == [(0, "corporate_action")]
        assert _codes(out) == []

    def test_the_cost_columns_are_not_aliased(self, tmp_path: Path):
        """GUARD: ``costbasis``, ``cost basis``, ``cost`` and ``basis_currency`` are read by nobody."""
        out = _parse(tmp_path, _csv("date,type,quantity,asset,costbasis,cost basis,cost,basis_currency", "2025-04-01,ADJUSTMENT,3,ACME,1,2,3,USD"))

        assert [_cost(tx) for tx in out.transactions] == [None]
        assert _todos(out) == [(0, "corporate_action")]


# ─── asset columns ────────────────────────────────────────────────────────────────────────────────────────────────────


class TestAssetColumns:
    def test_the_direct_columns_fill_the_fields_without_guessing(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,currency,asset_isin,asset_symbol,asset_name",
                "2025-04-01,BUY,1,-10.00,EUR,ie00bk5bqt80,vwce.de,Vanguard FTSE All-World",
                "2025-04-02,BUY,1,-10.00,EUR,,AAPL,",
                "2025-04-03,BUY,1,-10.00,EUR,,,Some Long Fund Name",
            ),
        )

        assert len(out.transactions) == 3, f"presence barrier: the three rows are imported; warnings {_codes(out)}"
        assert [_info(out, tx) for tx in out.transactions] == [
            ("IE00BK5BQT80", "VWCE.DE", "Vanguard FTSE All-World"),
            (None, "AAPL", None),
            (None, None, "Some Long Fund Name"),
        ]

    def test_a_long_symbol_is_a_symbol_not_a_name(self, tmp_path: Path):
        """The old guess would have called ``VWCE.DE`` (7 characters) a name."""
        out = _parse(tmp_path, _csv("date,type,quantity,amount,currency,asset_symbol", "2025-04-01,BUY,1,-10.00,EUR,VWCE.DE"))

        assert [_info(out, tx) for tx in out.transactions] == [(None, "VWCE.DE", None)]

    def test_the_old_column_merges_with_the_direct_ones_which_win(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,currency,asset,asset_isin,asset_symbol,asset_name",
                "2025-04-01,BUY,1,-10.00,EUR,AAPL,US0378331005,,",
                "2025-04-02,BUY,1,-10.00,EUR,MSFT,,MSFT.US,",
                "2025-04-03,BUY,1,-10.00,EUR,Alphabet Inc,,GOOG,",
                "2025-04-04,BUY,1,-10.00,EUR,NVDA,,AMD,Advanced Micro Devices",
            ),
        )

        assert [_info(out, tx) for tx in out.transactions] == [
            ("US0378331005", "AAPL", None),
            (None, "MSFT.US", None),
            (None, "GOOG", "Alphabet Inc"),
            (None, "AMD", "Advanced Micro Devices"),
        ]

    def test_two_rows_with_the_same_isin_are_one_asset_and_their_info_merges(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,currency,asset_isin,asset_symbol,asset_name",
                "2025-04-01,BUY,1,-10.00,EUR,IE00B3RBWM25,VWRL,",
                "2025-04-02,BUY,1,-10.00,EUR,ie00b3rbwm25,OTHER,FTSE All-World",
            ),
        )

        first, second = out.transactions
        assert first.asset_id is not None and first.asset_id == second.asset_id, f"one asset; warnings {_codes(out)}"
        assert len(out.extracted_assets) == 1
        assert _info(out, first) == ("IE00B3RBWM25", "VWRL", "FTSE All-World"), "the first non-empty value of each field is kept, the empty ones are filled by later rows"

    def test_the_identity_is_the_first_available_of_isin_symbol_name(self, tmp_path: Path):
        out = _parse(
            tmp_path,
            _csv(
                "date,type,quantity,amount,currency,asset_isin,asset_symbol,asset_name",
                "2025-04-01,BUY,1,-10.00,EUR,IE00B3RBWM25,VWRL,",
                "2025-04-02,BUY,1,-10.00,EUR,IE00B4L5Y983,VWRL,",
                "2025-04-03,BUY,1,-10.00,EUR,,SWDA,World A",
                "2025-04-04,BUY,1,-10.00,EUR,,SWDA,World B",
                "2025-04-05,BUY,1,-10.00,EUR,,,Same Name",
                "2025-04-06,BUY,1,-10.00,EUR,,,Same Name",
            ),
        )

        ids = [tx.asset_id for tx in out.transactions]
        assert len(out.transactions) == 6, f"presence barrier: every row is imported; warnings {_codes(out)}"
        assert ids[0] != ids[1], "same symbol, different ISIN: two assets"
        assert ids[2] == ids[3], "no ISIN, same symbol: one asset"
        assert ids[4] == ids[5], "no ISIN or symbol, same name: one asset"
        assert len({*ids}) == 4
        assert _info(out, out.transactions[2]) == (None, "SWDA", "World A"), "the first name stays"

    def test_the_old_column_keeps_its_identity_key_and_its_guess(self, tmp_path: Path):
        """GUARD: green before the change. Rows with only ``asset`` keep the ids and the classification of 1.1.0."""
        identifiers = ["AAPL", "Apple Inc", "US0378331005", "VWCE.DE", "bnd-x", "AAPL", "Apple Inc"]
        lines = [f"2025-04-{day:02d},BUY,1,-10.00,EUR,{ident}" for day, ident in enumerate(identifiers, start=1)]
        out = _parse(tmp_path, _csv("date,type,quantity,amount,currency,asset", *lines))
        oracle = _plugin()._classify_asset_identifier  # type: ignore[attr-defined]

        first_seen = list(dict.fromkeys(identifiers))
        expected_id = {ident: FAKE_ASSET_ID_BASE - index for index, ident in enumerate(first_seen)}
        assert [tx.asset_id for tx in out.transactions] == [expected_id[ident] for ident in identifiers]
        assert out.extracted_assets == {expected_id[ident]: oracle(ident) for ident in first_seen}
        assert _info(out, out.transactions[1]) == (None, None, "Apple Inc")
        assert _info(out, out.transactions[0]) == (None, "AAPL", None)

    @pytest.mark.parametrize("alias", ["symbol", "isin", "ticker", "name"])
    def test_the_old_aliases_still_guess(self, tmp_path: Path, alias: str):
        """GUARD: ``symbol``, ``isin``, ``ticker``, ``name`` stay aliases of ``asset``: ``Apple Inc`` is a name, ``AAPL`` a symbol."""
        out = _parse(tmp_path, _csv(f"date,type,quantity,amount,currency,{alias}", "2025-04-01,BUY,1,-10.00,EUR,Apple Inc", "2025-04-02,BUY,1,-10.00,EUR,AAPL", "2025-04-03,BUY,1,-10.00,EUR,US0378331005"))

        assert [_info(out, tx) for tx in out.transactions] == [(None, None, "Apple Inc"), (None, "AAPL", None), ("US0378331005", None, None)]

    def test_a_row_with_no_asset_at_all_gets_the_placeholder(self, tmp_path: Path):
        out = _parse(tmp_path, _csv("date,type,quantity,amount,currency,asset_isin,asset_symbol,asset_name", "2025-04-01,BUY,1,-10.00,EUR,,,", "2025-04-02,BUY,1,-10.00,EUR,US0378331005,,"))

        assert [_info(out, tx) for tx in out.transactions] == [(None, None, "UNKNOWN_ROW_2"), ("US0378331005", None, None)], f"the second row proves the columns are read; warnings {_codes(out)}"


class TestNewHeadersAreMatchedLikeTheOthers:
    def test_trimmed_and_in_any_case(self, tmp_path: Path):
        header = "Date, Type ,Quantity,Amount,Currency, Asset_ISIN ,ASSET_SYMBOL,asset_Name,TAGS, Cost_Basis ,COST_BASIS_CURRENCY,Cost_Basis_Mode,LINK"
        out = _parse(
            tmp_path,
            _csv(header, "2025-04-01,ADJUSTMENT,3,,,ie00bk5bqt80,vwce.de,Vanguard,growth|2025,12.5,usd,Manual,", "2025-04-02,FX_CONVERSION,0,-10.00,EUR,,,,,,,,pair", "2025-04-02,FX_CONVERSION,0,11.00,USD,,,,,,,,pair"),
        )

        adjustment = out.transactions[0]
        assert _types(out) == ["ADJUSTMENT", "FX_CONVERSION", "FX_CONVERSION"], f"presence barrier: the rows are imported; warnings {_codes(out)}, issues {out.validation_issues}"
        assert _info(out, adjustment) == ("IE00BK5BQT80", "VWCE.DE", "Vanguard")
        assert adjustment.tags == ["import", "csv", "growth", "2025"]
        assert (_cost(adjustment), adjustment.cost_basis_mode) == (("USD", Decimal("12.5")), "manual")
        assert out.field_todos == []
        assert {str(tx.link_uuid) for tx in out.transactions[1:]} == {fx_uuid("pair")}


# ─── the new sample ───────────────────────────────────────────────────────────────────────────────────────────────────


class TestTheNewSample:
    """``generic_fx_tags_cost.csv`` is written after the code, with invented values: one FX pair, tags, an ADJUSTMENT with a cost, a
    REWARD with a value, the asset columns, a fee/tax column and a ``parent_ref`` charge. It has no snapshot of 1.1.0 (1.1.0
    refused FX rows): there is no reimport test for it."""

    def _sample(self) -> Path:
        path = SampleDir() / NEW_SAMPLE
        assert path.exists(), f"the sample {NEW_SAMPLE} does not exist yet"
        return path

    def test_it_parses_clean(self):
        out = _plugin().parse(self._sample(), BROKER_ID)

        kinds = set(_types(out))
        assert {"FX_CONVERSION", "ADJUSTMENT", "REWARD"} <= kinds, f"presence barrier: the sample shows the new features; it holds {sorted(kinds)}"
        assert kinds & {"FEE", "TAX"}, "presence barrier: the sample holds a charge"
        assert (out.validation_issues, out.warnings, out.field_todos) == ([], [], [])
        assert_charge_link_structure(out, f"{PLUGIN_CODE} [{NEW_SAMPLE}]")

    def test_it_shows_every_new_column(self):
        out = _plugin().parse(self._sample(), BROKER_ID)

        legs = _only(out, TransactionType.FX_CONVERSION)
        assert len(legs) == 2 and len({str(tx.link_uuid) for tx in legs}) == 1 and legs[0].link_uuid is not None
        assert any(len(tx.tags or []) > 2 for tx in out.transactions), "a row carries tags of its own"
        costed = _only(out, TransactionType.ADJUSTMENT) + _only(out, TransactionType.REWARD)
        assert costed and all(_cost(tx) is not None for tx in costed), "the ADJUSTMENT and the REWARD carry their cost"
        assert any(info.extracted_isin and info.extracted_symbol for info in out.extracted_assets.values()), "an asset is given by its direct columns"
        assert any(tx.parent_ref for tx in out.transactions), "a charge is linked to its operation"

    def test_two_parses_are_identical(self):
        first = _plugin().parse(self._sample(), BROKER_ID)
        second = _plugin().parse(self._sample(), BROKER_ID)

        assert first.transactions, "presence barrier: the sample is not empty"
        assert first.model_dump(mode="json") == second.model_dump(mode="json")

    def test_the_other_samples_are_still_the_plugin_s(self):
        """GUARD: the seven old samples are still parsed by the generic plugin (their results are K3's ``TestSamplesAreUnchanged``)."""
        names = {"generic_dates.csv", "generic_multilang.csv", "generic_no_asset.csv", "generic_simple.csv", "generic_types.csv", "generic_with_assets.csv", "generic_with_warnings.csv"}
        for name in sorted(names):
            assert _plugin().parse(SampleDir() / name, BROKER_ID).transactions, name


# ─── the words: catalogue and fallback ────────────────────────────────────────────────────────────────────────────────


def _icu(text: str) -> str:
    """The sentence the catalogue holds: an apostrophe that touches a placeholder is doubled (see the top of the file)."""
    return text.replace("'{", "''{").replace("}'", "}''")


def _placeholders(text: str) -> set[str]:
    return set(re.findall(r"\{(\w+)\}", text))


@pytest.fixture(scope="module")
def catalogues() -> Dict[str, Dict[str, Any]]:
    """The four catalogues as flat key -> text, read without the English fallback: what the sources really translate."""
    return {language: dict(flatten(load_catalog(language, fallback=False))) for language in UI_LANGUAGES}


def _key(code: str) -> str:
    return f"importWizard.brimNotice.{code}"


class TestCatalogue:
    @pytest.mark.parametrize("language", UI_LANGUAGES)
    def test_the_catalogue_is_read(self, catalogues: Dict[str, Dict[str, Any]], language: str):
        """GUARD: the loader reads the import catalogue (an old key of the same branch is there)."""
        assert str(catalogues[language].get(_key("corporate_action")) or "").strip(), f"no {language} text for importWizard.brimNotice.corporate_action: the loader reads the wrong place"

    @pytest.mark.parametrize("code", NEW_CODES)
    @pytest.mark.parametrize("language", UI_LANGUAGES)
    def test_each_code_has_a_text_that_is_not_its_key(self, catalogues: Dict[str, Dict[str, Any]], language: str, code: str):
        text = catalogues[language].get(_key(code))

        assert isinstance(text, str) and text.strip(), f"{_key(code)} has no {language} text"
        assert text.strip() != _key(code) and not text.startswith("importWizard."), f"{_key(code)} resolves to its own key in {language}"
        assert text.strip() != code

    @pytest.mark.parametrize("code", NEW_CODES)
    @pytest.mark.parametrize("language", UI_LANGUAGES)
    def test_the_placeholders_are_keys_of_the_context(self, catalogues: Dict[str, Dict[str, Any]], language: str, code: str):
        text = str(catalogues[language].get(_key(code)) or "")

        assert text, f"presence barrier: {_key(code)} has a {language} text"
        assert _placeholders(text) <= set(NOTICE_TEXT[code][0]), f"{language} {code} names {sorted(_placeholders(text) - set(NOTICE_TEXT[code][0]))}, which the notice does not carry"
        assert _placeholders(text), f"{language} {code} uses none of the values of the notice"

    @pytest.mark.parametrize("code", NEW_CODES)
    def test_the_english_text_is_the_plugin_sentence(self, catalogues: Dict[str, Dict[str, Any]], code: str):
        assert catalogues["en"].get(_key(code)) == _icu(NOTICE_TEXT[code][1])

    @pytest.mark.parametrize("code", NEW_CODES)
    def test_the_translations_are_not_the_english_copy_nor_each_other(self, catalogues: Dict[str, Dict[str, Any]], code: str):
        texts = {language: catalogues[language].get(_key(code)) for language in UI_LANGUAGES}

        assert all(isinstance(text, str) and text.strip() for text in texts.values()), f"presence barrier: a text in every language; got {texts}"
        assert len(set(texts.values())) == 4, f"{code}: two languages share the same text: {texts}"
        for language in ("it", "fr", "es"):
            assert texts[language] != texts["en"], f"{code}: the {language} text is the English one"

    @pytest.mark.parametrize("code", NEW_CODES)
    @pytest.mark.parametrize("language", UI_LANGUAGES)
    def test_no_apostrophe_touches_a_placeholder_alone(self, catalogues: Dict[str, Dict[str, Any]], language: str, code: str):
        """ICU reads ``'{`` as an escape: a lone apostrophe before ``{`` or after ``}`` swallows the placeholder."""
        text = str(catalogues[language].get(_key(code)) or "")

        assert text, f"presence barrier: {_key(code)} has a {language} text"
        assert not re.search(r"(?<!')'(?=\{)|(?<=\})'(?!')", text), f"{language} {code}: a single apostrophe touches a placeholder: {text}"


# One file per code: what it contains, and the context the notice must carry.
SCENARIOS: Dict[str, Tuple[str, Dict[str, Any]]] = {
    PAIR_BETWEEN_BROKERS: (_csv("date,type,quantity,asset", "2025-04-01,TRANSFER,5,AAPL"), {"row": 2, "type": "TRANSFER"}),
    FX_LINK_MISSING: (_csv(FX_HEADER, "2025-04-01,FX_CONVERSION,-10.00,EUR,"), {"row": 2}),
    FX_NOT_A_PAIR: (_csv(FX_HEADER, "2025-04-01,FX_CONVERSION,-10.00,EUR, K ", "2025-04-02,FX_CONVERSION,11.00,USD,K", "2025-04-03,FX_CONVERSION,1.00,CHF,K"), {"link": "K", "count": 3, "rows": "2, 3, 4"}),
    LINK_IGNORED: (_csv("date,type,quantity,amount,currency,asset,link", "2025-04-01,BUY,1,-10.00,EUR,AAPL,x"), {"row": 2, "type": "BUY"}),
    MODE_UNKNOWN: (_csv(ADJ_HEADER, "2025-04-01,ADJUSTMENT,3,ACME,10,EUR,Manuel"), {"row": 2, "value": "Manuel"}),
    COST_UNREADABLE: (_csv(ADJ_HEADER, "2025-04-01,ADJUSTMENT,3,ACME,abc,EUR,"), {"row": 2, "value": "abc"}),
    DATE_EMPTY: (_csv("date,type,amount,currency", ",DEPOSIT,10.00,EUR"), {"row": 2}),
    TYPE_EMPTY: (_csv("date,type,amount,currency", "2025-04-01,,10.00,EUR"), {"row": 2}),
    TYPE_UNKNOWN: (_csv("date,type,amount,currency", "2025-04-01,Zorglub,10.00,EUR"), {"row": 2, "value": "Zorglub"}),
    # A code that is no currency: the cash cannot be built, the reason is the schema's own sentence. (Not «NaN»: since every importer
    # reads it as no number, that row is a validation issue, «requires cash», like any other text in the amount.)
    ROW_REFUSED: (_csv("date,type,amount,currency", "2025-04-01,DEPOSIT,10.00,ZZZ"), {"row": 2, "value": "Value error, Invalid currency code: 'ZZZ'. Must be ISO 4217 currency."}),
}


class TestTheFallbackMessage:
    @pytest.mark.parametrize("code", NEW_CODES)
    def test_the_message_is_the_english_text_filled_with_the_context(self, tmp_path: Path, code: str):
        text, context = SCENARIOS[code]
        out = _parse(tmp_path, text)

        found = _notices(out, code)
        assert len(found) == 1, f"presence barrier: exactly one {code} notice; got codes {_codes(out)}"
        notice = found[0]
        assert notice.severity == "warning"
        assert notice.context == context
        assert set(notice.context) == set(NOTICE_TEXT[code][0])
        assert notice.message == NOTICE_TEXT[code][1].format(**context)

    @pytest.mark.parametrize("code", NEW_CODES)
    def test_the_scenario_has_no_other_new_notice(self, tmp_path: Path, code: str):
        """The control of the case above: one file, one of the codes (a plugin that emits all of them everywhere would pass it)."""
        out = _parse(tmp_path, SCENARIOS[code][0])

        assert [candidate for candidate in NEW_CODES if _notices(out, candidate)] == [code], _codes(out)
