"""docs_browser_storage_names: every name the app keeps in a browser is in a table of the privacy page for hosts.

A host answers for what the app leaves in the browser of its users, so ``admin/privacy_for_hosts.en.md`` lists it. The names
are discovered from the code, never listed here by hand, so a new write point cannot pass unnoticed:

* **Writes** of the non-test sources of ``frontend/src`` (``.ts``, ``.svelte``, ``.html``; ``lib/dev/`` left out, the labs are
  only in debug builds) and of the scripts of ``frontend/static``: ``.setItem(``, ``writeStorage(``, ``writeStorageJson(``,
  ``setUserStorage(`` and ``storedValue(``. A removal (``writeStorage(key, null)``) keeps nothing.
* **Components** that save under a name their caller gives them (``PROP_NAMES``, and a prop with a default name of its own).
* **Cookies**: every ``set_cookie(`` of ``backend/app``.

A name written as a literal or a constant (of the same file or imported) is read from the code. A computed one must be in
``COMPUTED``, or the test fails with its file and line; an entry that matches no write fails too.

In the page a name is a backticked token of a table row. ``…`` stands for the part that varies: the account
(``lf_…_<name>``) or the tail of a family (``lf_…_dataTable_…``).

PURE: reads files. No DB, no server, no network, no writes.
"""

from __future__ import annotations

import ast
import re
from functools import cache
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
FRONTEND = PROJECT_ROOT / "frontend"
BACKEND_APP = PROJECT_ROOT / "backend" / "app"
PAGE = PROJECT_ROOT / "mkdocs_src" / "docs" / "admin" / "privacy_for_hosts.en.md"

#: The generic helpers: what they write is the caller's name, so their callers are the write points.
HELPERS = {"src/lib/utils/storage.ts", "src/lib/utils/storedValue.ts"}

#: (component, prop): the component saves under this name, for the signed-in user.
PROP_NAMES = {("ViewModeToggle", "storageKey"), ("AllocationPanel", "viewStorageKey")}

#: (file, expression at the write) -> (name in the page, file that spells it), for the names computed at run time.
#: ``None``: the name is the caller's, and the callers are read through ``PROP_NAMES``.
COMPUTED: dict[tuple[str, str], tuple[str, str] | None] = {
    ("src/lib/components/ui/ViewModeToggle.svelte", "storageKey"): None,
    ("src/lib/components/table/columnPreferences.svelte.ts", "key"): ("lf_…_dataTable_…", "src/lib/components/table/columnPreferences.svelte.ts"),
    ("src/lib/features/ai-export/aiExportMemory.ts", "key"): ("lf_…_ai_export_session_…", "src/lib/features/ai-export/aiExportMemory.ts"),
    ("src/lib/features/allocation/allocationController.svelte.ts", "key"): ("lf_…_allocation-filters:…", "src/lib/features/allocation/allocationFilters.ts"),
    ("src/lib/features/dashboard/dashboardViewStore.ts", "key"): ("librefolio_dashboardView:…", "src/lib/features/dashboard/dashboardViewStore.ts"),
    ("src/lib/features/risk/assetSetSelection.ts", "key"): ("lf_…_assetGlobal.riskSelection.v1", "src/lib/features/risk/assetSetSelection.ts"),
    ("src/lib/features/risk/riskBenchmarkStore.svelte.ts", "storageKey"): ("lf_…_risk_benchmark_asset", "src/lib/features/risk/riskBenchmarkStore.svelte.ts"),
    ("src/lib/features/risk/riskFreeRateStore.svelte.ts", "storageKey"): ("lf_…_risk_free_rate_percent", "src/lib/features/risk/riskFreeRateStore.svelte.ts"),
    ("src/lib/stores/app/onboarding.svelte.ts", "replayKey(userId, nextReplay.flow, nextReplay.version)"): ("lf_…_onboarding_replay_…", "src/lib/stores/app/onboarding.svelte.ts"),
    ("src/lib/stores/app/settings.ts", "key"): ("lf_…_user_settings", "src/lib/stores/app/settings.ts"),
    ("src/lib/stores/chartSettingsStore.svelte.ts", "storageKey"): ("lf_…_chartSettingsStore", "src/lib/stores/chartSettingsStore.svelte.ts"),
}

WRITE = re.compile(r"(?:\.(setItem)|(?<![\w.$#])(writeStorageJson|writeStorage|setUserStorage|storedValue))\s*(?:<[^()]*?>)?\s*\(")
LITERAL = re.compile(r"""'([^'\\]*)'|"([^"\\]*)"|`([^`$\\]*)`""")
IDENTIFIER = re.compile(r"[A-Za-z_$][\w$]*")


