"""
Test Suite: the warnings of a BRIM plugin carry a stable code and their values (``io.coded``)

A free-text warning (``warnings.append("Row 5: invalid date, skipping")``) reaches the wizard as the code ``legacy`` and cannot be
translated. A plugin that wraps its text in ``io.coded(code, message, **context)`` gives the wizard a code
(``importWizard.brimNotice.<code>``) and the values to put in the wording, and keeps the same English text as the fallback.

Two parts:

- A. BEHAVIOUR. Each converted plugin parses a tiny invented file with one row for every skip situation it has; the matching
  warning has the expected ``code``, the exact ``context`` and the exact old English ``message``.
- B. GATE over the source of every ``broker_*`` plugin (AST, nothing is run): the code of a call is a string literal, one code has one
  set of context keys and one message template everywhere, the catalogue ``EXPECTED`` below is what the code says, no context key is a
  name the wizard formats as money, and a converted plugin has no bare-string warning left. The gate is data driven: converting another
  plugin is a line in ``CONVERTED`` (and, for a new code, in ``EXPECTED``).

Every input is written in ``tmp_path`` with invented values. PURE: no server, no database.
"""

from __future__ import annotations

import ast
import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

from backend.app.config import PROJECT_ROOT
from backend.app.schemas.brim import BRIMParseOutput
from backend.app.services.brim.registry import BRIMProviderRegistry

PROVIDERS_DIR = PROJECT_ROOT / "backend" / "app" / "services" / "brim_providers"
BROKER_ID = 7
DAY = "2025-04-01"
ISIN = "SE0000000001"

#: The plugins whose warnings all carry a code. A later lot adds its plugin here: the gate then holds for it, and nothing else changes.
CONVERTED = ("avanza", "bux", "disnat")

#: The catalogue: code -> (context keys, the English text with ``{key}`` for each context value, plugins that use it today).
#: The text is the fallback the wizard shows when a translation is missing. Written out, never read from the plugins.
EXPECTED: Dict[str, Tuple[frozenset, str, Tuple[str, ...]]] = {
    "no_valid_transactions": (frozenset(), "No valid transactions found in file", ("avanza", "bux", "disnat")),
    "row_empty_type": (frozenset({"row"}), "Row {row}: empty transaction type, skipping", ("avanza", "bux", "disnat")),
    "row_unknown_type": (frozenset({"row", "type"}), "Row {row}: unknown type '{type}', skipping", ("avanza", "bux", "disnat")),
    "row_invalid_date_value": (frozenset({"row", "value"}), "Row {row}: invalid date '{value}', skipping", ("avanza", "bux")),
    "row_invalid_date": (frozenset({"row"}), "Row {row}: invalid date, skipping", ("disnat",)),
    "row_missing_cash_amount": (frozenset({"row", "type"}), "Row {row}: missing cash amount for '{type}', skipping", ("avanza", "bux", "disnat")),
    "row_discarded_quantity": (frozenset({"row", "type"}), "Row {row}: discarded quantity for {type}", ("avanza", "bux", "disnat")),
    "row_requires_asset_identifier": (frozenset({"row", "type"}), "Row {row}: {type} requires asset identifier, skipping", ("avanza", "bux")),
    "row_requires_asset_symbol": (frozenset({"row", "type"}), "Row {row}: {type} requires asset symbol, skipping", ("disnat",)),
}

#: The wizard formats a context key with one of these names as money, so it must come with a ``currency`` key.
MONEY_KEYS = frozenset({"amount", "cash", "charges", "nominale", "delta", "price", "quantity", "added_quantity"})


# =============================================================================
# A. BEHAVIOUR — the real plugin parses a tiny file
# =============================================================================


@dataclass(frozen=True)
class Layout:
    """How a plugin's file is written: the plugin code, the header, the delimiter and a row the plugin imports without a notice."""

    code: str
    header: Tuple[str, ...]
    delimiter: str
    good: Dict[str, str]


