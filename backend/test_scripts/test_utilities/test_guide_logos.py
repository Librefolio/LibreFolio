"""Guide logos: the guide holds its own copies of the bank and broker logos it shows, so a reader contacts no third-party site.

The pages of ``mkdocs_src/docs`` cite logos by their address on the owner's site. ``scripts/guide_logos.py`` downloads them
into ``docs/static/logos/`` (with a manifest, ``logos.json``), and the MkDocs hook ``mkdocs_src/hooks/guide_logos.py``
points the built pages at those copies. This file pins:

* ``collect_logo_urls``: the external ``<img src>`` of every Markdown page, once each, code examples ignored;
* ``logo_filename`` and ``sniff_image``: a stable file name, and only real images, never an HTML page or an active SVG;
* ``sync_logos``: one request per missing address; a definitive refusal is remembered, a transient error is not; a failed
  update keeps the old copy; a run with nothing to do touches neither the network nor the manifest;
* ``check_logos`` and ``main``: ``--check`` reports what is missing; a download run never fails the build;
* the hook: each logo served from the site, with the public copy and then the original address as fallbacks, links untouched;
* the repository: every cited logo is downloaded or refused, every file matches the manifest, no Google favicon proxy;
* emoji: no page writes a shortcode that the site renders as an image of another site (``:rocket:`` becomes an ``<img>``
  from cdn.jsdelivr.net: the page writes the character itself); Material's icons are inline SVG and stay; in the built
  site (when there is one) the «Support the Project» page of every language asks cdn.jsdelivr.net for no image.

PURE: strings and files under ``tmp_path``, the script and the hook loaded by path, and a fake logo site on an ephemeral
port of 127.0.0.1. Reads ``mkdocs_src/`` (read only), the built ``site/`` included when there is one. No DB, no LibreFolio
server, no internet, no writes outside ``tmp_path``.
"""

from __future__ import annotations

import functools
import hashlib
import importlib.util
import inspect
import json
import os
import posixpath
import re
import socket
import struct
import sys
import threading
import urllib.request
import zlib
from collections import Counter
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import ModuleType
from urllib.parse import urlsplit

import markdown
import pytest
from lxml import html as lxml_html
from material.extensions.emoji import to_svg, twemoji

from scripts.cli_base import docs_site_is_whole

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MKDOCS_SRC = PROJECT_ROOT / "mkdocs_src"
DOCS = MKDOCS_SRC / "docs"
LOGOS = DOCS / "static" / "logos"
SCRIPT = PROJECT_ROOT / "scripts" / "guide_logos.py"
HOOK_ENTRY = "hooks/guide_logos.py"
HOOK = MKDOCS_SRC / HOOK_ENTRY
FALLBACK_SCRIPT = "javascripts/logo-fallback.js"
PUBLIC = "https://librefolio.github.io/LibreFolio/"
SITE = MKDOCS_SRC / "site"
EMOJI_HOST = "cdn.jsdelivr.net"

needs_built_site = pytest.mark.skipif(not docs_site_is_whole(PROJECT_ROOT), reason="the docs are not built here, or their last build did not finish: run ./dev.py mkdocs build")


def load(path: Path, name: str) -> ModuleType:
    assert path.is_file(), f"{path.relative_to(PROJECT_ROOT)} does not exist"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # before exec_module: dataclasses look their module up there
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def logos() -> ModuleType:
    """``scripts/guide_logos.py``."""
    return load(SCRIPT, "guide_logos_script_under_test")


@pytest.fixture(scope="module")
def hook() -> ModuleType:
    """``mkdocs_src/hooks/guide_logos.py``."""
    return load(HOOK, "guide_logos_hook_under_test")


# ---------------------------------------------------------------------------
# images
# ---------------------------------------------------------------------------


