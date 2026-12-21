r"""
The texts the API client generator pastes unescaped into the TypeScript client (workstream E, backlog E-5).

``./dev.py api sync`` writes ``app.openapi()`` to ``frontend/src/lib/api/openapi.json`` (``scripts/list_api_endpoints.py``),
then runs ``npm run generate-api``: ``openapi-zod-client`` 1.18.3 with ``--export-types --with-docs`` writes
``frontend/src/lib/api/generated.ts``, copying texts of the document into that TypeScript source as they are, unescaped,
and ``frontend/scripts/strip-client-descriptions.mjs``, run right after it, removes the ``description`` properties of the
``makeApi([...])`` entries. The strip step parses the file, so a text that leaves it unparseable still stops the sync;
the ``/** … */`` comments of the exported types stay in the final file. In lot E2b a model docstring that spanned lines
and quoted ````GET /system/instance```` became a tagged template in ``.describe()``: the client threw
``TypeError: "The email part of " is not a function`` at import, and every page of the app broke. The option that wrote
``.describe()``, ``--with-description``, is gone; this guard keeps the two places a text still reaches out of harm. The
texts have to fit the generator (coordinator's decision).

The rule was first read from the generator's code (``templates/default.hbs``, ``generateJSDocArray``,
``openApiToTypescript``) and confirmed by isolated matrices (journal plan phase01Email, «E-5.0»). It was verified again
for the options without ``--with-description`` (2026-12-21) on small documents, one hazardous text in one place at a time,
on one line and on two, generated and parsed with TypeScript. The texts held a backtick, double backticks, ``"``, ``\n``,
``\x``, ``\u``, a trailing ``\``, ``${x}``, ``${a b}``, an unterminated ``${`` and ``*/``. Verdict, by where the text is:

- written nowhere: the description of a component referred to by a required field; a parameter's (query, path, header);
  a description beside a ``$ref`` (property, ``items``, ``additionalProperties``); inline ``additionalProperties``'; a
  2xx or ``default`` response's; an operation's ``summary``;
- JSDoc only: a field's, inline ``items``', a union field's and an ``anyOf`` member's description. Only ``*/`` breaks it
  (a syntax error); every other token parses;
- a template literal in an entry of ``makeApi``: the description of an operation, of a response whose status is not 2xx
  (with or without content) and of a request body (written on the ``body`` entry of ``parameters``). Handlebars escapes
  ``& < > " ' ` =`` and nothing else, so backticks, ``"``, ``*/`` and ``\n`` parse; ``\x`` and ``\u`` are syntax errors,
  and so is a trailing ``\`` on a one-line text (before a line break it is a line continuation); ``${x}`` parses as a
  substitution, which the strip step removes before it could run; ``${a b}`` and an unterminated ``${`` are syntax errors.

So the guard checks two forms:

- handlebars — ``description: `{{text}}```. Forbidden: ``${`` and ``\``. Conservative: once stripped, a ``${x}`` that
  parses and a ``\`` that only alters the text would be harmless, but the line between them and a sync that stops is one
  character wide;
- jsdoc — the ``/** … */`` the exported TypeScript types carry above a node: its ``description``, ``pattern``, ``enum``
  values (joined with ", "), ``default``, ``example`` and each of ``examples`` (as JSON), ``externalDocs.url``.
  Forbidden: ``*/``.

JSDoc lands on non-``$ref`` nodes inside an exported type, not only on properties: ``*/`` in the description of
``items`` or of an ``anyOf`` member is a syntax error too.

One conservative decision (night of 2026-10-16, to review); the guard may flag a text today's client would not carry, it
misses none: ``*/`` is checked on every schema node anywhere — the components and the schemas of parameters, request
bodies and responses, recursively, ``$ref`` siblings included — for every key ``generateJSDocArray`` writes. Recursively
means along every keyword the generator follows: ``properties``, ``items``, ``additionalProperties``, ``anyOf``,
``oneOf``, ``allOf``; 1.18.3 never reads ``prefixItems``, ``patternProperties`` or ``not``.

The walker also reads where the generator writes nothing: a component no endpoint reaches, a deprecated endpoint, a
cookie parameter, a response content other than JSON. A shape the rule was not verified on — a path item, parameter,
request body or response given by ``$ref``, a parameter described by ``content``, a ``$ref`` outside
``#/components/schemas/`` — fails OCT-032 until the rule is verified on it; FastAPI writes none of them.

When OCT-030 is red, each site gives where its text comes from, its form, the forbidden tokens and an excerpt.
``Model.field`` is a field's description; ``[]``, ``{}``, ``<anyOf0>`` are the items, the values, a member of what
precedes; a bare ``Model`` is the model's docstring; ``GET /path`` is the route's docstring or ``description=``,
``GET /path ?name`` a parameter's schema, ``GET /path 409`` a ``responses=`` entry, ``POST /path body`` the request body's
description. Then:

- handlebars: rephrase it without ``${`` and ``\``;
- jsdoc: never write ``*/`` in a description, a pattern, an enum value, a default or an example.

Never patch ``generated.ts`` by hand: the next ``api sync`` writes it again.

When OCT-001 is red, the generator, its options or the strip step changed: verify the rule again (journal plan
``LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/08_email/plan-phase01Email.prompt.md``, «E-5.0», and
its matrices) before moving ``VERIFIED_VERSION`` or ``VERIFIED_OPTIONS``.

OCT-001 pins the generator, its options and the strip step, and OCT-002 the reading of the npm script; OCT-013…018 run
the model on small hand-written documents, each case stating the generator's verdict; OCT-020 and OCT-021 run it on what
FastAPI and Pydantic write; OCT-030…032 on the real document, ``backend.app.main.app.openapi()``, the source ``api sync``
exports.

No database, no server, no network, and the tests write nothing. Importing ``backend.app.main`` (OCT-030…032 only)
configures the application's logging, which creates ``<data dir>/logs/`` and opens ``librefolio.log`` there, the lane's
log that its backend writes too: the runner keeps this unit in the category's ``write-scoped`` class, not ``pure``.
"""

