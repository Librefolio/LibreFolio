"""The one home of the 15 significant digits: ``financial_math/significant_digits.py`` (lot PN-AVVIO of release 1.5).

* ``REAL_SIGNIFICANT_DIGITS`` (15): the digits a stored double gives back exactly;
* ``round_to_significant(value)`` -> ``(value rounded, whether it changed)``: half-even at the 15th significant digit;
* ``digit_counts(value)`` -> ``(decimal places, significant digits, integer digits)``, None when it is not finite.

They were in ``db/real_decimal.py`` and ``db/precision.py`` (there ``_digit_counts``). The layer's ``fx_rates.py`` read
the rounding from ``db/precision.py``, so whoever read an exchange rate loaded SQLAlchemy and every model: a Tool worker
too, which never touches the database (``test_tools_worker_startup.py``). Hence the rules guarded here:

(a) the module imports the standard library and nothing else;
(b) ``backend/app`` defines each of the three once, there: a second definition, or a name bound to it again, is a copy;
(c) nothing in ``backend/app`` or ``backend/test_scripts`` reads them from ``backend.app.db``, and ``db/precision.py``
    does not offer them any more.

The sources are parsed with ``ast``. Each rule asserts an absence, so its detector first proves that it sees a presence.
The module is imported when a test runs, never at collection: before the lot it does not exist, and the scans must
still say what they find. Pure: no database, no server, no network.
"""

from __future__ import annotations

import ast
import functools
import importlib
import sys
from decimal import ROUND_DOWN, Decimal, localcontext
from importlib.util import resolve_name
from pathlib import Path
from types import ModuleType

import pytest

D = Decimal
REPO_ROOT = Path(__file__).resolve().parents[4]
APP_ROOT = REPO_ROOT / "backend" / "app"
TESTS_ROOT = REPO_ROOT / "backend" / "test_scripts"

HOME = "backend.app.services.financial_math.significant_digits"
HOME_FILE = "backend/app/services/financial_math/significant_digits.py"
OLD_PACKAGE = "backend.app.db"

#: What the module offers, by the names each had: the digit count was private.
PRIMITIVES = {
    "REAL_SIGNIFICANT_DIGITS": ("REAL_SIGNIFICANT_DIGITS",),
    "round_to_significant": ("round_to_significant",),
    "digit_counts": ("digit_counts", "_digit_counts"),
}
NAMES = frozenset(name for names in PRIMITIVES.values() for name in names)

#: The presence barrier of the scan of the readers: files that read one of the three.
KNOWN_READERS = (
    "backend/app/db/precision.py",
    "backend/app/db/real_decimal.py",
    "backend/app/services/financial_math/fx_rates.py",
    "backend/app/services/financial_math/trade_amount.py",
    "backend/app/services/brim/parsing.py",
    "backend/test_scripts/test_services/test_financial_math/test_unit_price_single_home.py",
)


def _home() -> ModuleType:
    return importlib.import_module(HOME)


# =============================================================================
# The behaviour
# =============================================================================


def _same(actual: Decimal, expected: str) -> None:
    """Same value and same form: sign, digits and exponent."""
    assert actual.as_tuple() == D(expected).as_tuple(), f"{actual!r} is not {expected}"


def test_a_double_keeps_fifteen_significant_digits():
    digits = _home().REAL_SIGNIFICANT_DIGITS
    assert digits == 15 == sys.float_info.dig


@pytest.mark.parametrize(
    ("value", "rounded"),
    [
        ("1.2345678901234567", "1.23456789012346"),
        ("-1234.5678901234567", "-1234.56789012346"),
        # A tie at the 16th digit goes to the even 15th; one unit past the tie goes up.
        ("1.234567890123445", "1.23456789012344"),
        ("1.234567890123455", "1.23456789012346"),
        ("1.2345678901234450000001", "1.23456789012345"),
        ("1.000000000000000001", "1.00000000000000"),
        # The digits count, not the decimal places: a huge number is rounded, and a carry moves its exponent.
        ("12345678901234567", "1.23456789012346E+16"),
        ("9999999999999999", "1.00000000000000E+16"),
        ("0.00000000001234567890123456789", "0.0000000000123456789012346"),
    ],
)
def test_more_than_fifteen_digits_are_rounded_half_even_at_the_fifteenth(value, rounded):
    result, changed = _home().round_to_significant(D(value))
    _same(result, rounded)
    assert changed is True


