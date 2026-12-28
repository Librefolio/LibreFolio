"""The guide writes no colour by hand (GR-10).

The guide takes its colours from the app's roles (``lf-tokens.css``, built from ``frontend/src/lib/theme/tokens.css``), in both
themes. A colour typed into a page, a stylesheet or a script stays the same in the dark theme and drifts from the palette.
So:

* a diagram writes no colour: a step is neutral, or the page says what it means with ``class X lf-ok`` (``lf-no``,
  ``lf-warn``, ``lf-main``), and ``mermaid-early.js`` gives each name its values, once;
* the stylesheets, the scripts, and the ``<style>`` blocks and ``style``/``fill``/``stroke`` attributes of the pages write
  none either, with two named exceptions (below);
* a sequence diagram has no «;» in its text: Mermaid ends the statement there and draws an error instead of the diagram.

The early script also keeps the text of a node in the colour its label was given: Material colours the ``<p>`` inside it
with the theme's label colour, so the script appends a rule that makes the ``<p>`` inherit. What the browser finally paints
is checked by the spec ``docs-diagram-colours``; this file reads the sources.

PURE: reads the Markdown, CSS and script sources only. No DB, no server, no network, no writes outside ``tmp_path``.
"""

import re
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DOCS = REPO / "mkdocs_src" / "docs"
TOKENS = REPO / "frontend" / "src" / "lib" / "theme" / "tokens.css"
EARLY = DOCS / "javascripts" / "mermaid-early.js"
# Copies the documentation build writes from the app's own files; git ignores them.
GENERATED = {"stylesheets/lf-tokens.css", "stylesheets/lf-flags.css"}

MERMAID = re.compile(r"```mermaid[ \t]*\n(.*?)```", re.S)
FRONTMATTER = re.compile(r"\A\s*---\n.*?\n[ \t]*---[ \t]*\n", re.S)
FENCE = re.compile(r"^[ \t]*(```+|~~~+).*?^[ \t]*\1[ \t]*$", re.M | re.S)
INLINE_CODE = re.compile(r"`[^`\n]*`")
STYLE_BLOCK = re.compile(r"<style[^>]*>(.*?)</style>", re.S)
ATTRIBUTE = re.compile(r"""\b(style|fill|stroke)=(?:"([^"]*)"|'([^']*)')""")

# A colour written out: a hex value, or rgb()/hsl() with numbers in it.
LITERAL = re.compile(r"(?<![\w/&#])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])|\b(?:rgba?|hsla?)\(\s*[\d.]+[^)]*\)")
# An address may end in an anchor that reads as hex, such as `#add`.
LINK_TARGET = re.compile(r"""(?:href=\\?["']|\]\()[^"')\s]*""")
COLOUR_NAMES = "white|black|red|green|blue|yellow|orange|purple|pink|brown|gray|grey|silver|maroon|navy|teal|olive|lime|aqua|fuchsia|gold|crimson|tomato"
COLOUR_PROPERTY = r"(?<![\w-])(?:--[\w-]+|color|background[\w-]*|border[\w-]*|outline[\w-]*|fill|stroke|box-shadow|text-shadow|caret-color|accent-color|stop-color)"
# A colour given by its name, as a CSS declaration or through a script's `element.style`; the fallback of a `var()` is
# written by hand too (`var(--x, white)`), a role as the fallback is not.
NAMED = re.compile(rf"(?:{COLOUR_PROPERTY}\s*:[^;{{}}\n]*?(?<![\w-])|\.style\.\w+\s*=\s*[\"'])(?:{COLOUR_NAMES})(?![\w(-])", re.I)

# Exception 1: the icon boxes keep the light theme's panel and border in the dark theme (developer decision, 10/12/2026,
# on trial). Each declaration passes once, and its value is checked against the app's tokens below.
ICON_BOX = {("static/extra.css", "background: #e8ece9;"): 1, ("static/extra.css", "border-color: #d8e0dc;"): 1}
# Exception 2: the black shadow under a page's picture.
IMAGE_SHADOW = re.compile(r"box-shadow:\s*0 \d+px \d+px rgba\(0,\s*0,\s*0,\s*0\.15?\)")

# In a diagram: the lines that give a colour to a node or an arrow, and the ones that write it inside a label.
STYLE_LINE = re.compile(r"^\s*(?:style|classDef|linkStyle)\s")
DECLARED = re.compile(r"(?<![\w-])(?:fill|stroke|color)\s*:", re.I)
LABEL_STYLE = re.compile(r"""<font\b|style=\\?["'][^"']*(?<![\w-])(?:color|background[\w-]*|fill|stroke)\s*:""", re.I)
APPLIED_CLASS = re.compile(r"^\s*class\s+[\w,]+\s+([\w-]+)\s*;?\s*$")
INLINE_CLASS = re.compile(r":::([\w-]+)")
CLASS_DEF = re.compile(r"^\s*classDef\s+([\w,-]+)\s")
# `#quot;`, `#9829;`, `&amp;`: a character written by its code, whose «;» belongs to it.
ENTITY = re.compile(r"&#?\w+;|#(?:\d+|quot|amp|lt|gt|nbsp|semi|colon);")


