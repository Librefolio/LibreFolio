# ✅ Verify the Image You Pull {: #verify-image }

Every image on GHCR (`ghcr.io/librefolio/librefolio`, full and light) has a **build attestation**, signed by the release pipeline of the project's repository: this exact image was built there from this code. No key of ours to keep or lose (GitHub proves the identity of the run, Sigstore records it): anyone can verify it.

**Where: where you have Docker and the [GitHub CLI](https://cli.github.com/).**

1. Take the digest of the image you pulled:

    ```bash
    # The digest of a tag (the line "Digest: sha256:…")
    docker buildx imagetools inspect ghcr.io/librefolio/librefolio:1.3.0
    ```

2. Ask GitHub to verify it:

    ```bash
    # Verify the attestation of that digest
    gh attestation verify oci://ghcr.io/librefolio/librefolio@sha256:<digest> --owner Librefolio
    ```

    Result: `✓ Verification succeeded!` with the repository and the workflow that built it. Only an error → this digest does not come from LibreFolio's pipeline: do not run it.

The attestation covers every tag that points to the same digest (`1.3.0`, `latest`...). Older releases have none.
