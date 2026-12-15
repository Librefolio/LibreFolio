"""
Tests for scripts/update_js_cache.py — the fail-loud contract (I1), and the
companions of a js library (R2, M-19 follow-up).

Before I1, a resource that could not be downloaded degraded the build
*silently*: the Docker image shipped a 404 on the emoji font for months and
flag glyphs rendered as letters. Now an undownloadable resource with no usable
cached copy — or a partially downloaded font — is a hard failure that turns
into a non-zero exit code from ``run_from_args``.

A js library may also declare ``companions``: the files its script loads from
beside itself. MathJax's CHTML output loads its fonts from
``[mathjax]/output/chtml/fonts/woff-v2``; with the script vendored alone, every
formula was drawn in fallback fonts. The contract (``TestCompanions``):

- the names are the matches of ``companions.pattern`` in the *cached* script,
  each fetched once from the library's URL with ``companions.dir`` beside it,
  and written to the same ``dir`` beside the cached script — an empty or
  ``"."`` dir being the script's own folder, never the host's root;
- they are checked on every run, an up-to-date script included — the script's
  ETag early return must not skip them — and fetched again when there is no
  record, when the script's hash is not the one the record was made for, or
  on ``force``; otherwise a file already present costs no request;
- a download counts only if it is non-empty and, for ``.woff``/``.woff2``,
  starts with the font signature: an error page served with a 200 is a failed
  download;
- a named file with neither a usable download nor a cached copy is one hard
  failure of the library, attributed to its consumer as the script's own
  failure is; with a cached copy it is soft;
- the files the pattern matches but the script no longer names are removed
  only when no named file is missing — the script and any other file in the
  folder are never touched — and the record is written only once every file
  is current, so a soft failure is retried on the next run.

The ``emoji-subset`` resource, 'LF Emoji' (``TestEmojiFaceRange`` onwards): the face's unicode-range is read from
``frontend/static/lf-flags.css`` (emoji and the two sequence joiners in; digits, ``#``, ``*``, (c) (r) (tm), arrows,
geometric shapes and the regional indicators out); the emoji are collected from the sources the user sees (tests,
``node_modules`` and ``vendor`` are not read; the joiners are never kept); the font is cut from a pinned source only when
that set's fingerprint changes, else nothing is asked of the network; a body that is not the pinned one, or no body,
is a hard failure of the frontend build when no file is cached — with a cached file a failed download is soft and a
wrong body still hard, as for a pinned js library. The source is a tiny TrueType font built here with fontTools, its
hash pinned in a copy of the real entry; the pipeline runs with ``PROJECT_ROOT`` and ``VENDOR_DIRS`` under ``tmp_path``.
``--only NAME`` (``TestOnly``) narrows the refresh to the named resources.

The guide's "Buy Me a Coffee" button (``TestImageResource`` onwards) is an ``image`` resource, ``bmc-button``, fetched at
build time into the git-ignored vendor folder and served by the site itself: unpinned, so that it follows its source;
a ``.png`` counts only if it starts with the PNG signature; and ``optional``, so that without a download and without a
cached copy it is a warning, not a hard failure (the pages keep their text link). No page or script of the guide names
the CDN it comes from, and the four contribute pages hold a text link, no ``<img>``. The mechanism is tested on a
synthetic resource at an example address: no test here can ask the real one for anything.

The module under test is import-time inert (all work happens inside
functions), so these tests monkeypatch the network boundary
(``download_file`` / ``get_remote_headers``) and point the filesystem side at
``tmp_path``. No DB, no server, no network, no writes outside tmp_path — PURE.
"""

import base64
import hashlib
import io
import json
import re
import subprocess
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest

import scripts.update_js_cache as js_cache

JS_CONFIG = {"type": "js", "url": "https://cdn.example/lib.js", "target": "lib.js"}
FONT_CONFIG = {
    "type": "font",
    "css_url": "https://fonts.example/fake.css",
    "file_prefix": "fake-font",
    "css_file": "fake-font.css",
}

# Two subsets, the minimum that makes "partial" mean something.
FAKE_CSS = """
@font-face { font-family: 'Fake'; src: url(https://fonts.example/a.woff2); unicode-range: U+0000-00FF; }
@font-face { font-family: 'Fake'; src: url(https://fonts.example/b.woff2); unicode-range: U+1F300-1F5FF; }
"""


@pytest.fixture(autouse=True)
def _clean_failures():
    """_HARD_FAILURES is module-global — every test starts and ends empty."""
    js_cache._HARD_FAILURES.clear()
    yield
    js_cache._HARD_FAILURES.clear()


_REAL_VENDOR_DIRS = tuple(Path(path).resolve() for path in js_cache.VENDOR_DIRS.values())


@pytest.fixture(autouse=True)
def _never_touch_the_real_cache(monkeypatch):
    """K-10: no test of this module writes a manifest into the project's real vendor folders, or reaches the network.

    The real ``frontend/static`` and ``mkdocs_src`` folders are the ones ``VENDOR_DIRS`` holds at import. A test that
    points ``VENDOR_DIRS`` at its ``tmp_path`` writes there freely. A violation is recorded and checked once the test
    is over, not raised: ``run_from_args`` catches what its refresh raises, so a raise would not fail the test.
    A test that fakes the network does so after this fixture and replaces its guards.
    """
    violations: list[str] = []
    real_save_manifest = js_cache.save_manifest

    def guarded_save_manifest(vendor_dir, manifest):
        if Path(vendor_dir).resolve() in _REAL_VENDOR_DIRS:
            violations.append(f"wrote the real cache manifest of {vendor_dir}")
            return None
        return real_save_manifest(vendor_dir, manifest)

    def no_real_request(url, *_args, **_kwargs):
        violations.append(f"reached the network: {url}")

    monkeypatch.setattr(js_cache, "save_manifest", guarded_save_manifest)
    monkeypatch.setattr(js_cache, "download_file", no_real_request)
    monkeypatch.setattr(js_cache, "get_remote_headers", no_real_request)
    yield
    assert not violations, f"a test of the js cache left the sandbox: {violations}"


@pytest.fixture
def no_network(monkeypatch):
    """Every download fails; every HEAD probe finds nothing."""
    monkeypatch.setattr(js_cache, "download_file", lambda *a, **kw: None)
    monkeypatch.setattr(js_cache, "get_remote_headers", lambda *a, **kw: None)


class TestJsResource:
    def test_download_failure_without_cache_is_recorded_as_hard_failure(self, tmp_path, no_network):
        updated = js_cache.update_library(tmp_path, {}, "mylib", JS_CONFIG)

        assert updated is False
        assert len(js_cache._HARD_FAILURES) == 1
        assert "mylib" in js_cache._HARD_FAILURES[0]

    def test_download_failure_with_cached_copy_is_soft(self, tmp_path, no_network):
        # A usable cached copy: the file exists and the manifest names a hash.
        lib_dir = tmp_path / "mylib"
        lib_dir.mkdir(parents=True)
        (lib_dir / "lib.js").write_bytes(b"cached")
        manifest = {"libraries": {"mylib": {"current_hash": "abc123", "versions": []}}}

        updated = js_cache.update_library(tmp_path, manifest, "mylib", JS_CONFIG)

        assert updated is False
        assert js_cache._HARD_FAILURES == []


class TestFontResource:
    def test_css_failure_without_cache_is_a_hard_failure(self, tmp_path, no_network):
        updated = js_cache.update_library(tmp_path, {}, "fake-font", FONT_CONFIG)

        assert updated is False
        assert len(js_cache._HARD_FAILURES) == 1
        assert "fake-font" in js_cache._HARD_FAILURES[0]

    def test_css_failure_with_cached_copy_is_soft(self, tmp_path, no_network):
        (tmp_path / "fake-font.css").write_text("/* cached */")

        updated = js_cache.update_library(tmp_path, {}, "fake-font", FONT_CONFIG)

        assert updated is False
        assert js_cache._HARD_FAILURES == []

    def test_partial_subsets_are_a_hard_failure_and_no_partial_css_is_written(self, tmp_path, monkeypatch):
        # The CSS downloads fine; exactly one of the two woff2 subsets does not.
        # A partial font renders SOME glyph ranges as fallback letters — the
        # same silent degradation as a missing font, hence loud.
        def fake_download(url, *a, **kw):
            if url == FONT_CONFIG["css_url"]:
                return FAKE_CSS.encode()
            if url.endswith("a.woff2"):
                return b"woff2-a"
            return None  # b.woff2 fails

        monkeypatch.setattr(js_cache, "download_file", fake_download)

        updated = js_cache.update_library(tmp_path, {}, "fake-font", FONT_CONFIG)

        assert updated is False
        assert len(js_cache._HARD_FAILURES) == 1
        assert "1/2" in js_cache._HARD_FAILURES[0]
        # The previous cached version (if any) stays authoritative: no partial CSS.
        assert not (tmp_path / "fake-font.css").exists()


class TestExitCode:
    def test_run_from_args_returns_1_when_any_hard_failure_was_collected(self, monkeypatch):
        def fake_update_all(force=False, only=None):
            js_cache._hard_fail("mylib", "download failed, no cached version")

        monkeypatch.setattr(js_cache, "update_all_libraries", fake_update_all)

        assert js_cache.run_from_args(SimpleNamespace(force=False)) == 1

    def test_run_from_args_returns_0_when_everything_is_cached_or_downloaded(self, monkeypatch):
        monkeypatch.setattr(js_cache, "update_all_libraries", lambda force=False, only=None: 0)

        assert js_cache.run_from_args(SimpleNamespace(force=False)) == 0


class TestConsumerScopedFailure:
    """Which build a missing resource actually breaks.

    I1 made every resource fatal to every build. That was right about silence
    and wrong about scope: MathJax lands in ``mkdocs_src/`` and is referenced
    nowhere under ``frontend/``, yet a failure to fetch it aborted the frontend
    build — on a fresh worktree, before any test could run. Meanwhile an older
    worktree with a warm cache went green, so the two lanes differed in *age*,
    not in health.

    Both halves are exercised below, because a gate proven only where it fires
    is not proven: the half that grants permission is the one that matters.
    """

    @pytest.fixture
    def only_docs_asset_missing(self, monkeypatch):
        def fake_update_all(force=False, only=None):
            js_cache._hard_fail("mathjax", "download failed, no cached version")

        monkeypatch.setattr(js_cache, "update_all_libraries", fake_update_all)

    @pytest.fixture
    def only_frontend_asset_missing(self, monkeypatch):
        def fake_update_all(force=False, only=None):
            js_cache._hard_fail("noto-color-emoji", "CSS download failed, no cached version")

        monkeypatch.setattr(js_cache, "update_all_libraries", fake_update_all)

    def test_a_docs_only_asset_no_longer_aborts_the_frontend_build(self, only_docs_asset_missing):
        args = SimpleNamespace(force=False, required_for=["frontend"])
        assert js_cache.run_from_args(args) == 0

    def test_but_it_is_still_reported_rather_than_swallowed(self, only_docs_asset_missing, capsys):
        js_cache.run_from_args(SimpleNamespace(force=False, required_for=["frontend"]))
        out = capsys.readouterr().out
        assert "mathjax" in out
        assert "mkdocs" in out, "the consumer that still needs it must be named"

    def test_a_frontend_asset_still_aborts_the_frontend_build(self, only_frontend_asset_missing):
        # The acceptance control: without this, the fix is a gate turned off
        # rather than a gate corrected.
        args = SimpleNamespace(force=False, required_for=["frontend"])
        assert js_cache.run_from_args(args) == 1

    def test_a_docs_only_asset_still_aborts_the_docs_build(self, only_docs_asset_missing):
        args = SimpleNamespace(force=False, required_for=["mkdocs"])
        assert js_cache.run_from_args(args) == 1

    def test_an_unnarrowed_call_keeps_every_resource_fatal(self, only_docs_asset_missing):
        # Docker ships mkdocs_src/site/ next to the bundle, so it must not narrow.
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=None)) == 1

    def test_attribution_comes_from_vendor_dir_key_not_from_a_name_list(self):
        # A hand-written exemption list rots exactly the way a hand-written
        # directory list does; the mapping must be derived from configuration.
        for name, config in js_cache.LIBRARIES.items():
            js_cache._HARD_FAILURES.clear()
            js_cache._hard_fail(name, "x")
            expected = js_cache.CONSUMERS[config["vendor_dir_key"]]
            assert js_cache._HARD_FAILURES[0].consumer == expected

    @pytest.mark.parametrize("required_for", [["frontend"], ["mkdocs"], None])
    def test_an_unattributed_resource_stays_fatal_for_every_consumer(self, required_for, monkeypatch):
        # Narrowing may only excuse a consumer we positively know does not ship
        # the resource. An unregistered name is not such a case, and letting it
        # fall through would turn "I don't know" into "it doesn't matter".
        # K-10: the refresh is faked, as in the tests above. Left real, it ran the network and rewrote the project's manifests.
        monkeypatch.setattr(js_cache, "update_all_libraries", lambda force=False, only=None: 0)
        js_cache._hard_fail("mystery", "download failed")
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=required_for)) == 1


# ---------------------------------------------------------------------------
# K step 12b (e): the Noto resource keeps only the flags subset
# ---------------------------------------------------------------------------

FLAGS_RANGE = "U+1f1e6-1f1ff"
DIGITS_RANGE = "U+23, U+2a, U+30-39, U+a9"