def _blocks(root: Path):
    for page in sorted(root.rglob("*.md")):
        for block in MERMAID.findall(page.read_text(encoding="utf-8")):
            yield page.relative_to(root).as_posix(), block


def diagram_colours(root: Path = DOCS) -> list[str]:
    offenders = []
    for page, block in _blocks(root):
        for line in block.splitlines():
            written = LITERAL.search(LINK_TARGET.sub("", ENTITY.sub("", line)))
            if written or LABEL_STYLE.search(line) or (STYLE_LINE.match(line) and DECLARED.search(line)):
                offenders.append(f"{page}: {line.strip()}")
    return offenders


def class_names(root: Path, defined: set[str]) -> tuple[list[str], set[str]]:
    """The classes a diagram gives that nobody defines, and the ``lf-`` names in use."""
    unknown, used = [], set()
    for page, block in _blocks(root):
        lines = block.splitlines()
        local = {name for line in lines if (found := CLASS_DEF.match(line)) for name in found.group(1).split(",")}
        for line in lines:
            applied = INLINE_CLASS.findall(line)
            if found := APPLIED_CLASS.match(line):
                applied.append(found.group(1))
            for name in applied:
                if name.startswith("lf-"):
                    used.add(name)
                if name not in (defined if name.startswith("lf-") else local):
                    unknown.append(f"{page}: {line.strip()}")
    return unknown, used


def _code(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    comment = r"/\*.*?\*/" if path.suffix == ".css" else r"(?<!:)//[^\n]*|/\*.*?\*/"
    return re.sub(comment, "", text, flags=re.S)


def _page_declarations(page: Path) -> list[str]:
    """What a page writes in its ``<style>`` blocks and ``style``/``fill``/``stroke`` attributes; code samples are not it."""
    text = INLINE_CODE.sub("", FENCE.sub("", page.read_text(encoding="utf-8")))
    lines = [line for block in STYLE_BLOCK.findall(text) for line in re.sub(r"/\*.*?\*/", "", block, flags=re.S).splitlines()]
    for name, double, single in ATTRIBUTE.findall(STYLE_BLOCK.sub("", text)):
        value = double or single
        lines.append(value if name == "style" else f"{name}: {value}")
    return [IMAGE_SHADOW.sub("", line) for line in lines]


def hand_colours(root: Path = DOCS) -> list[str]:
    offenders, allowed = [], Counter(ICON_BOX)
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if path.suffix not in {".md", ".css", ".js"} or "vendor" in path.parts or name in GENERATED:
            continue
        # A line that opens a rule is a selector, where `#add` is an element and no colour.
        lines = _page_declarations(path) if path.suffix == ".md" else [line for line in _code(path).splitlines() if not line.rstrip().endswith("{")]
        for line in (line.strip() for line in lines):
            if allowed[(name, line)]:
                allowed[(name, line)] -= 1
            elif LITERAL.search(LINK_TARGET.sub("", line)) or NAMED.search(line):
                offenders.append(f"{name}: {line}")
    return offenders


def semicolons_in_sequences(root: Path = DOCS) -> list[str]:
    offenders = []
    for page, block in _blocks(root):
        lines = [line.strip() for line in FRONTMATTER.sub("", block).splitlines()]
        lines = [line for line in lines if line and not line.startswith("%%")]
        if lines and lines[0].startswith("sequenceDiagram"):
            offenders += [f"{page}: {line}" for line in lines[1:] if ";" in ENTITY.sub("", line)]
    return offenders


def _defined_names() -> set[str]:
    return set(re.findall(r"\.node\.(lf-[\w-]+)", _code(EARLY)))


def _write(root: Path, name: str, text: str) -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text, encoding="utf-8")


def _diagram(*lines: str) -> str:
    return "```mermaid\n" + "\n".join(lines) + "\n```\n"


def test_no_diagram_writes_a_colour():
    assert diagram_colours() == []


def test_the_gate_sees_a_colour_in_a_diagram(tmp_path):
    written = [
        "style B fill:#d4edda,stroke:#28a745",
        "classDef ok fill:green",
        "linkStyle 3 stroke:var(--x)",
        "A[\"<font color='red'>no</font>\"]",
        "rect rgb(200, 255, 200)",
    ]
    _write(tmp_path, "page.md", _diagram("flowchart TD", *written))

    assert diagram_colours(tmp_path) == [f"page.md: {line}" for line in written]


