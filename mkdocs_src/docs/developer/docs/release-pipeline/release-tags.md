# 🔖 Release Tags and Publishing

A GitHub release's tag decides what the pipeline publishes and whether the in-app update prompt offers it. This page
says how to publish a release or a prerelease, how the job enforces the tag, and what the update prompt reads.

---

## 🚀 How to publish {: #prereleases }

- **Prerelease**: a new GitHub release with «Set as a pre-release» checked, on a new `vX.Y.Z-rc.N` tag.
- **Stable release**: a new GitHub release with «Set as a pre-release» unchecked, on a new plain `vX.Y.Z` tag, without
  `-rc.N` or any other suffix.
- **Never promote** a prerelease: publish the stable release from scratch, on its own tag.

The tag must match the release kind; the leading `v` is optional in both:

| Release kind | Tag | Example | On any other tag |
|--------------|-----|---------|------------------|
| Prerelease («Set as a pre-release» checked) | `vX.Y.Z-rc.N` | `v1.2.0-rc.1` | `::error title=Prerelease tag`, exit 1 |
| Stable release | Plain `vX.Y.Z`, no suffix | `v1.2.0` | `::error title=Release tag`, exit 1 |

**A prerelease is never promoted.** Of the release events, the workflow listens only to `published`. Promoting a
prerelease publishes nothing new (GitHub reports it as `released`), so the pipeline would not run: `latest` would not
move, the site would not be deployed, and the release notes would get no Docker section.

!!! warning "A published tag is never republished"

    Once a `vX.Y.Z` release is published, its tag is never moved, never deleted and created again, and its image is
    never replaced: a fix is a new release on the next tag. An `-rc.N` candidate is corrected by the next `-rc.N`.

    Whoever deploys from a tag may resolve it once and keep what it found, for example a hosting provider that pins
    the image's digest. If the same tag ever answers with another image, that is read as a possible tampering. A
    broken release is superseded, not rewritten.

---

## 🛡️ The tag guard {: #tag-guard }

The job's first step, «Release tag must match the release kind», checks the tag before the checkout. It runs for every
release, prerelease or stable (`if: github.event_name == 'release'`), and is skipped on nightlies and manual runs.

The release's prerelease flag selects the form the tag must have. Any other form fails the pipeline at once, with the
table's `::error` annotation: for example `v1.2.0`, `v1.2.0-beta.1` or `v1.2.0-rc` on a prerelease, `v1.2.0-rc.1` on a
stable release.

- Nothing is built or pushed, the site is not deployed, and the release notes are not updated.
- The GitHub release itself stays published.

The tag and the flag reach the check only through `env`, so neither is interpolated into the script. Bash matches the
tag as a whole string, not line by line as `grep` would:

```yaml
if: github.event_name == 'release'
env:
  TAG_NAME: ${{ github.event.release.tag_name }}
  PRERELEASE: ${{ github.event.release.prerelease }}
run: |
  if [ "$PRERELEASE" = "true" ]; then
    if ! [[ "$TAG_NAME" =~ ^v?[0-9]+\.[0-9]+\.[0-9]+-rc\.[0-9]+$ ]]; then
      echo "::error title=Prerelease tag::…"   # the tag, and how to publish instead
      exit 1
    fi
    echo "Prerelease tag OK: $TAG_NAME"
  else
    if ! [[ "$TAG_NAME" =~ ^v?[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
      echo "::error title=Release tag::…"      # the tag, and how to publish instead
      exit 1
    fi
    echo "Release tag OK: $TAG_NAME"
  fi
```

Each branch closes one mismatch between the flag and the tag:

- **A prerelease carries `-rc.N`.** The candidate status is then in the tag itself, not only in the flag, which can be
  edited. Neither `latest` nor the update prompt can mistake it for a release: under `auto`, metadata-action skips
  semver pre-releases ([Docker Images and Tags](docker-images.md#docker-images-and-tags)), and the prompt accepts only a
  plain `vX.Y.Z`.
- **A stable release carries a plain `vX.Y.Z`.** The deploy and the release notes follow the flag, while `latest` and
  the update prompt read the tag. An `-rc.N` tag published as stable would deploy the site and announce `:latest` in
  its notes, while `latest` stays in place and the prompt rejects the tag.

---

## 🏷️ The in-app update prompt {: #release-tag-convention }

For the «new version available» prompt, the server reads **`GET /repos/Librefolio/LibreFolio/releases/latest`**
(GitHub Releases API, `backend/app/services/platform/release_check.py`), and the web app compares the tag's version
numerically with the running one (`frontend/src/lib/features/update-check/updateCheck.ts`).
It runs for administrators after login, and on demand from the changelog modal.

A release reaches the prompt when:

- **Its tag is `vX.Y.Z`.** The leading `v` is optional (`1.2.0` works too), but the tag must be exactly three numbers.
  Anything else, `-rc.1` included, is an invalid release: the automatic check stays silent, a manual check reports an
  error.
- **It is not a draft, not a prerelease.** `releases/latest` never returns those, so a prerelease never triggers the
  prompt: it prompts only for stable updates.
- **It is numerically greater than the running version.** The comparison is per segment (major, minor, patch). A suffix
  on the running version is ignored: a build five commits after `v1.2.0` reports `v1.2.0-5-g<sha>` and counts as
  `1.2.0`.
- **Its image is on GHCR** (next section).

The release *name* is free-form: the prompt never reads it, and the modal shows the tag.

### 🐳 The image check

Images carry the version without the `v`: release `v1.2.0` publishes `1.2.0` (full), plus `1.2.0-light` and `latest`
(light) ([Docker Images and Tags](docker-images.md#docker-images-and-tags)). Before prompting:

1. The frontend asks the backend, through the authenticated endpoint
   `GET /api/v1/system/container-image-status?tag=1.2.0`, whether the release's `X.Y.Z` image is published.
2. The backend performs GHCR's anonymous token handshake, which a browser cannot complete through CORS
   (`backend/app/services/platform/container_registry.py`).
3. It sends a manifest `HEAD` request for `ghcr.io/librefolio/librefolio:X.Y.Z`.

| Answer | Status | Effect |
|--------|--------|--------|
| The manifest exists | `published` | The prompt may appear |
| `404` | `pending` | No prompt yet; a manual check reports the image as pending |
| Any other failure | `error` | The check fails closed |

The full `X.Y.Z` image is the pipeline's last push, after `X.Y.Z-light` and `latest`. No administrator is prompted
while the release run is still building, or when it fails before that push, a failed light build included. When the
prompt appears, every tag of the release already exists.

The CHANGELOG.md conventions the in-app changelog modal renders: `CLAUDE.md` → «Changelog Rules».

---

## 🔗 Related

- 🚀 **[Release & CI/CD Pipeline](index.md)** — triggers and flow
- 🐳 **[Docker Images and Tags](docker-images.md)** — the tags each run pushes