@pytest.mark.parametrize(
    "value",
    [
        "0",
        "-0.00",
        "0.02600996",
        "123456789012345",
        "-0.000000000000123456789012345",
        "1.50000000000000000",  # 18 digits written, 2 of them significant
        "1234567890123450000",
        "100.00",
        "1E+1000000",
        "1E-2000000",
        "NaN",
        "sNaN",
        "Infinity",
        "-Infinity",
    ],
)
def test_a_value_of_fifteen_digits_or_fewer_comes_back_as_it_is(value):
    """Its form included, trailing zeros not counted; what is not finite has no digits to round."""
    given = D(value)
    result, changed = _home().round_to_significant(given)
    assert result.as_tuple() == given.as_tuple()
    assert changed is False


def test_the_rounding_does_not_depend_on_the_callers_context():
    with localcontext() as context:
        context.prec = 5
        context.rounding = ROUND_DOWN
        result, changed = _home().round_to_significant(D("1.2345678901234567"))
        kept, unchanged = _home().round_to_significant(D("0.02600996"))
    _same(result, "1.23456789012346")
    _same(kept, "0.02600996")
    assert (changed, unchanged) == (True, False)


@pytest.mark.parametrize(
    ("value", "counts"),
    [
        ("0", (0, 1, 0)),
        ("0.000", (0, 1, 0)),
        ("0E+30", (0, 1, 0)),
        ("7", (0, 1, 1)),
        ("-1234.5678", (4, 8, 4)),
        ("1.50000000000000000", (1, 2, 1)),
        ("1234567890123450000", (0, 15, 19)),
        ("0.02600996", (8, 7, 0)),
        ("1.234E+2", (1, 4, 3)),
        # Read from the digits: a context would overflow the first and underflow the second.
        ("1E+1000000", (0, 1, 1_000_001)),
        ("1E-2000000", (2_000_000, 1, 0)),
    ],
)
def test_the_digits_are_counted_without_their_trailing_zeros(value, counts):
    """``(decimal places, significant digits, integer digits)``."""
    assert _home().digit_counts(D(value)) == counts


@pytest.mark.parametrize("value", ["NaN", "sNaN", "Infinity", "-Infinity"])
def test_what_is_not_finite_has_no_digit_counts(value):
    assert _home().digit_counts(D(value)) is None


# =============================================================================
# The detectors, and that they see what they look for
# =============================================================================


def _imports_outside_the_standard_library(source: str) -> list[tuple[int, str]]:
    """``(line, module)`` of every import, at any nesting, that is not the standard library's; a relative one never is."""
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = ["." * node.level + (node.module or "")]
        else:
            continue
        found.extend((node.lineno, module) for module in modules if module.split(".")[0] not in sys.stdlib_module_names)
    return sorted(found)


def _definitions(source: str) -> list[tuple[int, str]]:
    """``(line, name)`` wherever ``source`` defines one of ``NAMES``: a function at any nesting, or a name bound with ``=``.

    An alias counts (``round_to_significant = home.round_to_significant``): it offers the name from a second place.
    An import, a call or a parameter does not.
    """
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name in NAMES:
            found.append((node.lineno, node.name))
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node.id in NAMES:
            found.append((node.lineno, node.id))
    return sorted(found)


def _in_old_package(module: str) -> bool:
    return module == OLD_PACKAGE or module.startswith(OLD_PACKAGE + ".")