def test_the_gate_accepts_a_shape_an_anchor_and_a_character_code(tmp_path):
    lines = ["classDef soft stroke-dasharray: 5 5", "style A stroke-width:3px", 'click A href "other.md#add"', 'B["see [here](#add) #9829;"]', "class A lf-ok"]
    _write(tmp_path, "page.md", _diagram("flowchart TD", *lines))

    assert diagram_colours(tmp_path) == []


def test_every_class_a_diagram_gives_is_defined_and_every_defined_one_is_used():
    defined = _defined_names()
    unknown, used = class_names(DOCS, defined)

    assert defined, "mermaid-early.js defines the lf- names"
    assert unknown == []
    assert sorted(defined - used) == []


def test_the_gate_sees_a_name_nobody_defines(tmp_path):
    _write(tmp_path, "page.md", _diagram("flowchart TD", "classDef soft stroke-width:3px", "class A soft", "class B,C lf-ok", "class D lf-nope", "class E ok", "F:::no --> G"))

    unknown, used = class_names(tmp_path, {"lf-ok"})

    assert unknown == ["page.md: class D lf-nope", "page.md: class E ok", "page.md: F:::no --> G"]
    assert used == {"lf-ok", "lf-nope"}


def test_no_stylesheet_script_or_page_writes_a_colour_by_hand():
    assert hand_colours() == []


def test_the_gate_sees_a_hand_colour_and_keeps_its_two_exceptions(tmp_path):
    _write(tmp_path, "static/extra.css", "#add {\n    color: #fff;\n}\n.box {\n    background: #e8ece9;\n}\n.copy {\n    background: #e8ece9;\n}\n")
    _write(tmp_path, "javascripts/menu.js", 'a.style.color = "white";\nconst css = "color: var(--md-header-fg-color, black);";\nconst role = "color: var(--x, var(--lf-on-brand));";\n// color: #123456\n')
    _write(
        tmp_path,
        "page.md",
        '<svg stroke="#ef4444"></svg>\n<img style="box-shadow: 0 4px 16px rgba(0,0,0,0.1); border: 1px solid red">\n<svg stroke="currentColor"></svg>\n\n'
        "`color: #123456` in prose.\n\n```css\n.x { color: #123456; }\n```\n\n<style>\n.y { border-top: 1px solid rgba(16, 185, 129, 0.18); }\n</style>\n",
    )

    assert hand_colours(tmp_path) == [
        'javascripts/menu.js: a.style.color = "white";',
        'javascripts/menu.js: const css = "color: var(--md-header-fg-color, black);";',
        "page.md: .y { border-top: 1px solid rgba(16, 185, 129, 0.18); }",
        "page.md: stroke: #ef4444",
        "page.md: ; border: 1px solid red",
        "static/extra.css: color: #fff;",
        "static/extra.css: background: #e8ece9;",
    ]


def test_the_icon_box_keeps_the_light_panel_and_border():
    light = re.search(r"^:root\b[^{]*\{(.*?)^\}", TOKENS.read_text(encoding="utf-8"), re.M | re.S).group(1)
    values = {role: re.search(rf"--lf-{role}:\s*(#[0-9a-f]{{6}})", light).group(1) for role in ("surface-panel", "border-subtle")}

    assert sorted(line for _, line in ICON_BOX) == [f"background: {values['surface-panel']};", f"border-color: {values['border-subtle']};"]


def test_no_sequence_diagram_has_a_semicolon_in_its_text():
    assert semicolons_in_sequences() == []


def test_the_gate_sees_a_semicolon_only_where_it_ends_a_statement(tmp_path):
    _write(tmp_path, "page.md", _diagram("sequenceDiagram", "%% a note; not drawn", "A->>B: one; two", "A->>B: #quot;a#quot; &amp; b") + _diagram("flowchart LR", "A --> B;"))

    assert semicolons_in_sequences(tmp_path) == ["page.md: A->>B: one; two"]


def test_the_text_of_a_node_takes_the_colour_its_label_was_given():
    rule = re.search(r"""NODE_TEXT_CSS\s*=\s*["']([^"']+)["']""", _code(EARLY))

    assert rule, "mermaid-early.js defines the rule that lets a node's <p> inherit the colour of its label"
    assert re.search(r"\.nodeLabel p[^{]*\{[^}]*color:\s*inherit", rule.group(1)), "the <p> inside .nodeLabel inherits: Material colours it with the theme's label colour"
    assert re.search(r"\.cluster-label p[^{]*\{[^}]*color:\s*inherit", rule.group(1)), "the same for the label of a subgraph"


def test_the_rules_are_appended_after_materials_theme_css():
    code = _code(EARLY)

    # Same specificity as Material's `.nodeLabel p` rule: the later one wins, so ours are appended, never put first.
    assert re.search(r"themeCSS\s*=\s*\(\s*merged\.themeCSS\s*\|\|\s*[\"']{2}\s*\)\s*\+\s*NODE_TEXT_CSS\s*\+\s*PALETTE_CSS", code)
    assert "mermaid.initialize" in code and "initialize(merged)" in code