AVANZA = Layout(
    "broker_avanza",
    ("Datum", "Konto", "Typ av transaktion", "Värdepapper/beskrivning", "Antal", "Kurs", "Belopp", "Transaktionsvaluta", "Courtage (SEK)", "Valutakurs", "Instrumentvaluta", "ISIN", "Resultat"),
    ";",
    {"Datum": DAY, "Konto": "Synthetic", "Typ av transaktion": "Insättning", "Värdepapper/beskrivning": "Synthetic movement", "Belopp": "100", "Transaktionsvaluta": "SEK"},
)
BUX = Layout(
    "broker_bux",
    (
        "Transaction Time (CET)",
        "Transaction Category",
        "Transaction Type",
        "Transfer Type",
        "Transaction Amount",
        "Transaction Currency",
        "Cash Balance Amount",
        "Asset Id",
        "Asset Name",
        "Asset Quantity",
        "Asset Price",
        "Asset Currency",
        "Currency Pair",
        "Exchange Rate",
        "Profit And Loss Amount",
        "Profit And Loss Currency",
        "Dividend Currency",
        "Dividend Gross Amount",
        "Dividend Net Amount",
        "Dividend Tax Amount",
        "Transaction Description",
    ),
    ",",
    {"Transaction Time (CET)": f"{DAY} 10:00:00.000000", "Transaction Category": "transfers", "Transaction Type": "SEPA Deposit", "Transaction Amount": "100", "Transaction Currency": "EUR"},
)
DISNAT = Layout(
    "broker_disnat",
    ("Date de transaction", "Date de règlement", "Type de transaction", "Classe d'actif", "Symbole", "Description", "Marché", "Quantité", "Prix", "Devise du prix", "Commission payée", "Montant de l'opération", "Devise du compte"),
    ",",
    {"Date de transaction": DAY, "Date de règlement": DAY, "Type de transaction": "DEPOT", "Description": "Synthetic movement", "Quantité": "0", "Montant de l'opération": "100", "Devise du compte": "CAN"},
)


def _write(folder: Path, layout: Layout, *rows: Dict[str, str]) -> Path:
    path = folder / f"{layout.code}.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(layout.header), delimiter=layout.delimiter)
        writer.writeheader()
        writer.writerows({column: row.get(column, "") for column in layout.header} for row in rows)
    return path


def _parse(layout: Layout, path: Path) -> BRIMParseOutput:
    BRIMProviderRegistry.auto_discover()
    plugin = BRIMProviderRegistry.get_provider_instance(layout.code)
    assert plugin is not None, f"no BRIM plugin is registered as {layout.code}"
    return plugin.parse(path, BROKER_ID)


# A row that triggers a notice, written as the changes to the plugin's ``good`` row. It is the second data row of its file, so the
# plugin's own counter (the header is row 1) calls it row 3: that is the ``row`` of every context below.
BAD_ROW = 3