#: The fake Google subsets: (woff2 url, unicode-range, content). ``decoy`` starts
#: with the flags range but is not it — a subset is kept only when its whole
#: normalised range is listed, never because it overlaps the flags.
SUBSETS = {
    "digits": ("https://fonts.example/digits.woff2", DIGITS_RANGE, b"woff2-digits"),
    "flags": ("https://fonts.example/flags.woff2", FLAGS_RANGE, b"woff2-flags"),
    "decoy": ("https://fonts.example/decoy.woff2", "U+1f1e6-1f1ff, U+1f308", b"woff2-decoy"),
    "misc": ("https://fonts.example/misc.woff2", "U+1f300-1f5ff", b"woff2-misc"),
}
FLAGS_URL = SUBSETS["flags"][0]
KEEP_FLAGS_CONFIG = {**FONT_CONFIG, "keep_unicode_ranges": [FLAGS_RANGE]}
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def google_css(*names: str, flags_range: str | None = None) -> str:
    """A Google Fonts CSS response serving the named subsets, in the order given."""
    blocks = []
    for name in names:
        url, unicode_range, _content = SUBSETS[name]
        if name == "flags" and flags_range:
            unicode_range = flags_range
        blocks.append(f"/* {name} */\n@font-face {{\n  font-family: 'Fake';\n  font-weight: 400;\n  src: url({url}) format('woff2');\n  unicode-range: {unicode_range};\n}}\n")
    return "".join(blocks)


class FakeGoogle:
    """The network boundary: serves the CSS and the subsets, records every download asked for."""

    def __init__(self, css: str, failing: frozenset[str] = frozenset()):
        self.css = css.encode()
        self.failing = failing
        self.calls: list[str] = []

    def __call__(self, url, *args, **kwargs):
        self.calls.append(url)
        if url == FONT_CONFIG["css_url"]:
            return self.css
        for name, (subset_url, _range, content) in SUBSETS.items():
            if url == subset_url:
                return None if name in self.failing else content
        return None

    @property
    def woff2_downloads(self) -> list[str]:
        return [url for url in self.calls if url.endswith(".woff2")]


@pytest.fixture
def google(monkeypatch):
    """Install a fake Google Fonts: ``google(css, failing={...})`` returns the recorder."""

    def install(css: str, failing: frozenset[str] = frozenset()) -> FakeGoogle:
        fake = FakeGoogle(css, frozenset(failing))
        monkeypatch.setattr(js_cache, "download_file", fake)
        return fake

    return install


def _snapshot(root: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in root.iterdir() if path.is_file()}


class _SeededCache:
    """The cache the 11-subset generation left behind, and a way to prove it was not touched."""

    def __init__(self, root: Path, extra: dict[str, bytes] | None = None):
        files = {f"fake-font.{i}.woff2": f"old-subset-{i}".encode() for i in range(11)}
        files["fake-font.css"] = b"/* cached: 11 subsets */\n"
        files.update(extra or {})
        for name, content in files.items():
            (root / name).write_bytes(content)
        self.root = root
        self.files = files
        # Today's manifest shape: a CSS hash and no kept-ranges fingerprint.
        self.manifest = {"libraries": {"fake-font": {"current_hash": "0ld0ld0ld0ld", "versions": []}}}

    def unchanged(self) -> bool:
        return _snapshot(self.root) == self.files


def _woff2_files(root: Path) -> list[str]:
    return sorted(path.name for path in root.glob("fake-font.*.woff2"))


def _normalised(unicode_range: str) -> str:
    return re.sub(r"\s+", "", unicode_range).lower()


class TestKeepOnlyTheFlagsSubset:
    """K step 12b (e): Noto Color Emoji is cached for its flags, and for nothing else.

    The flags come from one global face, ``'LF Flags'`` (``frontend/static/lf-flags.css``), whose
    last source is ``/fonts/noto-color-emoji/noto-color-emoji.0.woff2``. So the cache must hold the
    regional indicators, U+1F1E6-1F1FF, **as subset 0** whatever position Google serves them in
    (D-b3), and nothing else: the other ten subsets are dead weight, and subset 2 — digits, ``#``,
    ``*`` — is the one that must never be served under the Noto family name again.

    The contract: ``keep_unicode_ranges`` on the resource; a subset is kept when its unicode-range,
    lowercased and without spaces, is in that list; no match is fail-loud exactly like "no subsets
    parsed" (hard without a cached copy, soft with one); "already up-to-date" also needs the stored
    kept-ranges fingerprint to equal the configuration, so the first run after the change rewrites
    the cache; a successful write removes the stale ``<prefix>.N.woff2`` files, a failed one
    removes and rewrites nothing.
    """

    def test_the_noto_resource_keeps_exactly_the_flags_range(self):
        assert js_cache.LIBRARIES["noto-color-emoji"].get("keep_unicode_ranges") == [FLAGS_RANGE]

    def test_subset_0_is_the_file_lf_flags_css_points_at(self):
        # Control: static/lf-flags.css reaches the flags through this exact path.
        config = js_cache.LIBRARIES["noto-color-emoji"]
        flags_file = js_cache.VENDOR_DIRS[config["vendor_dir_key"]] / f"{config['file_prefix']}.0.woff2"
        assert flags_file.resolve() == (PROJECT_ROOT / "frontend/static/fonts/noto-color-emoji/noto-color-emoji.0.woff2").resolve()

    @pytest.mark.parametrize(
        "order",
        [("flags", "digits", "misc", "decoy"), ("digits", "flags", "decoy", "misc"), ("digits", "misc", "decoy", "flags")],
        ids=["flags-first", "flags-middle", "flags-last"],
    )
    def test_only_the_flags_subset_is_downloaded_and_it_is_written_as_subset_0(self, tmp_path, google, order):
        fake = google(google_css(*order))

        updated = js_cache.update_library(tmp_path, {}, "fake-font", KEEP_FLAGS_CONFIG)

        assert updated is True
        assert js_cache._HARD_FAILURES == []
        assert fake.woff2_downloads == [FLAGS_URL], "only the flags subset is downloaded"
        assert _woff2_files(tmp_path) == ["fake-font.0.woff2"]
        assert (tmp_path / "fake-font.0.woff2").read_bytes() == b"woff2-flags", "subset 0 is the flags, wherever Google put them"

    def test_the_range_is_matched_after_normalisation(self, tmp_path, google):
        fake = google(google_css("digits", "flags", flags_range="U+1F1E6-1F1FF"))

        assert js_cache.update_library(tmp_path, {}, "fake-font", KEEP_FLAGS_CONFIG) is True
        assert fake.woff2_downloads == [FLAGS_URL]
        assert (tmp_path / "fake-font.0.woff2").read_bytes() == b"woff2-flags"

    def test_the_generated_css_declares_only_the_kept_subset(self, tmp_path, google):
        google(google_css("digits", "flags", "misc"))

        js_cache.update_library(tmp_path, {}, "fake-font", KEEP_FLAGS_CONFIG)

        faces = re.findall(r"@font-face\s*\{([^}]*)\}", (tmp_path / "fake-font.css").read_text())
        assert len(faces) == 1, "the generated CSS declares the kept subset and nothing else"
        sources = re.findall(r"url\(\s*['\"]?([^'\")]+)", faces[0])
        assert [Path(source).name for source in sources] == ["fake-font.0.woff2"]
        assert [_normalised(r) for r in re.findall(r"unicode-range:\s*([^;]+);", faces[0])] == [FLAGS_RANGE.lower()]

    def test_no_matching_subset_without_a_cached_copy_is_a_hard_failure(self, tmp_path, google):
        fake = google(google_css("digits", "decoy", "misc"))

        updated = js_cache.update_library(tmp_path, {}, "fake-font", KEEP_FLAGS_CONFIG)

        assert updated is False
        assert len(js_cache._HARD_FAILURES) == 1
        assert "fake-font" in js_cache._HARD_FAILURES[0]
        assert fake.woff2_downloads == [], "no subset matches: nothing is downloaded"
        assert not (tmp_path / "fake-font.css").exists()
        assert _woff2_files(tmp_path) == []

    def test_no_matching_subset_with_a_cached_copy_is_soft_and_leaves_the_cache_alone(self, tmp_path, google):
        cache = _SeededCache(tmp_path)
        fake = google(google_css("digits", "decoy", "misc"))

        updated = js_cache.update_library(tmp_path, cache.manifest, "fake-font", KEEP_FLAGS_CONFIG)

        assert updated is False
        assert js_cache._HARD_FAILURES == []
        assert fake.woff2_downloads == []
        assert cache.unchanged(), "the cached copy stays authoritative: nothing rewritten, nothing removed"

    def test_same_google_css_without_a_stored_fingerprint_is_not_up_to_date(self, tmp_path, google):
        # The cache the 11-subset generation wrote: same Google CSS, no kept-ranges fingerprint.
        css = google_css("flags", "digits", "misc")
        cache = _SeededCache(tmp_path)
        cache.manifest["libraries"]["fake-font"]["current_hash"] = js_cache.get_file_hash(css.encode())
        fake = google(css)

        updated = js_cache.update_library(tmp_path, cache.manifest, "fake-font", KEEP_FLAGS_CONFIG)

        assert updated is True, "same CSS hash, but the cache predates keep_unicode_ranges: the first run must rewrite it"
        assert fake.woff2_downloads == [FLAGS_URL]

    def test_same_google_css_with_a_different_kept_set_is_not_up_to_date(self, tmp_path, google):
        fake = google(google_css("flags", "digits"))
        manifest: dict = {}
        assert js_cache.update_library(tmp_path, manifest, "fake-font", {**FONT_CONFIG, "keep_unicode_ranges": [DIGITS_RANGE]}) is True
        js_cache.save_manifest(tmp_path, manifest)
        fake.calls.clear()

        updated = js_cache.update_library(tmp_path, js_cache.load_manifest(tmp_path), "fake-font", KEEP_FLAGS_CONFIG)

        assert updated is True, "same CSS hash, but the kept ranges changed: not up-to-date"
        assert fake.woff2_downloads == [FLAGS_URL]
        assert _woff2_files(tmp_path) == ["fake-font.0.woff2"]
        assert (tmp_path / "fake-font.0.woff2").read_bytes() == b"woff2-flags"

    def test_same_google_css_and_same_kept_set_is_up_to_date(self, tmp_path, google):
        # Control: the fingerprint survives the manifest's JSON round-trip, so a second run is a no-op.
        fake = google(google_css("digits", "flags"))
        manifest: dict = {}
        assert js_cache.update_library(tmp_path, manifest, "fake-font", KEEP_FLAGS_CONFIG) is True
        js_cache.save_manifest(tmp_path, manifest)
        fake.calls.clear()

        updated = js_cache.update_library(tmp_path, js_cache.load_manifest(tmp_path), "fake-font", KEEP_FLAGS_CONFIG)

        assert updated is False
        assert fake.woff2_downloads == []

    def test_stale_subsets_are_removed_after_a_successful_write(self, tmp_path, google):
        cache = _SeededCache(tmp_path, extra={"other-font.1.woff2": b"not ours", "notes.txt": b"not a subset"})
        google(google_css("digits", "misc", "flags"))

        updated = js_cache.update_library(tmp_path, cache.manifest, "fake-font", KEEP_FLAGS_CONFIG)

        assert updated is True
        assert _woff2_files(tmp_path) == ["fake-font.0.woff2"], "fake-font.1..10.woff2 are stale once only the flags are kept"
        assert (tmp_path / "fake-font.0.woff2").read_bytes() == b"woff2-flags"
        # The sweep is scoped to this resource's own subsets.
        assert (tmp_path / "other-font.1.woff2").read_bytes() == b"not ours"
        assert (tmp_path / "notes.txt").read_bytes() == b"not a subset"

    def test_a_failed_flags_download_removes_and_rewrites_nothing(self, tmp_path, google):
        cache = _SeededCache(tmp_path)
        google(google_css("digits", "flags", "misc"), failing={"flags"})

        updated = js_cache.update_library(tmp_path, cache.manifest, "fake-font", KEEP_FLAGS_CONFIG)

        assert updated is False
        assert len(js_cache._HARD_FAILURES) == 1, "I1: a subset that fails to download is loud"
        assert cache.unchanged(), "the previous cache stays exactly as it was: every stale file kept, none rewritten"

    def test_a_font_without_keep_unicode_ranges_keeps_every_subset(self, tmp_path, google):
        # Control, pinned by test_partial_subsets_are_a_hard_failure_and_no_partial_css_is_written:
        # the filter applies only where a resource declares it.
        google(google_css("flags", "digits"))

        assert js_cache.update_library(tmp_path, {}, "fake-font", FONT_CONFIG) is True
        assert _woff2_files(tmp_path) == ["fake-font.0.woff2", "fake-font.1.woff2"]


# ---------------------------------------------------------------------------
# R2, M-19 follow-up: a js library's companions — MathJax's CHTML fonts
# ---------------------------------------------------------------------------

#: A js library whose script loads its fonts from ``fonts/woff/`` beside itself.
COMPANION_CONFIG = {
    "type": "js",
    "url": "https://cdn.example/pkg/es5/lib.js",
    "target": "lib.js",
    "companions": {"pattern": r"F_[A-Za-z0-9-]+\.woff", "dir": "fonts/woff"},
}
#: Where the CDN serves them: the directory of the library's URL, then ``companions.dir``.
COMPANION_BASE = "https://cdn.example/pkg/es5/fonts/woff/"
#: The folder of the library's URL itself: where the companions live when ``dir`` is empty or ``"."``.
SCRIPT_FOLDER_URL = "https://cdn.example/pkg/es5/"
#: The same address for the real MathJax: what its bundle calls ``[mathjax]/output/chtml/fonts/woff-v2``.
MATHJAX_FONTS_BASE = "https://cdn.jsdelivr.net/npm/mathjax@3/es5/output/chtml/fonts/woff-v2/"
#: The ETag the fake CDN serves the script with, and the one a seeded manifest remembers.
SCRIPT_ETAG = '"v1"'
#: The hash of no script: a companions record made for it is a record made for another script.
OLD_HASH = "0ld0ld0ld0ld"
#: What a CDN may answer with a 200 instead of a font.
ERROR_PAGE = b"<!DOCTYPE html><html><head><title>404 Not Found</title></head></html>"


