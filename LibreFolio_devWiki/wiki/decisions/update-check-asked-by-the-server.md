---
title: "The update check asks GitHub from the server, and an administrator can switch it off"
category: decision
status: resolved
date: 2026-12-22
tags: [privacy, update-check, github, ghcr, settings, release-1.5]
related:
  - problems/ghcr-browser-cors-auth-flow
  - decisions/icons-served-by-the-instance
  - concepts/ci-release-pipeline
  - domains/layout-settings
  - sources/release-1-5-privacy
---

# Decision: one server asks for the latest release, not every administrator's browser

## Context

Since 1.2 the check had two halves: the browser asked GitHub for the latest release, and the server asked the image
registry whether that image could be pulled ([[problems/ghcr-browser-cors-auth-flow]]). The first half showed GitHub
the address of each administrator's browser, and forced the Content-Security-Policy to allow GitHub's API.

## Decision

- `GET /api/v1/system/latest-release` asks from the server: one fixed address, no version of ours in the request, a
  generic user agent, an answer kept for one hour (a manual check may ask again after 60 seconds), nothing in test
  mode. The page address in the answer is accepted only when it matches the project's own release pages.
- The policy of the pages no longer allows GitHub's API.
- A **global setting**, `update_check_enabled`, switches the automatic check off. «Check now», pressed by an
  administrator, still asks: it is an explicit request.
- On an installation updated by its operator the check does not exist, and the setting is off and locked.

**Rejected:** an environment variable for self-hosted installs: only whoever has access to the server could change it,
while the setting is in the hands of the administrator, inside the app.

## Consequences

- The two answers stay separate on purpose: a release can exist before its image is published, and the app announces an
  update only when both are true.
- Asking the registry with `HEAD` on the manifest does not raise the image's public download count (measured over one
  week), so the check does not inflate it.
- The cache is per process: with several server processes GitHub gets at most one request an hour from each.

## Source files

| Role | Path |
|------|------|
| Request to GitHub, cache | `backend/app/services/platform/release_check.py` |
| Route | `backend/app/api/v1/system/latest_release.py` |
| Image availability (unchanged) | `backend/app/services/platform/container_registry.py` |
| Setting | `backend/app/services/accounts/global_settings_service.py`, `frontend/src/lib/features/settings/tabs/GlobalSettingsTab.svelte` |
| The two answers together | `frontend/src/lib/features/update-check/updateCheck.ts` |
| Tests | `backend/test_scripts/test_services/test_release_check.py` |
