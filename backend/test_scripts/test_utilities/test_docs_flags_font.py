"""lf_flags_font: the docs site draws flags with the app's 'LF Flags' face, from its own copy of the Noto flags subset.

``mkdocs_src/hooks/lf_flags_font.py`` publishes, before each build, ``frontend/static/lf-flags.css`` and the font it points
to into the docs tree. This file pins:

* ``transform(face)``: the app's absolute font address becomes relative to ``docs/stylesheets/`` (the site is served under
  several roots), the banner comes first, nothing else changes; a face with the address zero or two times is refused;
* the real ``frontend/static/lf-flags.css`` transforms, keeps its flags-only ``unicode-range`` and names no absolute url;
* ``on_pre_build``: the font copied byte for byte and the face written; a missing face, a missing font (the message says
  ``./dev.py cache js``) or a font that is not WOFF2 stops the build;
* a second ``on_pre_build`` rewrites nothing (what keeps ``mkdocs serve`` from rebuilding in a loop), a changed face is
  rewritten;
* the wiring: ``mkdocs.yml`` lists the hook and the published face, ``.gitignore`` ignores both published outputs;
* the site's own CSS and the language selector name no emoji font in a font stack and no Google Fonts import, and
  Material's two stacks start with 'LF Flags'.
* ``dev.py copy_docs_assets()`` (every docs build, serve and deploy) fills the resource cache when the subset is missing,
  and asks nothing when it is there.

PURE: strings and files under ``tmp_path`` (the hook's four path constants are monkeypatched there, never the real docs
tree), the hook loaded by path; ``dev.py`` loaded in a child interpreter with ``PROJECT_ROOT`` under ``tmp_path`` and its
generators and ``update_js_cache`` stubbed. Reads ``frontend/static/lf-flags.css``, ``mkdocs_src/mkdocs.yml``,
``mkdocs_src/docs/static/extra.css``, ``mkdocs_src/docs/javascripts/site-lang-selector.js`` and asks ``git check-ignore``.
No DB, no server, no network, no writes outside ``tmp_path``.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path
from types import ModuleType

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MKDOCS_SRC = PROJECT_ROOT / "mkdocs_src"
HOOK_ENTRY = "hooks/lf_flags_font.py"
HOOK = MKDOCS_SRC / HOOK_ENTRY
APP_FACE = PROJECT_ROOT / "frontend" / "static" / "lf-flags.css"
EXTRA_CSS = MKDOCS_SRC / "docs" / "static" / "extra.css"
LANG_SELECTOR_JS = MKDOCS_SRC / "docs" / "javascripts" / "site-lang-selector.js"

EMOJI_FONTS = ("Noto Color Emoji", "Apple Color Emoji", "Segoe UI Emoji")
FAKE_FONT = b"wOF2\x00\x01\x00\x00\xff\xfe\x80\x00binary-tail\x00"
OLD_NS = 1_000_000_000 * 1_000_000_000  # 2001-09-09, far from any write this test makes


@pytest.fixture
def hook() -> ModuleType:
    spec = importlib.util.spec_from_file_location("lf_flags_font_under_test", HOOK)
    assert spec is not None and spec.loader is not None, f"cannot load {HOOK}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _face(hook: ModuleType) -> str:
    return f"@font-face {{\n    font-family: 'LF Flags';\n    src: local('Apple Color Emoji'), {hook.APP_URL} format('woff2');\n    unicode-range: U+1F1E6-1F1FF;\n}}\n"


@pytest.fixture
def sandbox(hook: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The hook with its four path constants under tmp_path; published paths in folders that do not exist yet."""
    monkeypatch.setattr(hook, "FACE", tmp_path / "app" / "lf-flags.css")
    monkeypatch.setattr(hook, "FONT", tmp_path / "app" / "fonts" / "noto-color-emoji" / "noto-color-emoji.0.woff2")
    monkeypatch.setattr(hook, "PUBLISHED_FACE", tmp_path / "docs" / "stylesheets" / "lf-flags.css")
    monkeypatch.setattr(hook, "PUBLISHED_FONT", tmp_path / "docs" / "fonts" / "noto-color-emoji" / "noto-color-emoji.0.woff2")
    for path in (hook.FACE, hook.FONT, hook.PUBLISHED_FACE, hook.PUBLISHED_FONT):
        assert tmp_path in path.parents, f"sandbox leak: {path}"
    assert not hook.PUBLISHED_FACE.parent.exists() and not hook.PUBLISHED_FONT.parent.exists()
    return hook


def _write_sources(hook: ModuleType, face: str | None, font: bytes | None) -> None:
    if face is not None:
        hook.FACE.parent.mkdir(parents=True, exist_ok=True)
        hook.FACE.write_text(face, encoding="utf-8")
    if font is not None:
        hook.FONT.parent.mkdir(parents=True, exist_ok=True)
        hook.FONT.write_bytes(font)


def _strip_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)