def png_bytes(shade: int = 0) -> bytes:
    """A real 1x1 grey PNG; ``shade`` makes two of them differ."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(bytes([0, shade]))) + chunk(b"IEND", b"")


PNG = png_bytes()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"><rect width="1" height="1"/></svg>'
SCRIPTED_SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
HTML_PAGE = b"<!DOCTYPE html>\n<html><head><title>Not found</title></head><body><p>No logo here</p></body></html>"


def svg_with(inner: str = "", attributes: str = "") -> bytes:
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" {attributes}>{inner}</svg>'.encode()


# ---------------------------------------------------------------------------
# the fake logo site
# ---------------------------------------------------------------------------


@dataclass
class Reply:
    status: int = 200
    content_type: str = "image/png"
    body: bytes = PNG
    send_length: bool = True
    drop: bool = False  # close the connection without answering


class FakeSite:
    """A logo site on 127.0.0.1 that counts the requests of each path."""

    def __init__(self) -> None:
        self.replies: dict[str, Reply] = {}
        self.requests: Counter[str] = Counter()
        self.agents: list[str] = []
        site = self

        class Handler(BaseHTTPRequestHandler):
            def answer(self, with_body: bool) -> None:
                site.requests[self.path] += 1
                site.agents.append(self.headers.get("User-Agent", ""))
                reply = site.replies.get(self.path, Reply(404, "text/html", HTML_PAGE))
                if reply.drop:
                    self.close_connection = True
                    return
                try:
                    self.send_response(reply.status)
                    self.send_header("Content-Type", reply.content_type)
                    if reply.send_length:
                        self.send_header("Content-Length", str(len(reply.body)))
                    self.end_headers()
                    if with_body:
                        self.wfile.write(reply.body)
                except (BrokenPipeError, ConnectionResetError):
                    pass  # the downloader stops reading a body that is too large

            def do_GET(self) -> None:
                self.answer(True)

            def do_HEAD(self) -> None:
                self.answer(False)

            def log_message(self, format: str, *args) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        self.thread.start()

    def url(self, path: str) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}{path}"

    def serve(self, path: str, reply: Reply | None = None) -> str:
        self.replies[path] = reply or Reply()
        return self.url(path)

    @property
    def total(self) -> int:
        return sum(self.requests.values())

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


@pytest.fixture
def site(monkeypatch):
    for name in ("http_proxy", "https_proxy", "all_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setattr(urllib.request, "_opener", None)  # an opener built earlier keeps the proxies it read then
    fake = FakeSite()
    yield fake
    fake.close()


@dataclass
class Folders:
    docs: Path
    logos: Path

    def cite(self, *urls: str, page: str = "page.md") -> None:
        (self.docs / page).write_text("".join(f'<img src="{url}" alt="">\n\n' for url in urls), encoding="utf-8")

    @property
    def manifest_path(self) -> Path:
        return self.logos / "logos.json"

    def manifest(self) -> dict:
        return json.loads(self.manifest_path.read_text(encoding="utf-8"))

    def section(self, name: str) -> dict:
        """One section of the manifest; empty when the run wrote no manifest at all."""
        return self.manifest()[name] if self.manifest_path.is_file() else {}

    def images(self) -> list[str]:
        return sorted(path.name for path in self.logos.iterdir() if path.name != "logos.json") if self.logos.is_dir() else []


@pytest.fixture
def folders(tmp_path) -> Folders:
    docs = tmp_path / "docs"
    docs.mkdir()
    return Folders(docs=docs, logos=docs / "static" / "logos")


def closed_port_url() -> str:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    return f"http://127.0.0.1:{port}/logo.png"


def make_old(path: Path) -> tuple[bytes, int]:
    """Date the file in the past, so any rewrite changes its mtime; returns its bytes and mtime."""
    os.utime(path, ns=(1_000_000_000_000_000_000, 1_000_000_000_000_000_000))
    return path.read_bytes(), path.stat().st_mtime_ns


# ---------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------


def test_the_constants(logos):
    assert logos.MANIFEST_NAME == "logos.json"
    assert logos.MAX_BYTES == 512 * 1024
    assert logos.USER_AGENT.startswith("Mozilla/")
    for forbidden in ("librefolio", "python", "@"):
        assert forbidden not in logos.USER_AGENT.lower(), f"the User-Agent names {forbidden!r}"


# ---------------------------------------------------------------------------
# collect_logo_urls
# ---------------------------------------------------------------------------


class TestCollect:
    def test_external_images_of_every_page_sorted_and_once(self, logos, tmp_path):
        (tmp_path / "user" / "fx").mkdir(parents=True)
        (tmp_path / "index.md").write_text('<img src="https://b.example/b.png" alt="B">\n', encoding="utf-8")
        (tmp_path / "user" / "fx" / "ecb.en.md").write_text(
            "| Bank |\n|---|\n| <img alt='A' width='24' src='http://a.example/a.ico'> [A](https://a.example/) |\n\n<img\n    src=\"https://b.example/b.png\"\n    width=\"24\">\n",
            encoding="utf-8",
        )

        assert logos.collect_logo_urls(tmp_path) == ["http://a.example/a.ico", "https://b.example/b.png"]

    def test_protocol_relative_becomes_https_and_entities_are_unescaped(self, logos, tmp_path):
        (tmp_path / "p.md").write_text('<img src="//c.example/c.png">\n<img src="https://g.example/favicons?domain=delta.app&amp;sz=64">\n', encoding="utf-8")

        assert logos.collect_logo_urls(tmp_path) == ["https://c.example/c.png", "https://g.example/favicons?domain=delta.app&sz=64"]

    def test_relative_images_links_and_other_files_are_ignored(self, logos, tmp_path):
        (tmp_path / "p.md").write_text(
            '<img src="../static/logo.png">\n<img src="/static/logo.png">\n<img data-src="https://lazy.example/l.png">\n' '<a href="https://link.example/page.png">link</a>\n[md](https://md.example/x)\n<img src="https://yes.example/y.png">\n',
            encoding="utf-8",
        )
        (tmp_path / "p.html").write_text('<img src="https://html.example/h.png">\n', encoding="utf-8")

        assert logos.collect_logo_urls(tmp_path) == ["https://yes.example/y.png"]

    def test_images_in_code_are_ignored(self, logos, tmp_path):
        def img(name: str) -> str:
            return f'<img src="https://{name}.example/x.png">'

        page = "\n".join(
            [
                img("before"),
                "",
                "```html",
                img("backticks"),
                "```",
                "",
                "~~~",
                img("tildes"),
                "~~~",
                "",
                "- an item:",
                "",
                "    ```python",
                f"    return '{img('indented')}'",
                "    ```",
                "",
                "````markdown",
                "```html",
                img("nested"),
                "```",
                img("still-nested"),
                "````",
                "",
                f"Write `{img('inline')}` or ``a ` {img('double')}`` in the page.",
                "",
                img("after"),
                "",
            ]
        )
        (tmp_path / "p.md").write_text(page, encoding="utf-8")

        assert logos.collect_logo_urls(tmp_path) == ["https://after.example/x.png", "https://before.example/x.png"]


# ---------------------------------------------------------------------------
# logo_filename and sniff_image
# ---------------------------------------------------------------------------


def digest(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:8]


class TestFilename:
    def test_host_slug_hash_and_extension(self, logos):
        url = "https://www.ECB.europa.eu/shared/img/logo.png"

        name = logos.logo_filename(url)

        match = re.fullmatch(r"([a-z0-9-]+)-([0-9a-f]{8})\.png", name)
        assert match, f"unexpected name: {name}"
        assert match.group(1).startswith("ecb") and "europa" in match.group(1)
        assert match.group(2) == digest(url)
        assert logos.logo_filename(url) == name

    def test_two_addresses_of_one_host_get_two_names(self, logos):
        assert logos.logo_filename("https://a.example/one.png") != logos.logo_filename("https://a.example/two.png")

    @pytest.mark.parametrize(
        ("path", "ext"),
        [
            ("/a.png", "png"),
            ("/a.jpg", "jpg"),
            ("/a.gif", "gif"),
            ("/a.webp", "webp"),
            ("/a.ico", "ico"),
            ("/a.svg", "svg"),
            ("/a.png?v=2.svg", "png"),
            ("/favicons?domain=a.png", "ico"),
            ("/logo", "ico"),
            ("/", "ico"),
            ("/a.php", "ico"),
        ],
    )
    def test_the_extension_comes_from_the_path(self, logos, path, ext):
        assert logos.logo_filename(f"https://a.example{path}").endswith(f".{ext}")

    @pytest.mark.parametrize(
        ("path", "kind", "ext"),
        [
            ("/a.png", "svg", "svg"),
            ("/a.svg", "png", "png"),
            ("/a.ico", "svg", "svg"),
            ("/logo", "svg", "svg"),
            ("/a.svg", "svg", "svg"),
            ("/a.ico", "png", "ico"),
            ("/a.png", "jpg", "png"),
            ("/logo", "png", "ico"),
        ],
    )
    def test_the_kind_overrides_only_when_one_side_is_svg(self, logos, path, kind, ext):
        assert logos.logo_filename(f"https://a.example{path}", kind).endswith(f".{ext}")


class TestSniff:
    @pytest.mark.parametrize(
        ("data", "kind"),
        [
            (PNG, "png"),
            (b"\xff\xd8\xff\xe0\x00\x10JFIF\x00", "jpg"),
            (b"GIF89a\x01\x00\x01\x00", "gif"),
            (b"GIF87a\x01\x00\x01\x00", "gif"),
            (b"RIFF\x24\x00\x00\x00WEBPVP8 ", "webp"),
            (b"\x00\x00\x01\x00\x01\x00\x10\x10", "ico"),
            (SVG, "svg"),
            (b'<?xml version="1.0" encoding="UTF-8"?>\n' + SVG, "svg"),
        ],
        ids=["png", "jpg", "gif89", "gif87", "webp", "ico", "svg", "svg-xml-declaration"],
    )
    def test_images_are_recognised(self, logos, data, kind):
        assert logos.sniff_image(data) == kind

    def test_an_svg_with_internal_references_is_accepted(self, logos):
        data = svg_with('<defs><path id="a"/><linearGradient id="g"/></defs><use href="#a"/><use xlink:href="#a" fill="url(#g)"/>', 'version="1.1"')

        assert logos.sniff_image(data) == "svg"

    @pytest.mark.parametrize(
        "data",
        [b"", b"just some text", HTML_PAGE, b"<html><body><svg></svg></body></html>", b"RIFF\x24\x00\x00\x00WAVEfmt ", b'{"error": "not found"}'],
        ids=["empty", "text", "html", "html-with-svg", "riff-wave", "json"],
    )
    def test_what_is_not_an_image_is_refused(self, logos, data):
        assert logos.sniff_image(data) is None

    @pytest.mark.parametrize(
        "data",
        [
            SCRIPTED_SVG,
            svg_with("<g>" + "<path d='M0 0'/>" * 500 + "</g><script>alert(1)</script>"),
            b'<?xml version="1.0"?><!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">' + SVG,
            b'<?xml version="1.0"?><!ENTITY x "y">' + SVG,
            svg_with(attributes='onload="alert(1)"'),
            svg_with("<rect onclick='alert(1)'/>"),
            svg_with('<a href="javascript:alert(1)"><rect/></a>'),
            svg_with("<foreignObject><p>x</p></foreignObject>"),
            svg_with('<image href="http://other.example/x.png"/>'),
            svg_with('<image xlink:href="https://other.example/x.png"/>'),
            svg_with('<rect style="fill: url(http://other.example/p.svg#g)"/>'),
            svg_with('<style>@import "other.css";</style>'),
        ],
        ids=["script", "late-script", "doctype", "entity", "onload", "onclick", "javascript", "foreignobject", "href", "xlink-href", "css-url", "css-import"],
    )
    def test_an_active_or_leaking_svg_is_refused(self, logos, data):
        assert logos.sniff_image(data) is None


# ---------------------------------------------------------------------------
# sync_logos
# ---------------------------------------------------------------------------


class TestSync:
    def test_a_good_logo_is_downloaded_and_listed(self, logos, site, folders):
        url = site.serve("/logo.png")
        folders.cite(url)

        report = logos.sync_logos(folders.docs, folders.logos)

        assert (list(report.downloaded), list(report.refused), list(report.unavailable)) == ([url], [], [])
        name = logos.logo_filename(url, "png")
        assert (folders.logos / name).read_bytes() == PNG
        manifest = folders.manifest()
        entry = manifest["logos"][url]
        assert entry["file"] == name and entry["sha256"] == hashlib.sha256(PNG).hexdigest()
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", entry["date"])
        assert manifest["refused"] == {}
        assert site.requests["/logo.png"] == 1
        assert site.agents == [logos.USER_AGENT]

    def test_the_name_follows_what_the_bytes_are(self, logos, site, folders):
        url = site.serve("/favicon.ico", Reply(content_type="image/x-icon", body=SVG))
        folders.cite(url)

        logos.sync_logos(folders.docs, folders.logos)

        assert folders.images() == [logos.logo_filename(url, "svg")]
        assert folders.images()[0].endswith(".svg")

    def test_a_body_of_exactly_the_limit_is_accepted(self, logos, site, folders):
        body = PNG + b"\0" * (logos.MAX_BYTES - len(PNG))
        url = site.serve("/big.png", Reply(body=body))
        folders.cite(url)

        report = logos.sync_logos(folders.docs, folders.logos)

        assert list(report.downloaded) == [url]
        assert (folders.logos / folders.manifest()["logos"][url]["file"]).stat().st_size == logos.MAX_BYTES

    @pytest.mark.parametrize("case", ["403", "404", "410", "html-page", "scripted-svg", "too-large", "too-large-without-length"])
    def test_a_definitive_refusal_is_remembered(self, logos, site, folders, case):
        oversized = PNG + b"\0" * (logos.MAX_BYTES + 1 - len(PNG))
        reply = {
            "403": Reply(403, "text/html", HTML_PAGE),
            "404": Reply(404, "text/html", HTML_PAGE),
            "410": Reply(410, "text/html", HTML_PAGE),
            "html-page": Reply(200, "image/png", HTML_PAGE),
            "scripted-svg": Reply(200, "image/svg+xml", SCRIPTED_SVG),
            "too-large": Reply(body=oversized),
            "too-large-without-length": Reply(body=oversized, send_length=False),
        }[case]
        url = site.serve("/logo.png", reply)
        folders.cite(url)

        first = logos.sync_logos(folders.docs, folders.logos)
        second = logos.sync_logos(folders.docs, folders.logos)

        assert (list(first.downloaded), list(first.refused), list(first.unavailable)) == ([], [url], [])
        assert list(second.downloaded) == []
        refused = folders.manifest()["refused"][url]
        assert refused["reason"] and re.fullmatch(r"\d{4}-\d{2}-\d{2}", refused["date"])
        assert url not in folders.manifest()["logos"]
        assert folders.images() == []
        assert site.requests["/logo.png"] == 1

    @pytest.mark.parametrize("reply", [Reply(500), Reply(502), Reply(503), Reply(drop=True)], ids=["500", "502", "503", "dropped-connection"])
    def test_a_transient_error_writes_nothing_and_is_asked_again(self, logos, site, folders, reply):
        url = site.serve("/logo.png", reply)
        folders.cite(url)

        first = logos.sync_logos(folders.docs, folders.logos)

        assert (list(first.downloaded), list(first.refused), list(first.unavailable)) == ([], [], [url])
        assert url not in folders.section("logos") and url not in folders.section("refused")
        assert folders.images() == []
        assert site.requests["/logo.png"] == 1  # no retry

        logos.sync_logos(folders.docs, folders.logos)
        assert site.requests["/logo.png"] == 2

        site.serve("/logo.png")
        assert list(logos.sync_logos(folders.docs, folders.logos).downloaded) == [url]

    def test_an_unreachable_host_is_transient(self, logos, site, folders):
        url = closed_port_url()
        folders.cite(url)

        report = logos.sync_logos(folders.docs, folders.logos)

        assert list(report.unavailable) == [url]
        assert url not in folders.section("logos") and url not in folders.section("refused")

    def test_a_run_with_nothing_missing_does_nothing(self, logos, site, folders):
        folders.cite(site.serve("/a.png"), site.serve("/b.png"), site.url("/gone.png"))
        logos.sync_logos(folders.docs, folders.logos)
        assert dict(site.requests) == {"/a.png": 1, "/b.png": 1, "/gone.png": 1}
        before = make_old(folders.manifest_path)

        report = logos.sync_logos(folders.docs, folders.logos)

        assert list(report.downloaded) == []
        assert site.total == 3
        assert (folders.manifest_path.read_bytes(), folders.manifest_path.stat().st_mtime_ns) == before

    def test_only_what_is_missing_is_downloaded(self, logos, site, folders):
        first, second = site.serve("/a.png"), site.serve("/b.png", Reply(body=png_bytes(1)))
        folders.cite(first)
        logos.sync_logos(folders.docs, folders.logos)
        folders.cite(second, page="more.md")

        report = logos.sync_logos(folders.docs, folders.logos)

        assert list(report.downloaded) == [second]
        assert dict(site.requests) == {"/a.png": 1, "/b.png": 1}
        assert set(folders.manifest()["logos"]) == {first, second}

    def test_a_listed_logo_whose_file_is_gone_is_downloaded_again(self, logos, site, folders):
        url = site.serve("/a.png")
        folders.cite(url)
        logos.sync_logos(folders.docs, folders.logos)
        (folders.logos / folders.manifest()["logos"][url]["file"]).unlink()

        report = logos.sync_logos(folders.docs, folders.logos)

        assert list(report.downloaded) == [url]
        assert (folders.logos / folders.manifest()["logos"][url]["file"]).read_bytes() == PNG

    def test_update_downloads_everything_again_refused_ones_included(self, logos, site, folders):
        kept, late = site.serve("/a.png"), site.url("/late.png")
        folders.cite(kept, late)
        logos.sync_logos(folders.docs, folders.logos)
        assert late in folders.manifest()["refused"]
        site.serve("/a.png", Reply(body=png_bytes(7)))
        site.serve("/late.png", Reply(body=png_bytes(9)))

        report = logos.sync_logos(folders.docs, folders.logos, update=True)

        assert sorted(report.downloaded) == sorted([kept, late])
        assert dict(site.requests) == {"/a.png": 2, "/late.png": 2}
        manifest = folders.manifest()
        assert manifest["refused"] == {}
        assert (folders.logos / manifest["logos"][kept]["file"]).read_bytes() == png_bytes(7)
        assert manifest["logos"][kept]["sha256"] == hashlib.sha256(png_bytes(7)).hexdigest()
        assert (folders.logos / manifest["logos"][late]["file"]).read_bytes() == png_bytes(9)

    @pytest.mark.parametrize("reply", [Reply(500), Reply(404, "text/html", HTML_PAGE), Reply(200, "text/html", HTML_PAGE), Reply(drop=True)], ids=["500", "404", "html-page", "dropped-connection"])
    def test_a_failed_update_keeps_the_old_copy(self, logos, site, folders, reply):
        url = site.serve("/a.png")
        folders.cite(url)
        logos.sync_logos(folders.docs, folders.logos)
        entry = folders.manifest()["logos"][url]
        site.serve("/a.png", reply)

        report = logos.sync_logos(folders.docs, folders.logos, update=True)

        assert list(report.downloaded) == []
        assert site.requests["/a.png"] == 2
        assert folders.manifest()["logos"][url] == entry
        assert (folders.logos / entry["file"]).read_bytes() == PNG

    def test_the_manifest_keys_are_sorted(self, logos, site, folders):
        folders.cite(site.serve("/z.png"), site.url("/y-gone.png"), site.serve("/b.png"), site.url("/a-gone.png"))

        logos.sync_logos(folders.docs, folders.logos)

        def check(pairs):
            keys = [key for key, _ in pairs]
            assert keys == sorted(keys), f"keys out of order: {keys}"
            return dict(pairs)

        manifest = json.loads(folders.manifest_path.read_text(encoding="utf-8"), object_pairs_hook=check)
        assert set(manifest) == {"logos", "refused"}
        assert len(manifest["logos"]) == 2 and len(manifest["refused"]) == 2


# ---------------------------------------------------------------------------
# check_logos and main
# ---------------------------------------------------------------------------


class TestCheckAndMain:
    def test_check_reports_the_missing_and_the_unused_without_network(self, logos, site, folders):
        dropped, kept, refused, lost = site.serve("/dropped.png"), site.serve("/kept.png"), site.url("/refused.png"), site.serve("/lost.png", Reply(body=png_bytes(3)))
        folders.cite(dropped, kept, refused, lost)
        logos.sync_logos(folders.docs, folders.logos)
        (folders.logos / folders.manifest()["logos"][lost]["file"]).unlink()
        added = site.serve("/added.png")
        folders.cite(kept, refused, lost, added)
        asked = site.total

        report = logos.check_logos(folders.docs, folders.logos)

        assert sorted(report.missing) == sorted([added, lost])
        assert sorted(report.unused) == [dropped]
        assert site.total == asked

    def test_a_download_run_always_succeeds(self, logos, site, folders):
        good = site.serve("/good.png")
        folders.cite(good, site.url("/gone.png"), site.serve("/broken.png", Reply(500)), site.serve("/page.png", Reply(body=HTML_PAGE)), closed_port_url())

        assert logos.main([], docs_dir=folders.docs, logos_dir=folders.logos) == 0
        assert good in folders.manifest()["logos"]
        assert logos.main(["--update"], docs_dir=folders.docs, logos_dir=folders.logos) == 0
        assert site.requests["/good.png"] == 2

    @pytest.mark.parametrize("case", ["logos-folder-is-a-file", "manifest-is-not-json"])
    def test_a_download_run_succeeds_whatever_fails_on_disk(self, logos, site, folders, case):
        folders.cite(site.serve("/good.png"))
        folders.logos.parent.mkdir(parents=True)
        if case == "logos-folder-is-a-file":
            folders.logos.write_text("in the way", encoding="utf-8")
        else:
            folders.logos.mkdir()
            folders.manifest_path.write_text("{ not json", encoding="utf-8")

        assert logos.main([], docs_dir=folders.docs, logos_dir=folders.logos) == 0
        assert logos.main(["--update"], docs_dir=folders.docs, logos_dir=folders.logos) == 0

    def test_check_fails_only_when_something_is_missing(self, logos, site, folders):
        url = site.serve("/good.png")
        folders.cite(url, site.url("/gone.png"))

        assert logos.main(["--check"], docs_dir=folders.docs, logos_dir=folders.logos) == 1
        assert site.total == 0

        logos.main([], docs_dir=folders.docs, logos_dir=folders.logos)
        asked = site.total
        assert logos.main(["--check"], docs_dir=folders.docs, logos_dir=folders.logos) == 0

        folders.cite()  # nothing is cited any more: the copy is unused, which only warns
        assert logos.main(["--check"], docs_dir=folders.docs, logos_dir=folders.logos) == 0
        assert site.total == asked

    def test_the_default_folders_are_the_repositorys(self, logos):
        parameters = inspect.signature(logos.main).parameters

        assert Path(parameters["docs_dir"].default).resolve() == DOCS
        assert Path(parameters["logos_dir"].default).resolve() == LOGOS


# ---------------------------------------------------------------------------
# the hook
# ---------------------------------------------------------------------------


ORIGINAL = "https://bank.example/img/logo.png"
PROXIED = "https://g.example/favicons?domain=delta.app&sz=64"
NOT_COPIED = "https://broker.example/favicon.ico"
NAMES = {ORIGINAL: "bank-example-11111111.png", PROXIED: "g-example-22222222.ico", NOT_COPIED: "broker-example-33333333.ico"}
PRESENT = {NAMES[ORIGINAL], NAMES[PROXIED]}


def images(page_html: str) -> dict:
    """The ``<img>`` elements of a page, by their ``alt``."""
    return {img.get("alt"): img for img in lxml_html.fromstring(page_html).iter("img")}


def resolved(page_dir: str, src: str) -> str:
    """Where a relative ``src`` of a page leads, from the site root."""
    assert not src.startswith("/") and "://" not in src, f"not a relative address: {src}"
    return posixpath.normpath(posixpath.join(page_dir, src))


class TestRewritePage:
    @pytest.mark.parametrize("page_dir", ["", "user/fx", "it", "it/user/transactions/import/delta"])
    def test_a_copied_logo_is_served_from_the_site(self, hook, page_dir):
        page = f'<p><img alt="bank" class="logo" width="24" style="vertical-align: middle" src="{ORIGINAL}"></p>'

        img = images(hook.rewrite_page(page, page_dir, NAMES, PRESENT, PUBLIC))["bank"]

        assert resolved(page_dir, img.get("src")) == f"static/logos/{NAMES[ORIGINAL]}"
        assert img.get("data-lf-fallbacks") == f"{PUBLIC}static/logos/{NAMES[ORIGINAL]} {ORIGINAL}"
        assert (img.get("class"), img.get("width"), img.get("style")) == ("logo", "24", "vertical-align: middle")

    def test_a_logo_not_in_the_site_comes_from_the_public_copy(self, hook):
        page = f'<img alt="broker" src="{NOT_COPIED}">'

        img = images(hook.rewrite_page(page, "user/fx", NAMES, PRESENT, PUBLIC))["broker"]

        assert img.get("src") == f"{PUBLIC}static/logos/{NAMES[NOT_COPIED]}"
        assert img.get("data-lf-fallbacks") == NOT_COPIED

    def test_the_address_is_matched_unescaped_and_written_escaped(self, hook):
        page = f"<img alt='delta' src='{PROXIED.replace('&', '&amp;')}'>"

        out = hook.rewrite_page(page, "user", NAMES, PRESENT, PUBLIC)

        img = images(out)["delta"]
        assert resolved("user", img.get("src")) == f"static/logos/{NAMES[PROXIED]}"
        assert img.get("data-lf-fallbacks").split(" ") == [f"{PUBLIC}static/logos/{NAMES[PROXIED]}", PROXIED]
        assert "&amp;sz=64" in out and "&sz=64" not in out

    def test_other_images_and_links_are_untouched(self, hook):
        page = f'<a href="{ORIGINAL}" title="a > b">logo</a><img alt="local" src="../static/logo.png"><img alt="other" src="https://else.example/x.png">' f'<p data-src="{ORIGINAL}">{ORIGINAL}</p>'

        assert hook.rewrite_page(page, "user", NAMES, PRESENT, PUBLIC) == page

    def test_it_is_idempotent(self, hook):
        page = "".join(f'<img alt="{name}" src="{url.replace("&", "&amp;")}">' for url, name in NAMES.items())

        once = hook.rewrite_page(page, "it/user", NAMES, PRESENT, PUBLIC)

        assert once != page
        assert hook.rewrite_page(once, "it/user", NAMES, PRESENT, PUBLIC) == once

    @pytest.mark.parametrize("page_dir", ["", "it/user", "it/user/transactions/import/delta"])
    def test_a_trial_page_asks_no_other_site_first(self, hook, page_dir):
        page = f"""<!doctype html>
