---
title: "Icons of other sites are fetched, kept and served by the instance, at a signed address"
category: decision
status: resolved
date: 2026-12-22
mkdocs: "developer/architecture/security/icons.md"
tags: [privacy, icons, security, ssrf, cache, signing, plugins, gallery, release-1.5]
related:
  - decisions/broker-icon-order-dedicated-plugin-first
  - decisions/update-check-asked-by-the-server
  - decisions/guide-logos-three-addresses
  - problems/playwright-favicon-aborted-by-routes
  - problems/schwab-favicon-blocked-by-orb
  - sources/release-1-5-privacy
---

# Decision: the browser asks the instance for an icon, never the site that owns it

## Context

A plugin names the icon of its broker, bank or data source with that site's own address, and the page put the address
in an `<img>`. So opening a list of brokers made each user's browser contact dozens of outside sites, each of which
learned the user's address and that they use LibreFolio. The gallery and the browser tests depended on the same sites.

## Options

| Option | Why not |
|---|---|
| Keep the images linked | the leak itself |
| Put every plugin's icon in the repository or the image | other companies' logos inside our repository, to refresh by hand; a plugin author would need a second file |
| An open route `?url=…` with a list of allowed addresses | the list must follow the database, or the route becomes a proxy for anyone |
| **The instance fetches at the first request and serves its copy at a signed address** (chosen) | — |

## Decision

- **The address is its own permission.** The API gives `/api/v1/icons/<address in base64url>.<signature>`. The
  signature is an HMAC with a key derived from the instance key for this purpose alone, so there is no table, no
  migration and no list to keep in step: the instance serves only the addresses it has itself signed. Signed-in users only.
- **It happens in the schema, not in each route.** The types `IconAddress` and `StoredIconAddress` sign on the way out
  and turn a signed address back into the real one on the way in.
- **The fetch is guarded**, because an address typed by a user makes the server open a connection:
  - https on port 443, no credentials in the address, every resolved address public, and the connection goes to the
    address that was checked (a name that resolves differently the second time gains nothing);
  - at most 3 redirects, each checked again; 5 seconds and 512 KB in all; the type is read from the bytes, never from
    the header; an SVG is served with a sandbox policy.
- **The copy is a cache**, in the instance's cache folder: 7 days, a failure 24 hours, an unresolved name 10 minutes,
  20 MB in total, least used out first. A stale copy is served at once and renewed afterwards, in a task that does not
  count as work in progress: an icon must not keep a sleeping instance awake.
- **Without a copy, two more steps** (the developer's fallback chain): a redirect to the original address, then a
  neutral local icon. The redirect is given only to an image request, so the route is no open redirect, and not when
  the site itself said the icon does not exist.
- **The real site's address, never a third party's icon service.** A plugin that used a search engine's favicon proxy
  was moved to its broker's own address.

## Consequences

- **Never store what the API printed.** `model_dump(mode="json")` holds the signed address. Written to the database, it
  would be dead after a restore in an instance with another key: `test_icons_not_stored.py` guards the writers.
- A Python check of «is this address public» with `ipaddress.is_global` alone is not enough: it lets through
  multicast, IPv4 addresses wrapped in IPv6 translation prefixes and one cloud provider's internal address.
- In test mode nothing is fetched: the instance draws a plain square, and a host ending in `.invalid` answers 404. The
  browser tests and the gallery run on these addresses; the gallery's runner reads the real pictures itself.
- The Content-Security-Policy does **not** restrict images (developer, 22/12/2026): the redirect of the chain and the
  preview of an address being typed still load from the site.
- A small remainder, accepted: the preview of an icon address not saved yet is loaded by the browser.

## Source files

| Role | Path |
|------|------|
| Route | `backend/app/api/v1/icons.py` |
| Signature and way back | `backend/app/services/icons/signing.py` |
| Fetch, guard, type from the bytes | `backend/app/services/icons/fetch.py`, `backend/app/services/icons/guard.py`, `backend/app/services/icons/image_type.py` |
| Copy, renewal, test squares | `backend/app/services/icons/cache.py`, `backend/app/services/icons/service.py` |
| Schema types | `backend/app/schemas/common.py` |
| The browser's twin of the way back | `frontend/src/lib/utils/icons/servedIcon.ts` |
| Image with its neutral fallback | `frontend/src/lib/components/ui/media/FallbackImage.svelte` |
| Tests | `backend/test_scripts/test_services/test_icon_signing.py`, `backend/test_scripts/test_services/test_icon_cache.py`, `backend/test_scripts/test_services/test_icon_fetch.py`, `backend/test_scripts/test_services/test_icons_not_stored.py`, `backend/test_scripts/test_schemas/test_icon_address.py`, `backend/test_scripts/test_api/test_icons_api.py`, `frontend/e2e/portfolio/instance-icons.spec.ts` |
| Icons in tests and gallery | `frontend/e2e/fixtures/instanceIcons.ts` |
| Developer page | `mkdocs_src/docs/developer/architecture/security/icons.md` |