def script_naming(*files: str, version: str = "v1") -> bytes:
    """A script loading ``files`` from beside itself, in the words of MathJax's bundle; ``version`` tells two apart."""
    faces = "".join(f'src:url("%%URL%%/{name}") format("woff");' for name in files)
    return f"/* {version} */ {faces}\n".encode()


def woff(label: str) -> bytes:
    """A font file: the WOFF signature, then a label telling files and versions apart."""
    return b"wOFF" + label.encode()


class FakeCdn:
    """The network boundary of one js library: its script, the script's ETag, the files served beside it.

    ``files`` maps a file name to what a GET at ``base + name`` answers (``None``: the request
    fails); any other URL fails too. Every GET is recorded.
    """

    def __init__(self, url: str, base: str, script: bytes | None, files: dict[str, bytes | None]):
        self.url = url
        self.base = base
        self.script = script
        self.files = files
        self.etag = SCRIPT_ETAG
        self.calls: list[str] = []

    def download_file(self, url, *args, **kwargs):
        self.calls.append(url)
        if url == self.url:
            return self.script
        return self.files.get(url.removeprefix(self.base)) if url.startswith(self.base) else None

    def get_remote_headers(self, url, *args, **kwargs):
        return {"ETag": self.etag} if url == self.url else None

    def publish(self, script: bytes, etag: str) -> None:
        """A new version of the script, under a new ETag."""
        self.script, self.etag = script, etag

    @property
    def companion_downloads(self) -> list[str]:
        """Every GET but the script's."""
        return [url for url in self.calls if url != self.url]


@pytest.fixture
def cdn(monkeypatch):
    """Install a fake CDN for one js library: ``cdn(script, {name: content})`` returns the recorder."""

    def install(script: bytes | None, files: dict[str, bytes | None], *, url: str = COMPANION_CONFIG["url"], base: str = COMPANION_BASE) -> FakeCdn:
        fake = FakeCdn(url, base, script, dict(files))
        monkeypatch.setattr(js_cache, "download_file", fake.download_file)
        monkeypatch.setattr(js_cache, "get_remote_headers", fake.get_remote_headers)
        return fake

    return install


def _record_of(files: dict[str, bytes]) -> dict:
    """``files`` as the companions record lists them."""
    return {name: {"hash": js_cache.get_file_hash(content), "size": len(content)} for name, content in files.items()}


def _companions_in(directory: str) -> dict:
    """``COMPANION_CONFIG`` with its companions in ``directory``, relative to the script's folder."""
    return {**COMPANION_CONFIG, "companions": {**COMPANION_CONFIG["companions"], "dir": directory}}


def _vendored(root: Path, script: bytes, fonts: dict[str, bytes] | None = None, *, name: str = "mylib", record_for: str | None = None, config: dict = COMPANION_CONFIG) -> dict:
    """Lay ``config`` out under ``root`` as an earlier run left it, and return its manifest.

    The script is cached and the manifest holds its hash and ``SCRIPT_ETAG``, so the fake CDN finds
    it up to date. ``fonts`` are already beside it; ``record_for`` is the script hash the companions
    record was made for (``None``: no record).
    """
    lib_dir = root / name
    lib_dir.mkdir(parents=True)
    (lib_dir / config["target"]).write_bytes(script)
    for file_name, content in (fonts or {}).items():
        path = lib_dir / config["companions"]["dir"] / file_name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    lib = {"current_hash": js_cache.get_file_hash(script), "etag": SCRIPT_ETAG, "size": len(script), "versions": []}
    if record_for is not None:
        lib["companions"] = {"dir": config["companions"]["dir"], "for_hash": record_for, "files": _record_of(fonts or {})}
    return {"libraries": {name: lib}}


def _installed(root: Path, fake: FakeCdn) -> dict:
    """A first install of ``COMPANION_CONFIG`` from ``fake``; return the manifest as the next run loads it."""
    manifest: dict = {}
    assert js_cache.update_library(root, manifest, "mylib", COMPANION_CONFIG) is True
    assert js_cache._HARD_FAILURES == []
    js_cache.save_manifest(root, manifest)
    fake.calls.clear()
    return js_cache.load_manifest(root)


def _companions_on_disk(root: Path, name: str = "mylib") -> dict[str, bytes]:
    """The companions directory of ``name`` under ``root``, as {file name: bytes} (empty when absent)."""
    directory = root / name / COMPANION_CONFIG["companions"]["dir"]
    return _snapshot(directory) if directory.exists() else {}


def _urls(*names: str, base: str = COMPANION_BASE) -> list[str]:
    return sorted(base + name for name in names)