from __future__ import annotations

import functools
import json
import re
import shlex
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from pydantic import BaseModel

from backend.test_scripts.test_utils import print_section, print_success

REPO_ROOT = Path(__file__).resolve().parents[3]
PACKAGE_JSON = REPO_ROOT / "frontend" / "package.json"
PACKAGE_LOCK = REPO_ROOT / "frontend" / "package-lock.json"
PLAN = "LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/08_email/plan-phase01Email.prompt.md"

GENERATOR = "openapi-zod-client"
#: The generator the rule was verified on, as frontend/package-lock.json pins it: what `npm ci` installs.
VERIFIED_VERSION = "1.18.3"
#: The options generate-api runs it with, on which the rule was verified, sorted, the output path aside.
VERIFIED_OPTIONS = ("--export-types", "--with-docs")
#: The step generate-api runs right after the generator: it takes the description properties out of the makeApi entries.
STRIP_STEP = ("node", "scripts/strip-client-descriptions.mjs")
#: The file that step rewrites when it gets no argument, as generate-api may also name it.
CLIENT_FILE = "src/lib/api/generated.ts"
OUTPUT_OPTIONS = frozenset({"-o", "--output"})
REVERIFY = f"the rule this guard encodes was verified on {GENERATOR} {VERIFIED_VERSION} run with exactly {' '.join(VERIFIED_OPTIONS)}: verify it again (journal plan {PLAN}, «E-5.0», and its matrices) before moving VERIFIED_VERSION or VERIFIED_OPTIONS"

HANDLEBARS = "handlebars"
JSDOC = "jsdoc"
FORMS = (HANDLEBARS, JSDOC)

#: What each form cannot carry (see the module docstring).
FORBIDDEN: dict[str, tuple[str, ...]] = {
    HANDLEBARS: ("${", "\\"),
    JSDOC: ("*/",),
}
WRITTEN_AS = {
    HANDLEBARS: "the description of an endpoint, of a non-2xx response or of a request body, written as description: `{{text}}` (Handlebars escapes & < > \" ' ` = and nothing else) until the strip step removes it",
    JSDOC: "a text of a schema node, written inside a /** … */ comment of the exported types",
}
FIX_HINTS = {
    HANDLEBARS: "rephrase it without ${ and \\ (backticks and double quotes are fine there: Handlebars escapes them)",
    JSDOC: "never write */ in a description, a pattern, an enum value, a default or an example",
}
LOCATIONS = (
    "Reading a location: Model.field is a field's description; [] {} <anyOf0> the items, the values, a member of what precedes; a bare Model the model's docstring; "
    "GET /path the route's docstring or description=; GET /path ?name a parameter's schema; GET /path 409 a responses= entry; POST /path body the request body's description."
)

HTTP_METHODS = frozenset({"get", "put", "post", "delete", "options", "head", "patch", "trace"})
UNIONS = ("anyOf", "oneOf", "allOf")
SCHEMA_REF = "#/components/schemas/"
EXCERPT_WIDTH = 120


# =============================================================================
# The model of the generator
# =============================================================================


@dataclass(frozen=True)
class Site:
    """A text the generator writes (or, conservatively, may write): where it comes from, its form, the text."""

    where: str
    form: str
    text: str

    @property
    def forbidden(self) -> tuple[str, ...]:
        """The tokens of the text its form cannot carry."""
        return tuple(token for token in FORBIDDEN[self.form] if token in self.text)


def is_error_status(status: str) -> bool:
    """Whether the generator writes the description of a response: any status but ``default`` and 2xx (``4XX`` too)."""
    return status != "default" and not (status.isdigit() and 200 <= int(status) < 300)


def jsdoc_texts(node: dict[str, Any]) -> list[str]:
    """The texts ``generateJSDocArray`` writes about a schema node, numbers and flags aside, empty ones dropped."""
    texts = [node.get("description"), node.get("pattern")]
    if isinstance(node.get("enum"), list):
        texts.append(", ".join(value if isinstance(value, str) else json.dumps(value) for value in node["enum"]))
    texts += [json.dumps(node[key], ensure_ascii=False) for key in ("default", "example") if key in node]
    if isinstance(node.get("examples"), list):
        texts += [json.dumps(example, ensure_ascii=False) for example in node["examples"]]
    docs = node.get("externalDocs")
    texts.append(docs.get("url") if isinstance(docs, dict) else None)
    return [text for text in texts if isinstance(text, str) and text]


