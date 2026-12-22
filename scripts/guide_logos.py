#!/usr/bin/env python3
"""Keep the guide's own copies of the bank, broker and data-source logos its pages show.

The pages write the real address of a logo in an ``<img>``. The copies live in ``mkdocs_src/docs/static/logos/``, in the
repository, so that opening a page of the guide tells none of those sites; ``logos.json`` there maps each address to its
file, and lists under ``refused`` the sites that do not give their image to a script (they are not asked again, and never
worked around). ``mkdocs_src/hooks/guide_logos.py`` points the built pages at the copies.

* no option: download what is missing (the docs build does this);
* ``--update``: download everything again, the refused addresses too;
* ``--check``: say what is missing or no longer used, without the network.

A failed download never fails: the guide builds without that logo. What comes down is untrusted data: its type is read
from its first bytes, its size is capped, and an SVG that could do anything but draw is refused. Nothing is ever deleted
for being unused: a guide built earlier asks the public site for that file.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import html
import http.client
import io
import json
import os
import re
import tempfile
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = PROJECT_ROOT / "mkdocs_src" / "docs"
LOGOS_DIR = DOCS_DIR / "static" / "logos"

MANIFEST_NAME = "logos.json"
MAX_BYTES = 512 * 1024
TIMEOUT_SECONDS = 15
# A browser's name: some sites (Bank of England, Schwab) refuse anything else. It says nothing about who asks.
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0"

KINDS = ("png", "jpg", "gif", "webp", "ico", "svg")

_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
_CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
IMG_TAG = re.compile(r"""<img\b(?:[^>"']|"[^"]*"|'[^']*')*>""", re.IGNORECASE)
SRC_ATTRIBUTE = re.compile(r"""(?<![\w-])src\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)

_SVG_PROLOG = re.compile(r"\A(?:\s+|<\?xml\s[^>]*\?>|<!--.*?-->)*", re.DOTALL)
# Anything in an SVG that runs, declares or fetches: scripts, DOCTYPE and entities, event handlers, foreign content,
# and references that leave the file (only "#id" and embedded images stay).
_UNSAFE_SVG = re.compile(
    r"<\s*(?:[\w.-]+:)?(?:script|foreignObject)\b"
    r"|<!\s*(?:DOCTYPE|ENTITY)"
    r"|<\?xml-stylesheet"
    r"""|[\s/"']on[a-z]+\s*="""
    r"|javascript\s*:"
    r"|@import"
    r"""|(?:href|src)\s*=\s*(?:"(?!\s*(?:#|data:image/))|'(?!\s*(?:#|data:image/)))"""
    r"""|url\(\s*["']?(?!\s*(?:["']\s*)?(?:#|data:image/))""",
    re.IGNORECASE,
)


class Refused(Exception):
    """The site answered, and will answer the same tomorrow: no image for this address."""


class Unavailable(Exception):
    """The site could not be reached this time."""


@dataclass
class SyncReport:
    downloaded: list[str] = field(default_factory=list)
    refused: list[str] = field(default_factory=list)
    unavailable: list[str] = field(default_factory=list)


@dataclass
class CheckReport:
    missing: list[str] = field(default_factory=list)
    unused: list[str] = field(default_factory=list)


def logo_address(src: str) -> str | None:
    """The address of an external ``src`` as the manifest writes it, or ``None`` for a file of the guide itself."""
    address = html.unescape(src).strip()
    if address.startswith("//"):
        address = "https:" + address
    return address if urlsplit(address).scheme in ("http", "https") else None


def _without_code(text: str) -> str:
    """The Markdown without its fenced blocks, code spans and comments: an example of an ``<img>`` is not an image."""
    kept: list[str] = []
    fence = ""
    for line in text.splitlines():
        match = _FENCE.match(line)
        if fence:
            if match and match.group(1).startswith(fence) and not line.strip().strip(fence[0]):
                fence = ""
            continue
        if match:
            fence = match.group(1)
            continue
        kept.append(_CODE_SPAN.sub("", line))
    return _COMMENT.sub("", "\n".join(kept))


def collect_logo_urls(docs_dir: Path) -> list[str]:
    """Every external image address the pages under ``docs_dir`` show, sorted."""
    addresses: set[str] = set()
    for page in Path(docs_dir).rglob("*.md"):
        for tag in IMG_TAG.findall(_without_code(page.read_text(encoding="utf-8"))):
            src = SRC_ATTRIBUTE.search(tag)
            address = logo_address(src.group(1) if src.group(1) is not None else src.group(2)) if src else None
            if address:
                addresses.add(address)
    return sorted(addresses)


def logo_filename(url: str, kind: str | None = None) -> str:
    """The file of a logo, computable from its address: a guide can ask the public site for a copy made after it.

    ``kind`` is what the content turned out to be. A browser draws a raster image whatever its extension says, but an SVG
    only under ``.svg``: that is the one case where the content overrides the extension of the address.
    """
    parts = urlsplit(url)
    host = (parts.hostname or "logo").removeprefix("www.")
    slug = re.sub(r"[^a-z0-9]+", "-", host.lower()).strip("-")[:40] or "logo"
    extension = PurePosixPath(parts.path).suffix.lower().lstrip(".").replace("jpeg", "jpg")
    if extension not in KINDS:
        extension = "ico"
    if kind and (kind == "svg") != (extension == "svg"):
        extension = kind
    return f"{slug}-{hashlib.sha256(url.encode('utf-8')).hexdigest()[:8]}.{extension}"


def _is_safe_svg(data: bytes) -> bool:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return False
    root = text[_SVG_PROLOG.match(text).end() :]
    return bool(re.match(r"<svg[\s/>]", root)) and not _UNSAFE_SVG.search(text)


def sniff_image(data: bytes) -> str | None:
    """What ``data`` is, from its first bytes: one of ``KINDS``, or ``None`` when it is not an image we keep."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith(b"\x00\x00\x01\x00"):
        return "ico"
    return "svg" if _is_safe_svg(data) else None


def fetch_logo(url: str, timeout: float = TIMEOUT_SECONDS) -> bytes:
    """One request for ``url``; no cookies, no referrer, never more than ``MAX_BYTES``."""
    headers = {"User-Agent": USER_AGENT, "Accept": "image/webp,image/png,image/svg+xml,image/*;q=0.8,*/*;q=0.5", "Accept-Encoding": "identity"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as response:
            if url.startswith("https:") and not response.geturl().startswith("https:"):
                raise Refused("redirected away from https")
            data = response.read(MAX_BYTES + 1)
            # Some servers compress although asked not to.
            if response.headers.get("Content-Encoding", "").lower() == "gzip":
                data = gzip.GzipFile(fileobj=io.BytesIO(data)).read(MAX_BYTES + 1)
    except urllib.error.HTTPError as error:
        if error.code >= 500 or error.code in (408, 429):
            raise Unavailable(f"HTTP {error.code}") from error
        raise Refused(f"HTTP {error.code}") from error
    except (OSError, EOFError, zlib.error, http.client.HTTPException) as error:
        raise Unavailable(type(error).__name__) from error
    except ValueError as error:
        raise Refused("not a valid address") from error
    if len(data) > MAX_BYTES:
        raise Refused(f"larger than {MAX_BYTES // 1024} KB")
    return data


def load_manifest(logos_dir: Path) -> dict:
    path = Path(logos_dir) / MANIFEST_NAME
    manifest = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    manifest.setdefault("logos", {})
    manifest.setdefault("refused", {})
    return manifest


def _write_atomically(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def _save_manifest(logos_dir: Path, manifest: dict) -> None:
    """Written only when it says something new, so that a build leaves the repository alone."""
    path = Path(logos_dir) / MANIFEST_NAME
    text = json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        _write_atomically(path, text.encode("utf-8"))


def _copy_of(logos_dir: Path, entry: dict | None) -> Path | None:
    path = Path(logos_dir) / entry["file"] if entry else None
    return path if path and path.is_file() else None


def _download(url: str) -> tuple[bytes, str]:
    data = fetch_logo(url)
    kind = sniff_image(data)
    if kind is None:
        raise Refused("not an image that is safe to keep")
    return data, kind


def _remember_refusal(manifest: dict, url: str, reason: str, today: str) -> None:
    """Note an address that has no copy and will not get one; the date moves only when the reason does."""
    manifest["logos"].pop(url, None)
    if manifest["refused"].get(url, {}).get("reason") != reason:
        manifest["refused"][url] = {"reason": reason, "date": today}


def _keep(logos_dir: Path, manifest: dict, url: str, data: bytes, kind: str, today: str) -> bool:
    """Write the copy of ``url``; ``False`` when the one already there is the same."""
    manifest["refused"].pop(url, None)
    entry = manifest["logos"].get(url)
    copy = _copy_of(logos_dir, entry)
    name = logo_filename(url, kind)
    digest = hashlib.sha256(data).hexdigest()
    if copy and copy.name == name and hashlib.sha256(copy.read_bytes()).hexdigest() == digest:
        return False
    _write_atomically(logos_dir / name, data)
    if copy and copy.name != name:
        copy.unlink()
    manifest["logos"][url] = {"file": name, "sha256": digest, "date": today}
    return True


def sync_logos(docs_dir: Path, logos_dir: Path, *, update: bool = False) -> SyncReport:
    """Download what the pages show and ``logos_dir`` lacks; with ``update``, everything again.

    A refusal is remembered in the manifest, an unreachable site is not; a copy already there is never replaced by a
    failure.
    """
    logos_dir = Path(logos_dir)
    manifest = load_manifest(logos_dir)
    loaded = json.dumps(manifest, sort_keys=True)
    today = datetime.date.today().isoformat()
    report = SyncReport()
    for url in collect_logo_urls(docs_dir):
        has_copy = _copy_of(logos_dir, manifest["logos"].get(url)) is not None
        if not update and (has_copy or url in manifest["refused"]):
            continue
        try:
            data, kind = _download(url)
        except Unavailable as error:
            report.unavailable.append(url)
            print(f"  ⚠️  {url}: not reached ({error})")
        except Refused as error:
            report.refused.append(url)
            print(f"  ⚠️  {url}: refused ({error})")
            if not has_copy:
                _remember_refusal(manifest, url, str(error), today)
        else:
            if _keep(logos_dir, manifest, url, data, kind, today):
                report.downloaded.append(url)
                # Saved after each logo: an interrupted run keeps what it has.
                _save_manifest(logos_dir, manifest)
    if json.dumps(manifest, sort_keys=True) != loaded:
        _save_manifest(logos_dir, manifest)
    return report


def check_logos(docs_dir: Path, logos_dir: Path) -> CheckReport:
    """What the pages show and have no copy (and no refusal), and what is kept and no page shows."""
    addresses = collect_logo_urls(docs_dir)
    manifest = load_manifest(logos_dir)
    missing = [url for url in addresses if url not in manifest["refused"] and not _copy_of(logos_dir, manifest["logos"].get(url))]
    unused = sorted((set(manifest["logos"]) | set(manifest["refused"])) - set(addresses))
    return CheckReport(missing=missing, unused=unused)


def main(argv: list[str] | None = None, *, docs_dir: Path = DOCS_DIR, logos_dir: Path = LOGOS_DIR) -> int:
    parser = argparse.ArgumentParser(description="The guide's own copies of the logos its pages show.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--update", action="store_true", help="download every logo again, the refused ones too")
    mode.add_argument("--check", action="store_true", help="list what is missing or unused, without the network")
    args = parser.parse_args(argv)

    if args.check:
        result = check_logos(docs_dir, logos_dir)
        for url in result.missing:
            print(f"  ❌ no copy: {url}")
        for url in result.unused:
            print(f"  ⚠️  no page shows it any more: {url}")
        print(f"Guide logos: {len(result.missing)} missing, {len(result.unused)} unused")
        return 1 if result.missing else 0

    try:
        report = sync_logos(docs_dir, logos_dir, update=args.update)
    except Exception as error:  # noqa: BLE001 — a logo never fails the docs build
        print(f"  ⚠️  Guide logos not updated: {type(error).__name__}: {error}")
        return 0
    if report.downloaded or report.refused or report.unavailable:
        print(f"Guide logos: {len(report.downloaded)} downloaded, {len(report.refused)} refused, {len(report.unavailable)} not reached")
    if report.downloaded:
        print(f"  New files in {Path(logos_dir)}: review and commit them.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
