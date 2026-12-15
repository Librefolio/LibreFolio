"""
Test Suite: a beta BRIM plugin leaves out a row it cannot import safely, and the warning invites the user to open an issue (lot L10)

The developer's principle (15/12/2026): the plugins labelled 🧪 Beta (the cards of ``user/transactions/import/index.en.md``) leave
out a row they cannot import safely, and show a warning that invites the user to open a GitHub issue. The mechanism is the one of the
stable plugins (``_brim_io.RowSkips``: one notice per reason, ``rows_not_recognized`` / ``rows_unreadable``, ``context`` ``{"count", "report_issue": True}``,
the rows as evidence with a «Reason» column), plus ONE flag, ``beta: True`` in the notice context, set in one place from one plugin property.

What is pinned:

- A. ``BRIMProvider.is_beta``: a read-only property, ``False`` on the base class, ``True`` on exactly the 21 plugins whose card says «🧪 Beta»
  (the set is written out here AND read from the cards of the English page: the two must say the same);
- B. the marking, done by ``parsing.parse_file`` (the function the API and the parse pool call), after ``plugin.parse``: a notice with
  ``context["report_issue"] is True`` of a beta plugin gets ``context["beta"] = True``; nothing else is touched; a stable plugin's notices never
  get it. Tried with real plugins (Avanza beta, Trade Republic stable, a tiny invented file with one unknown row) and with a stub plugin that returns
  prepared notices (the cases a real plugin does not give: an info note, ``report_issue`` False, a text that is not a real bool);
- C. Avanza, Bux and Disnat report every row they leave out through ``RowSkips`` (grouped, one notice per reason, the reason in the evidence), not one
  warning per row; ``io.coded`` stays for ``no_valid_transactions`` (file level) and ``row_discarded_quantity`` (the row is imported), both without a link;
  their versions are bumped;
- E. (lot L11) a row with an amount and an EMPTY currency is left out, never guessed: Avanza (it used to say SEK), Bux (EUR, also for a cell that is not a
  currency code), Freetrade (GBP) and Coinbase (EUR) report it as ``rows_unreadable`` with the reason ``missing currency`` (Bux: ``unreadable currency`` for a
  cell with something else in it); a row with no money figure still imports as it did; Swissquote, which already refused it, is pinned;
- F. (lot L11) Freetrade and Coinbase report every other row they leave out through ``RowSkips`` too, and their file-level notice is the coded
  ``no_valid_transactions``; their versions are bumped;
- D. the GitHub issue form ``.github/ISSUE_TEMPLATE/beta_importer_problem.yml`` the wizard's link opens: the fields GitHub prefills from the URL, the
  masking rules (send the export by email to the developer's address, which the form prints; never attach it in public), and the form is not a copy of the plugin request form.

Every file is written in ``tmp_path`` with invented values. PURE: no server, no database, no network, no clock.
"""

from __future__ import annotations

import inspect
import re
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest
import yaml

from backend.app.config import PROJECT_ROOT
from backend.app.schemas.brim import BRIMNotice, BRIMParseOutput
from backend.app.services.brim import storage
from backend.app.services.brim.brim_provider import BRIMProvider
from backend.app.services.brim.parsing import parse_file
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.test_scripts.brim_samples import SampleDir
from backend.test_scripts.test_external.test_brim_row_notices import (
    AVANZA,
    BUX,
    COINBASE,
    COINTRACKING,
    CRYPTOCOM,
    DELTA,
    DISNAT,
    FINPENSION,
    FREETRADE,
    INVESTENGINE,
    INVESTIMENTAL,
    PARQET,
    RABOBANK,
    RELAI,
    REVOLUT,
    SAXO,
    SCHWAB,
    SITUATIONS,
    Layout,
)
from backend.test_scripts.test_external.test_brim_row_notices import _write as write_layout
from backend.test_scripts.test_external.test_brim_row_skips import _SWISSQUOTE_ROW, _with, _write_with_row

BROKER_ID = 7
ROWS_NOT_RECOGNIZED = "rows_not_recognized"
ROWS_UNREADABLE = "rows_unreadable"
INDEX_PAGE = PROJECT_ROOT / "mkdocs_src" / "docs" / "user" / "transactions" / "import" / "index.en.md"
ISSUE_FORM = PROJECT_ROOT / ".github" / "ISSUE_TEMPLATE" / "beta_importer_problem.yml"
PLUGIN_REQUEST_FORM = PROJECT_ROOT / ".github" / "ISSUE_TEMPLATE" / "plugin_request.yml"
SAMPLE_DIR = SampleDir()
CONTACT_EMAIL = "alfanoing@gmail.com"

#: The plugins whose card in the import page says «🧪 Beta»: written out here, and compared with the cards below.
BETA_PLUGINS = frozenset(
    f"broker_{name}"
    for name in (
        "ibkr",
        "etoro",
        "schwab",
        "coinbase",
        "freetrade",
        "finpension",
        "trading212",
        "avanza",
        "bux",
        "disnat",
        "investengine",
        "rabobank",
        "parqet",
        "saxo",
        "swissquote",
        "bitvavo",
        "cryptocom",
        "relai",
        "cointracking",
        "delta",
        "investimental",
    )
)


def _plugin(code: str) -> Any:
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(code)
    assert plugin is not None, f"no BRIM plugin is registered as {code}"
    return plugin


def _registered() -> List[str]:
    BRIMProviderRegistry.auto_discover()
    return sorted(BRIMProviderRegistry._providers)


# =============================================================================
# A. is_beta
# =============================================================================


class _Minimal(BRIMProvider):
    """The smallest concrete plugin: nothing overridden but what the abstract class demands, so ``is_beta`` is the base class's own."""

    @property
    def provider_code(self) -> str:
        return "broker_minimal_beta_test"

    @property
    def provider_name(self) -> str:
        return "Minimal"

    @property
    def description(self) -> str:
        return "Minimal"

    def can_parse(self, file_path: Path) -> bool:
        return False

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:
        return BRIMParseOutput(transactions=[], warnings=[], extracted_assets={})


def _cards() -> Dict[str, str]:
    """Plugin code -> the text of the card's description, for every plugin card of the English import page (the community link is not one)."""
    text = INDEX_PAGE.read_text(encoding="utf-8")
    cards: Dict[str, str] = {}
    for match in re.finditer(r'<a href="([^"]+)/"[^>]*>(.*?)</a>', text, re.S):
        href, body = match.groups()
        if href.startswith("."):
            continue
        desc = re.search(r'class="card-desc">(.*?)</span>', body, re.S)
        assert desc, f"the card {href!r} has no card-desc"
        cards["broker_" + href.replace("-", "_")] = desc.group(1)
    return cards


class TestIsBeta:
    def test_the_base_class_is_not_beta(self):
        assert _Minimal().is_beta is False

    def test_is_beta_is_a_read_only_property_of_the_base_class(self):
        assert isinstance(inspect.getattr_static(BRIMProvider, "is_beta"), property)
        assert inspect.getattr_static(BRIMProvider, "is_beta").fset is None
        with pytest.raises(AttributeError):
            _Minimal().is_beta = True  # type: ignore[misc]

    def test_exactly_the_21_beta_plugins_are_beta(self):
        registered = _registered()
        assert BETA_PLUGINS <= set(registered), f"presence barrier: not registered: {sorted(BETA_PLUGINS - set(registered))}"
        assert len(BETA_PLUGINS) == 21

        values = {code: _plugin(code).is_beta for code in registered}

        assert all(type(value) is bool for value in values.values()), {code: value for code, value in values.items() if type(value) is not bool}
        assert {code for code, value in values.items() if value} == BETA_PLUGINS

    @pytest.mark.parametrize("code", sorted(BETA_PLUGINS))
    def test_a_beta_plugin_overrides_the_property_and_it_stays_read_only(self, code: str):
        plugin = _plugin(code)

        assert isinstance(inspect.getattr_static(type(plugin), "is_beta"), property)
        with pytest.raises(AttributeError):
            plugin.is_beta = False

    def test_the_plugins_whose_card_says_beta_are_the_beta_plugins(self):
        """The documentation is the source of «beta»: a card changes label (a plugin leaves the beta, a new one enters), ``is_beta`` follows."""
        cards = _cards()
        registered = set(_registered())
        assert len(cards) >= 30 and "broker_avanza" in cards, f"presence barrier: the page gives {len(cards)} cards, {sorted(cards)}"
        assert set(cards) <= registered, f"cards of no registered plugin: {sorted(set(cards) - registered)}"

        beta_cards = {code for code, desc in cards.items() if "🧪 Beta" in desc}

        assert beta_cards == {code for code in registered if _plugin(code).is_beta}
        assert beta_cards == BETA_PLUGINS, "the page and this file disagree: edit BETA_PLUGINS with the page"

    def test_alpha_plugins_are_not_beta(self):
        alpha = {code for code, desc in _cards().items() if "🔬 Alpha" in desc}

        assert alpha, "presence barrier: the page has Alpha cards"
        assert [code for code in sorted(alpha) if _plugin(code).is_beta] == []


