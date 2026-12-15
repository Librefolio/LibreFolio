"""lf_flags_font: the docs site draws flags and emoji with the app's 'LF Flags' and 'LF Emoji' faces, from its own copies of the fonts.

``mkdocs_src/hooks/lf_flags_font.py`` publishes, before each build, ``frontend/static/lf-flags.css`` and the two fonts it
points to (the Noto flags subset, WOFF2; the 'LF Emoji' cut, WOFF) into the docs tree. This file pins:

* ``FONTS``: exactly those two fonts, at their path under the app's ``/fonts/``, each with the signature of its format;
* ``transform(face)``: each font's absolute address becomes relative to ``docs/stylesheets/`` (the site is served under
  several roots), the banner comes first, nothing else changes; a face holding either address zero or two times is
  refused;
* the real ``frontend/static/lf-flags.css`` transforms, keeps both ``unicode-range`` declarations as they are and names no
  absolute url;
* ``on_pre_build``: both fonts copied byte for byte and the face written; a missing face, a missing font of either kind
  (the message says ``./dev.py cache js``) or a font of either kind that does not start with its signature stops the
  build, and nothing is published — not even the good font, not even over a previous good build;
* a second ``on_pre_build`` rewrites nothing (what keeps ``mkdocs serve`` from rebuilding in a loop), a changed face or a
  changed font is rewritten, and only that file;
* the wiring: ``mkdocs.yml`` lists the hook and the published face, ``.gitignore`` ignores every published output;
* the site's own CSS and the language selector name no emoji font in a font stack and no Google Fonts import, and
  Material's two stacks start with 'LF Flags', 'LF Emoji';
* ``dev.py copy_docs_assets()`` (every docs build, serve and deploy) fills the whole resource cache when the flags subset
  is missing, and otherwise checks the emoji font and the guide's coffee button alone (``only=["lf-emoji", "bmc-button"]``,
  names the cache script knows); and ``dev.py update_js_cache(only=...)`` passes one ``--only`` per name.

PURE: strings and files under ``tmp_path`` (the hook's four path constants are monkeypatched there, never the real docs
tree), the hook loaded by path and registered in ``sys.modules`` as MkDocs registers it (its ``Font`` is a dataclass);
``dev.py`` loaded in a child interpreter with ``PROJECT_ROOT`` under ``tmp_path`` and its generators, ``update_js_cache``
or ``run_command_live`` stubbed. Reads ``frontend/static/lf-flags.css``, ``mkdocs_src/mkdocs.yml``,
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

import scripts.update_js_cache as js_cache

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MKDOCS_SRC = PROJECT_ROOT / "mkdocs_src"
HOOK_ENTRY = "hooks/lf_flags_font.py"
HOOK = MKDOCS_SRC / HOOK_ENTRY
HOOK_MODULE = "lf_flags_font_under_test"
APP_FACE = PROJECT_ROOT / "frontend" / "static" / "lf-flags.css"
EXTRA_CSS = MKDOCS_SRC / "docs" / "static" / "extra.css"
LANG_SELECTOR_JS = MKDOCS_SRC / "docs" / "javascripts" / "site-lang-selector.js"

FLAGS_PATH = "noto-color-emoji/noto-color-emoji.0.woff2"
EMOJI_PATH = "lf-emoji/lf-emoji.woff"
KINDS = ("flags", "emoji")

EMOJI_FONTS = ("Noto Color Emoji", "Apple Color Emoji", "Segoe UI Emoji")
#: A font of each kind: its format's signature, then bytes that tell the two files apart.
FAKE_FONTS = {
    "flags": b"wOF2\x00\x01\x00\x00\xff\xfe\x80\x00flags-tail\x00",
    "emoji": b"wOFF\x00\x01\x00\x00\xfe\xff\x00\x80emoji-tail\x00",
}
#: A file that does not start with the signature of the kind it stands in for: an error page, or the other format.
WRONG_FONTS = {
    "flags": b"wOFF\x00the emoji format in the flags slot",
    "emoji": b"wOF2\x00the flags format in the emoji slot",
}
OLD_NS = 1_000_000_000 * 1_000_000_000  # 2001-09-09, far from any write this test makes


@pytest.fixture
def hook(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The hook, loaded as MkDocs loads it: registered in ``sys.modules`` before it runs (its ``Font`` is a dataclass)."""
    spec = importlib.util.spec_from_file_location(HOOK_MODULE, HOOK)
    assert spec is not None and spec.loader is not None, f"cannot load {HOOK}"
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, HOOK_MODULE, module)
    spec.loader.exec_module(module)
    return module


