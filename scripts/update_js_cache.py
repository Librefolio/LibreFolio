#!/usr/bin/env python3
"""
Static Resource Cache Manager for LibreFolio.

Downloads external JS libraries and font resources to local directories
for offline use.  Maintains versioned cache with automatic cleanup.

Supported resource types:
  - "js"   → single-file JS library (MathJax, etc.), plus the "companions" it
             loads from beside itself (MathJax's fonts), as its bundle names them
  - "font" → multi-file Google Fonts resource (CSS + woff2 subsets)
  - "npm-esm" → the ES modules of an npm package (Mermaid's ELK layout), read from the package's tarball and
                served only if its SRI hash is the pinned one
  - "emoji-subset" → the app's own emoji font ('LF Emoji'): a pinned Noto Color Emoji TTF cut down to the emoji
                that the app and the user guide actually write, rebuilt only when that set changes

Usage:
    python scripts/update_js_cache.py [--force] [--only NAME ...]

Called automatically by:
    - dev.py server (at startup)
    - Docker build (at build time)
"""

import base64
import hashlib
import io
import json
import re
import shutil
import sys
import tarfile
import urllib.parse
import urllib.request
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Optional

# Configuration
MAX_CACHED_VERSIONS = 4  # Keep last N versions of each library
CACHE_MANIFEST_FILE = ".cache_manifest.json"
CACHE_CHECK_INTERVAL_HOURS = 24  # Skip check if checked within this time

# I1 (02/09): a resource that cannot be downloaded AND has no usable cached copy
# must NOT degrade the build silently (the Docker image shipped with a 404 on
# the emoji font for months — flags rendered as letters on Windows). Hard
# failures are collected here and turn into a non-zero exit code so
# `dev.py front build` / `docker build` stop instead of shipping a broken build.
#
# 21/09: I1 was right about *silence* and wrong about *scope*. It made every
# resource fatal to every build, so an asset that only the documentation ships
# — MathJax lands in `mkdocs_src/`, and `grep -rn mathjax frontend/` finds
# nothing — aborted the build of the application. On a fresh worktree that is
# fatal before any test can run, while an older worktree with a warm cache goes
# green: the two lanes differ in age, not in health, and the green one means
# nothing.
#
# So a failure is now attributed to the build that actually consumes it. The
# missing verdict was never "present" or "fail" — it was **"absent, and not
# needed for what you are building"**. The attribution is derived from
# `vendor_dir_key`, never from a resource name: a hand-written exemption list
# would rot exactly the way a hand-written directory list does.
_HARD_FAILURES: list["_Failure"] = []


class _Failure(str):
    """A hard-failure message that remembers which build consumes the resource.

    Subclasses ``str`` on purpose: the collected messages are printed and
    substring-matched by callers and tests, and that contract predates the
    attribution. The consumer rides along as an attribute instead of changing
    the element type.
    """

    consumer: str | None
    """Which build ships this resource, or ``None`` when the attribution is unknown."""

    def __new__(cls, text: str, consumer: str | None) -> "_Failure":
        failure = super().__new__(cls, text)
        failure.consumer = consumer
        return failure


def _hard_fail(name: str, reason: str) -> None:
    vendor_key = LIBRARIES.get(name, {}).get("vendor_dir_key")
    consumer = CONSUMERS.get(vendor_key) if vendor_key else None
    _HARD_FAILURES.append(_Failure(f"{name}: {reason}", consumer))