class TestCompanions:
    """R2, M-19 follow-up: the files a js library loads from beside itself (contract: module docstring).

    MathJax vendored alone drew every formula in fallback fonts: its CHTML output fetches them from
    beside the script. Fetching them along with the script is not enough either — the script's path
    returns on an ETag match before anything else runs, so an install whose script is already
    current, which is every install but the first, would never get them. That regression is
    ``test_an_up_to_date_script_still_brings_its_missing_companions``.

    ``FakeCdn`` answers only at the address the library's URL implies: a wrongly derived URL is a
    failed download here, never a lucky one.
    """

    def test_the_names_come_from_the_cached_script_and_the_address_from_the_library_url(self, tmp_path, cdn):
        script = script_naming("F_A.woff", "F_B.woff", "F_B.woff")
        fonts = {"F_A.woff": woff("A"), "F_B.woff": woff("B")}
        fake = cdn(script, fonts)
        manifest: dict = {}

        updated = js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert updated is True
        assert js_cache._HARD_FAILURES == []
        assert sorted(fake.companion_downloads) == ["https://cdn.example/pkg/es5/fonts/woff/F_A.woff", "https://cdn.example/pkg/es5/fonts/woff/F_B.woff"], "one GET per file the script names (F_B.woff twice), beside the library's URL"
        assert _snapshot(tmp_path / "mylib" / "fonts" / "woff") == fonts
        lib = manifest["libraries"]["mylib"]
        assert lib["current_hash"] == js_cache.get_file_hash(script), "control: the hash of the script this run cached"
        assert lib["companions"] == {"dir": "fonts/woff", "for_hash": lib["current_hash"], "files": _record_of(fonts)}

    def test_an_up_to_date_script_still_brings_its_missing_companions(self, tmp_path, cdn):
        # An install from before companions: the script cached and current, nothing beside it.
        script = script_naming("F_A.woff", "F_B.woff")
        manifest = _vendored(tmp_path, script)
        fonts = {"F_A.woff": woff("A"), "F_B.woff": woff("B")}
        fake = cdn(script, fonts)

        updated = js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert COMPANION_CONFIG["url"] not in fake.calls, "control: the ETag matched, the script was not downloaded"
        assert sorted(fake.companion_downloads) == _urls(*fonts)
        assert _companions_on_disk(tmp_path) == fonts
        assert updated is True, "the fonts were written: the library was updated"
        assert js_cache._HARD_FAILURES == []
        assert manifest["libraries"]["mylib"]["companions"]["for_hash"] == js_cache.get_file_hash(script)

    def test_once_every_companion_is_current_a_run_downloads_nothing(self, tmp_path, cdn):
        fonts = {"F_A.woff": woff("A"), "F_B.woff": woff("B")}
        fake = cdn(script_naming(*fonts), fonts)
        manifest = _installed(tmp_path, fake)
        record = manifest["libraries"]["mylib"]["companions"]

        updated = js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert updated is False
        assert fake.calls == [], "the script is current (ETag) and so is every companion (for_hash): not one GET"
        assert js_cache._HARD_FAILURES == []
        assert _companions_on_disk(tmp_path) == fonts
        assert manifest["libraries"]["mylib"]["companions"] == record

    @pytest.mark.parametrize("trigger", ["new-script-version", "record-for-another-script", "force"])
    def test_every_companion_is_downloaded_again_when(self, tmp_path, cdn, trigger):
        names = ("F_A.woff", "F_B.woff")
        fake = cdn(script_naming(*names), {"F_A.woff": woff("A"), "F_B.woff": woff("B")})
        manifest = _installed(tmp_path, fake)  # without a trigger, the next run downloads nothing (test above)
        fake.files = {"F_A.woff": woff("A2"), "F_B.woff": woff("B2")}
        if trigger == "new-script-version":
            fake.publish(script_naming(*names, version="v2"), '"v2"')
        elif trigger == "record-for-another-script":
            manifest["libraries"]["mylib"]["companions"]["for_hash"] = OLD_HASH

        updated = js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG, force=trigger == "force")

        assert updated is True
        assert sorted(fake.companion_downloads) == _urls(*names), "every file, once each"
        assert _companions_on_disk(tmp_path) == {"F_A.woff": woff("A2"), "F_B.woff": woff("B2")}
        lib = manifest["libraries"]["mylib"]
        assert lib["current_hash"] == js_cache.get_file_hash(fake.script)
        assert lib["companions"]["for_hash"] == lib["current_hash"]

    def test_files_on_disk_without_a_record_are_downloaded_once_and_then_recorded(self, tmp_path, cdn):
        # The script and its hash are known and the fonts are on disk, but nothing says which script they were fetched for.
        script = script_naming("F_A.woff", "F_B.woff")
        manifest = _vendored(tmp_path, script, {"F_A.woff": woff("A-unknown"), "F_B.woff": woff("B-unknown")})
        fonts = {"F_A.woff": woff("A"), "F_B.woff": woff("B")}
        fake = cdn(script, fonts)

        assert js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG) is True

        assert COMPANION_CONFIG["url"] not in fake.calls, "control: the script is up to date"
        assert sorted(fake.companion_downloads) == _urls(*fonts), "every file, once each"
        assert _companions_on_disk(tmp_path) == fonts
        assert manifest["libraries"]["mylib"]["companions"] == {"dir": "fonts/woff", "for_hash": js_cache.get_file_hash(script), "files": _record_of(fonts)}

        fake.calls.clear()
        assert js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG) is False
        assert fake.calls == [], "recorded: the next run downloads nothing"

    def test_a_refresh_that_brings_the_same_bytes_writes_nothing_and_still_moves_the_record(self, tmp_path, cdn):
        fonts = {"F_A.woff": woff("A"), "F_B.woff": woff("B")}
        fake = cdn(script_naming(*fonts), fonts)
        manifest = _installed(tmp_path, fake)
        manifest["libraries"]["mylib"]["companions"]["for_hash"] = OLD_HASH

        updated = js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert sorted(fake.companion_downloads) == _urls(*fonts), "control: the record was for another script, so every file was fetched"
        assert updated is False, "the same bytes: nothing written, nothing to report"
        lib = manifest["libraries"]["mylib"]
        assert lib["companions"]["for_hash"] == lib["current_hash"], "...and the record is current again, so the next run fetches nothing"

    @pytest.mark.parametrize("name, consumer", [("mathjax", "mkdocs"), ("mylib", None)], ids=["mathjax-is-mkdocs", "unknown-is-unattributed"])
    def test_a_file_with_neither_a_download_nor_a_cached_copy_is_one_hard_failure(self, tmp_path, cdn, name, consumer):
        script = script_naming("F_A.woff", "F_B.woff")
        manifest = _vendored(tmp_path, script, {"F_OLD.woff": woff("old")}, name=name)  # F_OLD.woff: named by no script
        cdn(script, {"F_A.woff": woff("A"), "F_B.woff": None})

        updated = js_cache.update_library(tmp_path, manifest, name, COMPANION_CONFIG)

        assert len(js_cache._HARD_FAILURES) == 1, "one failure for the library, not one per file"
        failure = js_cache._HARD_FAILURES[0]
        assert name in failure
        assert "F_B.woff" in failure
        assert "F_A.woff" not in failure, "only the missing file is named"
        assert failure.consumer == consumer
        assert updated is True, "F_A.woff was written all the same"
        assert _companions_on_disk(tmp_path, name) == {"F_A.woff": woff("A"), "F_OLD.woff": woff("old")}, "nothing is removed"
        assert "companions" not in manifest["libraries"][name], "no record: the next run tries again"

    def test_a_file_that_fails_with_a_cached_copy_is_kept_and_retried_on_the_next_run(self, tmp_path, cdn):
        fonts = {"F_A.woff": woff("A"), "F_B.woff": woff("B")}
        fake = cdn(script_naming(*fonts), fonts)
        manifest = _installed(tmp_path, fake)
        record_v1 = {"dir": "fonts/woff", "for_hash": js_cache.get_file_hash(fake.script), "files": _record_of(fonts)}
        # A new script version makes every companion due again, and F_B.woff cannot be downloaded.
        fake.publish(script_naming(*fonts, version="v2"), '"v2"')
        fake.files = {"F_A.woff": woff("A2"), "F_B.woff": None}

        js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert COMPANION_BASE + "F_B.woff" in fake.companion_downloads, "control: F_B.woff was due and was asked for"
        assert js_cache._HARD_FAILURES == [], "a cached copy makes the failure soft"
        assert _companions_on_disk(tmp_path) == {"F_A.woff": woff("A2"), "F_B.woff": woff("B")}, "the cached bytes are untouched, the other file is refreshed"
        assert manifest["libraries"]["mylib"]["companions"] == record_v1, "the record still names the old script..."

        fake.files["F_B.woff"] = woff("B2")
        fake.calls.clear()
        js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert COMPANION_BASE + "F_B.woff" in fake.companion_downloads, "...so the next run tries again"
        assert _companions_on_disk(tmp_path)["F_B.woff"] == woff("B2")
        lib = manifest["libraries"]["mylib"]
        assert lib["companions"]["for_hash"] == lib["current_hash"] == js_cache.get_file_hash(fake.script)

    def test_after_a_lost_manifest_cached_companions_are_retried_softly_and_left_unrecorded(self, tmp_path, cdn):
        # Every file is on disk, the manifest is gone and the script cannot be downloaded: no known hash to tie them to.
        script = script_naming("F_A.woff", "F_B.woff")
        fonts = {"F_A.woff": woff("A"), "F_B.woff": woff("B")}
        _vendored(tmp_path, script, fonts)
        manifest = js_cache.load_manifest(tmp_path)
        fake = cdn(None, {"F_A.woff": None, "F_B.woff": None})

        updated = js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert COMPANION_CONFIG["url"] in fake.calls, "control: the script was asked for and failed..."
        assert "current_hash" not in manifest["libraries"].get("mylib", {}), "...so no script hash is known"
        assert sorted(fake.companion_downloads) == _urls(*fonts), "no record: every file is due"
        assert js_cache._HARD_FAILURES == [], "every file is cached: a failed download loses nothing"
        assert _companions_on_disk(tmp_path) == fonts
        assert "companions" not in manifest["libraries"].get("mylib", {}), "no record for files no known script was checked against"
        assert updated is False

        # Once the CDN answers again, the script comes back with its hash, and the companions get their record.
        fake.script = script
        fake.files = dict(fonts)
        fake.calls.clear()
        js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert sorted(fake.companion_downloads) == _urls(*fonts)
        assert manifest["libraries"]["mylib"]["companions"]["for_hash"] == js_cache.get_file_hash(script)

    def test_a_200_that_is_not_a_font_is_refused_like_a_failed_download(self, tmp_path, cdn):
        # F_A.woff is cached and F_B.woff is not; the CDN answers both with an error page and a 200.
        script = script_naming("F_A.woff", "F_B.woff")
        manifest = _vendored(tmp_path, script, {"F_A.woff": woff("A")}, record_for=OLD_HASH)
        fake = cdn(script, {"F_A.woff": ERROR_PAGE, "F_B.woff": ERROR_PAGE})

        updated = js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert sorted(fake.companion_downloads) == _urls("F_A.woff", "F_B.woff"), "control: both were due and both were answered"
        assert updated is False, "nothing was written"
        assert _companions_on_disk(tmp_path) == {"F_A.woff": woff("A")}, "no error page cached as a font, no cached font overwritten by one"
        assert len(js_cache._HARD_FAILURES) == 1
        failure = js_cache._HARD_FAILURES[0]
        assert "F_B.woff" in failure, "refused without a cached copy: missing"
        assert "F_A.woff" not in failure, "refused with a cached copy: kept"
        assert manifest["libraries"]["mylib"]["companions"]["for_hash"] == OLD_HASH

    @pytest.mark.parametrize(
        "file_name, content, usable",
        [
            ("F.woff", b"wOFF\x00\x01\x00\x00", True),
            ("F.woff2", b"wOF2\x00\x01\x00\x00", True),
            ("F.woff2", b"wOFF\x00\x01\x00\x00", False),
            ("F.woff", ERROR_PAGE, False),
            ("F.woff", b"", False),
            ("F.woff", None, False),
            ("F.js", b"console.log(1)", True),
            ("F.js", b"", False),
        ],
        ids=["woff", "woff2", "woff-bytes-named-woff2", "error-page", "empty-200", "failed", "no-known-signature", "no-known-signature-empty"],
    )
    def test_a_download_is_usable_when_it_has_content_and_its_font_signature(self, file_name, content, usable):
        assert js_cache._usable(file_name, content) is usable

    def test_a_script_that_names_no_companion_is_a_hard_failure_and_removes_nothing(self, tmp_path, cdn):
        # A version that no longer spells its fonts' names out the way the pattern expects.
        script = b'/* v2 */ src:url("%%URL%%/" + face + ".woff");\n'
        manifest = _vendored(tmp_path, script, {"F_A.woff": woff("A")}, record_for=OLD_HASH)
        fake = cdn(script, {"F_A.woff": woff("A2")})

        updated = js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert updated is False
        assert len(js_cache._HARD_FAILURES) == 1
        failure = js_cache._HARD_FAILURES[0]
        assert "mylib" in failure
        assert COMPANION_CONFIG["companions"]["pattern"] in failure, "the pattern that matched nothing is named"
        assert fake.companion_downloads == []
        assert _companions_on_disk(tmp_path) == {"F_A.woff": woff("A")}, "naming nothing does not make every cached file stale"

    def test_a_file_the_script_no_longer_names_is_removed_after_a_complete_run(self, tmp_path, cdn):
        fake = cdn(script_naming("F_A.woff", "F_B.woff"), {"F_A.woff": woff("A"), "F_B.woff": woff("B")})
        manifest = _installed(tmp_path, fake)
        fake.publish(script_naming("F_A.woff", "F_C.woff", version="v2"), '"v2"')  # v2 names F_C.woff instead of F_B.woff
        fake.files = {"F_A.woff": woff("A"), "F_C.woff": woff("C")}

        js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert js_cache._HARD_FAILURES == []
        current = {"F_A.woff": woff("A"), "F_C.woff": woff("C")}
        assert _companions_on_disk(tmp_path) == current, "F_B.woff is no longer named: removed"
        assert manifest["libraries"]["mylib"]["companions"]["files"] == _record_of(current)

    def test_a_file_the_script_no_longer_names_is_kept_while_a_named_one_is_missing(self, tmp_path, cdn):
        fake = cdn(script_naming("F_A.woff", "F_B.woff"), {"F_A.woff": woff("A"), "F_B.woff": woff("B")})
        manifest = _installed(tmp_path, fake)
        record_v1 = manifest["libraries"]["mylib"]["companions"]
        fake.publish(script_naming("F_A.woff", "F_C.woff", version="v2"), '"v2"')
        fake.files = {"F_A.woff": woff("A"), "F_C.woff": None}

        js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert len(js_cache._HARD_FAILURES) == 1
        assert "F_C.woff" in js_cache._HARD_FAILURES[0]
        assert _companions_on_disk(tmp_path) == {"F_A.woff": woff("A"), "F_B.woff": woff("B")}, "nothing is removed while a named file is missing"
        assert manifest["libraries"]["mylib"]["companions"] == record_v1, "and the record still names the old script"

    def test_a_stray_file_beside_current_companions_is_removed_and_reported(self, tmp_path, cdn):
        fonts = {"F_A.woff": woff("A"), "F_B.woff": woff("B")}
        fake = cdn(script_naming(*fonts), fonts)
        manifest = _installed(tmp_path, fake)
        (tmp_path / "mylib" / "fonts" / "woff" / "F_OLD.woff").write_bytes(woff("old"))

        updated = js_cache.update_library(tmp_path, manifest, "mylib", COMPANION_CONFIG)

        assert fake.calls == [], "control: nothing was due, so the removal is all this run did"
        assert updated is True, "a removal is an update"
        assert _companions_on_disk(tmp_path) == fonts

    @pytest.mark.parametrize("directory", ["", "."], ids=["empty-dir", "dot-dir"])
    def test_an_empty_or_dot_dir_is_the_script_s_own_folder(self, tmp_path, cdn, directory):
        script = script_naming("F_A.woff")
        fake = cdn(script, {"F_A.woff": woff("A")}, base=SCRIPT_FOLDER_URL)

        assert js_cache.update_library(tmp_path, {}, "mylib", _companions_in(directory)) is True

        assert js_cache._HARD_FAILURES == []
        assert fake.companion_downloads == ["https://cdn.example/pkg/es5/F_A.woff"], "from the script's folder, never from the host's root"
        assert _snapshot(tmp_path / "mylib") == {"lib.js": script, "F_A.woff": woff("A")}, "written beside the cached script"

    def test_companions_in_the_script_s_own_folder_sweep_only_what_the_pattern_names(self, tmp_path, cdn):
        config = _companions_in(".")
        script = script_naming("F_A.woff")
        manifest = _vendored(tmp_path, script, {"F_OLD.woff": woff("old")}, config=config)  # F_OLD.woff: a companion no longer named
        (tmp_path / "mylib" / "notes.txt").write_bytes(b"not a companion")
        cdn(script, {"F_A.woff": woff("A")}, base=SCRIPT_FOLDER_URL)

        assert js_cache.update_library(tmp_path, manifest, "mylib", config) is True

        assert js_cache._HARD_FAILURES == []
        assert _snapshot(tmp_path / "mylib") == {"lib.js": script, "F_A.woff": woff("A"), "notes.txt": b"not a companion"}, "F_OLD.woff is swept; the script and notes.txt match no pattern and stay"

    def test_without_a_cached_script_only_the_script_failure_is_recorded(self, tmp_path, cdn):
        fake = cdn(None, {"F_A.woff": woff("A"), "F_B.woff": woff("B")})  # the script fails to download, none is cached

        updated = js_cache.update_library(tmp_path, {}, "mylib", COMPANION_CONFIG)

        assert updated is False
        assert fake.companion_downloads == [], "no script, no names: nothing else is asked for"
        assert len(js_cache._HARD_FAILURES) == 1, "the script's failure, once: its companions do not report it again"
        assert "companion" not in js_cache._HARD_FAILURES[0]

    def test_a_js_library_without_companions_downloads_its_script_and_nothing_else(self, tmp_path, cdn):
        # The script even names a font: without ``companions`` in the config, nothing is read from it.
        fake = cdn(script_naming("F_A.woff"), {"F_A.woff": woff("A")}, url=JS_CONFIG["url"])
        manifest: dict = {}

        assert js_cache.update_library(tmp_path, manifest, "mylib", JS_CONFIG) is True
        assert fake.calls == [JS_CONFIG["url"]], "one GET: the script"
        assert sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*")) == ["mylib", "mylib/lib.js"]
        assert "companions" not in manifest["libraries"]["mylib"]

        fake.calls.clear()
        assert js_cache.update_library(tmp_path, manifest, "mylib", JS_CONFIG) is False, "and an up-to-date script is still a no-op"
        assert fake.calls == []

    def test_mathjax_fetches_its_fonts_from_beside_its_cdn_script_into_the_same_place_beside_its_copy(self, tmp_path, cdn):
        config = js_cache.LIBRARIES["mathjax"]
        fonts = {name: woff(name) for name in ("MathJax_Zero.woff", "MathJax_Main-Regular.woff", "MathJax_Math-BoldItalic.woff", "MathJax_Size1-Regular.woff")}
        fake = cdn(script_naming(*fonts, "MathJax_Zero.woff"), fonts, url=config["url"], base=MATHJAX_FONTS_BASE)

        assert js_cache.update_library(tmp_path, {}, "mathjax", config) is True

        assert js_cache._HARD_FAILURES == []
        assert sorted(fake.companion_downloads) == _urls(*fonts, base=MATHJAX_FONTS_BASE)
        # MathJax reads them from [mathjax]/output/chtml/fonts/woff-v2, [mathjax] being the script's own directory:
        # the copy must mirror the CDN relative to the script, so that offline it finds what it finds online.
        cdn_dir = config["url"].rsplit("/", 1)[0] + "/"
        local_dir = (tmp_path / "mathjax" / config["target"]).parent
        for url in fake.companion_downloads:
            assert url.startswith(cdn_dir)
            assert (local_dir / url.removeprefix(cdn_dir)).read_bytes() == fonts[url.rsplit("/", 1)[1]]

    def test_a_missing_mathjax_font_is_a_failure_of_the_docs_build(self, tmp_path, cdn):
        config = js_cache.LIBRARIES["mathjax"]
        cdn(script_naming("MathJax_Zero.woff", "MathJax_Main-Regular.woff"), {"MathJax_Zero.woff": woff("zero")}, url=config["url"], base=MATHJAX_FONTS_BASE)

        js_cache.update_library(tmp_path, {}, "mathjax", config)

        assert len(js_cache._HARD_FAILURES) == 1
        failure = js_cache._HARD_FAILURES[0]
        assert "MathJax_Main-Regular.woff" in failure
        assert failure.consumer == "mkdocs", "from vendor_dir_key: the docs ship MathJax, the frontend does not"


# ---------------------------------------------------------------------------
# H6-3 (M-22): the documentation serves Mermaid itself, pinned with its hash
# ---------------------------------------------------------------------------
#
# ``mermaid.mjs`` used to import Mermaid (``@11``, unpinned) and the ELK layout from jsDelivr: offline the
# diagrams stayed code, online every page called a third party. Now ``mermaid.min.js`` is vendored like
# MathJax, from an EXACT version, and the downloader refuses a body whose SHA-256 is not the pinned one. The ELK
# layout came back (E9C) under the same rule: ``mermaid-layout-elk`` is vendored from an exact version, read from
# the npm tarball and refused unless its SRI hash is the pinned one; ``mermaid-early.js`` imports it from the site.
# A library entry without ``sha256`` (MathJax is ``@3``, unpinned) behaves as before.
#
# The page gets it from the template, not from ``extra_javascript``: Material's bundle draws the diagrams as soon
# as it runs and, if ``window.mermaid`` is not defined yet, fetches its own copy from unpkg. So
# ``overrides/main.html`` (block ``extrahead``, which runs before the bundle) writes the site's copy and then
# ``mermaid-early.js``, only on a page that has a diagram.

