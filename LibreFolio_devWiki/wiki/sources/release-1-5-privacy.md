---
title: "Source: privacy in release 1.5 — what the browser asks other sites, and what a user can take away"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/07_privacy/plan-phase1.5Privacy.prompt.md
tags: [privacy, icons, update-check, frame-protection, export, guide, sign-in, release-1.5]
related:
  - decisions/icons-served-by-the-instance
  - decisions/update-check-asked-by-the-server
  - decisions/frame-protection-on-by-default
  - decisions/download-my-data-reimportable-files
  - decisions/guide-logos-three-addresses
  - decisions/owner-link-never-in-a-log
  - decisions/broker-list-visibility-non-members
---

# Source: privacy in release 1.5

## Summary

The plan started from one measure: opening the app or its guide made the user's browser contact dozens of outside sites
for logos, plus GitHub for updates. It moved those requests to the instance, or replaced them with copies, closed the app
to other sites' frames, and gave each user a way to take their own data away. It was delivered between 14 and 23
December 2026.

## Key takeaways

- **The server asks, once, for everybody**: icons and the latest release are fetched by the instance and kept.
- **Defaults protect whoever never reads the settings**: frame protection is on, and whoever embeds the app names the
  sites.
- **A copy of one's data is not a backup**: it is made of files the app can import again.
- **Between signed-in users of one instance there is trust**: emails in a broker's access list are visible to all.
- Accepted remainders: the preview of an icon address being typed, and the last-resort redirect to the original icon,
  still load from the site.
- Decided, not built yet: a guide page on privacy for whoever hosts an instance. Signing in through an external
  identity provider has not been designed yet.

## Wiki pages updated

Created: [[decisions/icons-served-by-the-instance]], [[decisions/update-check-asked-by-the-server]],
[[decisions/frame-protection-on-by-default]], [[decisions/download-my-data-reimportable-files]],
[[decisions/guide-logos-three-addresses]], [[decisions/owner-link-never-in-a-log]]. Updated: [[decisions/broker-list-visibility-non-members]],
[[problems/ghcr-browser-cors-auth-flow]], [[problems/playwright-favicon-aborted-by-routes]],
[[problems/schwab-favicon-blocked-by-orb]], [[decisions/broker-icon-order-dedicated-plugin-first]], [[domains/auth]],
[[domains/layout-settings]].

## Source files

| Role | Path |
|------|------|
| Icons | `backend/app/services/icons/service.py` |
| Update check | `backend/app/services/platform/release_check.py` |
| Response headers | `backend/app/services/platform/security_headers.py` |
| Export of one's data | `backend/app/services/my_data/export.py` |
| Plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/07_privacy/plan-phase1.5Privacy.prompt.md` |