# Libraries to cache
# type="js"   → single file download
# type="font" → fetch CSS from Google Fonts, parse woff2 URLs, download all
LIBRARIES = {
    "mathjax": {
        "type": "js",
        "url": "https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js",
        "target": "tex-mml-chtml.js",
        "vendor_dir_key": "mkdocs",
        # The CHTML output loads its fonts from beside the script ([mathjax]/output/chtml/fonts/woff-v2). The script
        # alone drew every formula in the page's font: letters upright, fractions clipped (R2 M-19).
        "companions": {
            "pattern": r"MathJax_[A-Za-z0-9-]+\.woff",
            "dir": "output/chtml/fonts/woff-v2",
        },
    },
    # H6-3 (M-22): the documentation's diagrams are drawn by our own copy, pinned to one version and to the hash of that
    # file; without internet they still draw.
    "mermaid": {
        "type": "js",
        "url": "https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js",
        "target": "mermaid.min.js",
        "sha256": "581ed7d74bd9048d0e3a91363927d72ef22942d7722546b27f7cc29e35390eb8",
        "vendor_dir_key": "mkdocs",
    },
    # The ELK layout of Mermaid, for the diagrams that say `layout: elk`. Same rule as Mermaid: our own copy, an exact version
    # compatible with the pinned Mermaid (0.2.x takes `^11.0.2`; 1.x is for Mermaid 12), nothing asked of a CDN when a page
    # opens. It is an ES module build: the entry point and ~100 chunks that the browser fetches from beside it, as it needs
    # them (5 MB on disk, ~1 KB to start). The tarball is checked against the npm SRI hash before anything is written.
    "mermaid-layout-elk": {
        "type": "npm-esm",
        "tarball": "https://registry.npmjs.org/@mermaid-js/layout-elk/-/layout-elk-0.2.3.tgz",
        "integrity": "sha512-m46RVGfvKK1PSMdAFGDz2nksI4jusEkFxvf0lb48bYWmqLQxZpjtpruiw29MbOy9rlWJtuMf9EzG9fAF8CVZbg==",
        "dist": "package/dist/",
        "include": r"mermaid-layout-elk\.esm\.min\.mjs|chunks/mermaid-layout-elk\.esm\.min/[A-Za-z0-9_.-]+\.mjs",
        "entry": "mermaid-layout-elk.esm.min.mjs",
        "vendor_dir_key": "mkdocs",
    },
    # The «Buy Me a Coffee» button of the guide: our own copy, so that opening a page asks nothing of Buy Me a Coffee.
    # No `sha256` on purpose: when they redraw the button, the next docs build takes the new one. `optional`: it is an
    # ornament, so a build without it goes on and the guide shows a text link (javascripts/bmc-widget.js).
    "bmc-button": {
        "type": "image",
        "url": "https://cdn.buymeacoffee.com/buttons/v2/default-green.png",
        "target": "default-green.png",
        "vendor_dir_key": "mkdocs",
        "optional": True,
    },
    "noto-color-emoji": {
        "type": "font",
        "css_url": "https://fonts.googleapis.com/css2?family=Noto+Color+Emoji&display=swap",
        "file_prefix": "noto-color-emoji",
        "css_file": "noto-color-emoji.css",
        "vendor_dir_key": "fonts",
        # Only the flags are served from this font — through the 'LF Flags' face of
        # frontend/static/lf-flags.css, which points at subset 0. The other subsets would be dead
        # weight, and one of them holds digits, '#' and '*'. The user guide draws its flags with the
        # same face and a copy of this same file (mkdocs_src/hooks/lf_flags_font.py).
        "keep_unicode_ranges": ["U+1f1e6-1f1ff"],
    },
    # Every other emoji: the 'LF Emoji' face of frontend/static/lf-flags.css (decision of the developer, 09/12/2026,
    # option B of the emoji analysis). One file holding only the emoji the app and the guide write, so that Windows,
    # Linux and Android draw the same emoji in both; Apple devices keep their own through local(). The source is the
    # Noto COLRv1 font without flags of the noto-emoji release v2.051 (OFL 1.1), pinned by sha256; the output is WOFF
    # (zlib), not WOFF2, because writing WOFF2 needs the Brotli module, which the locked environment does not have.
    "lf-emoji": {
        "type": "emoji-subset",
        "url": "https://raw.githubusercontent.com/googlefonts/noto-emoji/v2.051/fonts/Noto-COLRv1-noflags.ttf",
        "sha256": "469e3b92d63cfc203789f8742f1835b8672c7b5995ab4a832f1699b712a5afcc",
        "target": "lf-emoji.woff",
        "vendor_dir_key": "emoji",
    },
}

# Target directories (keyed by vendor_dir_key)
VENDOR_DIRS = {
    "mkdocs": Path(__file__).parent.parent / "mkdocs_src" / "docs" / "javascripts" / "vendor",
    "fonts": Path(__file__).parent.parent / "frontend" / "static" / "fonts" / "noto-color-emoji",
    "emoji": Path(__file__).parent.parent / "frontend" / "static" / "fonts" / "lf-emoji",
}

#: Which build ships each vendor directory. ``docker`` consumes both, because
#: the image copies ``mkdocs_src/site/`` alongside the frontend bundle.
CONSUMERS = {
    "mkdocs": "mkdocs",
    "fonts": "frontend",
    "emoji": "frontend",
}

# Backward compat alias
MKDOCS_VENDOR_DIR = VENDOR_DIRS["mkdocs"]


def get_file_hash(content: bytes) -> str:
    """Calculate SHA256 hash of content."""
    return hashlib.sha256(content).hexdigest()[:12]


def get_remote_headers(url: str, timeout: int = 10) -> Optional[dict]:
    """Get headers from URL using HEAD request (no download)."""
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "LibreFolio-CacheManager/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return dict(response.headers)
    except Exception:
        return None