def _font_stacks(text: str) -> list[tuple[str, str]]:
    """Every font-family declaration (custom properties ending in font-family included), comments dropped: (name, value)."""
    return [(name, value.strip()) for name, value in re.findall(r"((?:--[\w-]*)?font-family)\s*:\s*([^;}{]+)", _strip_comments(text))]


# ---------------------------------------------------------------------------
# transform()
# ---------------------------------------------------------------------------


class TestTransform:
    def test_the_app_url_becomes_relative_banner_first_rest_unchanged(self, hook):
        source = _face(hook)
        assert hook.APP_URL == "url('/fonts/noto-color-emoji/noto-color-emoji.0.woff2')"
        assert hook.SITE_URL == "url('../fonts/noto-color-emoji/noto-color-emoji.0.woff2')"
        result = hook.transform(source)
        assert result.startswith(hook.BANNER)
        assert result == hook.BANNER + source.replace(hook.APP_URL, hook.SITE_URL)
        assert hook.SITE_URL in result and hook.APP_URL not in result

    @pytest.mark.parametrize("times", [0, 2])
    def test_the_app_url_zero_or_two_times_is_refused(self, hook, times):
        source = "@font-face { font-family: 'LF Flags'; }\n" + f"src: {hook.APP_URL};\n" * times
        with pytest.raises(ValueError, match=f"found it {times} times"):
            hook.transform(source)

    def test_the_real_app_face_transforms(self, hook):
        source = APP_FACE.read_text(encoding="utf-8")
        assert source.count(hook.APP_URL) == 1, "positive control: the app's face holds the font address exactly once"
        result = hook.transform(source)
        assert "unicode-range: U+1F1E6-1F1FF" in result, "the face must stay flags-only"
        assert hook.SITE_URL in result and hook.APP_URL not in result
        assert not re.search(r"url\(\s*['\"]?/", result), "no absolute url may survive: the site is served under several roots"


# ---------------------------------------------------------------------------
# on_pre_build()
# ---------------------------------------------------------------------------


class TestPreBuild:
    def test_publishes_the_font_byte_for_byte_and_the_face(self, sandbox):
        face = _face(sandbox)
        _write_sources(sandbox, face, FAKE_FONT)
        sandbox.on_pre_build(config=None)
        assert sandbox.PUBLISHED_FONT.read_bytes() == FAKE_FONT
        assert sandbox.PUBLISHED_FACE.read_text(encoding="utf-8") == sandbox.transform(face)

    def test_a_missing_face_stops_the_build(self, sandbox):
        _write_sources(sandbox, None, FAKE_FONT)
        with pytest.raises(FileNotFoundError, match="lf-flags.css"):
            sandbox.on_pre_build(config=None)
        assert not sandbox.PUBLISHED_FONT.exists() and not sandbox.PUBLISHED_FACE.exists()

    def test_a_missing_font_stops_the_build_and_says_how_to_get_it(self, sandbox):
        _write_sources(sandbox, _face(sandbox), None)
        with pytest.raises(FileNotFoundError, match=re.escape("./dev.py cache js")):
            sandbox.on_pre_build(config=None)
        assert not sandbox.PUBLISHED_FONT.exists() and not sandbox.PUBLISHED_FACE.exists()

    def test_a_font_that_is_not_woff2_stops_the_build(self, sandbox):
        _write_sources(sandbox, _face(sandbox), b"<!DOCTYPE html><html>not a font</html>")
        with pytest.raises(ValueError, match="not a WOFF2 file"):
            sandbox.on_pre_build(config=None)
        assert not sandbox.PUBLISHED_FONT.exists() and not sandbox.PUBLISHED_FACE.exists()

    def test_a_second_build_rewrites_nothing_a_changed_face_is_rewritten(self, sandbox):
        face = _face(sandbox)
        _write_sources(sandbox, face, FAKE_FONT)
        sandbox.on_pre_build(config=None)
        for path in (sandbox.PUBLISHED_FONT, sandbox.PUBLISHED_FACE):
            os.utime(path, ns=(OLD_NS, OLD_NS))

        sandbox.on_pre_build(config=None)
        assert sandbox.PUBLISHED_FONT.stat().st_mtime_ns == OLD_NS, "an unchanged font must not be rewritten (mkdocs serve would loop)"
        assert sandbox.PUBLISHED_FACE.stat().st_mtime_ns == OLD_NS, "an unchanged face must not be rewritten (mkdocs serve would loop)"

        changed = face.replace("font-family: 'LF Flags';", "font-family: 'LF Flags';\n    font-display: swap;")
        assert changed != face
        _write_sources(sandbox, changed, None)
        sandbox.on_pre_build(config=None)
        assert sandbox.PUBLISHED_FACE.stat().st_mtime_ns != OLD_NS, "positive control: a changed face is published"
        assert sandbox.PUBLISHED_FACE.read_text(encoding="utf-8") == sandbox.transform(changed)
        assert sandbox.PUBLISHED_FONT.stat().st_mtime_ns == OLD_NS