#: layout -> {code: (changes to the good row, expected context, expected message)}. ``None`` changes = a file with a header and no row.
SITUATIONS: Dict[str, Tuple[Layout, Dict[str, Tuple[Optional[Dict[str, str]], Optional[Dict[str, Any]], str]]]] = {
    "avanza": (
        AVANZA,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "row_empty_type": ({"Typ av transaktion": ""}, {"row": BAD_ROW}, "Row 3: empty transaction type, skipping"),
            "row_unknown_type": ({"Typ av transaktion": "Mystery"}, {"row": BAD_ROW, "type": "Mystery"}, "Row 3: unknown type 'Mystery', skipping"),
            "row_invalid_date_value": ({"Datum": "not-a-date"}, {"row": BAD_ROW, "value": "not-a-date"}, "Row 3: invalid date 'not-a-date', skipping"),
            "row_missing_cash_amount": ({"Belopp": ""}, {"row": BAD_ROW, "type": "Insättning"}, "Row 3: missing cash amount for 'Insättning', skipping"),
            "row_discarded_quantity": (
                {"Typ av transaktion": "Utdelning", "Antal": "5", "ISIN": ISIN},
                {"row": BAD_ROW, "type": "DIVIDEND"},
                "Row 3: discarded quantity for DIVIDEND",
            ),
            "row_requires_asset_identifier": (
                {"Typ av transaktion": "Köp", "Antal": "1", "Belopp": "-100"},
                {"row": BAD_ROW, "type": "BUY"},
                "Row 3: BUY requires asset identifier, skipping",
            ),
        },
    ),
    "bux": (
        BUX,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "row_empty_type": ({"Transaction Type": ""}, {"row": BAD_ROW}, "Row 3: empty transaction type, skipping"),
            "row_unknown_type": ({"Transaction Type": "Mystery", "Transaction Category": "other"}, {"row": BAD_ROW, "type": "Mystery"}, "Row 3: unknown type 'Mystery', skipping"),
            "row_invalid_date_value": ({"Transaction Time (CET)": "not-a-date"}, {"row": BAD_ROW, "value": "not-a-date"}, "Row 3: invalid date 'not-a-date', skipping"),
            "row_missing_cash_amount": ({"Transaction Amount": ""}, {"row": BAD_ROW, "type": "SEPA Deposit"}, "Row 3: missing cash amount for 'SEPA Deposit', skipping"),
            "row_discarded_quantity": (
                {
                    "Transaction Category": "dividends",
                    "Transaction Type": "Cash Dividend",
                    "Asset Id": ISIN,
                    "Asset Name": "Synthetic security",
                    "Asset Quantity": "5",
                    "Dividend Currency": "EUR",
                    "Dividend Net Amount": "8.50",
                },
                {"row": BAD_ROW, "type": "DIVIDEND"},
                "Row 3: discarded quantity for DIVIDEND",
            ),
            "row_requires_asset_identifier": (
                {"Transaction Category": "trades", "Transaction Type": "Buy Trade", "Asset Quantity": "1", "Transaction Amount": "-100"},
                {"row": BAD_ROW, "type": "BUY"},
                "Row 3: BUY requires asset identifier, skipping",
            ),
        },
    ),
    "disnat": (
        DISNAT,
        {
            "no_valid_transactions": (None, None, "No valid transactions found in file"),
            "row_empty_type": ({"Type de transaction": ""}, {"row": BAD_ROW}, "Row 3: empty transaction type, skipping"),
            "row_unknown_type": ({"Type de transaction": "MYSTERY"}, {"row": BAD_ROW, "type": "MYSTERY"}, "Row 3: unknown type 'MYSTERY', skipping"),
            "row_invalid_date": ({"Date de transaction": "-", "Date de règlement": "-"}, {"row": BAD_ROW}, "Row 3: invalid date, skipping"),
            "row_missing_cash_amount": ({"Montant de l'opération": ""}, {"row": BAD_ROW, "type": "DEPOT"}, "Row 3: missing cash amount for 'DEPOT', skipping"),
            "row_discarded_quantity": (
                {"Type de transaction": "DIVIDENDE SOCIÉTÉ FIDUCIE", "Symbole": "SYN", "Quantité": "5"},
                {"row": BAD_ROW, "type": "DIVIDEND"},
                "Row 3: discarded quantity for DIVIDEND",
            ),
            "row_requires_asset_symbol": (
                {"Type de transaction": "ACHAT", "Quantité": "1", "Montant de l'opération": "-100"},
                {"row": BAD_ROW, "type": "BUY"},
                "Row 3: BUY requires asset symbol, skipping",
            ),
        },
    ),
}

CASES = [pytest.param(plugin, code, id=f"{plugin}-{code}") for plugin, (_, situations) in SITUATIONS.items() for code in situations]


@pytest.mark.parametrize("plugin, code", CASES)
def test_a_skip_situation_gives_a_coded_warning(tmp_path: Path, plugin: str, code: str):
    layout, situations = SITUATIONS[plugin]
    changes, context, message = situations[code]
    rows = [] if changes is None else [layout.good, {**layout.good, **changes}]

    out = _parse(layout, _write(tmp_path, layout, *rows))

    # The file is the test's own: its one situation is the only notice it can give.
    assert [(w.code, w.severity) for w in out.warnings] == [(code, "warning")]
    notice = out.warnings[0]
    assert notice.context == context
    assert notice.message == message
    assert notice.code != "legacy"


def test_the_good_row_alone_gives_no_notice(tmp_path: Path):
    """The baseline of every case above: the row they change is quiet."""
    for layout, _ in SITUATIONS.values():
        out = _parse(layout, _write(tmp_path, layout, layout.good))

        assert out.warnings == [], layout.code
        assert len(out.transactions) == 1, layout.code


def test_every_catalogue_code_of_a_converted_plugin_has_a_behaviour_case():
    """The table above and ``EXPECTED`` say the same: nothing in the catalogue is untested for a plugin that uses it."""
    for code, (_, _, plugins) in EXPECTED.items():
        for plugin in plugins:
            assert code in SITUATIONS[plugin][1], f"{plugin} uses {code} and has no behaviour case"
    for plugin, (_, situations) in SITUATIONS.items():
        for code in situations:
            assert plugin in EXPECTED[code][2], f"{plugin} has a case for {code}, the catalogue does not list it"


