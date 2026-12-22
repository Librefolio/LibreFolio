"""
MkDocs hook: the built pages show the guide's own copies of the logos, not the sites of the banks and brokers.

A page writes the real address of a logo; ``scripts/guide_logos.py`` keeps a copy of it in ``docs/static/logos/``. After
the build this hook rewrites each ``<img>`` of such an address so that the browser asks, in this order and only as far as
it needs:

1. the copy inside this site (a path relative to the page);
2. the same copy on the public guide, so that a logo added to the repository later also reaches an older installation;
3. the real site.

The first is the ``src``, the others go in ``data-lf-fallbacks``, which ``javascripts/logo-fallback.js`` reads when an
image fails. A logo with no copy in the site starts from the public one. Links (``<a href>``) are left alone, and so is
every image that is not a logo. The sources are not touched: translations and their stamps stay as they are.

It works on the finished site, where each page's folder is known (``it/…`` is one level deeper than the English page), and
runs before the minifier. No network.
"""

from __future__ import annotations

import html
import importlib.util
import logging
import posixpath
import sys
from pathlib import Path
from types import ModuleType

from mkdocs.plugins import event_priority

log = logging.getLogger("mkdocs.hooks.guide_logos")

_HERE = Path(__file__).resolve().parent
#: The folder of the copies, relative to the root of the built site (and of ``docs_dir``).
LOGOS_PATH = "static/logos"


def _load(name: str, path: Path) -> ModuleType:
    """Import a file by path. Registered in ``sys.modules`` first: dataclasses look their module up there."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


logos = _load("lf_guide_logos_script", _HERE.parents[1] / "scripts" / "guide_logos.py")


def rewrite_page(page_html: str, page_dir: str, addresses: dict[str, str], present: set[str], public_base: str) -> str:
    """The page with its logos pointed at the copies.

    ``addresses`` maps a logo's address to its file, ``present`` names the files this site holds, ``page_dir`` is the
    page's folder relative to the site's root (empty for the root page).
    """

    def point_at_copy(match) -> str:
        tag = match.group(0)
        src = logos.SRC_ATTRIBUTE.search(tag)
        address = logos.logo_address(src.group(1) if src.group(1) is not None else src.group(2)) if src else None
        name = addresses.get(address)
        if not name:
            return tag
        public = f"{public_base.rstrip('/')}/{LOGOS_PATH}/{name}"
        if name in present:
            first, rest = posixpath.relpath(f"{LOGOS_PATH}/{name}", page_dir or "."), [public, address]
        else:
            first, rest = public, [address]
        attributes = f'src="{html.escape(first)}" data-lf-fallbacks="{html.escape(" ".join(rest))}"'
        return tag[: src.start()] + attributes + tag[src.end() :]

    return logos.IMG_TAG.sub(point_at_copy, page_html)


def rewrite_site(site_dir: Path, addresses: dict[str, str], public_base: str) -> int:
    """Rewrite every page under ``site_dir`` in place; returns how many changed."""
    folder = site_dir / LOGOS_PATH
    present = {path.name for path in folder.iterdir()} if folder.is_dir() else set()
    changed = 0
    for page in sorted(site_dir.rglob("*.html")):
        original = page.read_bytes()
        if b"<img" not in original:
            continue
        text = original.decode("utf-8", errors="surrogateescape")
        page_dir = page.parent.relative_to(site_dir).as_posix()
        updated = rewrite_page(text, "" if page_dir == "." else page_dir, addresses, present, public_base)
        if updated != text:
            page.write_bytes(updated.encode("utf-8", errors="surrogateescape"))
            changed += 1
    return changed


def _inside_language_build(config) -> bool:
    """Whether this is one of the builds ``mkdocs-static-i18n`` runs for the non-default languages, from inside its own
    ``on_post_build``: the site is whole only when the outer build ends."""
    try:
        plugin = config.plugins.get("i18n")
    except (AttributeError, TypeError):
        return False
    return bool(getattr(plugin, "building", False))


@event_priority(-180)  # after the hooks that rewrite pages (-150, -170), before the minifier (-200)
def on_post_build(config) -> None:
    if _inside_language_build(config):
        return
    docs_dir = Path(config["docs_dir"])
    manifest = logos.load_manifest(docs_dir / LOGOS_PATH)
    # Every address a page shows, and those the manifest knows: one without a copy still gets the public address.
    addresses = {url: logos.logo_filename(url) for url in logos.collect_logo_urls(docs_dir)}
    addresses.update({url: entry["file"] for url, entry in manifest["logos"].items()})
    public_base = _load("lf_guide_logos_canonical", _HERE / "jsonld.py")._SITE_URL
    changed = rewrite_site(Path(config["site_dir"]), addresses, public_base)
    if changed:
        log.info("Logos served by the guide: %d pages rewritten", changed)