# =============================================================================
# B. the marking by parse_file
# =============================================================================

_TR_UNKNOWN_ROW = "2025-02-03;Zorglub;-10;Test fund;IE00BKX55T58;1;;"


def _traderepublic_file(folder: Path) -> Path:
    """Trade Republic's Dutch CSV: its header and one row of a type nobody maps (an unknown row of a STABLE plugin)."""
    header = (SAMPLE_DIR / "traderepublic-export.csv").read_bytes().decode("utf-8-sig").splitlines()[0]
    path = folder / "traderepublic-unknown.csv"
    path.write_text(f"{header}\n{_TR_UNKNOWN_ROW}\n", encoding="utf-8")
    return path


def _avanza_unknown_file(folder: Path) -> Path:
    return write_layout(folder, AVANZA, AVANZA.good, {**AVANZA.good, "Typ av transaktion": "Mystery"})


def _through_parse_file(monkeypatch: pytest.MonkeyPatch, path: Path, plugin_code: str) -> BRIMParseOutput:
    """The parse as the API and the parse pool run it: ``parsing.parse_file``, the stored file found by its id (here a path of ``tmp_path``)."""
    BRIMProviderRegistry.auto_discover()
    monkeypatch.setattr(storage, "get_file_path", lambda file_id: path)
    return parse_file("file-id-of-the-test", plugin_code, BROKER_ID)