MERMAID_URL = "https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js"
MERMAID_SHA256 = "581ed7d74bd9048d0e3a91363927d72ef22942d7722546b27f7cc29e35390eb8"
MERMAID_BODY = b"/* fake mermaid.min.js, not the real library */ globalThis.mermaid = {};"
JAVASCRIPTS_DIR = Path(__file__).resolve().parents[3] / "mkdocs_src" / "docs" / "javascripts"


def _fake_download(monkeypatch, body: bytes | None) -> list[str]:
    """Every GET answers ``body`` (None: fails); every HEAD finds nothing. Returns the recorded GETs."""
    calls: list[str] = []

    def download(url, *args, **kwargs):
        calls.append(url)
        return body

    monkeypatch.setattr(js_cache, "download_file", download)
    monkeypatch.setattr(js_cache, "get_remote_headers", lambda *a, **kw: None)
    return calls


class TestMermaidEntry:
    def test_the_entry_is_an_exact_version_vendored_beside_mathjax(self):
        config = js_cache.LIBRARIES["mermaid"]
        assert config["type"] == "js"
        assert config["vendor_dir_key"] == "mkdocs"
        assert config["url"] == MERMAID_URL, "an exact version: no @11, no latest"
        assert config["target"] == "mermaid.min.js"
        assert not config.get("companions"), "the UMD bundle loads nothing from beside itself"

    def test_the_entry_pins_the_hash_jsdelivr_publishes(self):
        assert js_cache.LIBRARIES["mermaid"].get("sha256") == MERMAID_SHA256

    def test_mathjax_stays_unpinned(self):
        # @3 moves with the CDN: a hash would turn every patch release into a build failure.
        assert "sha256" not in js_cache.LIBRARIES["mathjax"]

    def test_a_failure_of_mermaid_belongs_to_the_docs_build(self):
        js_cache._hard_fail("mermaid", "x")
        assert js_cache._HARD_FAILURES[0].consumer == "mkdocs"


ELK_VERSION = "0.2.3"
ELK_INTEGRITY = "sha512-m46RVGfvKK1PSMdAFGDz2nksI4jusEkFxvf0lb48bYWmqLQxZpjtpruiw29MbOy9rlWJtuMf9EzG9fAF8CVZbg=="


class TestMermaidElkEntry:
    def test_the_entry_is_an_exact_version_that_takes_the_pinned_mermaid(self):
        config = js_cache.LIBRARIES["mermaid-layout-elk"]
        assert config["type"] == "npm-esm"
        assert config["vendor_dir_key"] == "mkdocs"
        assert re.fullmatch(rf"https://registry\.npmjs\.org/@mermaid-js/layout-elk/-/layout-elk-{re.escape(ELK_VERSION)}\.tgz", config["tarball"]), "an exact version: no range, no latest"
        # The 0.2.x line takes Mermaid ^11.0.2; 1.x takes Mermaid 12, which the site does not serve.
        assert ELK_VERSION.startswith("0.2.") and "11." in MERMAID_URL

    def test_the_entry_pins_the_integrity_npm_publishes(self):
        config = js_cache.LIBRARIES["mermaid-layout-elk"]
        assert config["integrity"] == ELK_INTEGRITY
        assert re.fullmatch(r"sha512-[A-Za-z0-9+/]{86}==", config["integrity"])

    def test_only_the_minified_esm_build_is_served(self):
        include = re.compile(js_cache.LIBRARIES["mermaid-layout-elk"]["include"])
        for wanted in ("mermaid-layout-elk.esm.min.mjs", "chunks/mermaid-layout-elk.esm.min/render-T4E67GNI.mjs"):
            assert include.fullmatch(wanted), wanted
        for refused in ("mermaid-layout-elk.esm.min.mjs.map", "mermaid-layout-elk.core.mjs", "chunks/mermaid-layout-elk.esm/chunk-X.mjs", "chunks/mermaid-layout-elk.esm.min/a.mjs.map", "layouts.d.ts", "../x.mjs"):
            assert not include.fullmatch(refused), refused

    def test_a_failure_of_the_layout_belongs_to_the_docs_build(self):
        js_cache._hard_fail("mermaid-layout-elk", "x")
        assert js_cache._HARD_FAILURES[0].consumer == "mkdocs"


def _tree(root: Path) -> dict[str, bytes]:
    """Every file below ``root`` by its path from there, recursively."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def _elk_tarball(files: dict[str, bytes]) -> bytes:
    """An npm tarball: every file under ``package/``."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, data in files.items():
            member = tarfile.TarInfo(f"package/{name}")
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    return buffer.getvalue()


ELK_FILES = {
    "dist/mermaid-layout-elk.esm.min.mjs": b"export default [];",
    "dist/chunks/mermaid-layout-elk.esm.min/render-ABC.mjs": b"export const render = 1;",
    "dist/chunks/mermaid-layout-elk.esm.min/render-ABC.mjs.map": b"{}",
    "dist/mermaid-layout-elk.esm.min.mjs.map": b"{}",
    "dist/mermaid-layout-elk.core.mjs": b"export default 'core';",
    "dist/chunks/mermaid-layout-elk.core/other.mjs": b"x",
    "dist/layouts.d.ts": b"declare",
    "package.json": b"{}",
}


def _elk_config(tarball: bytes) -> dict:
    config = dict(js_cache.LIBRARIES["mermaid-layout-elk"])
    config["integrity"] = js_cache._sri_of(tarball)
    return config


class TestNpmEsmPackage:
    """The mechanism, on a synthetic tarball: the pinned integrity, what is written, what is kept."""

    @pytest.fixture(autouse=True)
    def _registered(self, monkeypatch):
        monkeypatch.setitem(js_cache.LIBRARIES, "mermaid-layout-elk", js_cache.LIBRARIES["mermaid-layout-elk"])

    def test_sri_is_the_base64_of_the_sha512(self):
        assert js_cache._sri_of(b"abc") == "sha512-" + base64.b64encode(hashlib.sha512(b"abc").digest()).decode()

    def test_a_tarball_with_the_pinned_integrity_writes_only_the_served_files(self, tmp_path, monkeypatch):
        tarball = _elk_tarball(ELK_FILES)
        _fake_download(monkeypatch, tarball)
        manifest: dict = {}

        assert js_cache.update_library(tmp_path, manifest, "mermaid-layout-elk", _elk_config(tarball)) is True

        assert js_cache._HARD_FAILURES == []
        written = _tree(tmp_path / "mermaid-layout-elk")
        assert written == {
            "mermaid-layout-elk.esm.min.mjs": b"export default [];",
            "chunks/mermaid-layout-elk.esm.min/render-ABC.mjs": b"export const render = 1;",
        }, "no source maps, no other builds, no types, nothing outside dist"
        record = manifest["libraries"]["mermaid-layout-elk"]
        assert record["integrity"] == js_cache._sri_of(tarball) and record["file_count"] == 2

    def test_a_tarball_with_another_integrity_is_refused_and_nothing_is_written(self, tmp_path, monkeypatch):
        good = _elk_tarball(ELK_FILES)
        _fake_download(monkeypatch, _elk_tarball({**ELK_FILES, "dist/mermaid-layout-elk.esm.min.mjs": b"alert(1)"}))
        manifest: dict = {}

        assert js_cache.update_library(tmp_path, manifest, "mermaid-layout-elk", _elk_config(good)) is False

        assert len(js_cache._HARD_FAILURES) == 1
        failure = js_cache._HARD_FAILURES[0]
        assert "mermaid-layout-elk" in failure and "integrity" in failure and failure.consumer == "mkdocs"
        assert not (tmp_path / "mermaid-layout-elk").exists() and manifest == {}

    def test_a_refused_tarball_keeps_the_cached_good_copy(self, tmp_path, monkeypatch):
        good = _elk_tarball(ELK_FILES)
        config = _elk_config(good)
        _fake_download(monkeypatch, good)
        manifest: dict = {}
        assert js_cache.update_library(tmp_path, manifest, "mermaid-layout-elk", config) is True
        before = _tree(tmp_path / "mermaid-layout-elk")

        _fake_download(monkeypatch, b"<html>an error page with a 200</html>")
        assert js_cache.update_library(tmp_path, manifest, "mermaid-layout-elk", config, force=True) is False

        assert len(js_cache._HARD_FAILURES) == 1
        assert _tree(tmp_path / "mermaid-layout-elk") == before

    def test_up_to_date_costs_no_download(self, tmp_path, monkeypatch):
        tarball = _elk_tarball(ELK_FILES)
        config = _elk_config(tarball)
        manifest: dict = {}
        _fake_download(monkeypatch, tarball)
        assert js_cache.update_library(tmp_path, manifest, "mermaid-layout-elk", config) is True

        calls = _fake_download(monkeypatch, None)
        assert js_cache.update_library(tmp_path, manifest, "mermaid-layout-elk", config) is False

        assert calls == [] and js_cache._HARD_FAILURES == []

    def test_a_new_version_replaces_the_files_and_removes_the_ones_it_no_longer_has(self, tmp_path, monkeypatch):
        first = _elk_tarball(ELK_FILES)
        manifest: dict = {}
        _fake_download(monkeypatch, first)
        js_cache.update_library(tmp_path, manifest, "mermaid-layout-elk", _elk_config(first))
        second = _elk_tarball({"dist/mermaid-layout-elk.esm.min.mjs": b"export default [1];", "dist/chunks/mermaid-layout-elk.esm.min/render-NEW.mjs": b"new"})
        _fake_download(monkeypatch, second)

        assert js_cache.update_library(tmp_path, manifest, "mermaid-layout-elk", _elk_config(second)) is True

        assert sorted(_tree(tmp_path / "mermaid-layout-elk")) == ["chunks/mermaid-layout-elk.esm.min/render-NEW.mjs", "mermaid-layout-elk.esm.min.mjs"]

    def test_no_download_and_no_cache_is_a_hard_failure_of_the_docs_build(self, tmp_path, monkeypatch):
        _fake_download(monkeypatch, None)

        assert js_cache.update_library(tmp_path, {}, "mermaid-layout-elk", js_cache.LIBRARIES["mermaid-layout-elk"]) is False

        assert js_cache._HARD_FAILURES[0].consumer == "mkdocs"

    def test_a_tarball_without_the_entry_point_is_refused(self, tmp_path, monkeypatch):
        tarball = _elk_tarball({"dist/chunks/mermaid-layout-elk.esm.min/render-ABC.mjs": b"x"})
        _fake_download(monkeypatch, tarball)

        assert js_cache.update_library(tmp_path, {}, "mermaid-layout-elk", _elk_config(tarball)) is False

        assert "mermaid-layout-elk.esm.min.mjs" in js_cache._HARD_FAILURES[0]
        assert not (tmp_path / "mermaid-layout-elk").exists()


PIN_CONFIG = {
    "type": "js",
    "url": "https://cdn.example/pinned@1.2.3/dist/pinned.min.js",
    "target": "pinned.min.js",
    "vendor_dir_key": "mkdocs",
    "sha256": hashlib.sha256(MERMAID_BODY).hexdigest(),
}


class TestSha256Pin:
    """The mechanism, on a synthetic pinned library: independent of the Mermaid entry (TestMermaidEntry)."""

    @pytest.fixture(autouse=True)
    def _registered(self, monkeypatch):
        """Registered by name, so a failure is attributed to the docs build as Mermaid's is."""
        monkeypatch.setitem(js_cache.LIBRARIES, "pinned", PIN_CONFIG)

    def test_a_body_with_the_pinned_hash_is_accepted_and_recorded(self, tmp_path, monkeypatch):
        _fake_download(monkeypatch, MERMAID_BODY)
        manifest: dict = {}

        assert js_cache.update_library(tmp_path, manifest, "pinned", PIN_CONFIG) is True

        assert js_cache._HARD_FAILURES == []
        assert (tmp_path / "pinned" / "pinned.min.js").read_bytes() == MERMAID_BODY
        assert manifest["libraries"]["pinned"]["current_hash"] == js_cache.get_file_hash(MERMAID_BODY)

    def test_a_body_with_another_hash_is_refused_and_nothing_is_written(self, tmp_path, monkeypatch):
        _fake_download(monkeypatch, b"<html>a CDN error page served with a 200</html>")
        manifest: dict = {}

        assert js_cache.update_library(tmp_path, manifest, "pinned", PIN_CONFIG) is False

        assert len(js_cache._HARD_FAILURES) == 1
        failure = js_cache._HARD_FAILURES[0]
        assert "pinned" in failure and "sha256" in failure.lower(), "the failure names the library and the check"
        assert failure.consumer == "mkdocs"
        assert not (tmp_path / "pinned").exists(), "no file, no directory"
        assert manifest == {}, "no manifest entry for a body that was refused"

    @pytest.mark.parametrize("force", [False, True])
    def test_a_refused_body_keeps_the_cached_good_copy(self, tmp_path, monkeypatch, force):
        _fake_download(monkeypatch, MERMAID_BODY)
        manifest: dict = {}
        assert js_cache.update_library(tmp_path, manifest, "pinned", PIN_CONFIG) is True
        before = {"files": _snapshot(tmp_path / "pinned"), "manifest": json_roundtrip(manifest)}

        _fake_download(monkeypatch, b"<html>a CDN error page served with a 200</html>")
        assert js_cache.update_library(tmp_path, manifest, "pinned", PIN_CONFIG, force=force) is False

        assert len(js_cache._HARD_FAILURES) == 1, "a refused body is a hard failure even when a copy is cached"
        assert js_cache._HARD_FAILURES[0].consumer == "mkdocs"
        assert _snapshot(tmp_path / "pinned") == before["files"], "the cached good copy is untouched"
        assert json_roundtrip(manifest) == before["manifest"]

    def test_an_entry_without_sha256_keeps_working(self, tmp_path, monkeypatch):
        _fake_download(monkeypatch, b"anything")
        assert js_cache.update_library(tmp_path, {}, "mylib", JS_CONFIG) is True
        assert js_cache._HARD_FAILURES == []

    @pytest.fixture
    def lane(self, tmp_path, monkeypatch):
        """The whole refresh, pointed at tmp_path with the pinned library the only one, served a wrong body."""
        monkeypatch.setattr(js_cache, "VENDOR_DIRS", {"mkdocs": tmp_path / "docs", "fonts": tmp_path / "fonts"})
        monkeypatch.setattr(js_cache, "LIBRARIES", {"pinned": PIN_CONFIG})
        _fake_download(monkeypatch, b"not the pinned body")

    def test_a_refused_body_stops_the_docs_build_and_only_that_one(self, lane):
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=["mkdocs"])) == 1
        js_cache._HARD_FAILURES.clear()
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=["frontend"])) == 0, "deferred, not silent: the frontend build does not ship it"


