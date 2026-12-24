---
title: "Only the app's own pages may frame it, in every profile; other sites are named one by one"
category: decision
status: resolved
date: 2026-12-22
mkdocs: "developer/architecture/security/response-headers.md"
tags: [security, privacy, headers, csp, iframe, configuration, breaking-change, release-1.5]
related:
  - decisions/icons-served-by-the-instance
  - decisions/update-check-asked-by-the-server
  - domains/auth
  - sources/release-1-5-privacy
---

# Decision: frame protection is on by default, with a list of origins that may embed the app

## Context

A page of another site that shows LibreFolio inside a frame can lay its own buttons over it and make a signed-in user
click something they do not see. The header against it existed, but was **off** for a self-hosted install, so that a
home dashboard (Home Assistant and the like) could show the app without any setting.

## Decision (developer)

- `LIBREFOLIO_FRAME_PROTECTION` is **on in every profile**. A self-hosted user who embeds the app must now say where.
- `LIBREFOLIO_FRAME_ANCESTORS` is that list: origins, `http(s)://name[:port]`, separated by commas, checked at
  startup. A wrong item is an error, not a silent omission.
- With a list, `X-Frame-Options` is **not** sent: that header knows only «nobody» or «the same site», and a browser
  that obeyed it would refuse the listed sites. `frame-ancestors` of the Content-Security-Policy carries the list.
- It is a **breaking change** and is announced as such in the changelog.

**Rejected:** leave it off for self-hosted installs, as before: no breaking change, but each one stays exposed until
somebody switches it on.

## Consequences

- Being framed is not enough to be signed in: the session cookie travels only when the page and the app are the same
  *site* (same scheme and same registrable domain). A dashboard on another domain shows the login page, and signing in
  there does not hold. The guide says so before the setting, because it looks like a bug.
- Some browsers ask the user's permission before a public page may frame an address of the local network.
- Of the related headers, `Permissions-Policy` is always sent, while HSTS stays a line of the proxy guide: only whoever
  owns the domain can promise https for months.

## Source files

| Role | Path |
|------|------|
| Settings, profiles, check of the list | `backend/app/config/__init__.py` |
| Headers | `backend/app/services/platform/security_headers.py` |
| What the configuration check says | `backend/app/services/platform/config_audit.py` |
| Administrator's guide | `mkdocs_src/docs/admin/configuration_security/frame_protection.en.md` |
| Developer page | `mkdocs_src/docs/developer/architecture/security/response-headers.md` |
