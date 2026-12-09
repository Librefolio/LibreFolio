"""
MkDocs hook: the site draws flags with the app's flag face, 'LF Flags', from its own copy of the font.

A flag is a pair of regional indicator symbols. Windows has no flag glyphs (Segoe UI Emoji prints the two letters), so
the app ships a face, ``frontend/static/lf-flags.css``, that draws only those symbols: Apple's own flags on Apple
devices, the self-hosted Noto flags subset elsewhere. ``scripts/update_js_cache.py`` keeps that subset as
``frontend/static/fonts/noto-color-emoji/noto-color-emoji.0.woff2`` (git-ignored), pinned by the hash of the Google
Fonts CSS it came from.

Before each build this hook publishes both into the docs tree, so the site asks no third party for a font and keeps a
single definition of the face:

* the font, byte for byte, to ``docs/fonts/noto-color-emoji/noto-color-emoji.0.woff2`` (git-ignored);
* the face to ``docs/stylesheets/lf-flags.css`` (git-ignored), changed in one place only: its ``url()`` becomes
  relative (``../fonts/…``), because the site is served under several roots (``/`` by ``mkdocs serve``, ``/mkdocs/``
  by the app, ``/LibreFolio/`` by GitHub Pages).

``static/extra.css`` then puts 'LF Flags' at the head of Material's text and code stacks.

A missing or broken font stops the build: a warning would ship a site whose flags are two letters on Windows, and the
builds that ``dev.py`` runs without ``--strict`` would not even notice (the I1 incident of the app's Docker image).
``dev.py`` fills the cache before building the docs; a plain ``mkdocs build`` on a fresh checkout says how.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FACE = ROOT / "frontend" / "static" / "lf-flags.css"
FONT = ROOT / "frontend" / "static" / "fonts" / "noto-color-emoji" / "noto-color-emoji.0.woff2"

DOCS = Path(__file__).resolve().parents[1] / "docs"
PUBLISHED_FACE = DOCS / "stylesheets" / "lf-flags.css"  # git-ignored
PUBLISHED_FONT = DOCS / "fonts" / "noto-color-emoji" / "noto-color-emoji.0.woff2"  # git-ignored

APP_URL = "url('/fonts/noto-color-emoji/noto-color-emoji.0.woff2')"
SITE_URL = "url('../fonts/noto-color-emoji/noto-color-emoji.0.woff2')"

BANNER = "/* Generated at build time from frontend/static/lf-flags.css by mkdocs_src/hooks/lf_flags_font.py.\n" "   Do not edit: change the face there. */\n"

HINT = "run `./dev.py cache js` (it downloads the Noto flags subset into frontend/static/fonts/)"


def transform(source: str) -> str:
    """The app's face, with the font's address made relative to ``docs/stylesheets/`` (see the module docstring)."""
    count = source.count(APP_URL)
    if count != 1:
        raise ValueError(f"lf-flags.css: expected the font address {APP_URL} once, found it {count} times")
    return BANNER + source.replace(APP_URL, SITE_URL)


def _write_if_changed(path: Path, content: bytes) -> None:
    """Rewrite only on a change, so ``mkdocs serve`` does not rebuild in a loop."""
    if path.is_file() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def on_pre_build(config) -> None:
    """Publish the face and the font into the docs tree before MkDocs collects the files."""
    if not FACE.is_file():
        raise FileNotFoundError(f"lf_flags_font hook: {FACE} not found (the docs read the flag face from it)")
    if not FONT.is_file():
        raise FileNotFoundError(f"lf_flags_font hook: {FONT} not found — {HINT}")
    font = FONT.read_bytes()
    if font[:4] != b"wOF2":
        raise ValueError(f"lf_flags_font hook: {FONT} is not a WOFF2 file — {HINT} --force")
    _write_if_changed(PUBLISHED_FONT, font)
    _write_if_changed(PUBLISHED_FACE, transform(FACE.read_text(encoding="utf-8")).encode("utf-8"))