# =============================================================================
# B. GATE — the source of every broker plugin
# =============================================================================


@dataclass(frozen=True)
class Site:
    """One ``coded(...)`` call: where it is, its code, its context keys and its message template (placeholders written ``{}``)."""

    plugin: str
    where: str
    code: Optional[str]
    keys: frozenset
    template: Optional[str]
    problems: Tuple[str, ...]


def _is_coded_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Attribute) and func.attr == "coded") or (isinstance(func, ast.Name) and func.id == "coded")


def _template(node: ast.AST) -> Optional[str]:
    """The message as a template: a plain string as is, an f-string with each placeholder replaced by ``{}``; anything else is None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(part.value if isinstance(part, ast.Constant) else "{}" for part in node.values)
    return None


def scan_sites(source: str, plugin: str, filename: str) -> List[Site]:
    sites = []
    for node in ast.walk(ast.parse(source)):
        if not _is_coded_call(node):
            continue
        problems: List[str] = []
        where = f"{filename}:{node.lineno}"
        first = node.args[0] if node.args else None
        code = first.value if isinstance(first, ast.Constant) and isinstance(first.value, str) else None
        if code is None:
            problems.append("the first argument (the code) is not a string literal")
        message = node.args[1] if len(node.args) > 1 else next((kw.value for kw in node.keywords if kw.arg == "message"), None)
        template = _template(message) if message is not None else None
        if template is None:
            problems.append("the message is not a string literal or an f-string")
        if len(node.args) > 2:
            problems.append("the context is passed by position, it must be keywords")
        if any(kw.arg is None for kw in node.keywords):
            problems.append("the context is a ** expansion: its keys cannot be read")
        keys = frozenset(kw.arg for kw in node.keywords if kw.arg not in (None, "message"))
        sites.append(Site(plugin, where, code, keys, template, tuple(problems)))
    return sites


def bare_warnings(source: str, filename: str) -> List[str]:
    """The ``warnings.append(...)`` calls whose argument is a string literal or an f-string (they reach the wizard as ``legacy``)."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("append", "extend")):
            continue
        target = node.func.value
        if not ((isinstance(target, ast.Name) and target.id == "warnings") or (isinstance(target, ast.Attribute) and target.attr == "warnings")):
            continue
        for arg in node.args:
            items = arg.elts if isinstance(arg, (ast.List, ast.Tuple)) else [arg]
            if any(isinstance(item, ast.JoinedStr) or (isinstance(item, ast.Constant) and isinstance(item.value, str)) for item in items):
                found.append(f"{filename}:{node.lineno}")
    return found


def _plugin_files() -> List[Tuple[str, Path]]:
    files = [(folder.name.removeprefix("broker_"), path) for folder in sorted(PROVIDERS_DIR.glob("broker_*")) if folder.is_dir() for path in sorted(folder.rglob("*.py"))]
    assert len(files) > 20, f"the scan found {len(files)} plugin files under {PROVIDERS_DIR}: the folder moved?"
    return files


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _all_sites() -> List[Site]:
    return [site for plugin, path in _plugin_files() for site in scan_sites(_read(path), plugin, str(path.relative_to(PROJECT_ROOT)))]


def _normalised(text: str) -> str:
    """An EXPECTED text with its ``{key}`` placeholders as ``{}``, the form ``_template`` gives."""
    return re.sub(r"\{\w+\}", "{}", text)


def test_the_scan_sees_the_converted_plugins():
    """A scan that finds nothing proves nothing: each converted plugin has its sites, every code of ``EXPECTED`` is used."""
    sites = _all_sites()
    seen = {site.plugin for site in sites}
    assert set(CONVERTED) <= seen, f"no io.coded call found in: {sorted(set(CONVERTED) - seen)}"
    used = {site.code for site in sites}
    assert set(EXPECTED) <= used, f"in the catalogue, in no plugin: {sorted(set(EXPECTED) - used)}"


def test_every_call_is_readable():
    """(i) The code is a string literal (and the message a literal or an f-string, the context keywords): the gate below can read it."""
    bad = [f"{site.where}: {problem}" for site in _all_sites() for problem in site.problems]
    assert bad == []


