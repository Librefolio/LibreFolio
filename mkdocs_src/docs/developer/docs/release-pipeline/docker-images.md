# 🐳 Docker Images and Tags {: #docker-images-and-tags }

After the documentation steps, the job builds the two image variants of `ghcr.io/librefolio/librefolio`, light first
and full last, and pushes them to GHCR with the tags of the run. What the variants contain, and which tag users should
pick, is written for users in
[Installation → Image Variants](../../../user/installation.md#image-variants-full-and-light).

```mermaid
flowchart TD
    N["Generate requirements.txt"] --> N2["Free runner disk space"]
    N2 --> O["QEMU, Buildx, GHCR login"]
    O --> P["Docker metadata: full and light tags"]
    P --> Q1{"Light tags?"}
    Q1 -->|yes| Q2["Build and push the light image, amd64 + arm64, DOCS_VARIANT=light"]
    Q1 -->|none| Q3
    Q2 --> Q2A["Attest the light image"]
    Q2A --> Q3{"Full tags?"}
    Q3 -->|yes| Q4["Build and push the full image, amd64 + arm64"]
    Q3 -->|none| Q5
    Q4 --> Q4A["Attest the full image"]
    Q4A --> Q5["Check every pushed tag's manifest for amd64 and arm64"]
```

---

## 🏗️ The build steps

1. `pipenv requirements > requirements.txt` generates the requirements the `Dockerfile` installs.
2. The job frees runner disk space: it removes the Android, .NET and GHC SDKs, which nothing here uses. After the
   gallery, a build from scratch of the two architectures could fill the disk.
3. It sets up QEMU and Buildx, and logs in to GHCR with the workflow's `GITHUB_TOKEN`.
4. Two `docker/metadata-action` steps compute the tags.
5. Two `docker/build-push-action` steps build the image from the repository root and push it, sharing the GitHub
   Actions layer cache (`type=gha`, `mode=max`).

| Variant | Build | Documentation images |
|---------|-------|----------------------|
| **Light**, pushed first | `DOCS_VARIANT=light` | The `Dockerfile`'s `docs-light` stage deletes every image and video file under the site's `gallery/` folder before it reaches the final image |
| **Full**, pushed last | The default `Dockerfile` build | The screenshots as WebP: the `docs-full` stage deletes the PNGs |

Both variants carry the 30 default avatars as WebP too: the `avatars-webp` and `backend-src` stages let no PNG of
`backend/staticResources/Avatars/` reach the image.

---

## ⏱️ Push order and build guards

**Light first, full last.** The in-app update prompt checks the plain `X.Y.Z` tag, the full variant's
([The in-app update prompt](release-tags.md#release-tag-convention)). Pushed last, that tag appears only once
`X.Y.Z-light` and `latest` exist. If the light build fails, the full build does not run (an `if:` without a status
function implies `success()`), so `X.Y.Z` is never pushed and no one is prompted.

**A build runs only when its metadata step yields a tag**: `if: steps.meta-light.outputs.tags != ''` for the light
build, `if: steps.meta.outputs.tags != ''` for the full one. A push without a tag can only fail (buildx: `tag is needed
when pushing to registry`), so a variant with nothing to publish is skipped instead.

**Multi-arch.** Both builds set `platforms: linux/amd64,linux/arm64`. arm64 is built under QEMU, so the builds are
slower.

---

## ✅ Attestation and manifest checks

- **Attestation.** «Attest the Light Image (build provenance)» and «Attest the Full Image (build provenance)»
  (`actions/attest-build-provenance`) sign a build attestation of each pushed image's digest, keyless through the
  run's OIDC token and Sigstore, and push it to the registry. It is attached to the digest, so it covers every tag of
  the variant. Each runs only when its build produced a digest. The users' side is in
  [Docker Advanced](../../../admin/docker_advanced/verify_image.md#verify-image).
- **Manifest checks.** «Check the light image manifests (amd64 and arm64)» and «Check the image manifests (amd64 and
  arm64)» run `docker buildx imagetools inspect` on every pushed tag. They fail the job if a manifest lacks
  `linux/amd64` or `linux/arm64`. Each runs only when its metadata step yielded tags.

!!! warning "Renaming the repository or `release.yml` breaks the verification"

    Whoever verifies the signature of an image relies on both names, the repository's and the workflow file's.

---

## 🏷️ Tags per run

| Run | Light variant (pushed first) | Full variant (pushed last) |
|-----|------------------------------|----------------------------|
| Stable release `vX.Y.Z` published | `X.Y.Z-light`, `latest` | `X.Y.Z` |
| Prerelease `vX.Y.Z-rc.N` published, e.g. `v1.2.0-rc.1` | `X.Y.Z-rc.N-light` | `X.Y.Z-rc.N` |
| Push to `dev`, or manual run from `dev` | `nightly-light` | `nightly` |
| Manual run from `main` | `latest` | none: build skipped |
| Manual run from any other branch | none: build skipped | none: build skipped |

- **No `v` in image tags.** The version tags are `docker/metadata-action`'s `{{version}}`: release `v1.2.0` publishes
  `1.2.0`, not `v1.2.0`. Only the GitHub release tag has the `v`, and the in-app update prompt accepts both forms.
- **There is no `latest-light` tag**: `latest` itself is the light variant.

```yaml
# Extract Docker Metadata (Version): full variant
flavor: |
  latest=false
tags: |
  type=semver,pattern={{version}}
  type=raw,value=nightly,enable=${{ github.ref_name == 'dev' }}

# Extract Docker Metadata (Light Variant)
flavor: |
  latest=${{ (github.event_name == 'release' && !github.event.release.prerelease) && 'auto' || 'false' }}
tags: |
  type=semver,pattern={{version}},suffix=-light
  type=raw,value=latest,enable=${{ github.ref_name == 'main' }}
  type=raw,value=nightly-light,enable=${{ github.ref_name == 'dev' }}
```

### 🔝 Who moves `latest`

`latest` is the light variant, moved only by a stable release or a manual run from `main`. Under the flavor
`latest=auto`, `docker/metadata-action` adds `latest` on its own whenever a `type=semver` tag matches a stable version.

- **The full variant sets `flavor: latest=false`.** Otherwise metadata-action would add `latest` to its semver tag
  too; with `false`, `latest` stays on the light variant whatever the push order.
- **The light variant uses `auto`** only for a release that is not a GitHub prerelease, and `false` for every other
  run. Its raw `latest` tag is enabled only on `main`.
- **The flavor is never `latest=true`**, which would add `latest` to every raw tag as well, `nightly-light` included.

Hence:

- a GitHub prerelease publishes only its own version tags, `X.Y.Z-rc.N` and `X.Y.Z-rc.N-light`: the
  [release tag guard](release-tags.md#tag-guard) lets no other tag through, and the `false` flavor would keep
  `latest` in place on any tag;
- a stable release reaches these steps only on a plain `vX.Y.Z` tag, which the same guard enforces. On a tag such as
  `v1.3.0-rc.1`, `latest` would stay in place, since under `auto` metadata-action skips semver pre-releases.

---

## 🔗 Related

- 🔖 **[Release Tags and Publishing](release-tags.md)** — the tag forms and the update prompt
- 🔢 **[Version Stamps](version-stamps.md#version-stamps)** — the version the images carry
