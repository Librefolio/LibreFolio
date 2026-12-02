"""The page each bound enricher has for an asset (82 ENR-LINK): the link the «Profilo» tab shows beside each source.

The address is the plugin's own ``page_url`` of the stored binding, the same one «Riconosci» and the search give; it is
computed at each read, never stored. Like a price provider's asset URL (``assets.core.public_asset_url``), it is shown
to the user, so one that would show a secret of the plugin is withheld whole.

A code is answered only when the registry serves its enricher (installed, test-only plugins in test mode, listed by
``LIBREFOLIO_ENRICHERS_ENABLED`` when set) and its ``page_url`` gives an address: a binding to an enricher removed or
turned off, or a source with no page per instrument (ESMA), has no key. A ``page_url`` that fails is logged and gives no
key: the read of the asset never fails for it.
"""

from __future__ import annotations

import asyncio
from collections.abc import Hashable, Mapping
from typing import Any

import structlog

from backend.app.services.enrichers.base import EnricherBinding, EnricherPlugin
from backend.app.services.enrichers.usable import configured_enricher
from backend.app.services.plugin_settings.contract import PluginSettingsMixin
from backend.app.utils.runtime.secret_masking import mask_text

logger = structlog.get_logger(__name__)

#: The two keys every stored binding holds; the others are the plugin's own parameters.
_FIXED_KEYS = ("identifier_type", "identifier")


def _binding(raw: Mapping[str, Any]) -> EnricherBinding:
    """The stored binding object as the plugin takes it."""
    params = {key: value for key, value in raw.items() if key not in _FIXED_KEYS}
    return EnricherBinding(identifier_type=str(raw.get("identifier_type", "")), identifier=str(raw.get("identifier", "")), params=params)


def _public_url(plugin: EnricherPlugin, url: str | None) -> str | None:
    """``url``, unless it shows one of the plugin's secrets (then None, with a log line naming the enricher)."""
    if not url:
        return None
    if isinstance(plugin, PluginSettingsMixin):
        secrets = plugin.settings.secret_values()
        if secrets and mask_text(url, secrets) != url:
            logger.warning("Enricher page URL withheld: it shows a secret", enricher=plugin.code)
            return None
    return url


def _page_url(plugin: EnricherPlugin, code: str, raw: Mapping[str, Any]) -> str | None:
    """The page of one binding; None when the plugin gives none or fails."""
    try:
        return _public_url(plugin, plugin.page_url(_binding(raw)))
    except Exception as exc:  # noqa: BLE001 - isolation boundary: a plugin's failure costs its link, never the asset's read
        logger.warning("Enricher page URL failed: no link for it", enricher=code, exc_info=exc)
        return None


def _all_page_urls[K: Hashable](configs: Mapping[K, Mapping[str, Mapping[str, Any]]], plugins: Mapping[str, EnricherPlugin]) -> dict[K, dict[str, str]]:
    """Every owner's pages, by code, from the plugins already bound."""
    answer: dict[K, dict[str, str]] = {}
    for owner, config in configs.items():
        pages: dict[str, str] = {}
        for code, raw in config.items():
            plugin = plugins.get(code)
            if plugin is None:
                continue
            url = _page_url(plugin, code, raw)
            if url:
                pages[code] = url
        answer[owner] = pages
    return answer


async def page_urls[K: Hashable](configs: Mapping[K, Mapping[str, Mapping[str, Any]]]) -> dict[K, dict[str, str]]:
    """For each owner (an asset id) and its ``asset_enrichers.config``, the page of each bound enricher that has one.

    Every owner of ``configs`` is answered, ``{}`` when no enricher of it has a page. Each code's plugin is taken (and
    its settings bound) once per call, whatever the number of owners. ``page_url`` is a plain blocking function of the
    plugin: the calls run in one worker thread, away from the event loop.
    """
    plugins: dict[str, EnricherPlugin] = {}
    for code in dict.fromkeys(code for config in configs.values() for code in config):
        plugin, _missing = await configured_enricher(code)
        if plugin is not None:
            plugins[code] = plugin
    if not plugins:
        return {owner: {} for owner in configs}
    return await asyncio.to_thread(_all_page_urls, configs, plugins)
