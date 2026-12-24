"""
Test Suite: a value read from a file with more than 15 significant digits is rounded, and the import says so (lot DF-8c)

Developer rule (15/12/2026): in an import, a value read from the file with more than 15 significant digits (a huge number, or one with
many decimals) is rounded to the 15th digit (half to even), and the row carries a warning that says so. Before this lot the plugin
passed the value as it was and Save All refused the row with ``significantDigitsExceeded``.

The step is ``parsing._round_significant_values(output)``, run by ``parsing.parse_file`` after ``plugin.parse`` (next to ``_mark_beta``).
For each ``TXCreateItem`` of ``output.transactions`` it looks at three values, each only when present: ``quantity``, ``cash.amount`` and
``cost_basis_override.amount``. A value that ``significant_digits.round_to_significant`` changes is replaced on the item (in place, its currency
code untouched). When at least one value changed, ONE notice is appended to ``output.warnings``, after the plugin's own:

- ``code="values_rounded"``, ``severity="warning"``, ``context == {"count": n}`` EXACTLY (n = values changed, not rows; no ``report_issue``,
  no ``beta``, even for a beta plugin);
- one ``BRIMEvidence`` titled ``Rounded values``, one row per changed value (item order, then quantity, cash, cost_basis_override), all
  cells strings.

Parts:

- A. PREPARED OUTPUTS through ``parse_file`` with a stub plugin: each of the three fields, the count, a linked charge, the asset column,
  the place of the notice, the values left as they were, a beta plugin, a huge integer part, a value that is not finite, what the step
  never touches.
- B. REAL PLUGINS. A loop over every ``sample_reports/`` file of every registered plugin (``plugin.parse`` then the step): the samples
  carry no 16-digit value, but ONE: Bitvavo's sample has two withdrawals with 17 significant digits (``-0.010713949999999999``), read
  from a real export; they are pinned here by name, never edited out of the sample. One end-to-end test parses a tiny Avanza file
  through ``parse_file``.

Every figure is invented (except the Bitvavo sample's, which belongs to the sample file). PURE: no server, no database, no network.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

from backend.app.schemas.brim import (
    BRIMCheckpoint,
    BRIMEvidence,
    BRIMExtractedAssetInfo,
    BRIMFieldTodo,
    BRIMNotice,
    BRIMParseOutput,
    BRIMValidationIssue,
    BRIMVerification,
)
from backend.app.schemas.common import Currency
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.services.brim import parsing, storage
from backend.app.services.brim.parsing import parse_file
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.financial_math.significant_digits import round_to_significant
from backend.test_scripts.brim_samples import BRIM_PROVIDERS_DIR
from backend.test_scripts.test_external.test_brim_row_notices import AVANZA
from backend.test_scripts.test_external.test_brim_row_notices import _write as write_layout

BROKER_ID = 7
CODE = "values_rounded"
TITLE = "Rounded values"
HEADERS = ["Position", "Date", "Type", "Asset", "Field", "File value", "Stored value"]
COMMENT = "The file value has more than 15 significant digits: the stored value is rounded to the 15th, half to even."
MESSAGE = "{n} values had more than 15 significant digits and were rounded to the 15th digit"
ASSET_ID = 2147483647  # a fake asset id of a plugin
OTHER_ASSET_ID = 2147483646

#: 17 significant digits, rounded half-even to 15.
LONG_QTY = Decimal("1.2345678901234567")
LONG_QTY_ROUNDED = Decimal("1.23456789012346")
LONG_CASH = Decimal("-1234.5678901234567")
LONG_CASH_ROUNDED = Decimal("-1234.56789012346")
LONG_COST = Decimal("42.123456789012345678")
LONG_COST_ROUNDED = Decimal("42.1234567890123")
LONG_FEE = Decimal("-0.1234567890123456789")
LONG_FEE_ROUNDED = Decimal("-0.123456789012346")


# =============================================================================
# the stub plugin and the items
# =============================================================================


class _StubPlugin:
    """A plugin of the tests: it answers ``can_parse`` and returns a prepared output, so ``parse_file`` is tried on values a real plugin does not give."""

    provider_code = "broker_stub_values_rounded_test"
    provider_name = "Stub"

    def __init__(self, beta: bool, output: BRIMParseOutput, copy: bool = True):
        self._beta = beta
        self._output = output
        self._copy = copy

    @property
    def is_beta(self) -> bool:
        return self._beta

    def can_parse(self, file_path: Path) -> bool:
        return True

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:
        return self._output.model_copy(deep=True) if self._copy else self._output


def _through_stub(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, output: BRIMParseOutput, beta: bool = False, copy: bool = True) -> BRIMParseOutput:
    """``parsing.parse_file`` as the API runs it, on a stub plugin that returns ``output``."""
    stub = _StubPlugin(beta, output, copy)
    path = tmp_path / "stub.csv"
    path.write_text("x\n", encoding="utf-8")
    monkeypatch.setattr(BRIMProviderRegistry, "get_provider_instance", staticmethod(lambda code, **kwargs: stub))
    monkeypatch.setattr(storage, "get_file_path", lambda file_id: path)
    return parse_file("file-id-of-the-test", stub.provider_code, BROKER_ID)


def _eur(amount: Decimal) -> Currency:
    return Currency(code="EUR", amount=amount)


def _buy(quantity: Decimal, amount: Decimal, day: date = date(2025, 1, 2), asset_id: Optional[int] = ASSET_ID) -> TXCreateItem:
    return TXCreateItem(broker_id=BROKER_ID, asset_id=asset_id, type="BUY", date=day, quantity=quantity, cash=_eur(amount))


def _reward(quantity: Decimal, cost: Decimal, day: date = date(2025, 1, 3)) -> TXCreateItem:
    return TXCreateItem(broker_id=BROKER_ID, asset_id=ASSET_ID, type="REWARD", date=day, quantity=quantity, cost_basis_override=_eur(cost))


def _fee(amount: Decimal, day: date = date(2025, 1, 4)) -> TXCreateItem:
    return TXCreateItem(broker_id=BROKER_ID, type="FEE", date=day, cash=_eur(amount))


def _output(*items: TXCreateItem, warnings: Optional[List[BRIMNotice]] = None, assets: Optional[Dict[int, BRIMExtractedAssetInfo]] = None, unchecked: bool = False) -> BRIMParseOutput:
    """A prepared output. ``unchecked``: built with ``model_construct`` (the schema would refuse the items: a NaN, a BUY with a cost basis)."""
    fields: Dict[str, Any] = {
        "transactions": list(items),
        "warnings": warnings or [],
        "extracted_assets": assets if assets is not None else {ASSET_ID: BRIMExtractedAssetInfo(extracted_symbol="ABC", extracted_isin="IT0000000001", extracted_name="Abc Inc")},
    }
    return BRIMParseOutput.model_construct(**fields) if unchecked else BRIMParseOutput(**fields)


def _rounded_notices(output: BRIMParseOutput) -> List[BRIMNotice]:
    return [notice for notice in output.warnings if notice.code == CODE]


def _the_notice(output: BRIMParseOutput) -> BRIMNotice:
    notices = _rounded_notices(output)
    assert len(notices) == 1, f"one notice expected: {[(n.code, n.context) for n in output.warnings]}"
    return notices[0]


def _evidence_rows(notice: BRIMNotice) -> List[List[str]]:
    assert len(notice.evidence) == 1
    return notice.evidence[0].rows


# =============================================================================
# A. prepared outputs through parse_file
# =============================================================================


class TestEachFieldIsRoundedAndReplaced:
    def test_a_quantity_is_replaced_by_the_rounded_one_and_the_notice_says_which(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, _output(_buy(LONG_QTY, Decimal("-10.5"))))

        item = out.transactions[0]
        assert item.quantity == LONG_QTY_ROUNDED
        assert item.cash is not None and item.cash.amount == Decimal("-10.5") and item.cash.code == "EUR", "the cash had 3 digits: untouched"
        notice = _the_notice(out)
        assert (notice.severity, notice.code) == ("warning", CODE)
        assert notice.message == MESSAGE.format(n=1)
        assert notice.context == {"count": 1}
        assert _evidence_rows(notice) == [["1", "2025-01-02", "BUY", "ABC", "quantity", "1.2345678901234567", "1.23456789012346"]]

    def test_a_cash_amount_is_replaced_and_its_currency_is_untouched(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, _output(_buy(Decimal("3"), LONG_CASH)))

        item = out.transactions[0]
        assert item.cash is not None
        assert item.cash.amount == LONG_CASH_ROUNDED
        assert item.cash.code == "EUR"
        assert item.quantity == Decimal("3")
        notice = _the_notice(out)
        assert notice.context == {"count": 1}
        assert _evidence_rows(notice) == [["1", "2025-01-02", "BUY", "ABC", "cash", "-1234.5678901234567", "-1234.56789012346"]]

    def test_a_cost_basis_amount_is_replaced_and_its_currency_is_untouched(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, _output(_reward(Decimal("2"), LONG_COST)))

        item = out.transactions[0]
        assert item.cost_basis_override is not None
        assert item.cost_basis_override.amount == LONG_COST_ROUNDED
        assert item.cost_basis_override.code == "EUR"
        assert item.cash is None
        notice = _the_notice(out)
        assert notice.context == {"count": 1}
        assert _evidence_rows(notice) == [["1", "2025-01-03", "REWARD", "ABC", "cost_basis_override", "42.123456789012345678", "42.1234567890123"]]

    def test_a_negative_quantity_and_a_tie_are_rounded_half_to_even(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        # 16 digits ending in 5: the 15th digit is 4 (even, stays) in the first, 5 (odd, goes up) in the second.
        sell = TXCreateItem(broker_id=BROKER_ID, asset_id=ASSET_ID, type="SELL", date=date(2025, 2, 1), quantity=Decimal("-1.234567890123445"), cash=_eur(Decimal("5")))
        buy = _buy(Decimal("1.234567890123455"), Decimal("-5"), day=date(2025, 2, 2))
        out = _through_stub(monkeypatch, tmp_path, _output(sell, buy))

        assert round_to_significant(Decimal("1.234567890123445"))[0] == Decimal("1.23456789012344")  # the helper's own half-even, the premise
        assert out.transactions[0].quantity == Decimal("-1.23456789012344")
        assert out.transactions[1].quantity == Decimal("1.23456789012346")
        assert _the_notice(out).context == {"count": 2}


class TestTheCountIsOfValuesNotOfRows:
    def test_one_item_with_two_long_values_counts_two_and_gives_two_evidence_rows(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, _output(_buy(LONG_QTY, LONG_CASH)))

        item = out.transactions[0]
        assert (item.quantity, item.cash.amount) == (LONG_QTY_ROUNDED, LONG_CASH_ROUNDED)
        notice = _the_notice(out)
        assert notice.context == {"count": 2}
        assert type(notice.context["count"]) is int
        assert notice.message == MESSAGE.format(n=2)
        assert _evidence_rows(notice) == [
            ["1", "2025-01-02", "BUY", "ABC", "quantity", "1.2345678901234567", "1.23456789012346"],
            ["1", "2025-01-02", "BUY", "ABC", "cash", "-1234.5678901234567", "-1234.56789012346"],
        ]

    def test_the_rows_follow_the_item_order_then_the_field_order_and_the_position_is_one_based(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        clean = _buy(Decimal("1"), Decimal("-1"), day=date(2025, 3, 1))
        # quantity, cash and cost basis on the same item: no transaction type carries all three, so the schema would refuse it: the output is built unchecked
        full = _buy(LONG_QTY, LONG_CASH, day=date(2025, 3, 2))
        object.__setattr__(full, "cost_basis_override", _eur(LONG_COST))
        reward = _reward(Decimal("1.0000000000000001"), LONG_COST, day=date(2025, 3, 3))
        out = _through_stub(monkeypatch, tmp_path, _output(clean, full, reward, unchecked=True), copy=False)

        notice = _the_notice(out)
        assert notice.context == {"count": 5}
        assert [(row[0], row[4]) for row in _evidence_rows(notice)] == [("2", "quantity"), ("2", "cash"), ("2", "cost_basis_override"), ("3", "quantity"), ("3", "cost_basis_override")]
        assert [row[1] for row in _evidence_rows(notice)] == ["2025-03-02"] * 3 + ["2025-03-03"] * 2
        assert out.transactions[0].model_dump() == clean.model_dump(), "the clean item is not touched"
        assert out.transactions[2].quantity == Decimal("1.00000000000000"), "1.0000000000000001 rounds to 15 digits"

    def test_a_linked_charge_with_its_own_long_cash_is_covered(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        buy = _buy(Decimal("2"), Decimal("-100"))
        fee = _fee(LONG_FEE)
        out = _through_stub(monkeypatch, tmp_path, _output(buy, fee))

        assert out.transactions[1].cash is not None and out.transactions[1].cash.amount == LONG_FEE_ROUNDED
        assert out.transactions[1].type.value == "FEE"
        notice = _the_notice(out)
        assert notice.context == {"count": 1}
        assert _evidence_rows(notice) == [["2", "2025-01-04", "FEE", "", "cash", "-0.1234567890123456789", "-0.123456789012346"]], "a charge without an asset: the asset cell is empty"


class TestTheAssetColumn:
    @pytest.mark.parametrize(
        ("info", "expected"),
        [
            (BRIMExtractedAssetInfo(extracted_symbol="ABC", extracted_isin="IT0000000001", extracted_name="Abc Inc"), "ABC"),
            (BRIMExtractedAssetInfo(extracted_isin="IT0000000001", extracted_name="Abc Inc"), "IT0000000001"),
            (BRIMExtractedAssetInfo(extracted_name="Abc Inc"), "Abc Inc"),
            (BRIMExtractedAssetInfo(), ""),
        ],
        ids=["symbol", "isin", "name", "nothing"],
    )
    def test_symbol_then_isin_then_name_then_empty(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, info: BRIMExtractedAssetInfo, expected: str):
        out = _through_stub(monkeypatch, tmp_path, _output(_buy(LONG_QTY, Decimal("-10")), assets={ASSET_ID: info}))

        assert _evidence_rows(_the_notice(out))[0][3] == expected

    def test_an_item_with_no_asset_has_an_empty_cell(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, _output(_fee(LONG_FEE)))

        assert _evidence_rows(_the_notice(out))[0][3] == ""

    def test_the_asset_is_looked_up_by_the_asset_id_of_the_item(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        assets = {ASSET_ID: BRIMExtractedAssetInfo(extracted_symbol="ABC"), OTHER_ASSET_ID: BRIMExtractedAssetInfo(extracted_symbol="XYZ")}
        out = _through_stub(monkeypatch, tmp_path, _output(_buy(LONG_QTY, Decimal("-10"), asset_id=OTHER_ASSET_ID), assets=assets))

        assert _evidence_rows(_the_notice(out))[0][3] == "XYZ"


class TestTheNoticeItself:
    def test_the_evidence_is_exactly_the_agreed_table(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, _output(_buy(LONG_QTY, Decimal("-10"))))

        notice = _the_notice(out)
        assert len(notice.evidence) == 1
        evidence = notice.evidence[0]
        assert isinstance(evidence, BRIMEvidence)
        assert evidence.title == TITLE
        assert evidence.headers == HEADERS
        assert evidence.row_numbers == []
        assert evidence.comment == COMMENT
        assert all(isinstance(cell, str) for row in evidence.rows for cell in row)
        assert all(len(row) == len(HEADERS) for row in evidence.rows)

    def test_the_table_and_its_columns_carry_stable_codes(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """The wizard translates the title and the columns by code; ``headers`` stays as written (the English fallback)."""
        evidence = _the_notice(_through_stub(monkeypatch, tmp_path, _output(_buy(LONG_QTY, Decimal("-10"))))).evidence[0]
        assert evidence.title_code == "rounded_values"
        assert evidence.header_codes == ["position", "date", "type", "asset", "field", "file_value", "stored_value"]
        assert len(evidence.header_codes) == len(evidence.headers) and evidence.headers == HEADERS

    def test_the_context_is_only_the_count_even_for_a_beta_plugin(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        for beta in (False, True):
            out = _through_stub(monkeypatch, tmp_path, _output(_buy(LONG_QTY, LONG_CASH)), beta=beta)

            notice = _the_notice(out)
            assert notice.context == {"count": 2}, f"is_beta={beta}"
            assert "report_issue" not in notice.context and "beta" not in notice.context

    def test_the_notice_is_appended_after_the_plugin_warnings_which_are_not_touched(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        own = [
            BRIMNotice(severity="warning", code="rows_not_recognized", message="2 rows", context={"count": 2, "report_issue": True}),
            BRIMNotice(severity="info", code="a_note", message="A note"),
        ]
        out = _through_stub(monkeypatch, tmp_path, _output(_buy(LONG_QTY, Decimal("-10")), warnings=own), beta=True)

        assert [notice.code for notice in out.warnings] == ["rows_not_recognized", "a_note", CODE], "after the plugin's own, never before"
        assert out.warnings[0].context == {"count": 2, "report_issue": True, "beta": True}, "a beta plugin's own report_issue notice is still marked"
        assert out.warnings[1].model_dump() == own[1].model_dump()
        assert out.warnings[2].context == {"count": 1}

    def test_a_beta_plugin_never_marks_the_rounding_notice(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, _output(_buy(LONG_QTY, Decimal("-10"))), beta=True)

        assert _the_notice(out).context == {"count": 1}


class TestWhatIsLeftAsItWas:
    def test_values_with_at_most_15_digits_keep_their_exact_form_and_there_is_no_notice(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        buy = _buy(Decimal("0.02600996"), Decimal("1.50000000000000000").copy_negate())  # 18 digits written, 2 significant: the trailing zeros do not count
        reward = _reward(Decimal("123456789012345"), Decimal("0.123456789012345"))  # exactly 15 significant digits, twice
        prepared = _output(buy, reward)
        out = _through_stub(monkeypatch, tmp_path, prepared)

        assert _rounded_notices(out) == []
        assert out.warnings == []
        assert [str(t.quantity) for t in out.transactions] == ["0.02600996", "123456789012345"]
        assert str(out.transactions[0].cash.amount) == "-1.50000000000000000", "the form of the value is kept, not only its number"
        assert str(out.transactions[1].cost_basis_override.amount) == "0.123456789012345"
        assert out.model_dump() == prepared.model_dump()

    def test_nothing_but_the_changed_values_and_the_notice_differs_from_what_the_plugin_gave(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        prepared = _output(_buy(LONG_QTY, LONG_CASH), _fee(Decimal("-0.5")))
        out = _through_stub(monkeypatch, tmp_path, prepared)

        before = prepared.model_dump()
        after = out.model_dump()
        for key in before:
            if key not in ("transactions", "warnings"):
                assert after[key] == before[key], key
        assert after["warnings"][:-1] == before["warnings"]
        assert after["transactions"][1] == before["transactions"][1]
        changed = after["transactions"][0]
        original = before["transactions"][0]
        assert {k: v for k, v in changed.items() if k not in ("quantity", "cash")} == {k: v for k, v in original.items() if k not in ("quantity", "cash")}
        assert changed["cash"]["code"] == original["cash"]["code"]

    def test_the_other_parts_of_the_output_are_never_touched(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        prepared = _output(_buy(LONG_QTY, LONG_CASH))
        prepared.validation_issues = [BRIMValidationIssue(row=4, code="cashRequired", message="m", field="cash.amount", params={"type": "BUY"}, context="1.2345678901234567")]
        prepared.field_todos = [BRIMFieldTodo(tx_index=0, field="cost_basis_override", severity="warning", reason_code="spin_off", message="m", context={"x": "1.2345678901234567"})]
        prepared.checkpoints = [BRIMCheckpoint(as_of=date(2025, 1, 1), kind="opening")]
        prepared.verifications = [BRIMVerification(as_of=date(2025, 1, 5))]
        out = _through_stub(monkeypatch, tmp_path, prepared)

        for name in ("validation_issues", "field_todos", "extracted_assets", "checkpoints", "verifications"):
            assert getattr(out, name) == getattr(prepared, name), name
        assert len(_the_notice(out).evidence[0].rows) == 2, "presence barrier: the step did run on this very output"

    def test_an_output_without_transactions_has_no_notice(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, _output())

        assert out.warnings == []

    def test_an_item_with_no_cash_and_no_cost_basis_is_fine(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        adjustment = TXCreateItem(broker_id=BROKER_ID, asset_id=ASSET_ID, type="ADJUSTMENT", date=date(2025, 4, 1), quantity=Decimal("-0.0107139499999999999"))
        assert adjustment.cash is None and adjustment.cost_basis_override is None
        out = _through_stub(monkeypatch, tmp_path, _output(adjustment))

        assert out.transactions[0].quantity == Decimal("-0.0107139500000000")
        assert out.transactions[0].cash is None and out.transactions[0].cost_basis_override is None
        assert _evidence_rows(_the_notice(out)) == [["1", "2025-04-01", "ADJUSTMENT", "ABC", "quantity", "-0.0107139499999999999", "-0.0107139500000000"]]

    def test_the_item_is_changed_in_place(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        item = _buy(LONG_QTY, LONG_CASH)
        prepared = _output(item)
        out = _through_stub(monkeypatch, tmp_path, prepared, copy=False)

        assert out is prepared
        assert out.transactions[0] is item
        assert item.quantity == LONG_QTY_ROUNDED
        assert item.cash.amount == LONG_CASH_ROUNDED


class TestAHugeIntegerPart:
    def test_17_digits_before_the_point_are_rounded_to_the_15th(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, _output(_buy(Decimal("12345678901234567"), Decimal("-10"))))

        stored = out.transactions[0].quantity
        assert stored == round_to_significant(Decimal("12345678901234567"))[0], "what round_to_significant gives, nothing else"
        assert stored == Decimal("12345678901234600"), "the same number as an integer: 15 digits kept, the last two become zeros"
        notice = _the_notice(out)
        assert notice.context == {"count": 1}
        assert _evidence_rows(notice) == [["1", "2025-01-02", "BUY", "ABC", "quantity", "12345678901234567", "12345678901234600"]], "format(value, 'f'): a plain integer, no exponent"


class TestAValueThatIsNotFinite:
    def test_a_nan_is_left_alone_and_makes_no_notice(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        item = _buy(Decimal("1"), Decimal("-1"))
        object.__setattr__(item, "quantity", Decimal("NaN"))  # the schema refuses it on the way in: the step must still not trip on it
        out = _through_stub(monkeypatch, tmp_path, _output(item, unchecked=True), copy=False)

        assert out.transactions[0].quantity.is_nan()
        assert _rounded_notices(out) == []

    def test_a_nan_beside_a_long_value_leaves_only_the_long_value_changed(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        item = _buy(Decimal("1"), LONG_CASH)
        object.__setattr__(item, "quantity", Decimal("Infinity"))
        out = _through_stub(monkeypatch, tmp_path, _output(item, unchecked=True), copy=False)

        assert out.transactions[0].quantity == Decimal("Infinity")
        assert out.transactions[0].cash.amount == LONG_CASH_ROUNDED
        notice = _the_notice(out)
        assert notice.context == {"count": 1}
        assert [row[4] for row in _evidence_rows(notice)] == ["cash"]


# =============================================================================
# B. real plugins
# =============================================================================

#: The one sample that holds a 16-digit-or-longer value: Bitvavo's two withdrawals (positions 1 and 38 of its parse), 17 significant digits each.
#: (plugin, file name) -> [(position, asset symbol, file value, stored value)]
SAMPLE_VALUES_ROUNDED: Dict[Tuple[str, str], List[Tuple[int, str, str, str]]] = {
    ("broker_bitvavo", "bitvavo-export.csv"): [
        (1, "ETH", "-0.010713949999999999", "-0.0107139500000000"),
        (38, "USDT", "-32.156874000000003", "-32.1568740000000"),
    ],
}

#: A report-set plugin's member file is imported through its combined file, never alone: the plugin refuses it with BRIMSetRequiredError.
REPORT_SET_PLUGINS = frozenset({"broker_credit_agricole", "broker_danske_bank"})


def _sample_files() -> List[Tuple[str, Path]]:
    BRIMProviderRegistry.auto_discover()
    found: List[Tuple[str, Path]] = []
    for code in sorted(BRIMProviderRegistry._providers):
        folder = BRIM_PROVIDERS_DIR / code / "sample_reports"
        if folder.is_dir():
            found.extend((code, path) for path in sorted(folder.iterdir()) if path.is_file())
    return found


SAMPLES = _sample_files()


def _parse_sample(code: str, path: Path) -> Optional[BRIMParseOutput]:
    """``plugin.parse`` of one sample (no server), or ``None`` for a report-set member that the plugin reads only through its combined file."""
    plugin = BRIMProviderRegistry.get_provider_instance(code)
    assert plugin is not None, f"no BRIM plugin is registered as {code}"
    if code in REPORT_SET_PLUGINS:
        return None
    assert plugin.can_parse(path), f"{code} does not read its own sample {path.name}"
    return plugin.parse(path, BROKER_ID)


class TestTheRealSamples:
    def test_the_samples_are_found(self):
        codes = {code for code, _ in SAMPLES}
        assert {"broker_avanza", "broker_bitvavo", "broker_degiro", "broker_ibkr"} <= codes
        assert len(SAMPLES) >= 50, f"presence barrier: only {len(SAMPLES)} sample files found"

    @pytest.mark.parametrize(("code", "path"), SAMPLES, ids=[f"{code}-{path.name}" for code, path in SAMPLES])
    def test_a_sample_gets_no_rounding_notice_except_the_ones_named_above(self, code: str, path: Path):
        output = _parse_sample(code, path)
        if output is None:
            pytest.skip(f"{code}: a report-set member, read only through its combined file (BRIMSetRequiredError without a server and a set)")
        assert output.transactions, f"presence barrier: {code} {path.name} parsed to nothing"

        parsing._round_significant_values(output)

        expected = SAMPLE_VALUES_ROUNDED.get((code, path.name), [])
        notices = _rounded_notices(output)
        if not expected:
            assert notices == [], f"{code} {path.name}: {[(n.context, n.evidence[0].rows if n.evidence else None) for n in notices]}"
            return
        assert len(notices) == 1
        assert notices[0].context == {"count": len(expected)}
        rows = _evidence_rows(notices[0])
        assert [(int(row[0]), row[3], row[4], row[5], row[6]) for row in rows] == [(position, symbol, "quantity", file_value, stored) for position, symbol, file_value, stored in expected]

    def test_the_report_set_plugins_really_are_the_ones_that_refuse_a_member_alone(self):
        for code in sorted(REPORT_SET_PLUGINS):
            assert BRIMProviderRegistry.get_provider_instance(code).is_report_set_plugin, f"{code} is no longer a report-set plugin: drop it from REPORT_SET_PLUGINS"


class TestAvanzaThroughParseFile:
    def test_a_trade_whose_quantity_has_17_digits_is_stored_rounded_with_the_notice(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        row = {
            "Datum": "2025-04-01",
            "Konto": "Synthetic",
            "Typ av transaktion": "Köp",
            "Värdepapper/beskrivning": "Synthetic fund",
            "Antal": "6,3572123456789567",  # 17 significant digits (a comma decimal, as the plugin reads it)
            "Kurs": "191,12",
            "Belopp": "-1214,99",
            "Transaktionsvaluta": "SEK",
            "Instrumentvaluta": "SEK",
            "ISIN": "SE0000000001",
        }
        path = write_layout(tmp_path, AVANZA, row)
        BRIMProviderRegistry.auto_discover()
        plugin = BRIMProviderRegistry.get_provider_instance("broker_avanza")
        assert plugin.is_beta, "the premise: a beta plugin, so a stray report_issue / beta flag would show"
        before = plugin.parse(path, BROKER_ID)
        assert [t.quantity for t in before.transactions] == [Decimal("6.3572123456789567")], "what the plugin itself passes on: the long value, as is"
        monkeypatch.setattr(storage, "get_file_path", lambda file_id: path)

        out = parse_file("file-id-of-the-test", "broker_avanza", BROKER_ID)

        assert [t.quantity for t in out.transactions] == [Decimal("6.35721234567896")]
        assert out.transactions[0].cash.amount == Decimal("-1214.99") and out.transactions[0].cash.code == "SEK"
        notice = _the_notice(out)
        assert notice.severity == "warning"
        assert notice.context == {"count": 1}, "no report_issue, no beta"
        assert notice.message == MESSAGE.format(n=1)
        assert _evidence_rows(notice) == [["1", "2025-04-01", "BUY", "SE0000000001", "quantity", "6.3572123456789567", "6.35721234567896"]]
        assert out.warnings[-1] is notice, "the notice is the last one"