# ---------------------------------------------------------------------------
# Wiring: mkdocs.yml and .gitignore
# ---------------------------------------------------------------------------


def _yaml_list(key: str) -> str:
    block = re.search(rf"^{key}:\n((?:[ \t]+-[^\n]*\n)+)", (MKDOCS_SRC / "mkdocs.yml").read_text(encoding="utf-8"), flags=re.MULTILINE)
    assert block is not None, f"mkdocs.yml has no {key}: list"
    return block.group(1)


class TestWiring:
    def test_the_hook_is_registered(self):
        assert re.search(rf"^\s+- {re.escape(HOOK_ENTRY)}\s*(#.*)?$", _yaml_list("hooks"), flags=re.MULTILINE)

    def test_the_published_face_is_an_extra_css(self):
        assert re.search(r"^\s+- stylesheets/lf-flags\.css\s*(#.*)?$", _yaml_list("extra_css"), flags=re.MULTILINE)

    @pytest.mark.parametrize("path", ["mkdocs_src/docs/stylesheets/lf-flags.css", "mkdocs_src/docs/fonts/noto-color-emoji/noto-color-emoji.0.woff2"])
    def test_the_published_outputs_are_git_ignored(self, path):
        result = subprocess.run(["git", "check-ignore", "-q", path], cwd=PROJECT_ROOT, capture_output=True, text=True)
        assert result.returncode == 0, f"{path} must be git-ignored (exit {result.returncode}: {result.stderr.strip()})"


# ---------------------------------------------------------------------------
# The site's own font stacks
# ---------------------------------------------------------------------------


class TestSiteFontStacks:
    @pytest.mark.parametrize("path", [EXTRA_CSS, LANG_SELECTOR_JS], ids=["extra.css", "site-lang-selector.js"])
    def test_no_emoji_font_in_any_font_stack(self, path):
        stacks = _font_stacks(path.read_text(encoding="utf-8"))
        assert stacks, f"positive control: {path.name} declares at least one font-family"
        for name, value in stacks:
            for font in EMOJI_FONTS:
                assert font not in value, f"{path.name}: {name} names {font!r} — 'LF Flags' draws the flags, the rest is the system's"

    def test_extra_css_imports_no_google_font(self):
        assert "fonts.googleapis.com" not in EXTRA_CSS.read_text(encoding="utf-8")

    @pytest.mark.parametrize("prop", ["--md-text-font-family", "--md-code-font-family"])
    def test_material_stacks_start_with_lf_flags(self, prop):
        values = [value for name, value in _font_stacks(EXTRA_CSS.read_text(encoding="utf-8")) if name == prop]
        assert values, f"extra.css must set {prop}"
        for value in values:
            assert value.startswith("'LF Flags',"), f"{prop} must start with 'LF Flags': {value}"


# ---------------------------------------------------------------------------
# dev.py fills the cache before a docs build, only when the subset is missing
# ---------------------------------------------------------------------------

#: A child's script: dev.py loaded as a module, ``PROJECT_ROOT`` pointed at argv[2], the icon generators, the service-worker
#: stamp and ``update_js_cache`` stubbed, then ``copy_docs_assets``. One JSON line: how many times the cache was asked.
COPY_ASSETS_DEV = textwrap.dedent("""\
    import importlib.util, json, sys
    from pathlib import Path

    spec = importlib.util.spec_from_file_location("dev_under_test", sys.argv[1])
    dev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dev)
    dev.PROJECT_ROOT = Path(sys.argv[2])
    calls = []
    dev.generate_favicon = lambda: None
    dev.generate_pwa_icons = lambda: None
    dev.stamp_service_worker = lambda: None
    dev.update_js_cache = lambda *args, **kwargs: calls.append(1) or 0
    dev.copy_docs_assets()
    print(json.dumps({"cache_calls": len(calls)}))
    """)


class TestDevFillsTheCache:
    @pytest.mark.parametrize("font_present, expected", [(False, 1), (True, 0)], ids=["missing-fills", "present-asks-nothing"])
    def test_copy_docs_assets_fills_the_cache_only_when_the_subset_is_missing(self, tmp_path, font_present, expected):
        font = tmp_path / "frontend" / "static" / "fonts" / "noto-color-emoji" / "noto-color-emoji.0.woff2"
        if font_present:
            font.parent.mkdir(parents=True)
            font.write_bytes(FAKE_FONT)
        script = tmp_path / "copy_assets.py"
        script.write_text(COPY_ASSETS_DEV, encoding="utf-8")
        result = subprocess.run([sys.executable, str(script), str(PROJECT_ROOT / "dev.py"), str(tmp_path)], cwd=tmp_path, capture_output=True, text=True, timeout=120)
        assert result.returncode == 0, result.stderr[-2000:]
        report = json.loads(result.stdout.strip().splitlines()[-1])
        assert report["cache_calls"] == expected, result.stdout[-2000:]
        assert (tmp_path / "mkdocs_src" / "docs" / "static").is_dir(), "positive control: copy_docs_assets ran on the tmp tree"