def _font(hook: ModuleType, kind: str):
    return hook.FONTS[KINDS.index(kind)]


def _face(hook: ModuleType) -> str:
    flags, emoji = _font(hook, "flags"), _font(hook, "emoji")
    return (
        f"@font-face {{\n    font-family: 'LF Flags';\n    src: local('Apple Color Emoji'), {flags.app_url} format('woff2');\n    unicode-range: U+1F1E6-1F1FF;\n}}\n"
        f"@font-face {{\n    font-family: 'LF Emoji';\n    src: local('Apple Color Emoji'), {emoji.app_url} format('woff');\n    unicode-range: U+200D, U+2600-27A0, U+1F200-1FAFF;\n}}\n"
    )


@pytest.fixture
def sandbox(hook: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The hook with its four path constants under tmp_path; published paths in folders that do not exist yet."""
    monkeypatch.setattr(hook, "FACE", tmp_path / "app" / "lf-flags.css")
    monkeypatch.setattr(hook, "APP_FONTS", tmp_path / "app" / "fonts")
    monkeypatch.setattr(hook, "PUBLISHED_FACE", tmp_path / "docs" / "stylesheets" / "lf-flags.css")
    monkeypatch.setattr(hook, "PUBLISHED_FONTS", tmp_path / "docs" / "fonts")
    for path in (hook.FACE, hook.APP_FONTS, hook.PUBLISHED_FACE, hook.PUBLISHED_FONTS):
        assert tmp_path in path.parents, f"sandbox leak: {path}"
    assert not hook.PUBLISHED_FACE.parent.exists() and not hook.PUBLISHED_FONTS.exists()
    return hook


def _source(hook: ModuleType, kind: str) -> Path:
    return hook.APP_FONTS / _font(hook, kind).path


def _published(hook: ModuleType, kind: str) -> Path:
    return hook.PUBLISHED_FONTS / _font(hook, kind).path


def _write_sources(hook: ModuleType, face: str | None, fonts: dict[str, bytes]) -> None:
    if face is not None:
        hook.FACE.parent.mkdir(parents=True, exist_ok=True)
        hook.FACE.write_text(face, encoding="utf-8")
    for kind, content in fonts.items():
        path = _source(hook, kind)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


def _published_outputs(hook: ModuleType) -> list[Path]:
    return [_published(hook, kind) for kind in KINDS] + [hook.PUBLISHED_FACE]


def _strip_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)


def _font_stacks(text: str) -> list[tuple[str, str]]:
    """Every font-family declaration (custom properties ending in font-family included), comments dropped: (name, value)."""
    return [(name, value.strip()) for name, value in re.findall(r"((?:--[\w-]*)?font-family)\s*:\s*([^;}{]+)", _strip_comments(text))]


def _unicode_ranges(text: str) -> list[str]:
    return [value.strip() for value in re.findall(r"unicode-range\s*:\s*([^;]+);", _strip_comments(text))]


# ---------------------------------------------------------------------------
# FONTS and transform()
# ---------------------------------------------------------------------------


class TestFonts:
    def test_the_two_fonts_their_paths_and_signatures(self, hook):
        assert [(font.path, font.signature) for font in hook.FONTS] == [(FLAGS_PATH, b"wOF2"), (EMOJI_PATH, b"wOFF")]

    @pytest.mark.parametrize("kind, path", [("flags", FLAGS_PATH), ("emoji", EMOJI_PATH)])
    def test_app_and_site_urls(self, hook, kind, path):
        font = _font(hook, kind)
        assert font.app_url == f"url('/fonts/{path}')"
        assert font.site_url == f"url('../fonts/{path}')"

    def test_the_emoji_font_is_the_one_the_cache_script_builds(self):
        # Control across the two halves: the hook publishes the file the 'lf-emoji' resource writes.
        config = js_cache.LIBRARIES["lf-emoji"]
        built = js_cache.VENDOR_DIRS[config["vendor_dir_key"]] / config["target"]
        assert built.resolve() == (PROJECT_ROOT / "frontend" / "static" / "fonts" / EMOJI_PATH).resolve()


class TestTransform:
    def test_both_app_urls_become_relative_banner_first_rest_unchanged(self, hook):
        source = _face(hook)
        expected = source
        for font in hook.FONTS:
            expected = expected.replace(font.app_url, font.site_url)
        result = hook.transform(source)
        assert result.startswith(hook.BANNER)
        assert result == hook.BANNER + expected
        for font in hook.FONTS:
            assert result.count(font.site_url) == 1 and font.app_url not in result

    @pytest.mark.parametrize("kind", KINDS)
    @pytest.mark.parametrize("times", [0, 2])
    def test_an_app_url_zero_or_two_times_is_refused(self, hook, kind, times):
        font = _font(hook, kind)
        source = _face(hook).replace(font.app_url, font.app_url * times)
        assert source.count(font.app_url) == times, "positive control: only this font's address is off"
        with pytest.raises(ValueError, match=re.escape(f"{font.app_url} once, found it {times} times")):
            hook.transform(source)

    def test_the_real_app_face_transforms(self, hook):
        source = APP_FACE.read_text(encoding="utf-8")
        for font in hook.FONTS:
            assert source.count(font.app_url) == 1, f"positive control: the app's face holds {font.app_url} exactly once"
        result = hook.transform(source)
        ranges = _unicode_ranges(result)
        assert ranges == _unicode_ranges(source), "both unicode-ranges are published as they are"
        assert len(ranges) == 2 and ranges[0] == "U+1F1E6-1F1FF", "the flags face stays flags-only; the emoji face keeps its range"
        for font in hook.FONTS:
            assert font.site_url in result and font.app_url not in result
        assert not re.search(r"url\(\s*['\"]?/", result), "no absolute url may survive: the site is served under several roots"


# ---------------------------------------------------------------------------
# on_pre_build()
# ---------------------------------------------------------------------------


class TestPreBuild:
    def test_publishes_both_fonts_byte_for_byte_and_the_face(self, sandbox):
        face = _face(sandbox)
        _write_sources(sandbox, face, FAKE_FONTS)
        sandbox.on_pre_build(config=None)
        for kind in KINDS:
            assert _published(sandbox, kind).read_bytes() == FAKE_FONTS[kind]
        assert sandbox.PUBLISHED_FACE.read_text(encoding="utf-8") == sandbox.transform(face)

    def test_a_missing_face_stops_the_build(self, sandbox):
        _write_sources(sandbox, None, FAKE_FONTS)
        with pytest.raises(FileNotFoundError, match="lf-flags.css"):
            sandbox.on_pre_build(config=None)
        assert not sandbox.PUBLISHED_FONTS.exists() and not sandbox.PUBLISHED_FACE.exists()

    @pytest.mark.parametrize("missing", KINDS)
    def test_a_missing_font_stops_the_build_says_how_to_get_it_and_publishes_nothing(self, sandbox, missing):
        _write_sources(sandbox, _face(sandbox), {kind: FAKE_FONTS[kind] for kind in KINDS if kind != missing})
        with pytest.raises(FileNotFoundError, match=re.escape("./dev.py cache js")) as raised:
            sandbox.on_pre_build(config=None)
        assert _font(sandbox, missing).path in str(raised.value), "the message names the missing font"
        assert not sandbox.PUBLISHED_FONTS.exists() and not sandbox.PUBLISHED_FACE.exists(), "not even the good font is published"

    @pytest.mark.parametrize("broken", KINDS)
    def test_a_font_without_its_signature_stops_the_build_and_publishes_nothing(self, sandbox, broken):
        _write_sources(sandbox, _face(sandbox), {**FAKE_FONTS, broken: WRONG_FONTS[broken]})
        signature = _font(sandbox, broken).signature
        with pytest.raises(ValueError, match=re.escape(f"does not start with {signature!r}")):
            sandbox.on_pre_build(config=None)
        assert not sandbox.PUBLISHED_FONTS.exists() and not sandbox.PUBLISHED_FACE.exists(), "not even the good font is published"

    @pytest.mark.parametrize("broken", KINDS)
    def test_a_broken_font_leaves_a_previous_build_untouched(self, sandbox, broken):
        face = _face(sandbox)
        _write_sources(sandbox, face, FAKE_FONTS)
        sandbox.on_pre_build(config=None)
        for path in _published_outputs(sandbox):
            os.utime(path, ns=(OLD_NS, OLD_NS))

        changed = face.replace("font-family: 'LF Flags';", "font-family: 'LF Flags';\n    font-display: swap;")
        _write_sources(sandbox, changed, {broken: WRONG_FONTS[broken]})
        with pytest.raises(ValueError):
            sandbox.on_pre_build(config=None)
        for path in _published_outputs(sandbox):
            assert path.stat().st_mtime_ns == OLD_NS, f"{path.name} was rewritten by a build that failed"
        assert sandbox.PUBLISHED_FACE.read_text(encoding="utf-8") == sandbox.transform(face), "the face of the failed build is not published"

    def test_a_second_build_rewrites_nothing_a_changed_file_is_rewritten_alone(self, sandbox):
        face = _face(sandbox)
        _write_sources(sandbox, face, FAKE_FONTS)
        sandbox.on_pre_build(config=None)
        outputs = _published_outputs(sandbox)
        for path in outputs:
            os.utime(path, ns=(OLD_NS, OLD_NS))

        sandbox.on_pre_build(config=None)
        for path in outputs:
            assert path.stat().st_mtime_ns == OLD_NS, f"an unchanged {path.name} must not be rewritten (mkdocs serve would loop)"

        changed = face.replace("font-family: 'LF Flags';", "font-family: 'LF Flags';\n    font-display: swap;")
        assert changed != face
        _write_sources(sandbox, changed, {})
        sandbox.on_pre_build(config=None)
        assert sandbox.PUBLISHED_FACE.stat().st_mtime_ns != OLD_NS, "positive control: a changed face is published"
        assert sandbox.PUBLISHED_FACE.read_text(encoding="utf-8") == sandbox.transform(changed)
        assert all(_published(sandbox, kind).stat().st_mtime_ns == OLD_NS for kind in KINDS)

        new_emoji = FAKE_FONTS["emoji"] + b"one-more-emoji"
        _write_sources(sandbox, None, {"emoji": new_emoji})
        sandbox.on_pre_build(config=None)
        assert _published(sandbox, "emoji").read_bytes() == new_emoji, "a rebuilt emoji font is published"
        assert _published(sandbox, "flags").stat().st_mtime_ns == OLD_NS, "the flags font did not change and is not rewritten"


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

    @pytest.mark.parametrize(
        "path",
        [
            "mkdocs_src/docs/stylesheets/lf-flags.css",
            f"mkdocs_src/docs/fonts/{FLAGS_PATH}",
            f"mkdocs_src/docs/fonts/{EMOJI_PATH}",
            f"frontend/static/fonts/{EMOJI_PATH}",
            "frontend/static/fonts/lf-emoji/.cache_manifest.json",
        ],
    )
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
                assert font not in value, f"{path.name}: {name} names {font!r} — 'LF Flags' and 'LF Emoji' draw the flags and the emoji"

    def test_extra_css_imports_no_google_font(self):
        assert "fonts.googleapis.com" not in EXTRA_CSS.read_text(encoding="utf-8")

    @pytest.mark.parametrize("prop", ["--md-text-font-family", "--md-code-font-family"])
    def test_material_stacks_start_with_lf_flags_then_lf_emoji(self, prop):
        values = [value for name, value in _font_stacks(EXTRA_CSS.read_text(encoding="utf-8")) if name == prop]
        assert values, f"extra.css must set {prop}"
        for value in values:
            assert value.startswith("'LF Flags', 'LF Emoji',"), f"{prop} must start with 'LF Flags', 'LF Emoji': {value}"


# ---------------------------------------------------------------------------
# dev.py fills the cache before a docs build: all of it when the flags subset is missing, else the emoji font and the button
# ---------------------------------------------------------------------------

#: A child's script: dev.py loaded as a module, ``PROJECT_ROOT`` pointed at argv[2], the icon generators, the service-worker
#: stamp and ``update_js_cache`` stubbed, then ``copy_docs_assets``. One JSON line: every call to the cache, with its
#: arguments.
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
    dev.update_js_cache = lambda *args, **kwargs: calls.append({"args": list(args), "kwargs": kwargs}) or 0
    dev.copy_docs_assets()
    print(json.dumps({"cache_calls": calls}))
    """)