def download_file(url: str, timeout: int = 30, ua: str = "LibreFolio-CacheManager/1.0") -> Optional[bytes]:
    """Download file from URL, return content or None on failure."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": ua})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.read()
    except Exception as e:
        print(f"  ⚠️  Failed to download {url}: {e}")
        return None


def load_manifest(vendor_dir: Path) -> dict:
    """Load cache manifest from vendor directory."""
    manifest_path = vendor_dir / CACHE_MANIFEST_FILE
    if manifest_path.exists():
        with suppress(Exception):  # corrupt manifest → treated as no cache
            with open(manifest_path) as f:
                return json.load(f)
    return {"libraries": {}, "versions": []}


def save_manifest(vendor_dir: Path, manifest: dict):
    """Save cache manifest to vendor directory."""
    manifest_path = vendor_dir / CACHE_MANIFEST_FILE
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)


def cleanup_old_versions(vendor_dir: Path, manifest: dict, library_name: str):
    """Remove old versions of a library, keeping MAX_CACHED_VERSIONS."""
    lib_versions = manifest.get("libraries", {}).get(library_name, {}).get("versions", [])

    while len(lib_versions) > MAX_CACHED_VERSIONS:
        old_version = lib_versions.pop(0)  # Remove oldest
        old_dir = vendor_dir / library_name / old_version["hash"]
        if old_dir.exists():
            shutil.rmtree(old_dir)
            print(f"  🗑️  Removed old version: {old_version['hash']}")


def should_skip_check(manifest: dict) -> bool:
    """Check if we should skip the update check based on last check time."""
    last_check = manifest.get("last_check")
    if not last_check:
        return False

    try:
        last_check_dt = datetime.fromisoformat(last_check.replace("Z", "+00:00"))
        if last_check_dt.tzinfo is None:
            last_check_dt = last_check_dt.replace(tzinfo=UTC)
        hours_since = (datetime.now(UTC) - last_check_dt).total_seconds() / 3600
        return hours_since < CACHE_CHECK_INTERVAL_HOURS
    except Exception:
        return False


def _parse_google_fonts_css(css_text: str):
    """
    Parse a Google Fonts CSS response into a list of subsets.

    Returns list of dicts:
      {src_url, unicode_range}
    """
    subsets = []
    # Find each @font-face block
    for match in re.finditer(r"@font-face\s*\{([^}]+)\}", css_text):
        block = match.group(1)
        url_match = re.search(r"src:\s*url\(([^)]+)\)", block)
        range_match = re.search(r"unicode-range:\s*([^;]+);", block)
        if url_match and range_match:
            subsets.append(
                {
                    "src_url": url_match.group(1).strip(),
                    "unicode_range": range_match.group(1).strip(),
                }
            )
    return subsets


def _normalise_unicode_range(unicode_range: str) -> str:
    """Compare unicode-ranges as Google writes them or as a config does: no spaces, lowercase."""
    return re.sub(r"\s+", "", unicode_range).lower()


def _kept_ranges_fingerprint(config: dict) -> Optional[list[str]]:
    """The subsets a font resource keeps, as the manifest stores them (None: every subset)."""
    keep = config.get("keep_unicode_ranges")
    if keep is None:
        return None
    return sorted({_normalise_unicode_range(r) for r in keep})


def _download_font_resource(vendor_dir: Path, manifest: dict, name: str, config: dict, force: bool = False) -> bool:  # noqa: C901 — flat download/manifest pipeline, no nested logic
    """
    Download a Google Fonts resource (CSS + woff2 files).

    Fetches the CSS from Google Fonts, extracts woff2 URLs, downloads each
    subset file, and writes a local CSS with relative paths.

    With ``keep_unicode_ranges`` only the subsets whose unicode-range is in that list are kept,
    numbered from 0 in the order Google serves them. The stored fingerprint of that list is part of
    "already up-to-date", so a changed list rewrites the cache even when Google's CSS did not change.
    Files are written only once every kept subset has downloaded; then the resource's stale
    ``<prefix>.N.woff2`` files are removed.
    """
    print(f"🔤 Checking font {name}...")

    lib_data = manifest.get("libraries", {}).get(name, {})
    current_hash = lib_data.get("current_hash")
    kept_fingerprint = _kept_ranges_fingerprint(config)

    target_dir = vendor_dir
    css_path = target_dir / config["css_file"]
    file_exists = css_path.exists()

    # Fetch CSS from Google Fonts (need a modern User-Agent to get woff2)
    css_bytes = download_file(
        config["css_url"],
        ua="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 " "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    )
    if css_bytes is None:
        if file_exists:
            print("  ⚠️  CSS download failed, keeping cached version")
        else:
            print("  ❌ CSS download failed and no cached version exists")
            _hard_fail(name, "CSS download failed, no cached version")
        return False

    css_text = css_bytes.decode("utf-8")
    css_hash = get_file_hash(css_bytes)

    if current_hash == css_hash and not force and file_exists and lib_data.get("kept_unicode_ranges") == kept_fingerprint:
        print(f"  ✓ Already up-to-date (CSS hash: {css_hash})")
        return False

    # Parse subsets
    subsets = _parse_google_fonts_css(css_text)
    if not subsets:
        print("  ⚠️  No subsets found in Google Fonts CSS")
        if not file_exists:
            _hard_fail(name, "no subsets parsed, no cached version")
        return False

    if kept_fingerprint is not None:
        subsets = [subset for subset in subsets if _normalise_unicode_range(subset["unicode_range"]) in kept_fingerprint]
        if not subsets:
            print(f"  ⚠️  No subset matches keep_unicode_ranges {kept_fingerprint}")
            if not file_exists:
                _hard_fail(name, "no subset matches keep_unicode_ranges, no cached version")
            return False

    print(f"  📋 Found {len(subsets)} subsets")
    target_dir.mkdir(parents=True, exist_ok=True)

    # Download each woff2 file
    prefix = config["file_prefix"]
    local_css_lines = [
        "/*",
        f" * {name} — self-hosted subsets (Google Fonts)",
        " * Auto-downloaded by scripts/update_js_cache.py",
        f" * Source: {config['css_url']}",
        f" * Updated: {datetime.now(UTC).strftime('%Y-%m-%d')}",
        f" * Subsets: {len(subsets)}",
        " */",
        "",
    ]

    total_size = 0
    failed_subsets = 0
    downloaded: list[tuple[str, bytes]] = []
    font_family = " ".join(w.capitalize() for w in name.split("-"))
    for i, subset in enumerate(subsets):
        local_filename = f"{prefix}.{i}.woff2"
        woff2_content = download_file(subset["src_url"])
        if woff2_content is None:
            # I1: a partially cached font renders SOME glyph ranges as fallback
            # letters — the same silent degradation as a missing font. Loud.
            print(f"  ❌ Failed to download subset {i}")
            failed_subsets += 1
            continue

        downloaded.append((local_filename, woff2_content))
        total_size += len(woff2_content)

        # Build CSS block
        local_css_lines.extend(
            [
                f"/* Subset {i} */",
                "@font-face {",
                f"\tfont-family: '{font_family}';",
                "\tfont-style: normal;",
                "\tfont-weight: 400;",
                "\tfont-display: swap;",
                f"\tsrc: url('./{local_filename}') format('woff2');",
                f"\tunicode-range: {subset['unicode_range']};",
                "}",
                "",
            ]
        )

    if failed_subsets:
        # Do not write a partial CSS/manifest: the cached previous version (if
        # any) stays authoritative, and the build learns this is broken.
        _hard_fail(name, f"{failed_subsets}/{len(subsets)} font subsets failed to download")
        return False

    # Every subset is in hand: only now does the cache change.
    for local_filename, woff2_content in downloaded:
        with open(target_dir / local_filename, "wb") as f:
            f.write(woff2_content)
    kept_files = {local_filename for local_filename, _ in downloaded}
    for stale in target_dir.glob(f"{prefix}.*.woff2"):
        if stale.name not in kept_files:
            stale.unlink()
            print(f"  🗑️  Removed stale subset: {stale.name}")

    # Write local CSS
    css_content = "\n".join(local_css_lines) + "\n"
    with open(css_path, "w") as f:
        f.write(css_content)

    # Update manifest
    if "libraries" not in manifest:
        manifest["libraries"] = {}
    if name not in manifest["libraries"]:
        manifest["libraries"][name] = {"versions": []}

    manifest["libraries"][name]["current_hash"] = css_hash
    manifest["libraries"][name]["kept_unicode_ranges"] = kept_fingerprint
    manifest["libraries"][name]["url"] = config["css_url"]
    manifest["libraries"][name]["type"] = "font"
    manifest["libraries"][name]["subset_count"] = len(subsets)
    manifest["libraries"][name]["total_size"] = total_size
    manifest["libraries"][name]["updated_at"] = datetime.now(UTC).isoformat()
    manifest["libraries"][name]["versions"].append(
        {
            "hash": css_hash,
            "downloaded_at": datetime.now(UTC).isoformat(),
            "subset_count": len(subsets),
            "total_size": total_size,
        }
    )

    cleanup_old_versions(vendor_dir, manifest, name)
    print(f"  ✅ Updated {len(subsets)} subsets ({total_size / 1024:.0f} KB total)")
    return True


# ---------------------------------------------------------------------------
# 'LF Emoji': the emoji the app and the guide write, cut from a pinned Noto font
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

#: The tracked file that declares the 'LF Emoji' face. Its unicode-range is the one definition of which characters the
#: face may draw: this script keeps, of the emoji written in the sources, only those inside it.
EMOJI_FACE_CSS = PROJECT_ROOT / "frontend" / "static" / "lf-flags.css"
EMOJI_FACE_FAMILY = "LF Emoji"

#: Where the emoji the user can see are written: the app's sources and its plugins' texts, the offline page, the user
#: guide and its menu, and the changelog the app shows. Tests and vendored files are not read: nobody sees them.
EMOJI_SOURCES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("frontend/src", ("*.svelte", "*.ts", "*.js", "*.json", "*.html", "*.css")),
    ("frontend/static", ("offline.html",)),
    ("backend/app", ("*.py", "*.json")),
    ("mkdocs_src/docs", ("*.md", "*.js", "*.html")),
    ("mkdocs_src/overrides", ("*.html",)),
    ("mkdocs_src", ("mkdocs.yml",)),
    (".", ("CHANGELOG*.md",)),
)
_EMOJI_SOURCE_SKIP = ("node_modules", "vendor", "gallery", "__tests__", "__mocks__")
_EMOJI_SOURCE_SKIP_SUFFIX = (".test.ts", ".test.js", ".spec.ts", ".spec.js")

#: Kept beside the emoji: the joiner and the emoji variation selector, which the sequences need.
_EMOJI_JOINERS = {0x200D, 0xFE0F}

#: Bump when the way the subset is cut changes: the cached file is then rebuilt even if the emoji did not change.
EMOJI_SUBSET_RECIPE = 1


def _parse_unicode_range(value: str) -> set[int]:
    """The code points of a CSS unicode-range value (``U+1F600-1F64F, U+2600``)."""
    points: set[int] = set()
    for part in value.split(","):
        part = part.strip().upper()
        if not part.startswith("U+"):
            raise ValueError(f"unicode-range: {part!r} is not a U+ range")
        first, _, last = part[2:].partition("-")
        points.update(range(int(first, 16), int(last or first, 16) + 1))
    return points


def emoji_face_range(css_path: Optional[Path] = None) -> set[int]:
    """The code points the 'LF Emoji' face may draw, read from its @font-face (exactly one must exist)."""
    css_path = css_path or EMOJI_FACE_CSS  # read at call time, so a test can point it elsewhere
    css = re.sub(r"/\*.*?\*/", "", css_path.read_text(encoding="utf-8"), flags=re.DOTALL)
    faces = [body for body in re.findall(r"@font-face\s*\{([^}]*)\}", css) if re.search(rf"font-family\s*:\s*['\"]{EMOJI_FACE_FAMILY}['\"]", body)]
    if len(faces) != 1:
        raise ValueError(f"{css_path.name}: expected one @font-face of '{EMOJI_FACE_FAMILY}', found {len(faces)}")
    found = re.search(r"unicode-range\s*:\s*([^;]+);", faces[0])
    if not found:
        raise ValueError(f"{css_path.name}: the '{EMOJI_FACE_FAMILY}' face has no unicode-range")
    return _parse_unicode_range(found.group(1))


def _emoji_source_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for base, patterns in EMOJI_SOURCES:
        directory = root / base
        for pattern in patterns:
            # mkdocs.yml and the changelogs sit at the top of their folder; everything else is searched in depth
            found = directory.glob(pattern) if base in ("mkdocs_src", ".") or pattern == "offline.html" else directory.rglob(pattern)
            for path in found:
                relative_parts = path.relative_to(root).parts
                if any(part in _EMOJI_SOURCE_SKIP for part in relative_parts) or path.name.endswith(_EMOJI_SOURCE_SKIP_SUFFIX):
                    continue
                files.append(path)
    return sorted(set(files))


def collect_used_emoji(root: Path, face_range: set[int], font_cmap: Optional[set[int]] = None) -> set[int]:
    """The code points written in the sources that the face may draw (and, with ``font_cmap``, that the font has)."""
    used: set[int] = set()
    for path in _emoji_source_files(root):
        used.update(ord(char) for char in path.read_text(encoding="utf-8", errors="ignore"))
    chosen = (used & face_range) - _EMOJI_JOINERS
    if font_cmap is not None:
        chosen &= font_cmap
    return chosen


def _emoji_set_fingerprint(code_points: set[int], config: dict) -> str:
    text = f"{config['sha256']}|{EMOJI_SUBSET_RECIPE}|" + ",".join(f"{cp:X}" for cp in sorted(code_points))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _subset_emoji_font(source: bytes, code_points: set[int]) -> tuple[bytes, int]:
    """The source font cut to ``code_points`` (sequences of them kept), as WOFF; and how many glyphs it holds."""
    from fontTools import subset  # noqa: PLC0415 — only this resource needs fontTools, and only when it is rebuilt
    from fontTools.ttLib import TTFont  # noqa: PLC0415

    font = TTFont(io.BytesIO(source))
    options = subset.Options()
    options.layout_features = ["*"]  # the ligatures that join ZWJ sequences and the emoji variation forms
    options.name_IDs = ["*"]  # copyright, licence (OFL) and version stay in the file
    options.name_languages = ["*"]
    options.notdef_outline = True
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=sorted(code_points | _EMOJI_JOINERS))
    subsetter.subset(font)
    font.flavor = "woff"
    out = io.BytesIO()
    font.save(out)
    return out.getvalue(), len(font.getGlyphOrder())


def _update_emoji_subset(vendor_dir: Path, manifest: dict, name: str, config: dict, force: bool = False) -> bool:  # noqa: C901 — flat build/manifest pipeline with guard returns
    """
    Build the 'LF Emoji' font: the pinned source cut to the emoji the sources write, inside the face's unicode-range.

    The set is read from the sources on every run (a fraction of a second) and fingerprinted with the source's sha256
    and the recipe: an unchanged fingerprint with the file in place is up to date and asks nothing of the network.
    A changed set downloads the source (checked against the pinned sha256) and rebuilds the file. When that is not
    possible the previous file stays (a new emoji falls back to the system's) — unless there is none, which is a hard
    failure: the build would ship a face whose file is missing.
    """
    print(f"🙂 Checking {name}...")
    lib_data = manifest.get("libraries", {}).get(name, {})
    target = vendor_dir / config["target"]
    face_range = emoji_face_range()
    wanted = collect_used_emoji(PROJECT_ROOT, face_range)
    fingerprint = _emoji_set_fingerprint(wanted, config)

    if not force and target.exists() and lib_data.get("fingerprint") == fingerprint:
        print(f"  ✓ Already up-to-date ({lib_data.get('emoji_count', '?')} emoji, {target.stat().st_size / 1024:.0f} KB)")
        return False

    source = download_file(config["url"], timeout=60)
    if source is None or hashlib.sha256(source).hexdigest() != config["sha256"]:
        reason = "download failed" if source is None else f"the download does not match the pinned sha256 {config['sha256'][:12]}…"
        if target.exists():
            print(f"  ⚠️  {reason}: keeping the cached file (new emoji fall back to the system's)")
            if source is not None:
                _hard_fail(name, reason)
        else:
            print(f"  ❌ {reason}, no cached file")
            _hard_fail(name, f"{reason}, no cached file")
        return False

    from fontTools.ttLib import TTFont  # noqa: PLC0415

    cmap = set(TTFont(io.BytesIO(source)).getBestCmap())
    kept = wanted & cmap
    missing = sorted(wanted - cmap)
    if missing:
        print(f"  ℹ️  {len(missing)} character(s) in range but not in the font (drawn by the next font): " + " ".join(chr(cp) for cp in missing[:20]))
    content, glyphs = _subset_emoji_font(source, kept)

    vendor_dir.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    manifest.setdefault("libraries", {})
    entry = manifest["libraries"].setdefault(name, {"versions": []})
    entry.update(
        {
            "type": "emoji-subset",
            "url": config["url"],
            "sha256": config["sha256"],
            "fingerprint": fingerprint,
            "emoji_count": len(kept),
            "glyph_count": glyphs,
            "size": len(content),
            "updated_at": datetime.now(UTC).isoformat(),
        }
    )
    entry["versions"].append({"hash": fingerprint, "built_at": datetime.now(UTC).isoformat(), "emoji_count": len(kept), "size": len(content)})
    del entry["versions"][:-MAX_CACHED_VERSIONS]
    print(f"  ✅ Built {config['target']}: {len(kept)} emoji, {glyphs} glyphs, {len(content) / 1024:.0f} KB")
    return True


def _sri_of(content: bytes) -> str:
    """The Subresource Integrity string npm publishes for a tarball: ``sha512-`` and the base64 of its SHA-512."""
    return "sha512-" + base64.b64encode(hashlib.sha512(content).digest()).decode()


def _update_npm_esm(vendor_dir: Path, manifest: dict, name: str, config: dict, force: bool = False) -> bool:  # noqa: C901 — flat download/manifest pipeline, no nested logic
    """
    Cache the ES modules of an npm package from its tarball.

    The tarball is served only if its SRI hash is exactly ``config["integrity"]``: anything else is not written, and the
    cached copy, if any, stays. Only the files under ``dist`` that match ``include`` are written (no source maps, no
    types, no other builds), at their path below ``dist``; files of an earlier version that the new one no longer has are
    removed once the new ones are in place. Returns True when the files were written.
    """
    print(f"📦 Checking {name}...")
    lib_data = manifest.get("libraries", {}).get(name, {})
    target_dir = vendor_dir / name
    entry = target_dir / config["entry"]

    if not force and entry.exists() and lib_data.get("integrity") == config["integrity"]:
        print(f"  ✓ Already up-to-date ({lib_data.get('file_count', '?')} files)")
        return False

    content = download_file(config["tarball"], timeout=120)
    if content is None:
        if entry.exists():
            print("  ⚠️  Download failed, keeping cached version")
        else:
            print("  ❌ Download failed and no cached version exists")
            _hard_fail(name, "download failed, no cached version")
        return False
    if _sri_of(content) != config["integrity"]:
        print("  ❌ The download does not match the pinned integrity, keeping what is cached")
        _hard_fail(name, f"the download does not match the pinned integrity {config['integrity'][:19]}…")
        return False

    include = re.compile(config["include"])
    dist = config["dist"]
    files: dict[str, bytes] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
            for member in archive.getmembers():
                if not member.isfile() or not member.name.startswith(dist):
                    continue
                relative = member.name[len(dist) :]
                if ".." in relative.split("/") or not include.fullmatch(relative):
                    continue
                extracted = archive.extractfile(member)
                if extracted is not None:
                    files[relative] = extracted.read()
    except (tarfile.TarError, OSError, EOFError) as error:
        print(f"  ❌ The tarball cannot be read: {error}")
        _hard_fail(name, "the tarball cannot be read")
        return False
    if config["entry"] not in files:
        print(f"  ❌ The tarball has no {config['entry']}")
        _hard_fail(name, f"the tarball has no {config['entry']}")
        return False

    for relative, data in files.items():
        path = target_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    removed = 0
    for stale in [p for p in target_dir.rglob("*") if p.is_file() and p.relative_to(target_dir).as_posix() not in files]:
        stale.unlink()
        removed += 1

    record = manifest.setdefault("libraries", {}).setdefault(name, {"versions": []})
    record.update(
        {
            "type": "npm-esm",
            "url": config["tarball"],
            "integrity": config["integrity"],
            "current_hash": get_file_hash(content),
            "file_count": len(files),
            "size": sum(len(data) for data in files.values()),
            "updated_at": datetime.now(UTC).isoformat(),
        }
    )
    print(f"  ✅ Updated {len(files)} files ({record['size'] / 1024:.0f} KB)" + (f", {removed} removed" if removed else ""))
    return True


def update_library(vendor_dir: Path, manifest: dict, name: str, config: dict, force: bool = False) -> bool:
    """
    Update a single library.

    Returns True if updated, False if already up-to-date.
    Dispatches to type-specific handler (font, emoji subset, npm-esm, else a single file: js or image). A js
    library's companions are checked on every run, whether the script itself changed or not.
    """
    resource_type = config.get("type", "js")
    if resource_type == "font":
        return _download_font_resource(vendor_dir, manifest, name, config, force)
    if resource_type == "emoji-subset":
        return _update_emoji_subset(vendor_dir, manifest, name, config, force)
    if resource_type == "npm-esm":
        return _update_npm_esm(vendor_dir, manifest, name, config, force)
    updated = _update_js_file(vendor_dir, manifest, name, config, force)
    if config.get("companions"):
        updated = _update_companions(vendor_dir, manifest, name, config, force) or updated
    return updated


def _update_js_file(vendor_dir: Path, manifest: dict, name: str, config: dict, force: bool = False) -> bool:  # noqa: C901 — flat update pipeline with guard returns, no nested logic
    """The single-file logic (a script, an image): True if written, False if up to date or not downloadable."""
    print(f"📦 Checking {name}...")

    lib_data = manifest.get("libraries", {}).get(name, {})
    current_hash = lib_data.get("current_hash")
    current_etag = lib_data.get("etag")
    current_size = lib_data.get("size")

    # Check if file exists locally
    target_path = vendor_dir / name / config["target"]
    file_exists = target_path.exists()

    if not force and file_exists and current_hash:
        # Try HEAD request first to check if update needed
        headers = get_remote_headers(config["url"])
        if headers:
            remote_etag = headers.get("ETag") or headers.get("etag")
            remote_size = headers.get("Content-Length") or headers.get("content-length")

            # If ETag matches, no update needed
            if remote_etag and current_etag and remote_etag == current_etag:
                print("  ✓ Already up-to-date (ETag match)")
                return False

            # If size matches and no ETag, likely same file
            if remote_size and current_size and int(remote_size) == current_size and not remote_etag:
                print(f"  ✓ Already up-to-date (size match: {current_size} bytes)")
                return False

    # Download current version
    content = download_file(config["url"])
    if not _usable(config["target"], content):
        if file_exists:
            print("  ⚠️  Download failed, keeping cached version")
        elif config.get("optional"):
            print("  ⚠️  Download failed and no cached version exists: optional, the build goes on without it")
        else:
            print("  ❌ Download failed and no cached version exists")
            _hard_fail(name, "download failed, no cached version")
        return False

    # A library pinned by `sha256` is served only if the download is exactly the file that was reviewed: anything
    # else is not written, and the cached copy, if any, stays (H6-3)
    expected_sha256 = config.get("sha256")
    if expected_sha256 and hashlib.sha256(content).hexdigest() != expected_sha256:
        print("  ❌ The download does not match the pinned sha256, keeping what is cached")
        _hard_fail(name, f"the download does not match the pinned sha256 {expected_sha256[:12]}…")
        return False

    # Calculate hash
    content_hash = get_file_hash(content)

    # Check if we already have this exact version
    if current_hash == content_hash and not force:
        print(f"  ✓ Already up-to-date (hash: {content_hash})")
        return False

    # Create directory structure
    lib_dir = vendor_dir / name
    lib_dir.mkdir(parents=True, exist_ok=True)

    # Save file
    target_path = lib_dir / config["target"]
    with open(target_path, "wb") as f:
        f.write(content)

    # Get headers for ETag storage
    headers = get_remote_headers(config["url"])
    etag = headers.get("ETag") or headers.get("etag") if headers else None

    # Update manifest
    if "libraries" not in manifest:
        manifest["libraries"] = {}

    if name not in manifest["libraries"]:
        manifest["libraries"][name] = {"versions": []}

    manifest["libraries"][name]["current_hash"] = content_hash
    manifest["libraries"][name]["url"] = config["url"]
    manifest["libraries"][name]["size"] = len(content)
    manifest["libraries"][name]["etag"] = etag
    manifest["libraries"][name]["updated_at"] = datetime.now(UTC).isoformat()
    manifest["libraries"][name]["versions"].append({"hash": content_hash, "downloaded_at": datetime.now(UTC).isoformat(), "size": len(content)})

    # Cleanup old versions
    cleanup_old_versions(vendor_dir, manifest, name)

    print(f"  ✅ Updated to version {content_hash}")
    return True


#: A file's first bytes, by extension: an error page served with a 200 must not be cached as a font or an image.
_FILE_SIGNATURES = {".woff": b"wOFF", ".woff2": b"wOF2", ".png": b"\x89PNG\r\n\x1a\n"}


def _usable(file_name: str, content: Optional[bytes]) -> bool:
    if not content:
        return False
    signature = _FILE_SIGNATURES.get(Path(file_name).suffix.lower())
    return signature is None or content.startswith(signature)


def _update_companions(vendor_dir: Path, manifest: dict, name: str, config: dict, force: bool = False) -> bool:  # noqa: C901 — flat download/manifest pipeline, no nested logic
    """
    Download the files a JS library loads from beside itself, as its cached script names them.

    The names come from the script (``companions.pattern``) and the address from
    the library's own URL, so a new version brings its own list. Every file is
    downloaded again when the script changes. A file that cannot be downloaded
    keeps its cached copy; without one, it is a hard failure for the library's
    consumer, as the script is. Files the script no longer names are removed once
    every named one is in place.

    Returns True when a file was written or removed.
    """
    spec = config["companions"]
    script = vendor_dir / name / config["target"]
    if not script.exists():
        return False  # the script's own failure is already recorded
    names = sorted(set(re.findall(spec["pattern"], script.read_text(encoding="utf-8", errors="replace"))))
    if not names:
        _hard_fail(name, f"the cached script names no file like {spec['pattern']}: its companions cannot be listed")
        return False

    lib = manifest.setdefault("libraries", {}).setdefault(name, {"versions": []})
    record = lib.get("companions") or {}
    script_hash = lib.get("current_hash")
    # No record: nothing says which script the files on disk belong to.
    refresh = force or not record or record.get("for_hash") != script_hash
    # An empty dir (or ".") is the script's own folder, never the host's root.
    rel = spec["dir"].strip("/")
    target_dir = vendor_dir / name / rel
    base_url = urllib.parse.urljoin(config["url"], f"{rel}/" if rel else "./")

    files, kept, missing, written = {}, [], [], 0
    for file_name in names:
        path = target_dir / file_name
        if path.exists() and not refresh:
            files[file_name] = record.get("files", {}).get(file_name) or {"hash": get_file_hash(path.read_bytes()), "size": path.stat().st_size}
            continue
        content = download_file(base_url + file_name)
        if not _usable(file_name, content):
            (kept if path.exists() else missing).append(file_name)
            continue
        if not path.exists() or path.read_bytes() != content:
            target_dir.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            written += 1
        files[file_name] = {"hash": get_file_hash(content), "size": len(content)}

    if missing:
        print(f"  ❌ {len(missing)} of {len(names)} companion file(s) not downloaded and not cached")
        _hard_fail(name, f"{len(missing)} of {len(names)} companion file(s) not downloaded, no cached copy: " f"{', '.join(missing)}")
        return written > 0
    removed = 0
    if target_dir.exists():
        # Only what the pattern names is a companion: the folder may hold the script itself, or other files.
        for stale in sorted(p for p in target_dir.iterdir() if p.is_file() and re.fullmatch(spec["pattern"], p.name) and p.name not in names):
            stale.unlink()
            removed += 1
    if kept:
        # Retried on the next run: the record is written only once every file is current.
        print(f"  ⚠️  {len(kept)} companion file(s) not downloaded, keeping the cached copies")
    else:
        lib["companions"] = {"dir": spec["dir"], "for_hash": script_hash, "files": files}
    size_kb = sum(entry["size"] for entry in files.values()) / 1024
    if written or removed:
        print(f"  ✅ Companions: {written} written, {removed} removed ({len(names)} files, {size_kb:.0f} KB)")
    else:
        print(f"  ✓ Companions up-to-date ({len(names)} files, {size_kb:.0f} KB)")
    return bool(written or removed)


def update_all_libraries(force: bool = False, only: Optional[list[str]] = None):
    """Update all configured libraries (with ``only``, just those)."""
    print("=" * 60)
    print("LibreFolio Static Resource Cache Manager")
    print("=" * 60)

    # Ensure all vendor directories exist
    for vendor_dir in VENDOR_DIRS.values():
        vendor_dir.mkdir(parents=True, exist_ok=True)

    # Update each library (each may use a different vendor dir)
    updated_count = 0
    for name, config in LIBRARIES.items():
        if only and name not in only:
            continue
        vendor_dir = VENDOR_DIRS[config.get("vendor_dir_key", "mkdocs")]
        manifest = load_manifest(vendor_dir)
        if update_library(vendor_dir, manifest, name, config, force):
            updated_count += 1
        manifest["last_check"] = datetime.now(UTC).isoformat()
        save_manifest(vendor_dir, manifest)

    print("-" * 60)
    if updated_count > 0:
        print(f"✅ Updated {updated_count} resource(s)")
    else:
        print("✓ All resources up-to-date")
    print("=" * 60)

    return updated_count


def add_arguments(parser) -> None:
    """Add arguments to a parser (reusable for both standalone and subparser)."""
    parser.add_argument("--force", "-f", action="store_true", help="Force re-download even if cached")
    parser.add_argument("--only", action="append", choices=sorted(LIBRARIES), metavar="NAME", help="Only check this resource (repeatable). Default: every resource.")
    parser.add_argument("--required-for", action="append", choices=sorted(set(CONSUMERS.values())), metavar="CONSUMER", help="Only fail for resources this build ships (repeatable). " "Default: every consumer, so a standalone cache refresh " "still reports everything.")


def run_from_args(args) -> int:
    """Execute the command from parsed args."""
    try:
        update_all_libraries(force=getattr(args, "force", False), only=getattr(args, "only", None))
        required = set(getattr(args, "required_for", None) or CONSUMERS.values())
        fatal, deferred = [], []
        for failure in _HARD_FAILURES:
            # An unattributed resource stays fatal everywhere: narrowing may
            # only ever excuse a consumer we positively know does not ship it.
            consumer = getattr(failure, "consumer", None)
            bucket = fatal if consumer is None or consumer in required else deferred
            bucket.append(failure)

        if deferred:
            # Not this build's problem, but never silent: the resource is still
            # missing, and the build that ships it will still stop.
            print("-" * 60)
            print("⚠️  Missing resources that this build does not ship:")
            for failure in deferred:
                print(f"   - {failure}  (needed by: {failure.consumer})")

        if fatal:
            # I1: a build missing a resource it cannot cache is a broken build.
            print("-" * 60)
            print("❌ Resource cache incomplete — the build would ship without these:")
            for failure in fatal:
                print(f"   - {failure}")
            return 1
        return 0
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted")
        return 1
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="JS Library Cache Manager", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    add_arguments(parser)
    args = parser.parse_args()
    sys.exit(run_from_args(args))


def register_subparser(subparsers) -> None:
    """Register as subparser for dev.py integration."""
    p = subparsers.add_parser("cache", help="📦 Cache management")
    cache_sub = p.add_subparsers(dest="cache_cmd", metavar="action")

    js_p = cache_sub.add_parser("js", help="Update JS library cache")
    add_arguments(js_p)
    js_p.set_defaults(func=run_from_args)


if __name__ == "__main__":
    main()
