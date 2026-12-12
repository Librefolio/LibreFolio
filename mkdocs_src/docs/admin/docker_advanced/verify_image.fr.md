# ✅ Vérifier l’image que vous téléchargez {: #verify-image }

Chaque image sur GHCR (`ghcr.io/librefolio/librefolio`, complète et légère) a une **attestation de construction**, signée par le pipeline de publication du dépôt du projet : cette image exacte y a été construite à partir de ce code. Aucune clé à nous à garder ou à perdre (GitHub prouve l’identité de l’exécution, Sigstore l’enregistre) : n’importe qui peut la vérifier.

**Où : là où vous avez Docker et le [GitHub CLI](https://cli.github.com/).**

1. Prenez le digest de l’image que vous avez téléchargée :

    ```bash
    # The digest of a tag (the line "Digest: sha256:…")
    docker buildx imagetools inspect ghcr.io/librefolio/librefolio:1.3.0
    ```

2. Demandez à GitHub de la vérifier :

    ```bash
    # Verify the attestation of that digest
    gh attestation verify oci://ghcr.io/librefolio/librefolio@sha256:<digest> --owner Librefolio
    ```

    Résultat : `✓ Verification succeeded!` avec le dépôt et le workflow qui l’a construite. Seulement une erreur → ce digest ne vient pas du pipeline de LibreFolio : ne l’exécutez pas.

L’attestation couvre tous les tags qui pointent vers le même digest (`1.3.0`, `latest`...). Les versions plus anciennes n’en ont aucune.
