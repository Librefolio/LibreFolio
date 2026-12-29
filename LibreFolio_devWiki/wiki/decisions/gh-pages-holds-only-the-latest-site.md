---
title: "The gh-pages branch holds only the latest documentation site"
category: decision
status: resolved
date: 2026-12-26
tags: [docs, mkdocs, release, gh-pages, repository-size, release-1.5]
related:
  - decisions/gallery-webp-with-png-fallback
  - concepts/ci-release-pipeline
  - decisions/static-demo-recorded-answers
---

# Decision: `gh-pages` keeps one commit

## Context

Each deploy of the public guide added a commit to `gh-pages` with the whole site, screenshots included. On 26/12/2026
the branch weighed 4.09 GB of the repository's 4.4 GB. The developer's condition: keep the history if it does not count,
remove it if it does.

The [[decisions/static-demo-recorded-answers|public demo]] is served from the same branch, and a job of its own
publishes it, apart from the guide.

## Decision

One program writes the branch, `scripts/pages_site.py`: the guide at the root of the site, the demo in `demo/`. Each
command replaces its own part and keeps the other as it is online.

- `dev.py mkdocs deploy` builds the guide and publishes it.
- `dev.py mkdocs demo-publish` publishes the demo; `--links-only` changes one file, the «Cloud» link.
- Every publication is **one commit with no parent**, pushed with a lease on what was read. If someone else published
  meanwhile, it starts over from there, three times at most.
- `.nojekyll` is written at the root.

**Why not `mkdocs gh-deploy`:** it writes the whole branch, so publishing the guide would erase the demo.

## Consequences

- The publications before the one online are not reachable from the branch. This cannot be undone from the repository.
- The space on GitHub is freed by its own garbage collection, not at once; a clone made before keeps the old commits
  until it prunes them.
- A release's site comes back from the release's full image (`/app/mkdocs_src/site`), or by rebuilding it from the tag
  in a separate worktree (`dev.py mkdocs gallery`, then `dev.py mkdocs build`).
- A deploy from a tag before 1.5 runs that tag's `dev.py`: it writes the whole branch with that release's guide alone,
  so the demo goes with it, and it adds a commit instead of replacing the branch.

## Source files

| Role | Path |
|------|------|
| The program that writes the branch | `scripts/pages_site.py` |
| Deploy and demo commands | `dev.py` |
| Deploy and publish steps | `.github/workflows/release.yml` |
| Tests | `backend/test_scripts/test_utilities/test_pages_site.py`, `backend/test_scripts/test_utilities/test_release_image_contract.py` |
| Developer docs | `mkdocs_src/docs/developer/docs/release-pipeline/publish.md`, `mkdocs_src/docs/developer/docs/release-pipeline/public-demo.md` |
