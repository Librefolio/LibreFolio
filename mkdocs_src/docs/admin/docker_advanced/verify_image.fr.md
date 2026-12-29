# ✅ Vérifier l’image que vous téléchargez {: #verify-image }

Chaque image sur GHCR (`ghcr.io/librefolio/librefolio`, complète et légère) a une **attestation de construction**, signée par le pipeline de publication du dépôt du projet : cette image exacte y a été construite à partir de ce code. Aucune clé à nous à garder ou à perdre (GitHub prouve l’identité de l’exécution, Sigstore l’enregistre) : n’importe qui peut la vérifier.

**Où : là où vous avez Docker et le [GitHub CLI](https://cli.github.com/).**

1. Prenez le digest de l’image que vous avez téléchargée :

    ```bash
    # The digest of a tag (the line "Digest: sha256:…")
    docker buildx imagetools inspect ghcr.io/librefolio/librefolio:1.4.0
    ```

2. Demandez à GitHub de la vérifier, en indiquant la version attendue :

    ```bash
    # Verify the attestation of that digest, for one version
    gh attestation verify oci://ghcr.io/librefolio/librefolio@sha256:<digest> \
      --repo Librefolio/LibreFolio \
      --signer-workflow Librefolio/LibreFolio/.github/workflows/release.yml \
      --source-ref refs/tags/v<version>
    ```

    - `--repo` : construite par le dépôt du projet.
    - `--signer-workflow` : par son workflow de publication.
    - `--source-ref` : à partir de la version que vous vouliez télécharger. `<version>` est la version publiée, par exemple `1.4.0`, aussi pour une image `-light`.

    **Une nightly** (`nightly`, `nightly-light`) est construite à partir de la branche de développement : utilisez `--source-ref refs/heads/dev`.

    Dans Windows PowerShell, écrivez la commande sur une seule ligne, sans les `\`.

    Résultat : `✓ Verification succeeded!` avec le dépôt et le workflow qui l’a construite. En cas d’erreur, n’exécutez pas l’image :

    - `expected SourceRepositoryRef to be …, got …` : LibreFolio l’a construite, mais pas à partir de cette version. Après `got`, vous lisez à partir de quoi elle a été construite.
    - Toute autre erreur : l’image n’est pas vérifiée.

L’attestation couvre tous les tags qui pointent vers le même digest, comme `latest` et la version `-light` la plus récente. Les versions jusqu’à la 1.2.1 n’en ont aucune.
