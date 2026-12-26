---
title: "The gh-pages branch holds only the latest documentation site"
category: decision
status: resolved
date: 2026-12-26
tags: [docs, mkdocs, release, gh-pages, repository-size, release-1.5]
related:
  - decisions/gallery-webp-with-png-fallback
  - concepts/ci-release-pipeline
---

# Decision: `gh-pages` keeps one commit

## Context

Each deploy of the public guide added a commit to `gh-pages` with the whole site, screenshots included. On 26/12/2026
the branch weighed 4.09 GB of the repository's 4.4 GB. The developer's condition: keep the history if it does not count,
remove it if it does.

## Decision

`dev.py mkdocs deploy` runs `mkdocs gh-deploy --force --no-history`: `ghp-import` writes the site as one commit with no
parent and force-pushes it. `.nojekyll` and a `CNAME` of the site are written as before.

## Consequences

- From the first deploy with this command, the earlier deploys are no longer reachable from the branch. This cannot be
  undone from the repository.
- The space on GitHub is freed by its own garbage collection, not at once; a clone made before keeps the old commits
  until it prunes them.
- A release's site comes back from the release's full image (`/app/mkdocs_src/site`), or by rebuilding it from the tag
  in a separate worktree (`dev.py mkdocs gallery`, then `dev.py mkdocs build`).
- A deploy from an old tag replaces the public site, and runs that tag's `dev.py`, which keeps history.

## Source files

| Role | Path |
|------|------|
| Deploy command | `dev.py` |
| Deploy step | `.github/workflows/release.yml` |
| Test | `backend/test_scripts/test_utilities/test_release_image_contract.py` |
| Developer docs | `mkdocs_src/docs/developer/docs/release-pipeline/publish.md` |