class ClientTextModel:
    """Every place where ``openapi-zod-client`` 1.18.3 would write a text of ``document``, with its form.

    ``sites`` holds them in document order: the components first, then the operations. ``unmodelled`` lists the shapes
    the rule was not verified on.
    """

    def __init__(self, document: dict[str, Any]) -> None:
        self.document = document
        self.schemas: dict[str, Any] = (document.get("components") or {}).get("schemas") or {}
        self.sites: list[Site] = []
        self.unmodelled: list[str] = []

    def run(self) -> ClientTextModel:
        """Read every component, then every operation of every path."""
        for name, schema in self.schemas.items():
            self._visit(schema, name)
        for path, item in (self.document.get("paths") or {}).items():
            self._path(path, item)
        return self

    # -- schemas ------------------------------------------------------------------------------------------------------

    def _visit(self, node: Any, where: str) -> None:
        """A schema node and everything below it: JSDoc everywhere (the conservative decision), never a string literal."""
        if not isinstance(node, dict):
            return
        self._jsdoc(node, where)
        if "$ref" in node:
            self._reference(node["$ref"], where)
            return
        for name, child in _mapping(node.get("properties")).items():
            self._visit(child, f"{where}.{name}")
        self._visit(node.get("items"), f"{where}[]")
        self._visit(node.get("additionalProperties"), f"{where}{{}}")
        for key in UNIONS:
            for index, member in enumerate(_sequence(node.get(key))):
                self._visit(member, f"{where}<{key}{index}>")

    def _reference(self, ref: Any, where: str) -> None:
        """A ``$ref`` outside ``#/components/schemas/`` or to no component is a shape the rule was not verified on."""
        name = ref.removeprefix(SCHEMA_REF) if isinstance(ref, str) and ref.startswith(SCHEMA_REF) else None
        if name not in self.schemas:
            self.unmodelled.append(f"{where}: $ref {ref!r} is not a component of {SCHEMA_REF}")

    def _handlebars(self, text: Any, where: str) -> None:
        if isinstance(text, str) and text:
            self.sites.append(Site(where, HANDLEBARS, text))

    def _jsdoc(self, node: dict[str, Any], where: str) -> None:
        self.sites.extend(Site(where, JSDOC, text) for text in jsdoc_texts(node))

    # -- operations ---------------------------------------------------------------------------------------------------

    def _path(self, path: str, item: Any) -> None:
        if not isinstance(item, dict) or "$ref" in item:
            self.unmodelled.append(f"{path}: a path item that is not an inline object")
            return
        shared = _sequence(item.get("parameters"))
        for method, operation in item.items():
            if method in HTTP_METHODS and isinstance(operation, dict):
                self._operation(f"{method.upper()} {path}", operation, shared)

    def _operation(self, label: str, operation: dict[str, Any], shared: list[Any]) -> None:
        """An operation: its description, the parameters of the path and its own, its request body, its responses."""
        self._handlebars(operation.get("description"), label)
        for parameter in [*shared, *_sequence(operation.get("parameters"))]:
            self._parameter(parameter, label)
        if operation.get("requestBody") is not None:
            self._request_body(operation["requestBody"], f"{label} body")
        for status, response in _mapping(operation.get("responses")).items():
            self._response(response, f"{label} {status}", str(status))

    def _parameter(self, parameter: Any, label: str) -> None:
        """A parameter: its description is written nowhere, its schema is read like any other."""
        if not isinstance(parameter, dict) or "$ref" in parameter:
            self.unmodelled.append(f"{label}: a parameter that is not an inline object: {parameter!r}")
            return
        where = f"{label} ?{parameter.get('name')}"
        if "content" in parameter:
            self.unmodelled.append(f"{where}: a parameter described by content instead of schema")
        self._visit(parameter.get("schema"), where)

    def _request_body(self, body: Any, where: str) -> None:
        if not isinstance(body, dict) or "$ref" in body:
            self.unmodelled.append(f"{where}: a request body that is not an inline object")
            return
        self._handlebars(body.get("description"), where)
        self._content(body, where)

    def _response(self, response: Any, where: str, status: str) -> None:
        if not isinstance(response, dict) or "$ref" in response:
            self.unmodelled.append(f"{where}: a response that is not an inline object")
            return
        if is_error_status(status):
            self._handlebars(response.get("description"), where)
        self._content(response, where)

    def _content(self, holder: dict[str, Any], where: str) -> None:
        """The schemas of a body's or a response's content, every media type."""
        for media in _mapping(holder.get("content")).values():
            if isinstance(media, dict):
                self._visit(media.get("schema"), where)


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _sequence(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def excerpt(site: Site, width: int = EXCERPT_WIDTH) -> str:
    """About ``width`` characters of the site's text, from a little before its first forbidden token, line breaks as ⏎."""
    first = min((site.text.index(token) for token in site.forbidden), default=0)
    start = max(0, first - width // 4)
    piece = site.text[start : start + width].replace("\r\n", "⏎").replace("\n", "⏎").replace("\r", "⏎")
    return ("…" if start else "") + piece + ("…" if start + width < len(site.text) else "")


def failure_report(sites: list[Site]) -> str:
    """What OCT-030 says when red: every site, grouped by form with the fix of its form, then how to read a location."""
    headline = f"{len(sites)} texts of app.openapi() that {GENERATOR} {VERIFIED_VERSION} would paste unescaped into frontend/src/lib/api/generated.ts"
    lines = [f"{headline}: after ./dev.py api sync the client would not parse, or would throw at import and break every page (lot E2b)."]
    for form in FORMS:
        group = [site for site in sites if site.form == form]
        if group:
            lines += ["", f"{form}: {WRITTEN_AS[form]}.", f"  fix: {FIX_HINTS[form]}."]
            lines += [f"  - [{form}] {site.where}  forbidden: {' '.join(site.forbidden)}  text: «{excerpt(site)}»" for site in group]
    return "\n".join([*lines, "", LOCATIONS])


# =============================================================================
# Small documents, in the shape of the matrices of «E-5.0»
# =============================================================================

LINE_BREAK = "\nSecond line."
#: The shape of lot E2b: double backticks in a text that spans lines.
E2B = "Read ``GET /system/instance`` first." + LINE_BREAK
#: A multi-line text with one pair of backticks, as the matrices wrote it.
BACKTICKS = "With `code`." + LINE_BREAK
CLOSE = "Closes */ here."
#: A component without any text; a field typed with it makes Holder an exported TypeScript type, where JSDoc is written.
PLAIN = {"Plain": {"type": "object", "properties": {"v": {"type": "string"}}}}


def _ref(name: str) -> dict[str, str]:
    return {"$ref": f"{SCHEMA_REF}{name}"}


def _json(schema: dict[str, Any]) -> dict[str, Any]:
    return {"application/json": {"schema": schema}}


def _ok(schema: dict[str, Any]) -> dict[str, Any]:
    return {"description": "OK", "content": _json(schema)}


def _object(description: str) -> dict[str, Any]:
    return {"type": "object", "description": description, "properties": {"v": {"type": "string"}}}


def _query(name: str = "q", **fields: Any) -> dict[str, Any]:
    return {"name": name, "in": "query", "required": False, **fields}


def _document(fields: dict[str, Any] | None = None, *, components: dict[str, Any] | None = None, operation: dict[str, Any] | None = None, method: str = "get", path_parameters: list[Any] | None = None) -> dict[str, Any]:
    """A small OpenAPI 3.1 document: the component ``Holder`` with ``fields``, more ``components``, and one operation on
    ``/a`` answering ``Holder`` with 200, changed by ``operation``."""
    schemas = {"Holder": {"type": "object", "properties": dict(fields or {})}, **(components or {})}
    path_item: dict[str, Any] = {method: {"operationId": "op_a", "responses": {"200": _ok(_ref("Holder"))}, **(operation or {})}}
    if path_parameters:
        path_item["parameters"] = path_parameters
    return {"openapi": "3.1.0", "info": {"title": "probe", "version": "1"}, "paths": {"/a": path_item}, "components": {"schemas": schemas}}


def _model(document: dict[str, Any]) -> ClientTextModel:
    return ClientTextModel(document).run()


def _literal_sites(model: ClientTextModel) -> list[tuple[str, str, tuple[str, ...]]]:
    """The sites written as string literals (Handlebars), JSDoc aside: (where, form, forbidden)."""
    return [(site.where, site.form, site.forbidden) for site in model.sites if site.form != JSDOC]


def _flagged(model: ClientTextModel) -> list[tuple[str, str, tuple[str, ...]]]:
    """Every site, JSDoc included, holding a token its form cannot carry: (where, form, forbidden)."""
    return [(site.where, site.form, site.forbidden) for site in model.sites if site.forbidden]


# =============================================================================
# OCT-001: the generator the rule was verified on
# =============================================================================


def _generator_runs(script: str) -> list[tuple[str, ...]]:
    """The options of each run of the generator in an npm script, sorted, the output path aside (``--x=v`` as ``--x``)."""
    runs = []
    for command in re.split(r"[;&|]+", script):
        tokens = shlex.split(command)
        starts = [index for index, token in enumerate(tokens) if Path(token).name == GENERATOR]
        if starts:
            options = {token.split("=", 1)[0] for token in tokens[starts[0] + 1 :] if token.startswith("-")}
            runs.append(tuple(sorted(options - OUTPUT_OPTIONS)))
    return runs


def _strip_follows_generator(script: str) -> bool:
    """Whether an npm script runs the strip step once, as the command right after the generator, with every command
    chained with ``&&`` so that no failure is passed over."""
    parts = re.split(r"(&&|\|\||[;&|])", script)
    commands, operators = [shlex.split(part) for part in parts[0::2]], parts[1::2]
    generator = [index for index, tokens in enumerate(commands) if any(Path(token).name == GENERATOR for token in tokens)]
    strip = [index for index, tokens in enumerate(commands) if any(Path(token).name == Path(STRIP_STEP[1]).name for token in tokens)]
    if len(generator) != 1 or strip != [generator[0] + 1] or set(operators) - {"&&"}:
        return False
    return tuple(commands[strip[0]]) in (STRIP_STEP, (*STRIP_STEP, CLIENT_FILE))


def test_the_generator_is_the_one_the_rule_was_verified_on() -> None:
    """OCT-001 — tripwire: ``frontend/package-lock.json`` pins openapi-zod-client 1.18.3, ``generate-api`` runs it once
    with exactly ``--export-types --with-docs`` besides its output path, and runs the strip step right after it. Another
    version or another option can move a text to another place or form (``--with-description`` writes ``.describe()``,
    ``--default-status auto-correct`` writes the ``default`` descriptions, ``-t`` swaps the template): the rule is
    verified again before the constants move. Without the strip step the endpoint texts reach the shipped client."""
    print_section("OCT-001: openapi-zod-client, its version, its options and the strip step")
    lock = json.loads(PACKAGE_LOCK.read_text(encoding="utf-8"))
    version = lock.get("packages", {}).get(f"node_modules/{GENERATOR}", {}).get("version")
    assert version == VERIFIED_VERSION, f"frontend/package-lock.json installs {GENERATOR} {version}; {REVERIFY}"

    script = json.loads(PACKAGE_JSON.read_text(encoding="utf-8")).get("scripts", {}).get("generate-api", "")
    problems = []
    runs = _generator_runs(script)
    if runs != [VERIFIED_OPTIONS]:
        problems.append(f"it runs {GENERATOR} {len(runs)} time(s), with the options {runs} (output path aside); {REVERIFY}")
    if not _strip_follows_generator(script):
        problems.append(f"it does not run `{' '.join(STRIP_STEP)}` right after {GENERATOR}, chained with &&")
    assert not problems, f"the generate-api script of frontend/package.json ({script!r}):\n" + "\n".join(f"  - {problem}" for problem in problems)
    print_success(f"{GENERATOR} {version}, run once by generate-api with {' '.join(VERIFIED_OPTIONS)}, then the strip step")


_GENERATE = f"npx {GENERATOR} in.json -o out.ts --export-types --with-docs"
_STRIP = " ".join(STRIP_STEP)


@pytest.mark.parametrize(
    ("script", "follows"),
    [
        pytest.param(f"node a.mjs && {_GENERATE} && {_STRIP} && node b.mjs", True, id="right-after"),
        pytest.param(f"{_GENERATE} && {_STRIP} {CLIENT_FILE}", True, id="naming-the-client"),
        pytest.param(f"node a.mjs && {_GENERATE} && node b.mjs", False, id="missing"),
        pytest.param(f"{_STRIP} && {_GENERATE}", False, id="before-the-generator"),
        pytest.param(f"{_GENERATE} && node b.mjs && {_STRIP}", False, id="not-right-after"),
        pytest.param(f"{_GENERATE} ; {_STRIP}", False, id="runs-after-a-failed-generator"),
        pytest.param(f"{_GENERATE} && {_STRIP} || true", False, id="failure-swallowed"),
        pytest.param(f"{_GENERATE} && {_STRIP} other.ts", False, id="on-another-file"),
    ],
)
def test_the_strip_step_is_read_right_after_the_generator(script: str, follows: bool) -> None:
    """OCT-002 — how OCT-001 reads the npm script: the strip step is the command right after the generator, joined to it
    by ``&&`` like every other command, on the generated client."""
    print_section(f"OCT-002: {script}")
    assert _strip_follows_generator(script) is follows, f"expected {follows} for {script!r}"
    print_success(f"{follows}")


# =============================================================================
# OCT-013…018: the model, case by case
# =============================================================================


@pytest.mark.parametrize(
    ("document", "in_jsdoc"),
    [
        pytest.param(_document({"p": {"type": "string", "description": E2B}}), True, id="field"),
        pytest.param(_document({"p": _ref("Comp")}, components={"Comp": _object(E2B)}), True, id="ref-field-and-its-component"),
        pytest.param(_document({"p": {"type": "array", "items": {"type": "string", "description": E2B}}}), True, id="inline-items"),
        pytest.param(_document({"p": {"anyOf": [{"type": "string", "description": E2B}, {"type": "null"}]}}), True, id="anyof-inline-member"),
        pytest.param(_document(operation={"responses": {"200": _ok({"type": "object", "description": E2B, "properties": {}})}}), True, id="inline-response-schema"),
        pytest.param(_document(operation={"parameters": [_query(description=BACKTICKS + " ${a b} \\", schema={"type": "string"})]}), False, id="parameter"),
        pytest.param(_document(path_parameters=[_query(description="${a b}", schema={"type": "string"})]), False, id="path-level-parameter"),
    ],
)
def test_a_schema_or_parameter_description_is_written_in_no_string_literal(document: dict[str, Any], in_jsdoc: bool) -> None:
    """OCT-013 — without ``--with-description`` no description of a schema node or of a parameter is written into the
    client's code. A schema node's is read by the JSDoc of the exported types alone, where only ``*/`` breaks, so the
    text of lot E2b (several lines, double backticks) is not flagged; a parameter's is written nowhere."""
    print_section(f"OCT-013: in JSDoc {in_jsdoc}")
    model = _model(document)
    assert _literal_sites(model) == [], f"nothing is written into the code here, got {_literal_sites(model)}"
    assert _flagged(model) == [], f"nothing is flagged here, got {_flagged(model)}"
    if in_jsdoc:
        assert [site.where for site in model.sites if site.text == E2B and site.form == JSDOC], "the walker never read the text: no JSDoc site carries it"
    print_success("no string literal")


@pytest.mark.parametrize(
    ("document", "expected"),
    [
        # matrix 1, operation: parses, the backticks escaped to &#x60;
        pytest.param(_document(operation={"description": "Read ``this`` `first`." + LINE_BREAK}), [("GET /a", HANDLEBARS, ())], id="operation-backticks"),
        # matrix 1, operation: a substitution
        pytest.param(_document(operation={"description": "With ${x}."}), [("GET /a", HANDLEBARS, ("${",))], id="operation-substitution"),
        # matrix 1, operation: a syntax error
        pytest.param(_document(operation={"description": "Path C:\\xdir."}), [("GET /a", HANDLEBARS, ("\\",))], id="operation-backslash"),
        # matrix 3, error-response-dollar: a substitution
        pytest.param(_document(operation={"responses": {"200": _ok(_ref("Holder")), "409": {**_ok(_ref("Holder")), "description": "With ${x}."}}}), [("GET /a 409", HANDLEBARS, ("${",))], id="error-response"),
        # matrix 3, error-no-content-dollar: a substitution
        pytest.param(_document(operation={"responses": {"200": _ok(_ref("Holder")), "404": {"description": "With ${x}."}}}), [("GET /a 404", HANDLEBARS, ("${",))], id="error-response-without-content"),
        # matrix 1, response-description: never written
        pytest.param(_document(operation={"responses": {"200": {**_ok(_ref("Holder")), "description": "With ${x}."}}}), [], id="success-response"),
        # matrix 3, default-response-dollar: never written
        pytest.param(_document(operation={"responses": {"200": _ok(_ref("Holder")), "default": {**_ok(_ref("Holder")), "description": "With ${x}."}}}), [], id="default-response"),
        # matrix 3, body-description-dollar: a substitution
        pytest.param(_document(method="post", operation={"requestBody": {"description": "With ${x}.", "required": True, "content": _json(_ref("Holder"))}}), [("POST /a body", HANDLEBARS, ("${",))], id="request-body"),
    ],
)
def test_endpoint_error_and_body_descriptions_are_handlebars_templates(document: dict[str, Any], expected: list[Any]) -> None:
    """OCT-015 — ``description: `{{text}}``` for an operation, a response whose status is not 2xx (with or without
    content) and a request body: Handlebars escapes the backticks and the double quotes, not ``${`` nor ``\\``. A 2xx
    or ``default`` response's description is never written («E-5.0», matrices 1 and 3)."""
    print_section(f"OCT-015: {expected}")
    model = _model(document)
    assert _literal_sites(model) == expected, f"expected {expected}, got {_literal_sites(model)}"
    print_success(f"{expected or 'not written'}")


@pytest.mark.parametrize(
    ("document", "where"),
    [
        # matrix 2, jsdoc-inline-in-type, and matrix 3, jsdoc-*-close: syntax error
        pytest.param(_document({"x": _ref("Plain"), "p": {"type": "string", "description": CLOSE}}, components=PLAIN), "Holder.p", id="field-description"),
        pytest.param(_document({"x": _ref("Plain"), "p": {"type": "string", "default": "*/5 * * * *"}}, components=PLAIN), "Holder.p", id="field-default"),
        pytest.param(_document({"x": _ref("Plain"), "p": {"type": "string", "pattern": "^.*/$"}}, components=PLAIN), "Holder.p", id="field-pattern"),
        pytest.param(_document({"x": _ref("Plain"), "p": {"type": "string", "enum": ["a", "*/x"]}}, components=PLAIN), "Holder.p", id="field-enum"),
        pytest.param(_document({"x": _ref("Plain"), "p": {"type": "string", "examples": ["*/x"]}}, components=PLAIN), "Holder.p", id="field-examples"),
        # code: generateJSDocArray writes example and externalDocs.url as well
        pytest.param(_document({"x": _ref("Plain"), "p": {"type": "string", "example": "*/x"}}, components=PLAIN), "Holder.p", id="field-example"),
        pytest.param(_document({"x": _ref("Plain"), "p": {"type": "string", "externalDocs": {"url": "https://example.org/*/x"}}}, components=PLAIN), "Holder.p", id="field-external-docs"),
        # matrix 4, jsdoc-items-desc-close / jsdoc-anyof-member-desc-close: syntax error
        pytest.param(_document({"x": _ref("Plain"), "p": {"type": "array", "items": {"type": "string", "description": CLOSE}}}, components=PLAIN), "Holder.p[]", id="items-description"),
        pytest.param(_document({"x": _ref("Plain"), "p": {"anyOf": [{"type": "string", "description": CLOSE}, {"type": "null"}]}}, components=PLAIN), "Holder.p<anyOf0>", id="anyof-member-description"),
        # decision 2, found harmless (matrix 4) or never seen, flagged all the same
        pytest.param(_document({"x": _ref("Plain"), "p": _ref("Comp")}, components={**PLAIN, "Comp": _object(CLOSE)}), "Comp", id="conservative-component-description"),
        pytest.param(_document({"x": _ref("Plain"), "p": {"type": "object", "additionalProperties": {"type": "string", "description": CLOSE}}}, components=PLAIN), "Holder.p{}", id="conservative-additional-properties"),
        pytest.param(_document({"x": _ref("Plain"), "p": {**_ref("Plain"), "description": CLOSE}}, components=PLAIN), "Holder.p", id="conservative-ref-sibling"),
        pytest.param(_document(operation={"parameters": [_query(schema={"type": "string", "default": "*/5 * * * *"})]}), "GET /a ?q", id="conservative-parameter-schema"),
        pytest.param(_document(operation={"responses": {"200": _ok({"type": "object", "properties": {"r": {"type": "string", "pattern": "^.*/$"}}})}}), "GET /a 200.r", id="conservative-response-schema"),
    ],
)
def test_no_schema_node_closes_a_jsdoc_comment(document: dict[str, Any], where: str) -> None:
    """OCT-016 — ``*/`` closes the ``/** … */`` the exported types carry above a node, whichever text of the node holds
    it: the description, the pattern, an enum value, the default, an example, ``externalDocs.url``. JSDoc lands on
    fields, items and union members («E-5.0», matrices 2, 3 and 4); decision 2 checks every schema node anywhere,
    ``$ref`` siblings included. One-line ``*/`` is fine in ``.describe()``: only the JSDoc site is flagged."""
    print_section(f"OCT-016: {where}")
    model = _model(document)
    assert _flagged(model) == [(where, JSDOC, ("*/",))], f"expected only {where} flagged as jsdoc, got {_flagged(model)}"
    print_success(f"{where}: jsdoc, */")


@pytest.mark.parametrize(
    ("document", "expected"),
    [
        pytest.param(_document(operation={"parameters": [{"$ref": "#/components/parameters/Q"}]}), "GET /a: a parameter that is not an inline object", id="parameter-ref"),
        pytest.param(_document(operation={"parameters": [_query(content=_json({"type": "string"}))]}), "GET /a ?q: a parameter described by content", id="parameter-content"),
        pytest.param(_document(method="post", operation={"requestBody": {"$ref": "#/components/requestBodies/B"}}), "POST /a body: a request body that is not an inline object", id="request-body-ref"),
        pytest.param(_document(operation={"responses": {"200": {"$ref": "#/components/responses/R"}}}), "GET /a 200: a response that is not an inline object", id="response-ref"),
        pytest.param(_document({"p": {"$ref": "#/$defs/Comp"}}), "Holder.p: $ref '#/$defs/Comp' is not a component", id="ref-outside-the-components"),
        pytest.param(_document({"p": _ref("Missing")}), "Holder.p: $ref '#/components/schemas/Missing' is not a component", id="dangling-ref"),
    ],
)
def test_a_shape_the_rule_was_not_verified_on_is_reported(document: dict[str, Any], expected: str) -> None:
    """OCT-017 — the walker knows the shapes FastAPI writes. Anything else — a parameter, request body or response
    given by ``$ref``, a parameter described by ``content``, a ``$ref`` outside ``#/components/schemas/`` or to no
    component — is reported, and OCT-032 fails on it, instead of being skipped in silence."""
    print_section(f"OCT-017: {expected}")
    model = _model(document)
    assert len(model.unmodelled) == 1 and model.unmodelled[0].startswith(expected), f"expected one unmodelled shape starting with {expected!r}, got {model.unmodelled}"
    print_success(model.unmodelled[0])


def test_the_failure_report_names_each_site_its_form_tokens_excerpt_and_fix() -> None:
    """OCT-018 — what OCT-030 says when red: every site with its location, form and forbidden tokens, an excerpt of
    about 120 characters cut around the first forbidden token (line breaks shown as ⏎), the fix of each form present
    and no other, and how to read a location."""
    print_section("OCT-018: the failure report")
    long_text = "x" * 300 + " ${code} " + "y" * 300 + LINE_BREAK
    sites = [Site("GET /a", HANDLEBARS, long_text), Site("Holder.p", JSDOC, CLOSE)]
    report = failure_report(sites)

    assert "[handlebars] GET /a  forbidden: ${" in report and "[jsdoc] Holder.p  forbidden: */" in report, report
    assert FIX_HINTS[HANDLEBARS] in report and FIX_HINTS[JSDOC] in report, report
    assert LOCATIONS in report, report
    one_form = failure_report(sites[:1])
    assert FIX_HINTS[HANDLEBARS] in one_form and FIX_HINTS[JSDOC] not in one_form, one_form
    cut = excerpt(sites[0])
    assert "${code}" in cut and cut.startswith("…") and cut.endswith("…") and len(cut) <= EXCERPT_WIDTH + 2, cut
    assert f"«{cut}»" in report, report
    assert excerpt(Site("GET /a", HANDLEBARS, BACKTICKS)) == "With `code`.⏎Second line."
    print_success("location, form, tokens, excerpt, fix")


# =============================================================================
# OCT-020/021: what FastAPI and Pydantic write
# =============================================================================


class Inner(BaseModel):
    """A probe model whose docstring spans lines and quotes ``code``, like the model of lot E2b.

    Pydantic writes the docstring as the component's description, line break included.
    """

    value: str


class Outer(BaseModel):
    """A probe model with a field typed with Inner."""

    inner: Inner


def _fastapi_document() -> dict[str, Any]:
    """The document of a one-route FastAPI app, as ``api sync`` writes it (JSON): the route has a docstring and a
    ``responses=`` entry that both hold a ``${``, and answers ``Outer``."""
    app = FastAPI(title="E-5 probe", version="1")

    @app.get("/probe", response_model=Outer, responses={409: {"description": "Taken: ${name}."}})
    def probe() -> None:
        """Probe ``one`` thing: ${name}."""

    return json.loads(json.dumps(app.openapi()))


def test_a_route_docstring_and_a_responses_entry_are_the_texts_of_the_endpoint() -> None:
    """OCT-020 — as FastAPI writes them: the route's docstring is the operation's description and a ``responses=`` entry
    the response's, both handlebars texts, flagged for their ``${``."""
    print_section("OCT-020: a route docstring and a responses= entry")
    document = _fastapi_document()
    flagged = _flagged(_model(document))
    assert flagged == [("GET /probe", HANDLEBARS, ("${",)), ("GET /probe 409", HANDLEBARS, ("${",))], f"got {flagged}"
    print_success("GET /probe and GET /probe 409: handlebars, ${")


def test_a_model_docstring_writes_no_code() -> None:
    """OCT-021 — the E2b shape, as FastAPI and Pydantic write it: ``Inner``, whose docstring spans lines and quotes
    ``code``, typed by the field ``Outer.inner``. It reaches no string literal, and JSDoc can carry it."""
    print_section("OCT-021: Outer.inner typed with Inner")
    document = _fastapi_document()
    description = document["components"]["schemas"]["Inner"].get("description", "")
    assert "\n" in description and "``code``" in description, f"Pydantic no longer writes Inner's docstring as its multi-line description: {description!r}"
    model = _model(document)
    assert [site.form for site in model.sites if site.text == description] == [JSDOC], f"expected the docstring as one JSDoc site, got {model.sites}"
    assert not [site for site in model.sites if site.where.startswith(("Inner", "Outer")) and site.forbidden], f"got {_flagged(model)}"
    print_success("Inner's docstring: jsdoc only, not flagged")


# =============================================================================
# OCT-030…032: the real document
# =============================================================================


@functools.cache
def _real_model() -> ClientTextModel:
    """The model of ``app.openapi()``, as ``api sync`` writes it to ``frontend/src/lib/api/openapi.json`` (JSON)."""
    from backend.app.main import app  # noqa: PLC0415 — only the tests of the real document pay for importing the application

    return _model(json.loads(json.dumps(app.openapi())))


def test_no_text_of_the_real_document_breaks_the_client() -> None:
    """OCT-030 — the guard: no text of ``app.openapi()`` holds a token its form cannot carry. When red, the message
    lists every site with its location, form, forbidden tokens, an excerpt and the fix of its form."""
    print_section("OCT-030: the texts of app.openapi()")
    model = _real_model()
    flagged = [site for site in model.sites if site.forbidden]
    assert not flagged, failure_report(flagged)
    print_success(f"{len(model.sites)} sites, none holding a token its form cannot carry")


def test_the_walker_reaches_every_form_of_the_real_document() -> None:
    """OCT-031 — the presence barrier of OCT-030, which asserts an absence: both forms have sites in the real document,
    with endpoint and error descriptions among the handlebars ones and fields among the JSDoc ones, so a walker that
    stopped reading cannot pass green."""
    print_section("OCT-031: what the walker reads in app.openapi()")
    model = _real_model()
    by_form = Counter(site.form for site in model.sites)
    assert all(by_form[form] for form in FORMS), f"no site of some forms in app.openapi(): {dict(by_form)}; the walker no longer reaches them"
    handlebars = [site.where for site in model.sites if site.form == HANDLEBARS]
    assert any(re.fullmatch(r"[A-Z]+ \S+", where) for where in handlebars), "no endpoint description in app.openapi(): the walker no longer reads the operations"
    assert any(re.fullmatch(r"[A-Z]+ \S+ \d{3}", where) for where in handlebars), "no error response description in app.openapi(): the walker no longer reads the responses"
    assert any("." in site.where and " " not in site.where for site in model.sites if site.form == JSDOC), "no field text in app.openapi(): the walker no longer follows the properties"
    print_success(f"{dict(by_form)}")


def test_the_real_document_has_only_shapes_the_rule_was_verified_on() -> None:
    """OCT-032 — every parameter, request body and response of ``app.openapi()`` is inline, and every ``$ref`` points
    into ``#/components/schemas/``: the shapes the rule was verified on. Anything else is listed, and the rule is
    verified on it before the model learns it."""
    print_section("OCT-032: the shapes of app.openapi()")
    model = _real_model()
    assert not model.unmodelled, f"shapes the rule was not verified on, {REVERIFY}:\n" + "\n".join(f"  - {shape}" for shape in model.unmodelled)
    print_success("only inline parameters, bodies and responses; every $ref in #/components/schemas/")