<html><body>
<h1><img alt="bank" title="a > b" src="{ORIGINAL}"> Bank</h1>
<table><tr><td><img alt="delta" src="{PROXIED.replace("&", "&amp;")}" width="24"> <a href="https://delta.example/">Delta</a></td></tr></table>
<p><img alt="broker" src="{NOT_COPIED}"> <a href="https://broker.example/">Broker</a> <a href="{ORIGINAL}">file</a></p>
</body></html>"""

        out = hook.rewrite_page(page, page_dir, NAMES, PRESENT, PUBLIC)

        def external_links(text: str) -> list[str]:
            return sorted(a.get("href") for a in lxml_html.fromstring(text).iter("a") if a.get("href").startswith("http"))

        after = images(out)
        assert set(after) == {"bank", "delta", "broker"}
        for img in after.values():
            src = img.get("src")
            assert src.startswith(PUBLIC) or not re.match(r"[a-z]+:|//", src), f"{page_dir!r}: {src} is another site"
        for alt, url in (("bank", ORIGINAL), ("delta", PROXIED)):
            src, *fallbacks = [after[alt].get("src"), *after[alt].get("data-lf-fallbacks").split(" ")]
            assert resolved(page_dir, src) == f"static/logos/{NAMES[url]}"
            assert fallbacks == [f"{PUBLIC}static/logos/{NAMES[url]}", url]
        assert len(external_links(out)) == 3 and external_links(out) == external_links(page)


class TestSite:
    def test_every_html_page_is_rewritten_in_place_and_nothing_else(self, hook, tmp_path):
        (tmp_path / "static" / "logos").mkdir(parents=True)
        (tmp_path / "static" / "logos" / NAMES[ORIGINAL]).write_bytes(PNG)
        (tmp_path / "it" / "user").mkdir(parents=True)
        page = f'<img alt="bank" src="{ORIGINAL}"><img alt="broker" src="{NOT_COPIED}">'
        (tmp_path / "index.html").write_text(page, encoding="utf-8")
        (tmp_path / "it" / "user" / "index.html").write_text(page, encoding="utf-8")
        (tmp_path / "plain.html").write_text("<p>no logo</p>", encoding="utf-8")
        (tmp_path / "search_index.json").write_text(json.dumps({"text": page}), encoding="utf-8")
        untouched = {name: make_old(tmp_path / name) for name in ("plain.html", "search_index.json", f"static/logos/{NAMES[ORIGINAL]}")}

        assert hook.rewrite_site(tmp_path, NAMES, PUBLIC) == 2

        for page_dir, path in (("", tmp_path / "index.html"), ("it/user", tmp_path / "it" / "user" / "index.html")):
            after = images(path.read_text(encoding="utf-8"))
            assert resolved(page_dir, after["bank"].get("src")) == f"static/logos/{NAMES[ORIGINAL]}"
            assert after["broker"].get("src") == f"{PUBLIC}static/logos/{NAMES[NOT_COPIED]}"  # not in the built site
        for name, before in untouched.items():
            assert ((tmp_path / name).read_bytes(), (tmp_path / name).stat().st_mtime_ns) == before, f"{name} was rewritten"
        once = (tmp_path / "index.html").read_bytes()
        assert hook.rewrite_site(tmp_path, NAMES, PUBLIC) == 0
        assert (tmp_path / "index.html").read_bytes() == once

    def test_the_build_is_rewritten_once_by_the_outer_build(self, hook, tmp_path):
        docs, built = tmp_path / "docs", tmp_path / "site"
        (docs / "static" / "logos").mkdir(parents=True)
        listed, unlisted = "https://bank.example/favicon.ico", "https://broker.example/logo.png"
        (docs / "page.md").write_text(f'<img src="{listed}">\n<img src="{unlisted}">\n', encoding="utf-8")
        # the manifest's name wins (here the bytes were an SVG); an address it does not list gets logo_filename(url)
        manifest = {"logos": {listed: {"file": "bank-example-44444444.svg", "sha256": "0" * 64, "date": "2026-01-01"}}, "refused": {}}
        (docs / "static" / "logos" / "logos.json").write_text(json.dumps(manifest), encoding="utf-8")
        script = load(SCRIPT, "guide_logos_script_for_the_hook_test")
        files = ["bank-example-44444444.svg", script.logo_filename(unlisted)]
        (built / "static" / "logos").mkdir(parents=True)
        for name in files:
            (built / "static" / "logos" / name).write_bytes(PNG)
        page = f'<img alt="listed" src="{listed}"><img alt="unlisted" src="{unlisted}">'
        target = built / "index.html"
        target.write_text(page, encoding="utf-8")

        class Plugin:
            building = True

        class Config(dict):
            plugins = {"i18n": Plugin()}

        config = Config(site_dir=str(built), docs_dir=str(docs), site_url=PUBLIC)

        hook.on_post_build(config)  # the nested build of one language: the site is not whole yet
        assert target.read_text(encoding="utf-8") == page

        config.plugins["i18n"].building = False
        hook.on_post_build(config)
        after = images(target.read_text(encoding="utf-8"))
        assert [after["listed"].get("src"), after["unlisted"].get("src")] == [f"static/logos/{name}" for name in files]
        assert after["listed"].get("data-lf-fallbacks") == f"{PUBLIC}static/logos/{files[0]} {listed}"

    def test_it_runs_after_the_other_hooks_and_before_minify(self, hook):
        priority = getattr(hook.on_post_build, "mkdocs_priority", 0)

        assert -200 < priority < -170, f"on_post_build has priority {priority}"

    def test_the_hook_and_the_fallback_script_are_registered(self):
        config = (MKDOCS_SRC / "mkdocs.yml").read_text(encoding="utf-8")

        def entries(key: str) -> list[str]:
            block = re.search(rf"^{key}:\n((?:(?:[ \t][^\n]*)?\n)+)", config, flags=re.MULTILINE)
            assert block is not None, f"mkdocs.yml has no {key}: list"
            return re.findall(r"^[ \t]+- +([^\s#]+)", block.group(1), flags=re.MULTILINE)

        hooks = entries("hooks")
        assert HOOK_ENTRY in hooks, f"mkdocs.yml does not list {HOOK_ENTRY} under hooks:"
        assert hooks.index(HOOK_ENTRY) < hooks.index("hooks/minify_html.py")
        assert FALLBACK_SCRIPT in entries("extra_javascript")
        assert (DOCS / FALLBACK_SCRIPT).is_file()


# ---------------------------------------------------------------------------
# the repository
# ---------------------------------------------------------------------------


def real_manifest() -> dict:
    path = LOGOS / "logos.json"
    assert path.is_file(), f"{path.relative_to(PROJECT_ROOT)} does not exist: the guide holds no copy of its logos"
    return json.loads(path.read_text(encoding="utf-8"))


class TestRepository:
    def test_every_cited_logo_is_copied_or_refused(self, logos):
        cited = logos.collect_logo_urls(DOCS)
        assert cited, "no logo is found in the guide: the check would be empty"
        manifest = real_manifest()

        unknown = [url for url in cited if url not in manifest["logos"] and url not in manifest["refused"]]

        assert unknown == []

    def test_the_folder_holds_exactly_the_listed_files(self, logos):
        entries = real_manifest()["logos"]
        assert entries, "the manifest lists no copy"

        problems = []
        for url, entry in entries.items():
            path = LOGOS / entry["file"]
            if not path.is_file():
                problems.append(f"{entry['file']}: missing")
                continue
            data = path.read_bytes()
            kind = logos.sniff_image(data)
            if hashlib.sha256(data).hexdigest() != entry["sha256"]:
                problems.append(f"{entry['file']}: sha256 differs from the manifest")
            if kind is None:
                problems.append(f"{entry['file']}: not an accepted image")
            elif entry["file"] != logos.logo_filename(url, kind):
                problems.append(f"{entry['file']}: expected {logos.logo_filename(url, kind)}")
            if len(data) > logos.MAX_BYTES:
                problems.append(f"{entry['file']}: {len(data)} bytes")
        assert problems == []
        assert sorted(path.name for path in LOGOS.iterdir()) == sorted({entry["file"] for entry in entries.values()} | {"logos.json"})

    def test_no_page_uses_the_google_favicon_proxy(self):
        pages = sorted(DOCS.rglob("*.md"))
        assert pages, f"no page under {DOCS}"

        using = [str(page.relative_to(DOCS)) for page in pages if "google.com/s2" in page.read_text(encoding="utf-8")]

        assert using == []


# ---------------------------------------------------------------------------
# emoji
# ---------------------------------------------------------------------------

SHORTCODE = re.compile(r":[+\-\w]+:")  # pymdownx.emoji's own pattern
FENCE = re.compile(r"^[ \t>]*(`{3,}(?=[^`]*$)|~{3,})")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)\1(?!`)", re.DOTALL)  # never across a blank line


def prose(text: str) -> str:
    """The Markdown without its fenced blocks and code spans; every line keeps its number."""
    lines = text.split("\n")
    start = 0
    while start < len(lines):
        opening = FENCE.match(lines[start])
        if opening:
            fence = opening.group(1)
            closing = re.compile(rf"^[ \t>]*{fence[0]}{{{len(fence)},}}[ \t]*$")
            end = next((i for i in range(start + 1, len(lines)) if closing.match(lines[i])), None)
            if end is not None:  # an unclosed fence is plain text
                lines[start : end + 1] = [""] * (end + 1 - start)
                start = end
        start += 1
    return CODE_SPAN.sub(lambda span: "\n" * span.group(0).count("\n"), "\n".join(lines))


@functools.cache
def is_remote_image(shortcode: str) -> bool:
    """Whether the site's emoji configuration renders the shortcode as an image of another site."""
    config = {"pymdownx.emoji": {"emoji_index": twemoji, "emoji_generator": to_svg}}
    rendered = markdown.markdown(shortcode, extensions=["pymdownx.emoji"], extension_configs=config)
    return any(urlsplit(img.get("src", "")).netloc for img in lxml_html.fromstring(rendered).iter("img"))


