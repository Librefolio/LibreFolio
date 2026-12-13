# 🔎 Optional: Web Search for New Assets {: #optional-web-search-for-new-assets }

When you create an asset, also from the broker import wizard, and a provider's own search finds nothing,
LibreFolio can find the asset's page with a web search through the
[`ddgs`](https://pypi.org/project/ddgs/) library. It is on by default and never used for price
updates.

**Where**: in LibreFolio's `.env`: uncomment a line of `.env.example` to change one. All optional. Then restart
LibreFolio. With Docker Compose, run `docker compose up -d`.

## `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` {: #librefolio-web-link-finder-enabled }

`0` turns the web search off; the providers' own search keeps working.

**Default**: `1`.

## `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` {: #librefolio-web-link-finder-engine }

The search engine. `ddgs` needs no setup. `apikey` is reserved for a paid search service and returns no results yet.

**Default**: `ddgs`.

## `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` {: #librefolio-web-link-finder-ddgs-region }

Search region. `wt-wt` (worldwide) keeps national sites such as Borsa Italiana from being pushed down.

**Default**: `wt-wt`.

Examples: `it-it`, `us-en`.

## `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` {: #librefolio-web-link-finder-ddgs-backend }

Engines that `ddgs` queries: `auto` rotates them for the widest coverage; a list such as `google,bing,duckduckgo`
gives steadier results.

**Default**: `auto`.

??? tip "🔁 Results change between attempts — when a known asset is sometimes not found"

    With `auto`, each search may reach different engines, so the same query can do better or worse
    from one try to the next. Retry once, or set
    `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND=google,bing,duckduckgo`.

## `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` {: #librefolio-web-link-finder-timeout }

Time limit of one search, in seconds.

**Default**: `6`.

At least `1`. Any other value means the default.

## `LIBREFOLIO_WEB_LINK_FINDER_MAX` {: #librefolio-web-link-finder-max }

Most links returned by one search.

**Default**: `5`.

A whole number, at least `1`. Any other value means the default.

## `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` {: #librefolio-web-link-finder-api-key }

Key for the `apikey` engine. See [Secrets](../configuration_secrets/secrets.md#secrets).

**Default**: empty.

`LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` reads it from a file instead.
