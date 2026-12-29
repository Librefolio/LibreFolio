# ✅ Verify the Image You Pull {: #verify-image }

Every image on GHCR (`ghcr.io/librefolio/librefolio`, full and light) has a **build attestation**, signed by the release pipeline of the project's repository: this exact image was built there from this code. No key of ours to keep or lose (GitHub proves the identity of the run, Sigstore records it): anyone can verify it.

**Where: where you have Docker and the [GitHub CLI](https://cli.github.com/).**

1. Take the digest of the image you pulled:

    ```bash
    # The digest of a tag (the line "Digest: sha256:…")
    docker buildx imagetools inspect ghcr.io/librefolio/librefolio:1.4.0
    ```

2. Ask GitHub to verify it, naming the version you expect:

    ```bash
    # Verify the attestation of that digest, for one version
    gh attestation verify oci://ghcr.io/librefolio/librefolio@sha256:<digest> \
      --repo Librefolio/LibreFolio \
      --signer-workflow Librefolio/LibreFolio/.github/workflows/release.yml \
      --source-ref refs/tags/v<version>
    ```

    - `--repo`: built by the project's repository.
    - `--signer-workflow`: by its release workflow.
    - `--source-ref`: from the version you meant to pull. `<version>` is the release, such as `1.4.0`, also for a `-light` image.

    **A nightly** (`nightly`, `nightly-light`) is built from the development branch: use `--source-ref refs/heads/dev`.

    In Windows PowerShell, write the command on one line, without the `\`.

    Result: `✓ Verification succeeded!` with the repository and the workflow that built it. On an error, do not run the image:

    - `expected SourceRepositoryRef to be …, got …`: LibreFolio built it, but not from that version. After `got` you read what it was built from.
    - Any other error: the image is not verified.

The attestation covers every tag that points to the same digest, as `latest` and the newest `-light` version do. Releases up to 1.2.1 have none.