def remote_emoji(text: str) -> list[tuple[int, str]]:
    """``(line, shortcode)`` of every shortcode of the page's prose that would be a remote image."""
    return [(number, code) for number, line in enumerate(prose(text).split("\n"), start=1) for code in SHORTCODE.findall(line) if is_remote_image(code)]


class TestEmoji:
    def test_the_configuration_checked_is_the_sites(self):
        config = (MKDOCS_SRC / "mkdocs.yml").read_text(encoding="utf-8")

        assert "emoji_index: !!python/name:material.extensions.emoji.twemoji\n" in config
        assert "emoji_generator: !!python/name:material.extensions.emoji.to_svg\n" in config

    def test_the_detector_tells_a_remote_emoji_from_an_icon_and_from_text(self):
        page = "\n".join(
            [
                "# Title :rocket:",
                ":material-check: :octicons-arrow-right-24: :fontawesome-brands-github: inline icons",
                "an address is ip:port, a time 10:20:30, a name :not-an-emoji:",
                "in code `:smile:` and ``a ` :smile:``",
                "```text",
                ":smile:",
                "```",
                "    ~~~",
                "    :smile:",
                "    ~~~",
                "after the code :+1:",
            ]
        )

        assert remote_emoji(page) == [(1, ":rocket:"), (11, ":+1:")]

    def test_no_page_writes_a_shortcode_that_is_a_remote_image(self):
        pages = sorted(DOCS.rglob("*.md"))
        assert pages, f"no page under {DOCS}"

        found = [f"{page.relative_to(DOCS)}:{line} {code}" for page in pages for line, code in remote_emoji(page.read_text(encoding="utf-8"))]

        assert not found, f"{len(found)} emoji shortcodes are images of another site, write the character:\n" + "\n".join(found)


@needs_built_site
@pytest.mark.parametrize("language", ["", "it", "fr", "es"], ids=["en", "it", "fr", "es"])
def test_the_built_support_page_asks_no_emoji_of_another_site(language):
    page = SITE / language / "community" / "contribute" / "index.html"
    assert page.is_file(), f"{page.relative_to(SITE)} is not in the built site"
    document = lxml_html.fromstring(page.read_bytes())
    assert document.findall(".//article//h1"), "the page has no content: the check would be empty"

    remote = [f"{img.get('alt')} {img.get('src')}" for img in document.iter("img") if urlsplit(img.get("src", "")).netloc == EMOJI_HOST]

    assert not remote, f"{page.relative_to(SITE)} takes {len(remote)} images from {EMOJI_HOST}:\n" + "\n".join(remote)