def json_roundtrip(value: dict) -> dict:
    """A deep, comparable copy of a manifest."""
    return json.loads(json.dumps(value, sort_keys=True))


class TestMermaidServedLocally:
    """Source scan of what the browser is given: the early script, the template, the site config, the docs scripts."""

    EARLY = "mermaid-early.js"

    @staticmethod
    def _version(url: str) -> str:
        match = re.search(r"mermaid@(\d+\.\d+\.\d+)/", url)
        assert match, f"{url}: Mermaid must be pinned to an exact x.y.z"
        return match.group(1)

    @staticmethod
    def _code_of(name: str) -> str:
        """A script without its comments: the explanation of why something is gone may name it."""
        text = (JAVASCRIPTS_DIR / name).read_text(encoding="utf-8")
        return re.sub(r"(?<!:)//[^\n]*|/\*.*?\*/", "", text, flags=re.S)  # `(?<!:)`: the // of https:// is not a comment

    @staticmethod
    def _extra_javascript() -> str:
        """The ``extra_javascript:`` block of mkdocs.yml, up to the next top-level key."""
        site = (JAVASCRIPTS_DIR.parents[1] / "mkdocs.yml").read_text(encoding="utf-8")
        match = re.search(r"^extra_javascript:[^\n]*\n((?:[ \t]+[^\n]*\n|[ \t]*\n)*)", site, re.M)
        assert match, "mkdocs.yml has no extra_javascript block"
        return match.group(1)

    @staticmethod
    def _extrahead() -> str:
        html = (JAVASCRIPTS_DIR.parents[1] / "overrides" / "main.html").read_text(encoding="utf-8")
        match = re.search(r"\{%-?\s*block extrahead\s*-?%\}(.*?)\{%-?\s*endblock\s*-?%\}", html, re.S)
        assert match, "overrides/main.html has no block extrahead"
        return re.sub(r"\{#.*?#\}", "", match.group(1), flags=re.S)  # Jinja comments may name the files too

    def test_the_early_script_pins_the_same_version_as_the_downloader(self):
        text = self._code_of(self.EARLY)
        cdn = re.search(r"""["'](https://cdn\.jsdelivr\.net/npm/mermaid@[^"']+)["']""", text)
        assert cdn, "mermaid-early.js names the pinned CDN copy it falls back on"
        config_url = js_cache.LIBRARIES["mermaid"]["url"]
        assert self._version(config_url) == "11.17.2"
        assert self._version(cdn.group(1)) == self._version(config_url)
        assert cdn.group(1) == config_url == MERMAID_URL, "the very same file the downloader pins by hash"

    def test_the_early_script_is_a_classic_script_that_imports_the_elk_layout_only_from_the_site_or_the_pinned_file(self):
        raw = (JAVASCRIPTS_DIR / self.EARLY).read_text(encoding="utf-8")
        text = self._code_of(self.EARLY)
        assert not re.search(r"^\s*import\b", text, re.M), "a classic script: no static import"
        assert not re.search(r"\bexport\b", text), "a classic script: no export"
        assert len(re.findall(r"\bimport\s*\(", text)) == 1, "one dynamic import, of the ELK layout, in one place"
        for forbidden in ("mermaid.esm", "mermaid@11/", "unpkg"):
            assert forbidden not in text, f"{forbidden}: only the exactly pinned files may be named"
        assert "mermaid@11/" not in raw, "not even in a comment: a pin must not be written unpinned"

    def test_the_early_script_pins_the_elk_layout_like_the_downloader(self):
        text = self._code_of(self.EARLY)
        cdn = re.search(r"""["'](https://cdn\.jsdelivr\.net/npm/@mermaid-js/layout-elk@([^/"']+)/dist/mermaid-layout-elk\.esm\.min\.mjs)["']""", text)
        assert cdn, "mermaid-early.js names the pinned CDN copy of the layout it falls back on"
        assert cdn.group(2) == ELK_VERSION == re.search(r"layout-elk-(\d+\.\d+\.\d+)\.tgz", js_cache.LIBRARIES["mermaid-layout-elk"]["tarball"]).group(1)
        # The site's own copy, where the downloader writes it: <vendor>/<library name>/<entry point>
        config = js_cache.LIBRARIES["mermaid-layout-elk"]
        assert f"vendor/mermaid-layout-elk/{config['entry']}" in text

    def test_mermaid_waits_for_the_layout_before_it_draws(self):
        text = self._code_of(self.EARLY)
        assert "registerLayoutLoaders" in text, "the layout is registered with Mermaid"
        assert "mermaid.render" in text and re.search(r"ready\s*\.then", text), "a diagram drawn before the registration would use the default layout: render waits"
        assert ".catch(" in text, "a layout that cannot be imported leaves the default one: the diagrams still draw"

    def test_the_early_script_adds_the_loose_security_level_to_what_material_passes(self):
        text = self._code_of(self.EARLY)
        assert re.search(r"""securityLevel\s*:\s*["']loose["']""", text)
        assert "mermaid.initialize" in text, "initialize is wrapped, so Material's own call gets the level"
        assert "window.lfMermaidReady" in text

    def test_mkdocs_loads_the_loader_and_neither_mermaid_script(self):
        block = self._extra_javascript()
        assert "javascripts/lib-loader.js" in block
        assert "mermaid.mjs" not in block, "the module is gone: it ran after Material's bundle"
        assert "mermaid-early" not in block, "it runs before the bundle, from the template; extra_javascript comes after"

    def test_the_mermaid_module_is_gone(self):
        assert not (JAVASCRIPTS_DIR / "mermaid.mjs").exists()
        loader = (JAVASCRIPTS_DIR / "lib-loader.js").read_text(encoding="utf-8")
        assert "name: 'mermaid'" not in loader, "the loader carries MathJax only; Mermaid is not loaded after Material"

    def test_the_template_writes_the_sites_own_copy_then_the_early_script_on_pages_with_a_diagram(self):
        config = js_cache.LIBRARIES["mermaid"]
        head = self._extrahead()
        condition = re.search(r"""\{%-?\s*if\b[^%]*class="mermaid"[^%]*%\}""", head)
        assert condition, 'only a page whose content has class="mermaid" gets the scripts'
        # Where the downloader writes it: <vendor>/<library name>/<target>, as for MathJax.
        local = head.find(f"javascripts/vendor/mermaid/{config['target']}")
        early = head.find(f"javascripts/{self.EARLY}")
        assert local != -1, "the site's own copy is written"
        assert early != -1, "the early script is written"
        assert condition.start() < local < early, "inside the condition, the library before the script that adjusts it"
        assert "cdn.jsdelivr.net" not in head and "unpkg" not in head, "the template names no third party"
        end_if = re.search(r"\{%-?\s*endif\s*-?%\}", head[early:])
        assert end_if, "both scripts close inside the condition"

    def test_no_docs_script_imports_mermaid_or_elk_from_a_cdn_except_the_pinned_fallbacks(self):
        offenders = []
        pinned = re.escape(MERMAID_URL)
        pinned_elk = re.escape(f"https://cdn.jsdelivr.net/npm/@mermaid-js/layout-elk@{ELK_VERSION}/dist/mermaid-layout-elk.esm.min.mjs")
        for path in sorted(JAVASCRIPTS_DIR.iterdir()):
            if not path.is_file() or path.suffix not in {".js", ".mjs"}:
                continue  # vendor/ holds the downloaded libraries, not our scripts
            text = path.read_text(encoding="utf-8")
            for forbidden in ("cdn.jsdelivr.net/npm/mermaid@11/", "mermaid.esm", "unpkg.com/mermaid"):
                if forbidden in text:
                    offenders.append(f"{path.name}: {forbidden}")
            # Any other CDN address of mermaid or of its layout: only the two exactly pinned files may appear, and only in the early script.
            for found in re.findall(r"https?://[^\s\"'`)]*(?:mermaid|layout-elk)[^\s\"'`)]*", text):
                if not (path.name == self.EARLY and (re.fullmatch(pinned, found) or re.fullmatch(pinned_elk, found))):
                    offenders.append(f"{path.name}: {found}")
        assert offenders == []


# ---------------------------------------------------------------------------
# H6-4: the full screen view of a diagram, served by the site itself
# ---------------------------------------------------------------------------
#
# ``diagram-zoom.js`` opens a Mermaid diagram full screen with zoom and pan. Material for MkDocs draws each diagram
# into a *closed* shadow root of its ``div.mermaid``, so the script replaces ``Element.prototype.attachShadow`` to make
# those roots open: it must run before Material's bundle, hence written in ``<head>`` by ``overrides/main.html`` next
# to ``mermaid-early.js``, on the pages that have a diagram, and not listed in ``extra_javascript`` / ``extra_css``
# (which come after the bundle). It loads nothing from outside and carries no word of the private repository.


class TestDiagramZoomServedLocally:
    """Source scan of the script, the template and the site config. The behaviour is pinned by the E2E ``docs-diagram-zoom``."""

    SCRIPT = "diagram-zoom.js"
    STYLE = "diagram-zoom.css"
    EARLY = TestMermaidServedLocally.EARLY

    @staticmethod
    def _raw() -> str:
        return (JAVASCRIPTS_DIR / TestDiagramZoomServedLocally.SCRIPT).read_text(encoding="utf-8")

    @staticmethod
    def _extra_css() -> str:
        """The ``extra_css:`` block of mkdocs.yml, up to the next top-level key."""
        site = (JAVASCRIPTS_DIR.parents[1] / "mkdocs.yml").read_text(encoding="utf-8")
        match = re.search(r"^extra_css:[^\n]*\n((?:[ \t]+[^\n]*\n|[ \t]*\n)*)", site, re.M)
        assert match, "mkdocs.yml has no extra_css block"
        return match.group(1)

    def test_the_stylesheet_exists_beside_the_other_stylesheets(self):
        assert (JAVASCRIPTS_DIR.parent / "stylesheets" / self.STYLE).is_file()

    def test_the_script_is_a_classic_script_that_loads_nothing(self):
        code = TestMermaidServedLocally._code_of(self.SCRIPT)
        assert not re.search(r"^\s*import\b", code, re.M), "a classic script: no static import"
        assert not re.search(r"\bimport\s*\(", code), "no dynamic import either"
        assert not re.search(r"\bexport\b", code), "a classic script: no export"
        assert "fetch(" not in code, "it asks for nothing"
        assert "XMLHttpRequest" not in code
        raw = self._raw()
        assert "http://" not in raw and "https://" not in raw, "not one address, not even in a comment"

    def test_the_script_names_nothing_of_the_private_repository(self):
        raw = self._raw().lower()
        assert "business" not in raw, "the word of the private repository is not written in a public script"
        assert "business-plan" not in raw

    def test_the_script_opens_the_shadow_roots_of_the_diagrams(self):
        code = TestMermaidServedLocally._code_of(self.SCRIPT)
        assert "Element.prototype.attachShadow" in code, "the patch is the reason this script runs before Material's bundle"
        assert re.search(r"""mode\s*:\s*["']open["']""", code), 'sets mode: "open"'
        assert "mermaid" in code

    def test_the_script_has_its_texts_in_the_four_languages(self):
        code = TestMermaidServedLocally._code_of(self.SCRIPT)
        for lang in ("en", "it", "fr", "es"):
            assert re.search(rf"^\s*{lang}\s*:\s*\{{", code, re.M), f"texts for «{lang}»"
        assert "document.documentElement.lang" in code, "the texts follow <html lang>"

    def test_the_template_writes_the_stylesheet_and_the_script_in_the_same_condition_as_the_early_script(self):
        head = TestMermaidServedLocally._extrahead()
        condition = re.search(r"""\{%-?\s*if\b[^%]*class="mermaid"[^%]*%\}""", head)
        assert condition, 'only a page whose content has class="mermaid" gets the scripts'
        early = head.find(f"javascripts/{self.EARLY}")
        assert early != -1, "the early script is written"
        for written in (f"stylesheets/{self.STYLE}", f"javascripts/{self.SCRIPT}"):
            at = head.find(written)
            assert at != -1, f"{written} is written by the template"
            assert condition.end() < at, f"{written} is inside the condition, not before it"
            assert not re.search(r"\{%-?\s*(end)?if\b", head[condition.end() : at]), f"{written} is in the same condition as {self.EARLY}, with no other if or endif between"
        end_if = re.search(r"\{%-?\s*endif\s*-?%\}", head[condition.end() :])
        assert end_if, "the condition closes"
        closes = condition.end() + end_if.start()
        for written in (f"stylesheets/{self.STYLE}", f"javascripts/{self.SCRIPT}", f"javascripts/{self.EARLY}"):
            assert head.find(written) < closes, f"{written} is written before the condition closes"

    def test_the_site_config_does_not_list_them(self):
        for block, name in ((TestMermaidServedLocally._extra_javascript(), self.SCRIPT), (self._extra_css(), self.STYLE)):
            assert "diagram-zoom" not in block, f"{name}: it runs before Material's bundle, from the template; extra_javascript and extra_css come after"