#: A child's script: dev.py loaded as a module, ``run_command_live`` stubbed, then ``update_js_cache(only=argv[2:])``.
#: One JSON line: the command it would have run.
UPDATE_CACHE_DEV = textwrap.dedent("""\
    import importlib.util, json, sys

    spec = importlib.util.spec_from_file_location("dev_under_test", sys.argv[1])
    dev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dev)
    commands = []
    dev.run_command_live = lambda command, *args, **kwargs: commands.append(list(command)) or 0
    dev.update_js_cache(only=sys.argv[2:] or None)
    print(json.dumps({"commands": commands}))
    """)


def _run_child(tmp_path: Path, script_text: str, *args: str) -> dict:
    script = tmp_path / "child.py"
    script.write_text(script_text, encoding="utf-8")
    result = subprocess.run([sys.executable, str(script), str(PROJECT_ROOT / "dev.py"), *args], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr[-2000:]
    return json.loads(result.stdout.strip().splitlines()[-1])


class TestDevFillsTheCache:
    @pytest.mark.parametrize("font_present", [False, True], ids=["missing-fills-everything", "present-checks-the-emoji-font-and-the-button"])
    def test_copy_docs_assets_asks_the_cache_once(self, tmp_path, font_present):
        font = tmp_path / "frontend" / "static" / "fonts" / FLAGS_PATH
        if font_present:
            font.parent.mkdir(parents=True)
            font.write_bytes(FAKE_FONTS["flags"])
        report = _run_child(tmp_path, COPY_ASSETS_DEV, str(tmp_path))
        calls = report["cache_calls"]
        assert len(calls) == 1, calls
        assert calls[0]["args"] == [], calls
        if font_present:
            assert calls[0]["kwargs"] == {"only": ["lf-emoji", "bmc-button"]}, "a warm flags cache still checks the emoji font and the button, and only them"
        else:
            assert calls[0]["kwargs"] == {}, "a missing flags subset fills the whole cache: no only"
        assert (tmp_path / "mkdocs_src" / "docs" / "static").is_dir(), "positive control: copy_docs_assets ran on the tmp tree"

    def test_the_names_dev_py_passes_are_resources_of_the_cache_script(self):
        assert {"lf-emoji", "bmc-button"} <= set(js_cache.LIBRARIES)
        assert js_cache.LIBRARIES["lf-emoji"]["type"] == "emoji-subset"

    @pytest.mark.parametrize("only", [[], ["lf-emoji"], ["lf-emoji", "mathjax"]], ids=["none", "one", "two"])
    def test_update_js_cache_passes_one_only_per_name(self, tmp_path, only):
        commands = _run_child(tmp_path, UPDATE_CACHE_DEV, *only)["commands"]
        assert len(commands) == 1, commands
        command = commands[0]
        assert "scripts/update_js_cache.py" in command, command
        passed = [command[i + 1] for i, arg in enumerate(command) if arg == "--only"]
        assert passed == only, command