def _reads_from_the_old_package(source: str, package: str) -> list[tuple[int, str]]:
    """``(line, what)`` wherever ``source``, a module of ``package``, reads one of ``NAMES`` from ``backend.app.db``.

    ``from backend.app.db.precision import round_to_significant`` (or ``*``), and an attribute of a module of that package
    whatever its name here: ``precision.round_to_significant`` after ``from backend.app.db import precision``, or the
    whole dotted path after ``import backend.app.db.precision``.
    """
    tree = ast.parse(source)
    found: list[tuple[int, str]] = []
    aliases: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            aliases.update(alias.asname or alias.name for alias in node.names if _in_old_package(alias.name))
        elif isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package)
            aliases.update(alias.asname or alias.name for alias in node.names if _in_old_package(f"{base}.{alias.name}"))
            if _in_old_package(base):
                found.extend((node.lineno, f"{base}.{alias.name}") for alias in node.names if alias.name in NAMES or alias.name == "*")
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in NAMES and ast.unparse(node.value) in aliases:
            found.append((node.lineno, ast.unparse(node)))
    return sorted(found)


def _package_of(path: str) -> str:
    return ".".join(Path(path).parts[:-1])


@functools.cache
def _sources_naming_a_primitive() -> dict[str, str]:
    """Every module of the app and of the tests whose text spells one of ``NAMES`` (whoever defines or reads one does)."""
    paths = sorted(path for root in (APP_ROOT, TESTS_ROOT) for path in root.rglob("*.py"))
    sources = {path.relative_to(REPO_ROOT).as_posix(): path.read_text(encoding="utf-8") for path in paths}
    return {path: source for path, source in sources.items() if any(name in source for name in NAMES)}


def test_the_import_detector_sees_every_import_that_is_not_the_standard_librarys():
    for source, found in (
        ("import sqlalchemy", [(1, "sqlalchemy")]),
        ("import math, pydantic.fields as fields", [(1, "pydantic.fields")]),
        ("from backend.app.db.models import Transaction", [(1, "backend.app.db.models")]),
        ("from . import weights", [(1, ".")]),
        ("from .weights import shares", [(1, ".weights")]),
        ("from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    import sqlmodel\n", [(4, "sqlmodel")]),
        ("def late():\n    from backend.app import config\n", [(2, "backend.app")]),
    ):
        assert _imports_outside_the_standard_library(source) == found, source
    allowed = '"""import sqlalchemy"""\nfrom __future__ import annotations\n\nimport decimal\nfrom collections.abc import Callable\n'
    assert _imports_outside_the_standard_library(allowed) == []


def test_the_definition_detector_sees_every_shape_of_a_definition():
    for source, found in (
        ("REAL_SIGNIFICANT_DIGITS = 15", [(1, "REAL_SIGNIFICANT_DIGITS")]),
        ("REAL_SIGNIFICANT_DIGITS: int = 15", [(1, "REAL_SIGNIFICANT_DIGITS")]),
        ("def round_to_significant(value):\n    return value, False\n", [(1, "round_to_significant")]),
        ("class Rounder:\n    def digit_counts(self, value):\n        return None\n", [(2, "digit_counts")]),
        ("def _digit_counts(value):\n    return None\n", [(1, "_digit_counts")]),
        ("round_to_significant = home.round_to_significant", [(1, "round_to_significant")]),
    ):
        assert _definitions(source) == found, source
    for source in (
        "from backend.app.services.financial_math.significant_digits import REAL_SIGNIFICANT_DIGITS",
        "rounded = round_to_significant(value)[0]",
        "limit = REAL_SIGNIFICANT_DIGITS",
        '"""REAL_SIGNIFICANT_DIGITS = 15"""',
        "def round_to_significant_figures(value):\n    return value\n",
    ):
        assert _definitions(source) == [], source