# ---------------------------------------------------------------------------
# 'LF Emoji': the emoji-subset resource
# ---------------------------------------------------------------------------

#: The face that declares 'LF Emoji'. Read, never written: its unicode-range is what the subset keeps.
LF_FLAGS_CSS = PROJECT_ROOT / "frontend" / "static" / "lf-flags.css"
EMOJI_NAME = "lf-emoji"

#: The tiny source font: what it maps, by glyph name. U+0030 is in the font but never in the face's range; U+200D is the
#: joiner the subset keeps beside the emoji.
TINY_CMAP = {0x1F600: "smile", 0x2600: "sun", 0x2614: "umbrella", 0x30: "zero", 0x200D: "zwj"}
#: In the face's range, written in the sources, and not in the tiny font: counted in the fingerprint, not in the file.
NOT_IN_FONT = 0x2705  # ✅


def _tiny_ttf() -> bytes:
    """A real TrueType font, small enough to build in a test: one square glyph per code point of ``TINY_CMAP``."""
    from fontTools.fontBuilder import FontBuilder  # noqa: PLC0415 — only these tests need it
    from fontTools.pens.ttGlyphPen import TTGlyphPen  # noqa: PLC0415

    def square():
        pen = TTGlyphPen(None)
        pen.moveTo((0, 0))
        pen.lineTo((0, 500))
        pen.lineTo((500, 500))
        pen.lineTo((500, 0))
        pen.closePath()
        return pen.glyph()

    names = [".notdef", *TINY_CMAP.values()]
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap(TINY_CMAP)  # U+1F600 is beyond the BMP: a format-12 subtable
    builder.setupGlyf({name: square() for name in names})
    builder.setupHorizontalMetrics(dict.fromkeys(names, (600, 0)))
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Tiny Emoji", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    out = io.BytesIO()
    builder.save(out)
    return out.getvalue()


TINY_TTF = _tiny_ttf()
#: The real resource, with the tiny font's hash pinned in place of Noto's.
TINY_EMOJI_CONFIG = {**js_cache.LIBRARIES[EMOJI_NAME], "sha256": hashlib.sha256(TINY_TTF).hexdigest()}


def _cmap_of(font: bytes) -> set[int]:
    from fontTools.ttLib import TTFont  # noqa: PLC0415

    return set(TTFont(io.BytesIO(font)).getBestCmap())


def _write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class FakeRawGithub:
    """The network boundary of the emoji resource: answers the pinned URL with ``body``, records every GET."""

    def __init__(self, body: bytes | None):
        self.body = body
        self.calls: list[str] = []

    def __call__(self, url, *args, **kwargs):
        self.calls.append(url)
        return self.body if url == TINY_EMOJI_CONFIG["url"] else None


@pytest.fixture
def emoji_lane(tmp_path, monkeypatch):
    """The emoji pipeline on a tmp tree: ``PROJECT_ROOT`` is ``tmp_path / "repo"``, the vendor folder ``tmp_path / "emoji"``.

    ``emoji_face_range`` takes its default ``css_path`` at definition time, so patching ``EMOJI_FACE_CSS`` would not
    reach the pipeline: the face is read from the real ``frontend/static/lf-flags.css`` (read only), which is the range
    the product ships. ``serve(body)`` installs the fake download and returns its recorder.
    """
    repo = tmp_path / "repo"
    vendor = tmp_path / "emoji"
    monkeypatch.setattr(js_cache, "PROJECT_ROOT", repo)
    monkeypatch.setattr(js_cache, "VENDOR_DIRS", {"mkdocs": tmp_path / "docs", "fonts": tmp_path / "fonts", "emoji": vendor})
    _write(repo, "frontend/src/lib/Smile.svelte", f"<span>😀 ☀ {chr(NOT_IN_FONT)} 0 1 2 →</span>\n")

    def serve(body: bytes | None) -> FakeRawGithub:
        fake = FakeRawGithub(body)
        monkeypatch.setattr(js_cache, "download_file", fake)
        return fake

    return SimpleNamespace(repo=repo, vendor=vendor, target=vendor / TINY_EMOJI_CONFIG["target"], serve=serve)


def _update_emoji(lane, manifest: dict, force: bool = False) -> bool:
    return js_cache.update_library(lane.vendor, manifest, EMOJI_NAME, TINY_EMOJI_CONFIG, force)


class TestEmojiFaceRange:
    """The 'LF Emoji' face's unicode-range, read from the real lf-flags.css: emoji in, text out."""

    @pytest.fixture
    def face_range(self) -> set[int]:
        return js_cache.emoji_face_range(LF_FLAGS_CSS)

    def test_the_default_css_is_the_app_face(self):
        assert js_cache.EMOJI_FACE_CSS.resolve() == LF_FLAGS_CSS.resolve()
        assert js_cache.emoji_face_range() == js_cache.emoji_face_range(LF_FLAGS_CSS)

    @pytest.mark.parametrize("char", ["😀", "⚠", "🚀", "✅", "❤"])
    def test_emoji_are_in(self, face_range, char):
        assert ord(char) in face_range

    @pytest.mark.parametrize("code_point", [0x200D, 0xFE0F], ids=["ZWJ", "VS16"])
    def test_the_sequence_joiners_are_in(self, face_range, code_point):
        assert code_point in face_range

    @pytest.mark.parametrize("char", [*"0123456789", "#", "*", "©", "®", "™", "‼", "⁉", "→", "↔", "➡", "⤴", "⬅", "▶", "■", "\U0001f1e6", "\U0001f1ff", "A", " "])
    def test_text_and_flags_are_out(self, face_range, char):
        assert ord(char) not in face_range, f"U+{ord(char):04X} must keep the text font (or 'LF Flags')"

    def test_parse_unicode_range(self):
        assert js_cache._parse_unicode_range("U+30, u+1F600-1F602 ,U+2600") == {0x30, 0x1F600, 0x1F601, 0x1F602, 0x2600}

    def test_parse_unicode_range_refuses_a_non_u_part(self):
        with pytest.raises(ValueError, match="not a U\\+ range"):
            js_cache._parse_unicode_range("U+30, 1F600")

    def test_a_css_without_exactly_one_emoji_face_is_refused(self, tmp_path):
        flags_only = tmp_path / "flags-only.css"
        flags_only.write_text("@font-face { font-family: 'LF Flags'; unicode-range: U+1F1E6-1F1FF; }\n/* 'LF Emoji' in a comment is not a face */\n", encoding="utf-8")
        with pytest.raises(ValueError, match="found 0"):
            js_cache.emoji_face_range(flags_only)


class TestCollectUsedEmoji:
    """Which emoji the sources write: those the user can see, inside the face's range, never the joiners."""

    @pytest.fixture
    def tree(self, tmp_path):
        root = tmp_path / "repo"
        _write(root, "frontend/src/lib/components/Badge.svelte", "<span>😀</span>\n")
        _write(root, "mkdocs_src/docs/user/page.en.md", "# Launch 🚀\n")
        _write(root, "backend/app/services/brim_providers/fake_broker/i18n/en.json", '{"title": "Rising 📈"}\n')
        _write(root, "CHANGELOG.md", "### ✨ Added\n")
        _write(root, "frontend/static/offline.html", "<p>📴</p>\n")
        # Text the face must never draw, written as if it were emoji: digits, keycap bases, ©®™, arrows, shapes, a flag.
        _write(root, "frontend/src/lib/Text.svelte", "0123456789 # * © ® ™ ‼ ⁉ → ↔ ➡ ⤴ ⬅ ▶ ■ 🇮🇹\n")
        # Sequences: the joiner and the variation selector go, their emoji stay.
        _write(root, "frontend/src/lib/Family.svelte", "👨‍👩‍👧 ❤️\n")
        # Not read: tests, dependencies, vendored files.
        _write(root, "frontend/src/lib/Badge.test.ts", "expect('🐛')\n")
        _write(root, "frontend/src/node_modules/pkg/index.js", "'🦄'\n")
        _write(root, "mkdocs_src/docs/javascripts/vendor/lib.js", "'🔥'\n")
        return root

    @pytest.fixture
    def used(self, tree):
        return js_cache.collect_used_emoji(tree, js_cache.emoji_face_range(LF_FLAGS_CSS))

    def test_exactly_the_visible_emoji(self, used):
        expected = {ord(c) for c in "😀🚀📈✨📴👨👩👧❤"}
        assert used == expected, sorted(f"U+{cp:04X}" for cp in used ^ expected)

    @pytest.mark.parametrize("char, where", [("🐛", ".test.ts"), ("🦄", "node_modules"), ("🔥", "vendor")])
    def test_ignored_files_are_not_read(self, used, char, where):
        assert ord(char) not in used, f"{char} is written only in a {where} file"

    def test_no_text_character(self, used):
        for char in "0123456789#*©®™‼⁉→↔➡⤴⬅▶■\U0001f1ee\U0001f1f9":
            assert ord(char) not in used, f"U+{ord(char):04X}"

    def test_no_joiner(self, used):
        assert not used & {0x200D, 0xFE0F}

    def test_the_font_cmap_narrows_the_set(self, tree):
        face_range = js_cache.emoji_face_range(LF_FLAGS_CSS)
        assert js_cache.collect_used_emoji(tree, face_range, font_cmap=_cmap_of(TINY_TTF)) == {0x1F600}