def split_top(text: str, start: int, end: str) -> tuple[list[str], int]:
    """The top-level comma-separated parts of ``text`` from ``start`` to the closing ``end``, and the position of ``end``."""
    parts, depth, quote, last, i = [], 0, "", start, start
    while i < len(text):
        char = text[i]
        if quote:
            if char == "\\":
                i += 1
            elif char == quote:
                quote = ""
        elif char in "'\"`":
            quote = char
        elif depth == 0 and char == end:
            break
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(text[last:i].strip())
            last = i + 1
        i += 1
    parts.append(text[last:i].strip())
    return [part for part in parts if part], i


@cache
def sources() -> dict[str, str]:
    """Path relative to ``frontend/`` -> text, of every source that can run in a user's browser."""
    found = [p for p in (FRONTEND / "src").rglob("*") if p.suffix in {".ts", ".svelte", ".html"}]
    found += [p for p in (FRONTEND / "static").rglob("*") if p.suffix in {".js", ".html"}]
    files = {p.relative_to(FRONTEND).as_posix(): p for p in sorted(found)}
    return {name: p.read_text(encoding="utf-8") for name, p in files.items() if ".test." not in name and not name.startswith("src/lib/dev/")}


def constant(name: str, file: str) -> str | None:
    """The text of the string constant ``name`` of ``file``, or of the module ``file`` imports it from."""
    text = sources().get(file, "")
    values = re.findall(rf"^\s*(?:export\s+)?const {re.escape(name)}(?:\s*:[^=\n]+)?\s*=\s*(['\"])([^'\"\n]*)\1\s*;", text, re.M)
    if values:
        return values[0][1] if len({value for _, value in values}) == 1 else None
    imported = re.search(rf"import\s*\{{[^}}]*\b{re.escape(name)}\b[^}}]*\}}\s*from\s*'([^']+)'", text)
    if not imported:
        return None
    target = imported.group(1)
    if target.startswith("$lib/"):
        base = "src/lib/" + target.removeprefix("$lib/")
    elif target.startswith("."):
        base = (FRONTEND / file).parent.joinpath(target).resolve().relative_to(FRONTEND).as_posix()
    else:
        return None
    for candidate in (base, f"{base}.ts", f"{base}.svelte", f"{base}/index.ts"):
        if candidate in sources():
            return constant(name, candidate)
    return None


def own_default(expression: str, file: str) -> tuple[str, str] | None:
    """``(default name, prop)`` when ``expression`` is a prop of ``file``'s component with a default name of its own."""
    if not IDENTIFIER.fullmatch(expression):
        return None
    text = sources()[file]
    fallback = re.search(rf"const {expression} = untrack\(\(\) => (\w+)\) \?\? '([^']+)'", text)
    if fallback:
        return fallback.group(2), fallback.group(1)
    props = re.search(r"let \{(.*?)\}\s*:\s*\w+\s*=\s*\$props\(\)", text, re.S)
    default = props and re.search(rf"\b{expression} = '([^']+)'", props.group(1))
    return (default.group(1), expression) if default else None