def test_one_code_has_one_set_of_context_keys():
    """(ii) The wizard writes one translation per code and names its keys: every site of a code passes the same keys."""
    keys_by_code: Dict[str, Dict[frozenset, List[str]]] = {}
    for site in _all_sites():
        if site.code is not None:
            keys_by_code.setdefault(site.code, {}).setdefault(site.keys, []).append(f"{site.plugin} ({site.where})")
    split = {code: {tuple(sorted(keys)): where for keys, where in variants.items()} for code, variants in keys_by_code.items() if len(variants) > 1}
    assert split == {}


def test_one_code_has_one_message_template():
    """(iii) One code, one wording: the fallback text of a code is the same in every plugin that raises it."""
    templates_by_code: Dict[str, Dict[Optional[str], List[str]]] = {}
    for site in _all_sites():
        if site.code is not None:
            templates_by_code.setdefault(site.code, {}).setdefault(site.template, []).append(f"{site.plugin} ({site.where})")
    split = {code: variants for code, variants in templates_by_code.items() if len(variants) > 1}
    assert split == {}


@pytest.mark.parametrize("code", sorted(EXPECTED))
def test_the_code_says_what_the_catalogue_says(code: str):
    """(iii) The catalogue is the contract with the wizard's translations: its keys and its English text are what every site has."""
    keys, text, plugins = EXPECTED[code]
    sites = [site for site in _all_sites() if site.code == code]

    assert {site.keys for site in sites} == {keys}
    assert {site.template for site in sites} == {_normalised(text)}
    assert set(plugins) <= {site.plugin for site in sites}, "a plugin the catalogue lists does not raise this code"
    # The placeholders of the text are the keys of the context: nothing is interpolated that the translation cannot name.
    assert set(re.findall(r"\{(\w+)\}", text)) <= keys


def test_no_context_key_is_read_as_money_without_a_currency():
    """(iv) The wizard formats ``amount``, ``price``, ``quantity``... as money: a bare number under such a name needs its ``currency``."""
    bad = [f"{site.plugin} ({site.where}): {sorted(site.keys & MONEY_KEYS)}" for site in _all_sites() if site.keys & MONEY_KEYS and "currency" not in site.keys]
    assert bad == []


@pytest.mark.parametrize("plugin", CONVERTED)
def test_a_converted_plugin_has_no_bare_warning_left(plugin: str):
    """(v) Every warning of a converted plugin is ``io.coded(...)`` (or a notice built elsewhere): a plain string would be ``legacy``."""
    bare = [location for name, path in _plugin_files() if name == plugin for location in bare_warnings(_read(path), str(path.relative_to(PROJECT_ROOT)))]
    assert bare == []


# --- The gate has teeth: it reads source it is given, so it is tried on invented source --------------------------------------------------

BAD_SOURCE = """
def parse():
    warnings.append(f"Row {n}: invalid date, skipping")
    warnings.append("plain text")
    warnings.extend(["a", io.coded("ok", "fine")])
    self.warnings.append(io.coded(code_name, "x", row=n))
    warnings.append(io.coded("c1", "Row {n}", row=n, amount=3))
    warnings.append(io.coded("c2", "m", **extra))
    warnings.append(io.coded("c3", message_var))
"""
GOOD_SOURCE = """
def parse():
    warnings.append(io.coded("c1", f"Row {n}: {kind} left", row=n, type=kind))
    warnings.append(io.coded("c2", "No rows"))
    warnings.append(BRIMNotice(severity="info", code="x", message="m"))
"""


def test_the_scanner_finds_what_the_gate_forbids():
    sites = scan_sites(BAD_SOURCE, "invented", "invented.py")
    problems = {site.where.split(":")[1]: site.problems for site in sites if site.problems}

    assert len(problems) == 3  # a code that is not a literal, a ** expansion, a message that is not a literal
    assert any("not a string literal" in p for ps in problems.values() for p in ps)
    assert any("** expansion" in p for ps in problems.values() for p in ps)
    assert [site for site in sites if site.keys & MONEY_KEYS and "currency" not in site.keys]
    assert len(bare_warnings(BAD_SOURCE, "invented.py")) == 3  # the f-string, the string, the list holding a string


def test_the_scanner_lets_good_source_pass():
    sites = scan_sites(GOOD_SOURCE, "invented", "invented.py")

    assert [(site.code, site.keys, site.template, site.problems) for site in sites] == [
        ("c1", frozenset({"row", "type"}), "Row {}: {} left", ()),
        ("c2", frozenset(), "No rows", ()),
    ]
    assert bare_warnings(GOOD_SOURCE, "invented.py") == []