class TestTheMarking:
    def test_a_beta_plugin_notice_that_asks_for_a_report_is_marked_beta(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        path = _avanza_unknown_file(tmp_path)
        before = _plugin("broker_avanza").parse(path, BROKER_ID)  # the plugin itself does not mark: ``parse_file`` does
        assert [(w.code, w.context) for w in before.warnings] == [(ROWS_NOT_RECOGNIZED, {"count": 1, "report_issue": True})]

        out = _through_parse_file(monkeypatch, path, "broker_avanza")

        assert [(w.code, w.severity) for w in out.warnings] == [(ROWS_NOT_RECOGNIZED, "warning")]
        assert out.warnings[0].context == {"count": 1, "report_issue": True, "beta": True}
        assert type(out.warnings[0].context["beta"]) is bool
        assert [t.model_dump() for t in out.transactions] == [t.model_dump() for t in before.transactions], "the transactions are the plugin's own"
        assert out.warnings[0].evidence == before.warnings[0].evidence

    def test_a_stable_plugin_notice_never_gets_beta(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        path = _traderepublic_file(tmp_path)

        out = _through_parse_file(monkeypatch, path, "broker_traderepublic")

        unknown = [w for w in out.warnings if w.code == ROWS_NOT_RECOGNIZED]
        assert len(unknown) == 1, f"presence barrier: {[(w.code, w.context) for w in out.warnings]}"
        assert unknown[0].context == {"count": 1, "report_issue": True}
        assert [w.code for w in out.warnings if "beta" in (w.context or {})] == []

    @pytest.mark.parametrize("code", ["broker_avanza", "broker_bux", "broker_disnat", "broker_investimental"])
    def test_a_file_level_notice_of_a_beta_plugin_is_not_marked(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str):
        """A header and no row: the coded ``no_valid_transactions``, no link, no ``beta`` (Investimental since lane K3c G6: a plain string before)."""
        layout = {"broker_avanza": AVANZA, "broker_bux": BUX, "broker_disnat": DISNAT, "broker_investimental": INVESTIMENTAL}[code]

        out = _through_parse_file(monkeypatch, write_layout(tmp_path, layout), code)

        assert [(w.code, w.context) for w in out.warnings] == [("no_valid_transactions", None)]

    @pytest.mark.parametrize(
        ("code", "layout", "unknown"),
        [
            ("broker_finpension", FINPENSION, {"Category": "Zorglub"}),
            ("broker_investengine", INVESTENGINE, {"Transaction Type": "Zorglub"}),
            ("broker_rabobank", RABOBANK, {"Type mutatie": "Zorglub"}),
            ("broker_relai", RELAI, {"Transaction Type": "Zorglub"}),
            ("broker_parqet", PARQET, {"type": "Zorglub"}),
            ("broker_schwab", SCHWAB, {"Action": "Zorglub"}),
            ("broker_saxo", SAXO, {"Event": "Zorglub 2 @ 10.00 EUR"}),  # lane K3c G4
            ("broker_cryptocom", CRYPTOCOM, {"Transaction Kind": "zorglub"}),  # lane K3c G5
            ("broker_cointracking", COINTRACKING, {"Type": "Zorglub"}),  # lane K3c G5
            ("broker_delta", DELTA, {"Way": "ZORGLUB"}),  # lane K3c G5
        ],
        ids=["finpension", "investengine", "rabobank", "relai", "parqet", "schwab", "saxo", "cryptocom", "cointracking", "delta"],
    )
    def test_lane_k3c_g2_the_skip_notice_of_a_beta_plugin_is_marked_beta_by_parse_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str, layout: Layout, unknown: Dict[str, str]):
        path = write_layout(tmp_path, layout, layout.good, {**layout.good, **unknown})
        if code == "broker_parqet":  # its ``can_parse`` looks for the quoted names of the header, as Parqet writes them
            _, _, body = path.read_text(encoding="utf-8").partition("\n")
            path.write_text(";".join(f'"{name}"' for name in layout.header) + "\n" + body, encoding="utf-8")

        out = _through_parse_file(monkeypatch, path, code)

        assert [(w.code, w.severity, w.context) for w in out.warnings] == [(ROWS_NOT_RECOGNIZED, "warning", {"count": 1, "report_issue": True, "beta": True})]

    def test_lane_k3c_g6_the_unreadable_row_of_investimental_is_marked_beta_by_parse_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """Investimental (beta) has no row it does not recognise (an order it knows it may drop is silent): the row it leaves out loudly is
        ``rows_unreadable``, here a row with no Order ID beside a good order. The plugin asks for a report, ``parse_file`` marks it ``beta``. RED
        before G6: a plain string «Row 3: missing Order ID, skipping» and a «Summary» line."""
        path = write_layout(tmp_path, INVESTIMENTAL, INVESTIMENTAL.good, {**INVESTIMENTAL.good, "Order ID": ""})

        out = _through_parse_file(monkeypatch, path, "broker_investimental")

        assert [(w.code, w.severity, w.context) for w in out.warnings] == [(ROWS_UNREADABLE, "warning", {"count": 1, "report_issue": True, "beta": True})]
        assert [tx.type.value for tx in out.transactions] == ["BUY"], "presence barrier: the good order is imported"

    def test_lane_k3c_g4_the_skip_notice_of_revolut_asks_for_a_report_and_is_never_marked_beta(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """Revolut is STABLE (decision D4: RowSkips replaces the plain strings): its notice asks for a report (``report_issue`` True) and ``parse_file`` adds no ``beta`` key."""
        path = write_layout(tmp_path, REVOLUT, REVOLUT.good, {**REVOLUT.good, "Type": "Zorglub"})

        out = _through_parse_file(monkeypatch, path, "broker_revolut")

        assert [(w.code, w.severity, w.context) for w in out.warnings] == [(ROWS_NOT_RECOGNIZED, "warning", {"count": 1, "report_issue": True})]
        assert [w.code for w in out.warnings if "beta" in (w.context or {})] == []
        assert _plugin("broker_revolut").is_beta is False

    def test_lane_k3c_g3_schwab_dividend_read_as_interest_is_coded_and_not_marked_beta_by_parse_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """The row IS imported (as INTEREST): its note has a code and the values, no link to open an issue, so ``parse_file`` leaves it alone."""
        _, situations = SITUATIONS["schwab"]
        changes, context, message = situations["dividend_without_ticker_as_interest"]
        assert changes is not None
        path = write_layout(tmp_path, SCHWAB, SCHWAB.good, {**SCHWAB.good, **changes})

        out = _through_parse_file(monkeypatch, path, "broker_schwab")

        assert [(w.code, w.severity, w.context, w.message) for w in out.warnings] == [("dividend_without_ticker_as_interest", "warning", context, message)]
        assert "beta" not in (out.warnings[0].context or {}) and "report_issue" not in (out.warnings[0].context or {})

    @pytest.mark.parametrize(
        ("code", "layout", "situation"),
        [
            ("broker_cryptocom", CRYPTOCOM, "reward_without_units"),
            ("broker_cointracking", COINTRACKING, "crypto_fee_as_adjustment"),
            ("broker_delta", DELTA, "crypto_fee_as_adjustment"),
            ("broker_investimental", INVESTIMENTAL, "investimental_cash_estimated"),  # lane K3c G6
        ],
        ids=["cryptocom-reward_without_units", "cointracking-crypto_fee_as_adjustment", "delta-crypto_fee_as_adjustment", "investimental-investimental_cash_estimated"],
    )
    def test_lane_k3c_g5_a_coded_note_of_a_beta_plugin_is_not_marked_beta_by_parse_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str, layout: Layout, situation: str):
        """Neither note is a row to report: the crypto fee IS imported (an ADJUSTMENT), the reward without units has nothing to credit (D5), and
        Investimental's estimated amount is told on an order it imports (lane K3c G6; its three other notes on imported orders are pinned with their
        exact context in test_brim_investimental.py). So the plugin gives no link (``report_issue``) and ``parse_file`` adds no ``beta``, although
        the four plugins are beta."""
        _, situations = SITUATIONS[code.removeprefix("broker_")]
        changes, context, message = situations[situation]
        assert changes is not None
        path = write_layout(tmp_path, layout, layout.good, {**layout.good, **changes})

        out = _through_parse_file(monkeypatch, path, code)

        assert [(w.code, w.severity, w.context, w.message) for w in out.warnings] == [(situation, "warning", context, message)]
        assert "beta" not in (out.warnings[0].context or {}) and "report_issue" not in (out.warnings[0].context or {})
        assert _plugin(code).is_beta is True, "presence barrier: the plugin is beta, so the absence of ``beta`` is parse_file's choice"


class _StubPlugin:
    """A plugin of the tests: it answers ``can_parse`` and returns prepared notices, so ``parse_file`` is tried on the notices a real plugin does not give."""

    provider_code = "broker_stub_beta_test"
    provider_name = "Stub"

    def __init__(self, beta: bool, notices: List[BRIMNotice]):
        self._beta = beta
        self._notices = notices

    @property
    def is_beta(self) -> bool:
        return self._beta

    def can_parse(self, file_path: Path) -> bool:
        return True

    def parse(self, file_path: Path, broker_id: int) -> BRIMParseOutput:
        return BRIMParseOutput(transactions=[], warnings=[notice.model_copy(deep=True) for notice in self._notices], extracted_assets={})


def _notices() -> List[BRIMNotice]:
    return [
        BRIMNotice(severity="warning", code=ROWS_NOT_RECOGNIZED, message="2 rows", context={"count": 2, "report_issue": True}),
        BRIMNotice(severity="info", code="a_note", message="A note"),
        BRIMNotice(severity="warning", code="no_flag", message="m", context={"count": 1}),
        BRIMNotice(severity="warning", code="flag_false", message="m", context={"count": 1, "report_issue": False}),
        BRIMNotice(severity="warning", code="flag_text", message="m", context={"report_issue": "True"}),
        BRIMNotice(severity="warning", code="no_context", message="m"),
        BRIMNotice(severity="warning", code=ROWS_UNREADABLE, message="1 row", context={"count": 1, "report_issue": True}),
    ]


def _through_stub(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, beta: bool) -> BRIMParseOutput:
    stub = _StubPlugin(beta, _notices())
    path = tmp_path / "stub.csv"
    path.write_text("x\n", encoding="utf-8")
    monkeypatch.setattr(BRIMProviderRegistry, "get_provider_instance", staticmethod(lambda code, **kwargs: stub))
    monkeypatch.setattr(storage, "get_file_path", lambda file_id: path)
    return parse_file("file-id-of-the-test", stub.provider_code, BROKER_ID)


class TestTheMarkingOnPreparedNotices:
    def test_only_the_notices_with_a_true_report_issue_get_beta(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, beta=True)

        expected = [notice.model_dump() for notice in _notices()]
        expected[0]["context"] = {"count": 2, "report_issue": True, "beta": True}
        expected[6]["context"] = {"count": 1, "report_issue": True, "beta": True}
        assert [notice.model_dump() for notice in out.warnings] == expected

    def test_an_info_note_without_the_flag_never_gets_beta(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, beta=True)

        by_code = {notice.code: notice for notice in out.warnings}
        assert by_code["a_note"].context is None
        assert by_code["no_flag"].context == {"count": 1}
        assert by_code["flag_false"].context == {"count": 1, "report_issue": False}
        assert by_code["flag_text"].context == {"report_issue": "True"}, "``is True``: a text is not the flag"
        assert by_code["no_context"].context is None

    def test_a_stable_plugin_gets_nothing(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        out = _through_stub(monkeypatch, tmp_path, beta=False)

        assert [notice.model_dump() for notice in out.warnings] == [notice.model_dump() for notice in _notices()]

    def test_nothing_but_the_notices_changes(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        stable = _through_stub(monkeypatch, tmp_path, beta=False)
        beta = _through_stub(monkeypatch, tmp_path, beta=True)

        assert beta.model_dump(exclude={"warnings"}) == stable.model_dump(exclude={"warnings"})
        assert [(n.severity, n.code, n.message, n.evidence) for n in beta.warnings] == [(n.severity, n.code, n.message, n.evidence) for n in stable.warnings]


# =============================================================================
# C. Avanza, Bux and Disnat: the rows they leave out are RowSkips notices
# =============================================================================


class Skip:
    """One row that changes the good row of a layout, and what the plugin owes for it: the shared code and the reason of the evidence."""

    def __init__(self, changes: Dict[str, str], code: str, reason: str):
        self.changes, self.code, self.reason = changes, code, reason


#: plugin code -> (layout, {situation: Skip}, the text of the unknown type that the grouping test changes, a second one)
PLUGINS: Dict[str, Tuple[Layout, Dict[str, Skip], Tuple[str, str]]] = {
    "broker_avanza": (
        AVANZA,
        {
            "empty-type": Skip({"Typ av transaktion": ""}, ROWS_UNREADABLE, "empty transaction type"),
            "unknown-type": Skip({"Typ av transaktion": "Mystery"}, ROWS_NOT_RECOGNIZED, "unknown type: 'Mystery'"),
            "invalid-date": Skip({"Datum": "not-a-date"}, ROWS_UNREADABLE, "invalid date"),
            "missing-cash": Skip({"Belopp": ""}, ROWS_UNREADABLE, "missing cash amount for 'Insättning'"),
            "requires-asset": Skip({"Typ av transaktion": "Köp", "Antal": "1", "Belopp": "-100"}, ROWS_UNREADABLE, "BUY requires asset identifier"),
        },
        ("Mystery", "Enigma"),
    ),
    "broker_bux": (
        BUX,
        {
            "empty-type": Skip({"Transaction Type": ""}, ROWS_UNREADABLE, "empty transaction type"),
            "unknown-type": Skip({"Transaction Type": "Mystery", "Transaction Category": "other"}, ROWS_NOT_RECOGNIZED, "unknown type: 'Mystery'"),
            "invalid-date": Skip({"Transaction Time (CET)": "not-a-date"}, ROWS_UNREADABLE, "invalid date"),
            "missing-cash": Skip({"Transaction Amount": ""}, ROWS_UNREADABLE, "missing cash amount for 'SEPA Deposit'"),
            "requires-asset": Skip({"Transaction Category": "trades", "Transaction Type": "Buy Trade", "Asset Quantity": "1", "Transaction Amount": "-100"}, ROWS_UNREADABLE, "BUY requires asset identifier"),
        },
        ("Mystery", "Enigma"),
    ),
    "broker_disnat": (
        DISNAT,
        {
            "empty-type": Skip({"Type de transaction": ""}, ROWS_UNREADABLE, "empty transaction type"),
            "unknown-type": Skip({"Type de transaction": "MYSTERY"}, ROWS_NOT_RECOGNIZED, "unknown type: 'MYSTERY'"),
            "invalid-date": Skip({"Date de transaction": "-", "Date de règlement": "-"}, ROWS_UNREADABLE, "invalid date"),
            "missing-cash": Skip({"Montant de l'opération": ""}, ROWS_UNREADABLE, "missing cash amount for 'DEPOT'"),
            "requires-asset": Skip({"Type de transaction": "ACHAT", "Quantité": "1", "Montant de l'opération": "-100"}, ROWS_UNREADABLE, "BUY requires asset symbol"),
        },
        ("MYSTERY", "ENIGMA"),
    ),
}
SKIP_PARAMS = [pytest.param(code, situation, id=f"{code.removeprefix('broker_')}-{situation}") for code, (_, skips, _) in PLUGINS.items() for situation in skips]
NEW_VERSIONS = {"broker_avanza": "1.4.0", "broker_bux": "1.3.0", "broker_disnat": "1.0.2", "broker_freetrade": "1.4.0", "broker_coinbase": "1.3.0"}  # L11: the four stop guessing a currency
SHARED_CONTEXT = {"count": 1, "report_issue": True}


def _bad(code: str, situation: str) -> Dict[str, str]:
    layout, skips, _ = PLUGINS[code]
    return {**layout.good, **skips[situation].changes}


def _parse(code: str, path: Path) -> BRIMParseOutput:
    return _plugin(code).parse(path, BROKER_ID)


class TestTheSkippedRowsAreGrouped:
    @pytest.mark.parametrize(("code", "situation"), SKIP_PARAMS)
    def test_a_row_left_out_is_one_shared_notice_with_its_reason(self, tmp_path: Path, code: str, situation: str):
        layout, skips, _ = PLUGINS[code]
        skip = skips[situation]

        out = _parse(code, write_layout(tmp_path, layout, layout.good, _bad(code, situation)))

        # The first data row is row 2 and the bad one row 3 (the plugin's own counter: the header is row 1).
        assert [(w.code, w.severity) for w in out.warnings] == [(skip.code, "warning")], [(w.code, w.context) for w in out.warnings]
        notice = out.warnings[0]
        assert notice.context == SHARED_CONTEXT, "the plugin sets the count and the link; ``beta`` is set by parse_file"
        assert len(notice.evidence) == 1
        evidence = notice.evidence[0]
        assert evidence.row_numbers == [3]
        assert evidence.headers[-1] == "Reason"
        assert len(evidence.rows) == 1 and evidence.rows[0][-1] == skip.reason
        assert all(len(row) == len(evidence.headers) for row in evidence.rows)
        assert len(out.transactions) == 1, "only the good row is imported"

    @pytest.mark.parametrize("code", sorted(PLUGINS))
    def test_the_rows_of_one_reason_are_one_notice_unknown_first(self, tmp_path: Path, code: str):
        layout, skips, (first_type, second_type) = PLUGINS[code]
        unknown = skips["unknown-type"].changes
        rows = [
            _bad(code, "invalid-date"),  # row 3
            {**layout.good, **unknown},  # row 4
            _bad(code, "missing-cash"),  # row 5
            {**layout.good, **{key: value.replace(first_type, second_type) for key, value in unknown.items()}},  # row 6
        ]

        out = _parse(code, write_layout(tmp_path, layout, layout.good, *rows))

        assert [w.code for w in out.warnings] == [ROWS_NOT_RECOGNIZED, ROWS_UNREADABLE], [(w.code, w.context) for w in out.warnings]
        unknown_notice, unreadable_notice = out.warnings
        assert unknown_notice.context == {"count": 2, "report_issue": True}
        assert unreadable_notice.context == {"count": 2, "report_issue": True}
        assert unknown_notice.evidence[0].row_numbers == [4, 6]
        assert unreadable_notice.evidence[0].row_numbers == [3, 5]
        assert [row[-1] for row in unknown_notice.evidence[0].rows] == [f"unknown type: '{first_type}'", f"unknown type: '{second_type}'"]
        assert [row[-1] for row in unreadable_notice.evidence[0].rows] == ["invalid date", skips["missing-cash"].reason]
        assert len(out.transactions) == 1

    @pytest.mark.parametrize("code", sorted(PLUGINS))
    def test_no_row_left_out_is_a_warning_of_its_own_any_more(self, tmp_path: Path, code: str):
        layout, skips, _ = PLUGINS[code]
        rows = [{**layout.good, **skip.changes} for skip in skips.values()]

        out = _parse(code, write_layout(tmp_path, layout, layout.good, *rows))

        assert {w.code for w in out.warnings} == {ROWS_NOT_RECOGNIZED, ROWS_UNREADABLE}, [(w.code, w.message) for w in out.warnings]
        assert [w.code for w in out.warnings if w.code.startswith("row_") or w.code == "legacy"] == []
        counts = {w.code: w.context["count"] for w in out.warnings}
        assert counts == {ROWS_NOT_RECOGNIZED: 1, ROWS_UNREADABLE: len(skips) - 1}

    @pytest.mark.parametrize("code", sorted(PLUGINS))
    def test_through_parse_file_the_notices_are_beta(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str):
        layout, skips, _ = PLUGINS[code]
        path = write_layout(tmp_path, layout, layout.good, {**layout.good, **skips["unknown-type"].changes}, _bad(code, "invalid-date"))

        out = _through_parse_file(monkeypatch, path, code)

        assert {w.code: w.context for w in out.warnings} == {ROWS_NOT_RECOGNIZED: {"count": 1, "report_issue": True, "beta": True}, ROWS_UNREADABLE: {"count": 1, "report_issue": True, "beta": True}}


class TestWhatStaysCoded:
    @pytest.mark.parametrize("code", sorted(PLUGINS))
    def test_a_file_with_no_row_is_a_file_level_notice_without_a_link(self, tmp_path: Path, code: str):
        layout, _, _ = PLUGINS[code]

        out = _parse(code, write_layout(tmp_path, layout))

        assert [(w.code, w.severity, w.context, w.evidence) for w in out.warnings] == [("no_valid_transactions", "warning", None, [])]

    @pytest.mark.parametrize("code", sorted(PLUGINS))
    def test_a_file_whose_only_row_is_left_out_has_both_notices(self, tmp_path: Path, code: str):
        layout, skips, _ = PLUGINS[code]

        out = _parse(code, write_layout(tmp_path, layout, {**layout.good, **skips["unknown-type"].changes}))

        by_code = {w.code: w for w in out.warnings}
        assert sorted(by_code) == ["no_valid_transactions", ROWS_NOT_RECOGNIZED], [(w.code, w.context) for w in out.warnings]
        assert by_code["no_valid_transactions"].context is None
        assert by_code[ROWS_NOT_RECOGNIZED].context == SHARED_CONTEXT
        assert out.transactions == []

    @pytest.mark.parametrize("code", sorted(PLUGINS))
    def test_a_discarded_quantity_stays_a_per_row_notice_without_a_link(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str):
        """The row IS imported (only a quantity it had is dropped), so there is nothing to report: no ``report_issue``, hence no ``beta`` either."""
        layout, skips, _ = PLUGINS[code]
        short_name = code.removeprefix("broker_")
        discarded, context, message = SITUATIONS[short_name][1]["row_discarded_quantity"]
        assert discarded is not None
        path = write_layout(tmp_path, layout, layout.good, {**layout.good, **discarded}, {**layout.good, **skips["unknown-type"].changes})

        plain = _parse(code, path)
        marked = _through_parse_file(monkeypatch, path, code)

        for out in (plain, marked):
            by_code = {w.code: w for w in out.warnings}
            assert sorted(by_code) == ["row_discarded_quantity", ROWS_NOT_RECOGNIZED], [(w.code, w.context) for w in out.warnings]
            assert by_code["row_discarded_quantity"].context == context
            assert by_code["row_discarded_quantity"].message == message
            assert by_code[ROWS_NOT_RECOGNIZED].evidence[0].row_numbers == [4]
            assert len(out.transactions) >= 2, "the good row and the row that loses its quantity are imported"
        assert [w.code for w in marked.warnings if (w.context or {}).get("beta")] == [ROWS_NOT_RECOGNIZED], "only the notice with the link is beta; the discarded quantity has no link"
        assert not [w.code for w in plain.warnings if "beta" in (w.context or {})]

    @pytest.mark.parametrize(("code", "version"), sorted(NEW_VERSIONS.items()), ids=sorted(NEW_VERSIONS))
    def test_the_plugin_version_is_bumped(self, code: str, version: str):
        assert _plugin(code).plugin_version == version


# =============================================================================
# E. lot L11: a row with an amount and an empty currency is left out, never guessed
# =============================================================================

MISSING = "missing currency"
UNREADABLE_CURRENCY = "unreadable currency"
GOOD_ASSET = "SE0000000001"

#: The column each plugin read the currency of a row from, and (before lot L11) guessed when it was empty.
CURRENCY_COLUMN = {"broker_avanza": "Transaktionsvaluta", "broker_bux": "Transaction Currency", "broker_freetrade": "Account Currency", "broker_coinbase": "Price Currency"}
#: Every currency cell of the four is empty in these rows; the amount is not (a figure the plugin imported in a currency it had made up).
Case = Tuple[Dict[str, str], str]

CURRENCY_CASES: Dict[str, Tuple[Layout, Dict[str, Case]]] = {
    "broker_avanza": (
        AVANZA,
        {
            "deposit": ({"Transaktionsvaluta": ""}, MISSING),
            "deposit-blank": ({"Transaktionsvaluta": "   "}, MISSING),
            "buy": ({"Typ av transaktion": "Köp", "Antal": "2", "Belopp": "-100", "ISIN": GOOD_ASSET, "Transaktionsvaluta": ""}, MISSING),
            "dividend-with-courtage": ({"Typ av transaktion": "Utdelning", "Belopp": "50", "Courtage (SEK)": "1", "ISIN": GOOD_ASSET, "Transaktionsvaluta": ""}, MISSING),
        },
    ),
    "broker_bux": (
        BUX,
        {
            "deposit": ({"Transaction Currency": ""}, MISSING),
            "deposit-blank": ({"Transaction Currency": "   "}, MISSING),
            "buy": ({"Transaction Category": "trades", "Transaction Type": "Buy Trade", "Asset Id": GOOD_ASSET, "Asset Name": "Synthetic security", "Asset Quantity": "2", "Transaction Amount": "-100", "Transaction Currency": ""}, MISSING),
            "dividend-in-the-transaction-columns": ({"Transaction Category": "dividends", "Transaction Type": "Cash Dividend", "Asset Id": GOOD_ASSET, "Asset Name": "Synthetic security", "Transaction Amount": "8.50", "Transaction Currency": ""}, MISSING),
            # The dividend columns hold a net but no currency, so the row falls back to its Transaction columns, which have none either
            "dividend-without-its-currency": (
                {"Transaction Category": "dividends", "Transaction Type": "Cash Dividend", "Asset Id": GOOD_ASSET, "Asset Name": "Synthetic security", "Dividend Net Amount": "8.50", "Dividend Currency": "", "Transaction Amount": "8.50", "Transaction Currency": ""},
                MISSING,
            ),
            # A cell that is not empty and is not a currency code was guessed EUR as well
            "currency-too-long": ({"Transaction Currency": "EURO"}, UNREADABLE_CURRENCY),
            "currency-with-a-digit": ({"Transaction Currency": "E1R"}, UNREADABLE_CURRENCY),
            "currency-a-symbol": ({"Transaction Currency": "€"}, UNREADABLE_CURRENCY),
        },
    ),
    "broker_freetrade": (
        FREETRADE,
        {
            "top-up": ({"Account Currency": ""}, MISSING),
            "top-up-blank": ({"Account Currency": "   "}, MISSING),
            "withdrawal": ({"Type": "WITHDRAWAL", "Account Currency": ""}, MISSING),
            "buy": ({"Type": "ORDER", "Buy / Sell": "BUY", "ISIN": GOOD_ASSET, "Ticker": "SYN", "Quantity": "2", "Total Amount": "-100", "Account Currency": ""}, MISSING),
            "dividend": ({"Type": "DIVIDEND", "ISIN": GOOD_ASSET, "Ticker": "SYN", "Quantity": "10", "Total Amount": "8.50", "Account Currency": ""}, MISSING),
            # A free share has no cash: its price per share is the money figure
            "free-share-with-a-price": ({"Type": "FREESHARE_ORDER", "ISIN": GOOD_ASSET, "Ticker": "SYN", "Quantity": "1", "Total Amount": "", "Price per Share in Account Currency": "3.21", "Account Currency": ""}, MISSING),
        },
    ),
    "broker_coinbase": (
        COINBASE,
        {
            "buy": ({"Price Currency": ""}, MISSING),
            "buy-blank": ({"Price Currency": "   "}, MISSING),
            "sell": ({"Transaction Type": "Sell", "Total (inclusive of fees and/or spread)": "€995.00", "Price Currency": ""}, MISSING),
            # (A Convert is no longer here: since lane K3b it is a row not recognised whatever its currency, test_brim_coinbase.py.)
            # No total, but a fee above zero is money too
            "fee-only": ({"Total (inclusive of fees and/or spread)": "", "Fees and/or Spread": "€0.10", "Price Currency": ""}, MISSING),
            "reward-with-a-subtotal": ({"Transaction Type": "Staking Income", "Asset": "ETH", "Subtotal": "€10.00", "Total (inclusive of fees and/or spread)": "€10.00", "Price Currency": ""}, MISSING),
            "reward-with-a-fee": ({"Transaction Type": "Rewards Income", "Asset": "ETH", "Total (inclusive of fees and/or spread)": "", "Fees and/or Spread": "€0.25", "Price Currency": ""}, MISSING),
        },
    ),
}
CURRENCY_PARAMS = [pytest.param(code, situation, id=f"{code.removeprefix('broker_')}-{situation}") for code, (_, situations) in CURRENCY_CASES.items() for situation in situations]


def _currency_row(code: str, situation: str) -> Dict[str, str]:
    layout, situations = CURRENCY_CASES[code]
    return {**layout.good, **situations[situation][0]}


class TestARowWithAnAmountAndNoCurrencyIsLeftOut:
    @pytest.mark.parametrize(("code", "situation"), CURRENCY_PARAMS)
    def test_it_is_one_unreadable_row_with_the_reason_and_the_good_row_is_imported(self, tmp_path: Path, code: str, situation: str):
        layout, situations = CURRENCY_CASES[code]
        reason = situations[situation][1]

        out = _parse(code, write_layout(tmp_path, layout, layout.good, _currency_row(code, situation)))

        # The first data row is row 2 (the good one), the bad one row 3: the plugin's own counter, the header being row 1.
        assert [(w.code, w.severity) for w in out.warnings] == [(ROWS_UNREADABLE, "warning")], [(w.code, w.message) for w in out.warnings]
        notice = out.warnings[0]
        assert notice.context == SHARED_CONTEXT, "the plugin sets the count and the link; ``beta`` is set by parse_file"
        assert len(notice.evidence) == 1
        evidence = notice.evidence[0]
        assert evidence.row_numbers == [3]
        assert evidence.headers[-1] == "Reason"
        assert len(evidence.rows) == 1 and evidence.rows[0][-1] == reason
        assert all(len(row) == len(evidence.headers) for row in evidence.rows)
        assert out.validation_issues == []
        assert len(out.transactions) == 1, "only the good row is imported: the other is left out, not imported in a guessed currency"
        good_cash = out.transactions[0].cash
        assert good_cash is not None and good_cash.code == layout.good[CURRENCY_COLUMN[code]], "the one transaction is the good row, in its own currency"
        assert out.field_todos == [], "a row left out leaves no todo behind"

    @pytest.mark.parametrize("code", sorted(CURRENCY_CASES))
    def test_two_such_rows_are_one_notice_with_a_count_of_two(self, tmp_path: Path, code: str):
        layout, situations = CURRENCY_CASES[code]
        first, second = list(situations)[:2]

        out = _parse(code, write_layout(tmp_path, layout, layout.good, _currency_row(code, first), _currency_row(code, second)))

        assert [w.code for w in out.warnings] == [ROWS_UNREADABLE]
        assert out.warnings[0].context == {"count": 2, "report_issue": True}
        assert out.warnings[0].evidence[0].row_numbers == [3, 4]
        assert [row[-1] for row in out.warnings[0].evidence[0].rows] == [situations[first][1], situations[second][1]]
        assert len(out.transactions) == 1

    @pytest.mark.parametrize("code", sorted(CURRENCY_CASES))
    def test_through_parse_file_the_notice_is_beta(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str):
        layout, situations = CURRENCY_CASES[code]
        path = write_layout(tmp_path, layout, layout.good, _currency_row(code, next(iter(situations))))

        out = _through_parse_file(monkeypatch, path, code)

        assert {w.code: w.context for w in out.warnings} == {ROWS_UNREADABLE: {"count": 1, "report_issue": True, "beta": True}}

    @pytest.mark.parametrize("code", sorted(CURRENCY_CASES))
    def test_a_row_with_a_currency_is_still_imported(self, tmp_path: Path, code: str):
        """Guard (green today and after): the same rows with the currency written import, so the cases above fail for the currency alone."""
        layout, situations = CURRENCY_CASES[code]
        column = CURRENCY_COLUMN[code]
        rows = [{**_currency_row(code, situation), column: layout.good[column]} for situation, (_, reason) in situations.items() if reason == MISSING]

        out = _parse(code, write_layout(tmp_path, layout, *rows))

        assert [w for w in out.warnings if w.code in (ROWS_UNREADABLE, ROWS_NOT_RECOGNIZED)] == []
        assert out.transactions, f"presence barrier: {code} imports nothing from {len(rows)} rows"
        assert {tx.cash.code for tx in out.transactions if tx.cash} == {layout.good[column]}


class TestARowWithNoMoneyFigureAndNoCurrencyIsAsItWas:
    """Guards (green today and after): the currency is asked of a row that has a figure; a row without one is not the currency's business."""

    @pytest.mark.parametrize(
        ("code", "changes", "reason"),
        [
            pytest.param("broker_avanza", {"Belopp": "", "Transaktionsvaluta": ""}, "missing cash amount for 'Insättning'", id="avanza-no-amount-no-currency"),
            pytest.param("broker_bux", {"Transaction Amount": "", "Transaction Currency": ""}, "missing cash amount for 'SEPA Deposit'", id="bux-no-amount-no-currency"),
            # Shifted columns whose Cash Balance Amount is not a currency code either: the old answer was «no amount», and it stays
            pytest.param("broker_bux", {"Transaction Amount": "", "Transaction Currency": "100", "Cash Balance Amount": "500"}, "missing cash amount for 'SEPA Deposit'", id="bux-shifted-without-a-code"),
        ],
    )
    def test_a_row_with_no_amount_is_still_refused_for_its_amount(self, tmp_path: Path, code: str, changes: Dict[str, str], reason: str):
        layout, _ = CURRENCY_CASES[code]

        out = _parse(code, write_layout(tmp_path, layout, layout.good, {**layout.good, **changes}))

        assert [(w.code, w.context) for w in out.warnings] == [(ROWS_UNREADABLE, SHARED_CONTEXT)]
        assert out.warnings[0].evidence[0].rows[0][-1] == reason
        assert len(out.transactions) == 1

    @pytest.mark.parametrize(
        ("code", "changes", "todo_symbol"),
        [
            pytest.param("broker_freetrade", {"Type": "FREESHARE_ORDER", "ISIN": GOOD_ASSET, "Ticker": "SYN", "Quantity": "1", "Total Amount": "", "Account Currency": ""}, "SYN", id="freetrade-free-share-without-a-price"),
            pytest.param(
                "broker_coinbase",
                {"Transaction Type": "Staking Income", "Asset": "ETH", "Quantity Transacted": "0.5", "Total (inclusive of fees and/or spread)": "", "Fees and/or Spread": "", "Price Currency": ""},
                "ETH",
                id="coinbase-reward-without-a-value",
            ),
        ],
    )
    def test_a_reward_with_no_value_and_no_currency_is_imported_with_its_todo(self, tmp_path: Path, code: str, changes: Dict[str, str], todo_symbol: str):
        layout, _ = CURRENCY_CASES[code]

        out = _parse(code, write_layout(tmp_path, layout, layout.good, {**layout.good, **changes}))

        assert out.warnings == [], [(w.code, w.message) for w in out.warnings]
        assert out.validation_issues == []
        assert [tx.type.value for tx in out.transactions] == ["DEPOSIT" if code == "broker_freetrade" else "BUY", "REWARD"]
        assert out.transactions[1].cash is None and out.transactions[1].cost_basis_override is None
        assert len(out.field_todos) == 1 and todo_symbol in out.field_todos[0].message


class TestBuxKeepsItsOtherWaysToFindACurrency:
    """Guards (green today and after): the shifted columns of the sample and the dividend columns are read as before."""

    def test_shifted_columns_amount_in_the_currency_cell_and_the_code_in_the_cash_balance(self, tmp_path: Path):
        """The export of the sample's first rows: «Transaction Amount» empty, the amount where the currency should be, the code in «Cash Balance Amount»."""
        row = {**BUX.good, "Transaction Amount": "", "Transaction Currency": "100", "Cash Balance Amount": "USD"}

        out = _parse("broker_bux", write_layout(tmp_path, BUX, row))

        assert out.warnings == []
        assert [(tx.type.value, tx.cash.amount, tx.cash.code) for tx in out.transactions] == [("DEPOSIT", Decimal("100"), "USD")]

    def test_the_dividend_path_reads_its_own_net_and_currency(self, tmp_path: Path):
        row = {
            **BUX.good,
            "Transaction Category": "dividends",
            "Transaction Type": "Cash Dividend",
            "Asset Id": GOOD_ASSET,
            "Asset Name": "Synthetic security",
            "Transaction Amount": "",
            "Transaction Currency": "",
            "Dividend Currency": "USD",
            "Dividend Net Amount": "8.50",
        }

        out = _parse("broker_bux", write_layout(tmp_path, BUX, row))

        assert out.warnings == []
        assert [(tx.type.value, tx.cash.amount, tx.cash.code) for tx in out.transactions] == [("DIVIDEND", Decimal("8.50"), "USD")]

    def test_a_dividend_without_its_currency_uses_the_transaction_currency(self, tmp_path: Path):
        row = {
            **BUX.good,
            "Transaction Category": "dividends",
            "Transaction Type": "Cash Dividend",
            "Asset Id": GOOD_ASSET,
            "Asset Name": "Synthetic security",
            "Transaction Amount": "8.50",
            "Transaction Currency": "GBP",
            "Dividend Currency": "",
            "Dividend Net Amount": "8.50",
        }

        out = _parse("broker_bux", write_layout(tmp_path, BUX, row))

        assert out.warnings == []
        assert [(tx.type.value, tx.cash.amount, tx.cash.code) for tx in out.transactions] == [("DIVIDEND", Decimal("8.50"), "GBP")]

    def test_a_currency_code_in_lower_case_is_still_a_code(self, tmp_path: Path):
        out = _parse("broker_bux", write_layout(tmp_path, BUX, {**BUX.good, "Transaction Currency": "usd"}))

        assert out.warnings == []
        assert [(tx.cash.amount, tx.cash.code) for tx in out.transactions] == [(Decimal("100"), "USD")]


class TestSwissquoteKeepsItsRefusal:
    """Swissquote already left out a row with no currency (``missing currency``): pinned, unchanged, at 1.5.0."""

    def test_the_row_is_unreadable_with_its_reason_and_beta_through_parse_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        sample = "swissquote-export.csv"
        path, line = _write_with_row(tmp_path, sample, _with(_SWISSQUOTE_ROW, c12=""), ";")
        base = _plugin("broker_swissquote").parse(SAMPLE_DIR / sample, BROKER_ID)

        plain = _parse("broker_swissquote", path)
        marked = _through_parse_file(monkeypatch, path, "broker_swissquote")

        for out in (plain, marked):
            unreadable = [w for w in out.warnings if w.code == ROWS_UNREADABLE]
            assert len(unreadable) == 1, [(w.code, w.context) for w in out.warnings]
            evidence = unreadable[0].evidence[0]
            assert evidence.row_numbers == [line] and evidence.rows[0][-1] == MISSING
            assert len(out.transactions) == len(base.transactions), "the row gives no transaction"
        assert plain.warnings[[w.code for w in plain.warnings].index(ROWS_UNREADABLE)].context == SHARED_CONTEXT
        assert [w.code for w in marked.warnings if (w.context or {}).get("beta")] == [ROWS_UNREADABLE], "only the notice with the link is beta"
        assert not [w.code for w in plain.warnings if "beta" in (w.context or {})]

    def test_the_version_stays(self):
        assert _plugin("broker_swissquote").plugin_version == "1.5.0"


# =============================================================================
# F. lot L11: Freetrade and Coinbase leave their other rows out through RowSkips
# =============================================================================

#: A row Freetrade cannot read as an order: a direction, ISIN and quantity so that only the direction is wrong
_FT_ORDER = {"Type": "ORDER", "ISIN": GOOD_ASSET, "Ticker": "SYN", "Quantity": "1", "Total Amount": "-100"}

#: plugin code -> (layout, {situation: Skip}); the good row of each layout imports as it is, and each Skip changes it. The reasons are the plugins' own words.
NEW_PLUGINS: Dict[str, Tuple[Layout, Dict[str, Skip]]] = {
    "broker_freetrade": (
        FREETRADE,
        {
            "unknown-type": Skip({"Type": "MYSTERY_TYPE"}, ROWS_NOT_RECOGNIZED, "unknown type: 'mystery_type'"),
            "unknown-direction": Skip({**_FT_ORDER, "Buy / Sell": "HOLD"}, ROWS_NOT_RECOGNIZED, "unknown order direction: 'HOLD'"),
            "empty-direction": Skip({**_FT_ORDER, "Buy / Sell": ""}, ROWS_NOT_RECOGNIZED, "unknown order direction: ''"),
            "invalid-date": Skip({"Timestamp": "not-a-date"}, ROWS_UNREADABLE, "invalid date"),
            "buy-requires-asset": Skip({"Type": "ORDER", "Buy / Sell": "BUY", "Quantity": "1", "Total Amount": "-100"}, ROWS_UNREADABLE, "BUY requires asset identifier"),
            "dividend-requires-asset": Skip({"Type": "DIVIDEND", "Total Amount": "5"}, ROWS_UNREADABLE, "DIVIDEND requires asset identifier"),
            "missing-currency": Skip({"Account Currency": ""}, ROWS_UNREADABLE, MISSING),
        },
    ),
    "broker_coinbase": (
        COINBASE,
        {
            "unknown-type": Skip({"Transaction Type": "Zorglub"}, ROWS_NOT_RECOGNIZED, "unknown type: 'zorglub'"),
            "invalid-date": Skip({"Timestamp": "not-a-date"}, ROWS_UNREADABLE, "invalid date"),
            "missing-currency": Skip({"Price Currency": ""}, ROWS_UNREADABLE, MISSING),
        },
    ),
}
NEW_PLUGIN_PARAMS = [pytest.param(code, situation, id=f"{code.removeprefix('broker_')}-{situation}") for code, (_, skips) in NEW_PLUGINS.items() for situation in skips]


def _bad_row(code: str, situation: str) -> Dict[str, str]:
    layout, skips = NEW_PLUGINS[code]
    return {**layout.good, **skips[situation].changes}


class TestFreetradeAndCoinbaseSkippedRowsAreGrouped:
    @pytest.mark.parametrize(("code", "situation"), NEW_PLUGIN_PARAMS)
    def test_a_row_left_out_is_one_shared_notice_with_its_reason(self, tmp_path: Path, code: str, situation: str):
        layout, skips = NEW_PLUGINS[code]
        skip = skips[situation]

        out = _parse(code, write_layout(tmp_path, layout, layout.good, _bad_row(code, situation)))

        assert [(w.code, w.severity) for w in out.warnings] == [(skip.code, "warning")], [(w.code, w.message) for w in out.warnings]
        notice = out.warnings[0]
        assert notice.context == SHARED_CONTEXT, "the plugin sets the count and the link; ``beta`` is set by parse_file"
        assert len(notice.evidence) == 1
        evidence = notice.evidence[0]
        assert evidence.row_numbers == [3], "the plugin's own counter: the header is row 1, the good row 2"
        assert evidence.headers[-1] == "Reason"
        assert len(evidence.rows) == 1 and evidence.rows[0][-1] == skip.reason
        assert all(len(row) == len(evidence.headers) for row in evidence.rows)
        assert len(out.transactions) == 1, "only the good row is imported"
        assert [w for w in out.warnings if w.code == "legacy"] == []

    @pytest.mark.parametrize("code", sorted(NEW_PLUGINS))
    def test_the_rows_of_one_reason_are_one_notice_unknown_first(self, tmp_path: Path, code: str):
        layout, skips = NEW_PLUGINS[code]
        names = list(skips)
        # The unreadable situations first, so that the order of the file is not the order of the notices
        ordered = sorted(names, key=lambda name: skips[name].code == ROWS_NOT_RECOGNIZED)
        rows = [_bad_row(code, name) for name in ordered]

        out = _parse(code, write_layout(tmp_path, layout, layout.good, *rows))

        line = {name: 3 + index for index, name in enumerate(ordered)}
        unknown = [name for name in ordered if skips[name].code == ROWS_NOT_RECOGNIZED]
        unreadable = [name for name in ordered if skips[name].code == ROWS_UNREADABLE]
        assert [w.code for w in out.warnings] == [ROWS_NOT_RECOGNIZED, ROWS_UNREADABLE], [(w.code, w.context) for w in out.warnings]
        unknown_notice, unreadable_notice = out.warnings
        assert unknown_notice.context == {"count": len(unknown), "report_issue": True}
        assert unreadable_notice.context == {"count": len(unreadable), "report_issue": True}
        assert unknown_notice.evidence[0].row_numbers == [line[name] for name in unknown]
        assert unreadable_notice.evidence[0].row_numbers == [line[name] for name in unreadable]
        assert [row[-1] for row in unknown_notice.evidence[0].rows] == [skips[name].reason for name in unknown]
        assert [row[-1] for row in unreadable_notice.evidence[0].rows] == [skips[name].reason for name in unreadable]
        assert len(out.transactions) == 1

    @pytest.mark.parametrize("code", sorted(NEW_PLUGINS))
    def test_through_parse_file_the_notices_are_beta(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str):
        layout, skips = NEW_PLUGINS[code]
        unknown = next(name for name, skip in skips.items() if skip.code == ROWS_NOT_RECOGNIZED)
        path = write_layout(tmp_path, layout, layout.good, _bad_row(code, unknown), _bad_row(code, "invalid-date"))

        out = _through_parse_file(monkeypatch, path, code)

        assert {w.code: w.context for w in out.warnings} == {ROWS_NOT_RECOGNIZED: {"count": 1, "report_issue": True, "beta": True}, ROWS_UNREADABLE: {"count": 1, "report_issue": True, "beta": True}}

    @pytest.mark.parametrize("code", sorted(NEW_PLUGINS))
    def test_a_file_with_no_row_is_a_file_level_notice_without_a_link(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str):
        layout, _ = NEW_PLUGINS[code]
        path = write_layout(tmp_path, layout)

        plain = _parse(code, path)
        marked = _through_parse_file(monkeypatch, path, code)

        for out in (plain, marked):
            assert [(w.code, w.severity, w.context, w.evidence, w.message) for w in out.warnings] == [("no_valid_transactions", "warning", None, [], "No valid transactions found in file")]

    @pytest.mark.parametrize("code", sorted(NEW_PLUGINS))
    def test_a_file_whose_only_row_is_left_out_has_both_notices(self, tmp_path: Path, code: str):
        layout, skips = NEW_PLUGINS[code]
        unknown = next(name for name, skip in skips.items() if skip.code == ROWS_NOT_RECOGNIZED)

        out = _parse(code, write_layout(tmp_path, layout, _bad_row(code, unknown)))

        by_code = {w.code: w for w in out.warnings}
        assert sorted(by_code) == ["no_valid_transactions", ROWS_NOT_RECOGNIZED], [(w.code, w.context) for w in out.warnings]
        assert by_code["no_valid_transactions"].context is None
        assert by_code[ROWS_NOT_RECOGNIZED].context == SHARED_CONTEXT
        assert by_code[ROWS_NOT_RECOGNIZED].evidence[0].row_numbers == [2]
        assert out.transactions == []

    @pytest.mark.parametrize(
        ("code", "kind"),
        [
            pytest.param("broker_freetrade", "MONTHLY_STATEMENT", id="freetrade-monthly-statement"),
            pytest.param("broker_freetrade", "PROPERTY", id="freetrade-property"),
            pytest.param("broker_coinbase", "Send", id="coinbase-send"),
            pytest.param("broker_coinbase", "Receive", id="coinbase-receive"),
        ],
    )
    def test_a_type_the_plugin_knows_it_drops_stays_silent(self, tmp_path: Path, code: str, kind: str):
        """Guard (green today and after)."""
        layout, _ = NEW_PLUGINS[code]
        column = "Type" if code == "broker_freetrade" else "Transaction Type"

        out = _parse(code, write_layout(tmp_path, layout, layout.good, {**layout.good, column: kind}))

        assert out.warnings == []
        assert len(out.transactions) == 1


# =============================================================================
# D. the issue form
# =============================================================================


def _form() -> Dict[str, Any]:
    assert ISSUE_FORM.is_file(), f"{ISSUE_FORM.relative_to(PROJECT_ROOT)} does not exist"
    loaded = yaml.safe_load(ISSUE_FORM.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def _fields(form: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {item["id"]: item for item in form["body"] if isinstance(item, dict) and "id" in item}


def _all_text(form: Dict[str, Any]) -> str:
    parts: List[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, str):
            parts.append(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(form)
    return "\n".join(parts)


class TestTheIssueForm:
    def test_it_is_a_github_issue_form(self):
        form = _form()

        assert form["name"] == "🧪 Beta importer problem"
        assert isinstance(form.get("description"), str) and form["description"].strip()
        assert isinstance(form["body"], list) and form["body"]
        assert all(item["type"] in ("markdown", "input", "textarea", "dropdown", "checkboxes") for item in form["body"])
        assert all(item["attributes"].get("label") for item in form["body"] if item["type"] != "markdown")
        ids = [item["id"] for item in form["body"] if "id" in item]
        assert len(ids) == len(set(ids)), "an id is used twice"

    def test_the_fields_github_prefills_from_the_url_are_there(self):
        """GitHub fills a form field from the query parameter named like its id: the wizard's link passes ``broker`` and ``notice-code``."""
        fields = _fields(_form())

        assert fields["broker"]["type"] == "input"
        assert fields["notice-code"]["type"] == "input"
        assert fields["what-happened"]["type"] == "textarea"

    def test_it_says_to_send_the_export_by_email_and_never_to_attach_it_in_public(self):
        text = _all_text(_form())

        assert re.search(r"e-?mail", text, re.I), "the form must say the export goes by email"
        assert re.search(r"(never|do not|don't)\W+(?:\w+\W+){0,4}attach", text, re.I), "the form must say never to attach the export"
        assert re.search(r"public", text, re.I)

    def test_it_prints_the_contact_address(self):
        """Developer decision 15/12/2026: the address is public on other issues already, so the form prints it (exactly this one), where the export is to be sent."""
        text = ISSUE_FORM.read_text(encoding="utf-8")

        assert CONTACT_EMAIL in text
        assert set(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)) == {CONTACT_EMAIL}, "no other address"

    def test_it_has_the_masking_rules(self):
        """What the user may change in the export (personal identifiers, dates by one shift, amounts by one factor) and what must stay as the broker wrote it."""
        text = _all_text(_form())

        assert re.search(r"personal\W+(?:\w+\W+){0,3}(identifiers?|data|details)", text, re.I), "personal identifiers are replaced"
        assert re.search(r"dates?\W+(?:\w+\W+){0,8}(shift|mov)\w*", text, re.I) and re.search(r"same\W+number\W+of\W+days", text, re.I), "dates: all shifted by the same number of days"
        assert re.search(r"amounts?\W+(?:\w+\W+){0,8}multipl\w*", text, re.I) and re.search(r"same\W+factor", text, re.I), "amounts: all multiplied by the same factor"
        for kept in ("file type", "sheets", "headers", "column order", "separators", "formats", "labels", "descriptions"):
            assert kept in text.lower(), f"the form must say to leave the {kept} as the broker writes them"
        assert re.search(r"internal", text, re.I), "the file is used only internally"
        assert re.search(r"invented", text, re.I), "the repository gets an invented example"

    def test_it_is_not_a_copy_of_the_plugin_request_form(self):
        form, other = _form(), yaml.safe_load(PLUGIN_REQUEST_FORM.read_text(encoding="utf-8"))

        assert form["name"] != other["name"]
        assert form.get("title") != other.get("title")
        assert form.get("labels") != other.get("labels")
        assert not set(_fields(form)) & set(_fields(other)), "a field id of the plugin request form is used again"