class Discovery:
    """The names the app keeps in a browser: name -> where it is written."""

    def __init__(self) -> None:
        self.names: dict[str, str] = {}
        self.problems: list[str] = []
        self.used: set[tuple[str, str]] = set()
        self.props = set(PROP_NAMES)

    def add(self, expression: str, file: str, position: int, scoped: bool) -> None:
        """Record the name written by ``expression``; ``scoped``: the write puts the account in front of it."""
        expression = re.sub(r"^\(\)\s*=>\s*", "", expression)
        wrapped = re.fullmatch(r"getUserStorageKey\((.*)\)", expression, re.S)
        if wrapped:
            expression, scoped = wrapped.group(1).strip(), True
        line = sources()[file].count("\n", 0, position) + 1
        where = f"{file}:{line}"
        literal = LITERAL.fullmatch(expression)
        name = next(group for group in literal.groups() if group is not None) if literal else None
        if name is None and IDENTIFIER.fullmatch(expression):
            name = constant(expression, file)
        if name is None and (default := own_default(expression, file)):
            name = default[0]
            self.props.add((Path(file).stem, default[1]))
        if name is not None:
            self.names.setdefault(f"lf_…_{name}" if scoped else name, where)
        elif (file, expression) in COMPUTED:
            self.used.add((file, expression))
            if entry := COMPUTED[(file, expression)]:
                self.names.setdefault(entry[0], where)
        else:
            self.problems.append(f"{where}: cannot read the name `{expression}`; add it to COMPUTED")

    def scan_writes(self) -> None:
        for file, text in sources().items():
            if file in HELPERS:
                continue
            if alias := re.search(r"import\s*\{[^}]*\b(?:writeStorageJson|writeStorage|setUserStorage|storedValue)\s+as\s", text):
                self.problems.append(f"{file}: a storage helper imported under another name is not followed: {alias.group(0)!r}")
            for match in WRITE.finditer(text):
                helper = match.group(1) or match.group(2)
                line_start = text[text.rfind("\n", 0, match.start()) + 1 : match.start()].lstrip()
                if line_start.startswith(("//", "*", "/*")) or line_start.endswith("function "):
                    continue
                if match.group(2) and re.search(rf"\bfunction {helper}\b", text):
                    continue  # a local function that only shares the helper's name
                arguments, _ = split_top(text, match.end(), ")")
                if helper == "writeStorage" and arguments[1:] == ["null"]:
                    continue
                key = arguments[0]
                if helper == "storedValue":
                    fields, _ = split_top(key, 1, "}")
                    key = next((f.partition(":")[2].strip() or f for f in fields if re.match(r"key\b", f)), key)
                self.add(key, file, match.start(), scoped=helper == "setUserStorage")

    def scan_props(self) -> None:
        done: set[tuple[str, str]] = set()
        while pending := self.props - done:
            component, prop = pending.pop()
            done.add((component, prop))
            for file, text in sources().items():
                for tag in re.finditer(rf"<{component}(?=[\s/>])", text):
                    _, end = split_top(text, tag.end(), ">")
                    body = text[tag.end() : end]
                    for use in re.finditer(rf"(?<![\w.-])(?:bind:)?{prop}=(?:\"([^\"]*)\"|\{{)|(?<![=\w$])\{{\s*({prop})\s*\}}", body):
                        if (quoted := use.group(1)) is not None:
                            where = f"{file}:{text.count(chr(10), 0, tag.start()) + 1}"
                            if "{" in quoted:
                                self.problems.append(f'{where}: cannot read the name `"{quoted}"`; give it as one expression')
                            else:
                                self.names.setdefault(f"lf_…_{quoted}", where)
                            continue
                        expression = use.group(2) or body[use.end() : split_top(body, use.end(), "}")[1]].strip()
                        self.add(expression, file, tag.start(), scoped=True)

    def scan_cookies(self) -> None:
        for path in sorted(BACKEND_APP.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "set_cookie":
                    key = next((k.value for k in node.keywords if k.arg == "key"), node.args[0] if node.args else None)
                    where = f"{path.relative_to(PROJECT_ROOT).as_posix()}:{node.lineno}"
                    name = python_string(key, tree)
                    if name is None:
                        self.problems.append(f"{where}: cannot read the cookie's name")
                    else:
                        self.names.setdefault(name, where)


def python_string(node: ast.expr | None, tree: ast.Module) -> str | None:
    """A string literal, a module constant, or ``module.CONSTANT`` of a module imported with ``from package import module``."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else None
    if isinstance(node, ast.Name):
        values = [s.value for s in tree.body if isinstance(s, ast.Assign) and any(isinstance(t, ast.Name) and t.id == node.id for t in s.targets)]
        return python_string(values[0], tree) if len(values) == 1 else None
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        for statement in ast.walk(tree):
            if isinstance(statement, ast.ImportFrom) and statement.module and any(a.name == node.value.id for a in statement.names):
                module = PROJECT_ROOT.joinpath(*statement.module.split("."), f"{node.value.id}.py")
                if module.is_file():
                    return python_string(ast.Name(id=node.attr), ast.parse(module.read_text(encoding="utf-8")))
    return None


@pytest.fixture(scope="module")
def discovery() -> Discovery:
    found = Discovery()
    found.scan_writes()
    found.scan_props()
    found.scan_cookies()
    return found


def test_every_write_is_read(discovery: Discovery) -> None:
    assert not discovery.problems, "\n".join(discovery.problems)
    stale = sorted(set(COMPUTED) - discovery.used)
    assert not stale, f"COMPUTED entries that match no write: {stale}"
    for entry in filter(None, COMPUTED.values()):
        name, file = entry
        fixed = name.removeprefix("lf_…_").removesuffix("…")
        assert fixed in sources()[file], f"COMPUTED says `{name}`, but {file} no longer spells {fixed!r}"


def test_the_discovery_sees_the_known_names(discovery: Discovery) -> None:
    """A scan that finds nothing would make the page check pass on any page."""
    known = {"session", "oidc_flow", "librefolio-theme", "librefolio_dateRange", "lf_…_assetsViewMode", "lf_…_user_settings", "lf_…_dataTable_…"}
    assert known <= set(discovery.names), f"not discovered: {sorted(known - set(discovery.names))}"


def test_the_privacy_page_lists_every_name(discovery: Discovery) -> None:
    page = PAGE.relative_to(PROJECT_ROOT).as_posix()
    if not PAGE.is_file():
        pytest.fail(f"{page} is not written yet: it must list, in a table, the {len(discovery.names)} names the app keeps in a browser")
    rows = [line for line in PAGE.read_text(encoding="utf-8").splitlines() if line.lstrip().startswith("|")]
    listed = {token for line in rows for token in re.findall(r"`([^`]+)`", line)}
    missing = [f"`{name}` (written at {where})" for name, where in sorted(discovery.names.items()) if name not in listed]
    assert not missing, f"Names the app keeps in a browser that no table of {page} lists:\n" + "\n".join(missing)