def test_the_reader_detector_sees_every_way_to_the_old_package():
    package = "backend.app.services.assets"
    for source, found in (
        ("from backend.app.db.precision import round_to_significant", [(1, "backend.app.db.precision.round_to_significant")]),
        ("from backend.app.db.precision import storable_price, _digit_counts as counts", [(1, "backend.app.db.precision._digit_counts")]),
        ("from backend.app.db.real_decimal import REAL_SIGNIFICANT_DIGITS", [(1, "backend.app.db.real_decimal.REAL_SIGNIFICANT_DIGITS")]),
        ("from ...db.precision import round_to_significant", [(1, "backend.app.db.precision.round_to_significant")]),
        ("from backend.app.db.precision import *", [(1, "backend.app.db.precision.*")]),
        ("from backend.app.db import precision\nprecision.round_to_significant(value)\n", [(2, "precision.round_to_significant")]),
        ("import backend.app.db.precision as p\np._digit_counts(value)\n", [(2, "p._digit_counts")]),
        ("import backend.app.db.precision\nbackend.app.db.precision.round_to_significant(value)\n", [(2, "backend.app.db.precision.round_to_significant")]),
        ("def late():\n    from backend.app.db.precision import round_to_significant\n", [(2, "backend.app.db.precision.round_to_significant")]),
    ):
        assert _reads_from_the_old_package(source, package) == found, source
    for source in (
        "from backend.app.services.financial_math.significant_digits import REAL_SIGNIFICANT_DIGITS, digit_counts, round_to_significant",
        "from backend.app.services.financial_math import significant_digits\nsignificant_digits.round_to_significant(value)\n",
        "from backend.app.db.precision import storable_price",
        "from backend.app.db import precision\nprecision.storable_price(value)\n",
        '"""from backend.app.db.precision import round_to_significant"""',
    ):
        assert _reads_from_the_old_package(source, package) == [], source


def test_the_scan_reaches_the_modules_that_read_the_three():
    missing = sorted(set(KNOWN_READERS) - set(_sources_naming_a_primitive()))
    assert not missing, f"the scan of {APP_ROOT} and {TESTS_ROOT} missed {missing}: if one no longer reads the three, replace it in KNOWN_READERS"


# =============================================================================
# The rules
# =============================================================================


def test_the_module_imports_only_the_standard_library():
    """(a) Whoever reads the 15 digits loads nothing with them."""
    path = REPO_ROOT / HOME_FILE
    assert path.is_file(), f"{HOME_FILE} does not exist"
    found = _imports_outside_the_standard_library(path.read_text(encoding="utf-8"))
    assert not found, f"{HOME_FILE} must import the standard library only: " + ", ".join(f"line {line} imports {module}" for line, module in found)


@pytest.mark.parametrize("primitive", PRIMITIVES)
def test_each_is_defined_once_in_the_app_in_its_home(primitive):
    """(b) Red before PN-AVVIO: the three are defined in ``db/precision.py`` and ``db/real_decimal.py``."""
    places = [(path, name) for path, source in _sources_naming_a_primitive().items() if path.startswith("backend/app/") for _line, name in _definitions(source) if name in PRIMITIVES[primitive]]
    assert places == [(HOME_FILE, primitive)], f"{primitive} must be defined once in backend/app, in {HOME_FILE}"


@pytest.mark.parametrize("root", ["backend/app/", "backend/test_scripts/"])
def test_nothing_reads_the_three_from_the_database_package(root):
    """(c) Red before PN-AVVIO, naming every reader to move."""
    offenders = [f"{path}:{line} {what}" for path, source in _sources_naming_a_primitive().items() if path.startswith(root) for line, what in _reads_from_the_old_package(source, _package_of(path))]
    assert not offenders, f"read them from {HOME}:\n" + "\n".join(offenders)


@pytest.mark.parametrize("name", ["round_to_significant", "_digit_counts"])
def test_the_database_precision_module_does_not_offer_them(name):
    """(c) No re-export: ``db/precision.py`` uses the module, it does not hand its functions on."""
    precision = importlib.import_module("backend.app.db.precision")
    assert callable(precision.round_computed_value), "barrier: the module that offered them"
    assert not hasattr(precision, name), f"backend.app.db.precision still offers {name}"
