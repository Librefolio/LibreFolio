"""
MkDocs hook: the site draws flags and emoji with the app's faces, 'LF Flags' and 'LF Emoji', from its own copies of the fonts.

A flag is a pair of regional indicator symbols. Windows has no flag glyphs (Segoe UI Emoji prints the two letters), so
the app ships a face, ``frontend/static/lf-flags.css``, that draws only those symbols: Apple's own flags on Apple
devices, the self-hosted Noto flags subset elsewhere. ``scripts/update_js_cache.py`` keeps that subset as
``frontend/static/fonts/noto-color-emoji/noto-color-emoji.0.woff2`` (git-ignored), pinned by the hash of the Google
Fonts CSS it came from.

The same file declares 'LF Emoji', the face of every other emoji: Apple's own on Apple devices, elsewhere
``frontend/static/fonts/lf-emoji/lf-emoji.woff`` (git-ignored), which the same script cuts from a pinned Noto font to
the emoji the app and this guide write (the developer's decision of 09/12/2026).

Before each build this hook publishes them into the docs tree, so the site asks no third party for a font and keeps a
single definition of the faces:

* each font, byte for byte, to ``docs/fonts/…`` (git-ignored), at the path it has under the app's ``/fonts/``;
* the faces to ``docs/stylesheets/lf-flags.css`` (git-ignored), changed in one way only: each ``url()`` becomes
  relative (``../fonts/…``), because the site is served under several roots (``/`` by ``mkdocs serve``, ``/mkdocs/``
  by the app, ``/LibreFolio/`` by GitHub Pages).

``static/extra.css`` then puts 'LF Flags' and 'LF Emoji' at the head of Material's text and code stacks.

A missing or broken font stops the build: a warning would ship a site whose flags are two letters on Windows, and the
builds that ``dev.py`` runs without ``--strict`` would not even notice (the I1 incident of the app's Docker image).
``dev.py`` fills the cache before building the docs; a plain ``mkdocs build`` on a fresh checkout says how.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FACE = ROOT / "frontend" / "static" / "lf-flags.css"
APP_FONTS = ROOT / "frontend" / "static" / "fonts"

DOCS = Path(__file__).resolve().parents[1] / "docs"
PUBLISHED_FACE = DOCS / "stylesheets" / "lf-flags.css"  # git-ignored
PUBLISHED_FONTS = DOCS / "fonts"  # git-ignored

BANNER = "/* Generated at build time from frontend/static/lf-flags.css by mkdocs_src/hooks/lf_flags_font.py.\n" "   Do not edit: change the face there. */\n"

HINT = "run `./dev.py cache js` (it downloads and builds the fonts into frontend/static/fonts/)"


@dataclass(frozen=True)
class Font:
    """One font of the faces: its path under the app's ``/fonts/`` and the bytes its format starts with."""

    path: str
    signature: bytes

    @property
    def app_url(self) -> str:
        return f"url('/fonts/{self.path}')"

    @property
    def site_url(self) -> str:
        return f"url('../fonts/{self.path}')"


FONTS = (
    Font("noto-color-emoji/noto-color-emoji.0.woff2", b"wOF2"),  # 'LF Flags'
    Font("lf-emoji/lf-emoji.woff", b"wOFF"),  # 'LF Emoji'
)


def transform(source: str) -> str:
    """The app's faces, with each font's address made relative to ``docs/stylesheets/`` (see the module docstring)."""
    for font in FONTS:
        count = source.count(font.app_url)
        if count != 1:
            raise ValueError(f"lf-flags.css: expected the font address {font.app_url} once, found it {count} times")
        source = source.replace(font.app_url, font.site_url)
    return BANNER + source


def _write_if_changed(path: Path, content: bytes) -> None:
    """Rewrite only on a change, so ``mkdocs serve`` does not rebuild in a loop."""
    if path.is_file() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def on_pre_build(config) -> None:
    """Publish the faces and the fonts into the docs tree before MkDocs collects the files."""
    if not FACE.is_file():
        raise FileNotFoundError(f"lf_flags_font hook: {FACE} not found (the docs read the faces from it)")
    face = transform(FACE.read_text(encoding="utf-8")).encode("utf-8")
    contents = []
    for font in FONTS:
        source = APP_FONTS / font.path
        if not source.is_file():
            raise FileNotFoundError(f"lf_flags_font hook: {source} not found — {HINT}")
        content = source.read_bytes()
        if content[:4] != font.signature:
            raise ValueError(f"lf_flags_font hook: {source} does not start with {font.signature!r} — {HINT} --force")
        contents.append((PUBLISHED_FONTS / font.path, content))
    for published, content in contents:
        _write_if_changed(published, content)
    _write_if_changed(PUBLISHED_FACE, face)