class TestEmojiSubsetPipeline:
    """``_update_emoji_subset``: rebuilt when the set of emoji changes, fail-loud only when there is no file to keep."""

    def test_the_tiny_font_is_a_real_font(self):
        # Positive control for everything below: the source parses, and holds what the tests rely on.
        assert _cmap_of(TINY_TTF) == set(TINY_CMAP)
        assert NOT_IN_FONT not in TINY_CMAP

    def test_first_run_downloads_once_and_writes_the_subset(self, emoji_lane):
        fake = emoji_lane.serve(TINY_TTF)
        manifest: dict = {}

        assert _update_emoji(emoji_lane, manifest) is True

        assert js_cache._HARD_FAILURES == []
        assert fake.calls == [TINY_EMOJI_CONFIG["url"]], "one download, of the pinned URL"
        content = emoji_lane.target.read_bytes()
        assert content[:4] == b"wOFF", "the file the hook publishes as 'LF Emoji' (signature wOFF)"
        cmap = _cmap_of(content)
        assert {0x1F600, 0x2600} <= cmap
        assert 0x30 not in cmap and 0x2614 not in cmap, "only the emoji the sources write, inside the face's range"
        entry = manifest["libraries"][EMOJI_NAME]
        wanted = {0x1F600, 0x2600, NOT_IN_FONT}
        assert entry["fingerprint"] == js_cache._emoji_set_fingerprint(wanted, TINY_EMOJI_CONFIG), "the fingerprint is of the set written"
        assert entry["emoji_count"] == 2, "the count is of the emoji the font holds"
        assert entry["size"] == len(content)
        assert entry["sha256"] == TINY_EMOJI_CONFIG["sha256"]

    def test_an_unchanged_set_asks_nothing(self, emoji_lane):
        emoji_lane.serve(TINY_TTF)
        manifest: dict = {}
        assert _update_emoji(emoji_lane, manifest) is True
        before = emoji_lane.target.read_bytes()

        fake = emoji_lane.serve(TINY_TTF)
        assert _update_emoji(emoji_lane, manifest) is False

        assert fake.calls == [], "an up-to-date fingerprint costs no request"
        assert emoji_lane.target.read_bytes() == before
        assert js_cache._HARD_FAILURES == []

    def test_a_new_emoji_rebuilds(self, emoji_lane):
        emoji_lane.serve(TINY_TTF)
        manifest: dict = {}
        assert _update_emoji(emoji_lane, manifest) is True
        first = manifest["libraries"][EMOJI_NAME]["fingerprint"]

        _write(emoji_lane.repo, "mkdocs_src/docs/user/rain.en.md", "Rain ☔\n")
        fake = emoji_lane.serve(TINY_TTF)
        assert _update_emoji(emoji_lane, manifest) is True

        assert fake.calls == [TINY_EMOJI_CONFIG["url"]]
        assert manifest["libraries"][EMOJI_NAME]["fingerprint"] != first
        assert manifest["libraries"][EMOJI_NAME]["emoji_count"] == 3
        assert 0x2614 in _cmap_of(emoji_lane.target.read_bytes())

    def test_force_rebuilds_an_unchanged_set(self, emoji_lane):
        emoji_lane.serve(TINY_TTF)
        manifest: dict = {}
        assert _update_emoji(emoji_lane, manifest) is True
        fake = emoji_lane.serve(TINY_TTF)
        assert _update_emoji(emoji_lane, manifest, force=True) is True
        assert fake.calls == [TINY_EMOJI_CONFIG["url"]]

    def test_a_body_with_another_hash_and_no_cached_file_is_a_hard_failure(self, emoji_lane):
        emoji_lane.serve(b"<html>an error page served with a 200</html>")
        manifest: dict = {}

        assert _update_emoji(emoji_lane, manifest) is False

        assert len(js_cache._HARD_FAILURES) == 1
        failure = js_cache._HARD_FAILURES[0]
        assert EMOJI_NAME in failure and "sha256" in failure
        assert failure.consumer == "frontend"
        assert not emoji_lane.target.exists()
        assert EMOJI_NAME not in manifest.get("libraries", {})

    def test_a_download_failure_with_no_cached_file_is_a_hard_failure(self, emoji_lane):
        emoji_lane.serve(None)
        assert _update_emoji(emoji_lane, {}) is False
        assert len(js_cache._HARD_FAILURES) == 1
        assert js_cache._HARD_FAILURES[0].consumer == "frontend"
        assert not emoji_lane.target.exists()

    def _cached(self, emoji_lane) -> tuple[dict, bytes]:
        """A good build, then a new emoji in the sources: the next run has to reach the download."""
        emoji_lane.serve(TINY_TTF)
        manifest: dict = {}
        assert _update_emoji(emoji_lane, manifest) is True
        _write(emoji_lane.repo, "CHANGELOG.md", "### ☔ Rain\n")
        return manifest, emoji_lane.target.read_bytes()

    def test_a_download_failure_with_a_cached_file_keeps_it_softly(self, emoji_lane):
        manifest, before = self._cached(emoji_lane)
        recorded = json_roundtrip(manifest)
        fake = emoji_lane.serve(None)

        assert _update_emoji(emoji_lane, manifest) is False

        assert fake.calls == [TINY_EMOJI_CONFIG["url"]], "positive control: the changed set reached the download"
        assert emoji_lane.target.read_bytes() == before
        assert json_roundtrip(manifest) == recorded, "the record still describes the file that is there"
        assert js_cache._HARD_FAILURES == []

    def test_a_body_with_another_hash_and_a_cached_file_keeps_it_and_fails_loud(self, emoji_lane):
        # As for a pinned js library: a body that is not the pinned one is a hard failure even with a good copy cached.
        manifest, before = self._cached(emoji_lane)
        recorded = json_roundtrip(manifest)
        fake = emoji_lane.serve(b"<html>an error page served with a 200</html>")

        assert _update_emoji(emoji_lane, manifest) is False

        assert fake.calls == [TINY_EMOJI_CONFIG["url"]]
        assert emoji_lane.target.read_bytes() == before
        assert json_roundtrip(manifest) == recorded
        assert len(js_cache._HARD_FAILURES) == 1
        assert js_cache._HARD_FAILURES[0].consumer == "frontend"

    def test_the_whole_refresh_writes_the_file_and_the_manifest_in_the_lane(self, emoji_lane, monkeypatch):
        monkeypatch.setitem(js_cache.LIBRARIES, EMOJI_NAME, TINY_EMOJI_CONFIG)
        fake = emoji_lane.serve(TINY_TTF)

        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=None, only=[EMOJI_NAME])) == 0

        assert fake.calls == [TINY_EMOJI_CONFIG["url"]], "only the emoji resource was checked"
        assert js_cache._HARD_FAILURES == []
        assert emoji_lane.target.read_bytes()[:4] == b"wOFF"
        saved = json.loads((emoji_lane.vendor / js_cache.CACHE_MANIFEST_FILE).read_text())
        assert saved["libraries"][EMOJI_NAME]["emoji_count"] == 2

        again = emoji_lane.serve(TINY_TTF)
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=None, only=[EMOJI_NAME])) == 0
        assert again.calls == [], "the saved manifest makes the next run ask nothing"

    def test_a_missing_emoji_font_fails_the_frontend_build_not_the_docs_one(self, emoji_lane, monkeypatch):
        monkeypatch.setitem(js_cache.LIBRARIES, EMOJI_NAME, TINY_EMOJI_CONFIG)
        emoji_lane.serve(None)
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=["frontend"], only=[EMOJI_NAME])) == 1
        js_cache._HARD_FAILURES.clear()
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=["mkdocs"], only=[EMOJI_NAME])) == 0
        assert not emoji_lane.target.exists()


class TestOnly:
    """``--only NAME``: the refresh checks just the named resources (``dev.py`` refreshes the emoji font this way)."""

    @pytest.fixture
    def recorded(self, tmp_path, monkeypatch):
        """Every vendor folder under tmp_path; ``update_library`` records the names it is asked for."""
        monkeypatch.setattr(js_cache, "VENDOR_DIRS", {key: tmp_path / key for key in js_cache.VENDOR_DIRS})
        names: list[str] = []
        monkeypatch.setattr(js_cache, "update_library", lambda vendor_dir, manifest, name, config, force=False: names.append(name) or False)
        return names

    def test_only_one_name_touches_only_that_library(self, recorded):
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=None, only=[EMOJI_NAME])) == 0
        assert recorded == [EMOJI_NAME]

    def test_only_is_repeatable(self, recorded):
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=None, only=["mathjax", EMOJI_NAME])) == 0
        assert sorted(recorded) == sorted(["mathjax", EMOJI_NAME])

    @pytest.mark.parametrize("only", [None, []], ids=["absent", "empty"])
    def test_without_only_every_library_is_touched(self, recorded, only):
        # The control: the filter narrows, it does not decide alone what runs.
        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=None, only=only)) == 0
        assert recorded == list(js_cache.LIBRARIES)

    def test_the_cli_accepts_only_known_names_and_repeats(self):
        import argparse  # noqa: PLC0415

        parser = argparse.ArgumentParser()
        js_cache.add_arguments(parser)
        assert parser.parse_args(["--only", EMOJI_NAME, "--only", "mathjax"]).only == [EMOJI_NAME, "mathjax"]
        assert parser.parse_args([]).only is None
        with pytest.raises(SystemExit):
            parser.parse_args(["--only", "no-such-resource"])


# ---------------------------------------------------------------------------
# The guide's "Buy Me a Coffee" button: an image the build fetches, served by the site itself
# ---------------------------------------------------------------------------

BMC_NAME = "bmc-button"
BMC_PAGE = "https://www.buymeacoffee.com/librefolio"
BMC_CDN_HOST = "cdn.buymeacoffee.com"
#: Where the pages ask for the button, from the site's root.
BMC_SITE_PATH = "javascripts/vendor/bmc-button/default-green.png"
DOCS_DIR = Path(__file__).resolve().parents[3] / "mkdocs_src" / "docs"
#: A synthetic image resource at an example address.
IMAGE_NAME = "button"
IMAGE_CONFIG = {"type": "image", "url": "https://cdn.example/button.png", "target": "button.png", "vendor_dir_key": "mkdocs", "optional": True}
PNG_V1 = b"\x89PNG\r\n\x1a\n" + b"first-button"
PNG_V2 = b"\x89PNG\r\n\x1a\n" + b"a-new-button"
#: A failed download of an image: no answer at all, or a 200 whose body is not a PNG.
BAD_PNG = [pytest.param(None, id="no-answer"), pytest.param(b"<html>a CDN error page served with a 200</html>", id="error-page")]


class TestImageResource:
    @pytest.fixture(autouse=True)
    def _registered(self, monkeypatch):
        """Registered by name, so that the script can look the entry up and attribute a failure to the docs build."""
        monkeypatch.setitem(js_cache.LIBRARIES, IMAGE_NAME, IMAGE_CONFIG)

    def test_a_png_is_written_and_a_changed_source_replaces_it(self, tmp_path, monkeypatch):
        # The positive control of the signature rule, and why the entry carries no pinned hash.
        target = tmp_path / IMAGE_NAME / IMAGE_CONFIG["target"]
        manifest: dict = {}
        for body in (PNG_V1, PNG_V2):
            _fake_download(monkeypatch, body)
            assert js_cache.update_library(tmp_path, manifest, IMAGE_NAME, IMAGE_CONFIG) is True
            assert target.read_bytes() == body
        assert js_cache._HARD_FAILURES == []

    @pytest.mark.parametrize("body", BAD_PNG)
    def test_an_optional_image_that_cannot_be_had_writes_nothing_and_is_no_failure(self, tmp_path, monkeypatch, body):
        calls = _fake_download(monkeypatch, body)
        manifest: dict = {}

        assert js_cache.update_library(tmp_path, manifest, IMAGE_NAME, IMAGE_CONFIG) is False

        assert calls == [IMAGE_CONFIG["url"]], "positive control: the download was tried"
        assert not (tmp_path / IMAGE_NAME / IMAGE_CONFIG["target"]).exists()
        assert IMAGE_NAME not in manifest.get("libraries", {}), "nothing to record for a file that was not written"
        assert js_cache._HARD_FAILURES == []

    @pytest.mark.parametrize("body", BAD_PNG)
    def test_a_failed_download_keeps_the_cached_image(self, tmp_path, monkeypatch, body):
        _fake_download(monkeypatch, PNG_V1)
        manifest: dict = {}
        assert js_cache.update_library(tmp_path, manifest, IMAGE_NAME, IMAGE_CONFIG) is True
        before = {"files": _snapshot(tmp_path / IMAGE_NAME), "manifest": json_roundtrip(manifest)}

        _fake_download(monkeypatch, body)
        assert js_cache.update_library(tmp_path, manifest, IMAGE_NAME, IMAGE_CONFIG) is False

        assert _snapshot(tmp_path / IMAGE_NAME) == before["files"]
        assert json_roundtrip(manifest) == before["manifest"]
        assert js_cache._HARD_FAILURES == []

    @pytest.mark.parametrize("body", BAD_PNG)
    def test_without_optional_the_same_failure_stays_hard(self, tmp_path, monkeypatch, body):
        config = {key: value for key, value in IMAGE_CONFIG.items() if key != "optional"}
        monkeypatch.setitem(js_cache.LIBRARIES, IMAGE_NAME, config)
        _fake_download(monkeypatch, body)

        assert js_cache.update_library(tmp_path, {}, IMAGE_NAME, config) is False

        assert [failure.consumer for failure in js_cache._HARD_FAILURES] == ["mkdocs"]
        assert not (tmp_path / IMAGE_NAME / config["target"]).exists()

    @pytest.mark.parametrize("required_for", [["mkdocs"], None], ids=["docs-build", "every-build"])
    @pytest.mark.parametrize("body", BAD_PNG)
    def test_the_refresh_warns_and_the_build_goes_on(self, tmp_path, monkeypatch, capsys, body, required_for):
        monkeypatch.setattr(js_cache, "VENDOR_DIRS", {key: tmp_path / key for key in js_cache.VENDOR_DIRS})
        monkeypatch.setattr(js_cache, "LIBRARIES", {IMAGE_NAME: IMAGE_CONFIG})
        _fake_download(monkeypatch, body)

        assert js_cache.run_from_args(SimpleNamespace(force=False, required_for=required_for)) == 0

        out = capsys.readouterr().out
        assert "\u26a0" in out, "a missing optional resource is never silent"
        assert "Resource cache incomplete" not in out
        assert not (tmp_path / "mkdocs" / IMAGE_NAME / IMAGE_CONFIG["target"]).exists()


class TestBmcButtonEntry:
    def test_the_entry_is_an_optional_unpinned_image_of_the_docs(self):
        # Exact: in particular no sha256, the image follows its source.
        assert js_cache.LIBRARIES.get(BMC_NAME) == {
            "type": "image",
            "url": f"https://{BMC_CDN_HOST}/buttons/v2/default-green.png",
            "target": "default-green.png",
            "vendor_dir_key": "mkdocs",
            "optional": True,
        }

    def test_it_lands_where_the_pages_ask_for_it_and_is_never_committed(self):
        config = js_cache.LIBRARIES.get(BMC_NAME)
        assert config is not None, f"no {BMC_NAME!r} resource"
        target = js_cache.VENDOR_DIRS[config["vendor_dir_key"]] / BMC_NAME / config["target"]
        assert target.resolve() == (DOCS_DIR / BMC_SITE_PATH).resolve()
        result = subprocess.run(["git", "check-ignore", "-q", str(target.resolve())], cwd=DOCS_DIR, capture_output=True, text=True)
        assert result.returncode == 0, f"{target} must be git-ignored (exit {result.returncode}: {result.stderr.strip()})"

    def test_the_cli_accepts_it_in_only(self):
        import argparse  # noqa: PLC0415

        parser = argparse.ArgumentParser()
        js_cache.add_arguments(parser)
        assert parser.parse_args(["--only", BMC_NAME]).only == [BMC_NAME]


class TestGuideButtonServedLocally:
    """Source scan of the guide. ``javascripts/vendor`` is not read: its manifest records where each file came from."""

    def test_no_page_or_script_of_the_guide_names_the_coffee_cdn(self):
        scanned = [path for path in DOCS_DIR.rglob("*") if path.suffix in {".md", ".js", ".html", ".css"} and not {"vendor", "gallery"} & set(path.relative_to(DOCS_DIR).parts)]
        assert DOCS_DIR / "javascripts" / "bmc-widget.js" in scanned, "positive control: the scan reads the guide's scripts"
        naming = sorted(path.relative_to(DOCS_DIR).as_posix() for path in scanned if BMC_CDN_HOST in path.read_text(encoding="utf-8"))
        assert naming == []

    @pytest.mark.parametrize("lang, text", [("en", "Buy Me a Coffee"), ("it", "Buy Me a Coffee"), ("fr", "Offrez-moi un caf\u00e9"), ("es", "Buy Me a Coffee")])
    def test_the_contribute_page_holds_a_text_link_and_no_image(self, lang, text):
        page = (DOCS_DIR / "community" / f"contribute.{lang}.md").read_text(encoding="utf-8")
        assert f'<a class="bmc-button" href="{BMC_PAGE}" target="_blank" rel="noopener">{text}</a>' in page
        assert "<img" not in page, "a raw <img> of a file that may be absent fails the built-site asset check"
