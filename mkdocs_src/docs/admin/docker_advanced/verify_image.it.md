# ✅ Verificare l'immagine che scaricate {: #verify-image }

Ogni immagine su GHCR (`ghcr.io/librefolio/librefolio`, completa e light) ha una **attestazione di build**, firmata dalla pipeline di rilascio del repository del progetto: questa esatta immagine è stata compilata lì da questo codice. Nessuna nostra chiave da conservare o perdere (GitHub dimostra l'identità dell'esecuzione, Sigstore la registra): chiunque può verificarla.

**Dove: dove hai Docker e la [GitHub CLI](https://cli.github.com/).**

1. Prendi il digest dell'immagine scaricata:

    ```bash
    # The digest of a tag (the line "Digest: sha256:…")
    docker buildx imagetools inspect ghcr.io/librefolio/librefolio:1.4.0
    ```

2. Chiedi a GitHub di verificarlo, indicando la versione che ti aspetti:

    ```bash
    # Verify the attestation of that digest, for one version
    gh attestation verify oci://ghcr.io/librefolio/librefolio@sha256:<digest> \
      --repo Librefolio/LibreFolio \
      --signer-workflow Librefolio/LibreFolio/.github/workflows/release.yml \
      --source-ref refs/tags/v<version>
    ```

    - `--repo`: compilata dal repository del progetto.
    - `--signer-workflow`: dal suo workflow di rilascio.
    - `--source-ref`: dalla versione che volevi scaricare. `<version>` è la release, per esempio `1.4.0`, anche per un'immagine `-light`.

    **Una nightly** (`nightly`, `nightly-light`) è compilata dal ramo di sviluppo: usa `--source-ref refs/heads/dev`.

    In Windows PowerShell, scrivi il comando su una sola riga, senza le `\`.

    Risultato: `✓ Verification succeeded!` con repository e workflow che l'hanno compilata. In caso di errore, non eseguire l'immagine:

    - `expected SourceRepositoryRef to be …, got …`: l'ha compilata LibreFolio, ma non da quella versione. Dopo `got` leggi da cosa è stata compilata.
    - Qualunque altro errore: l'immagine non è verificata.

L'attestazione copre ogni tag che punta allo stesso digest, come fanno `latest` e la versione `-light` più recente. Le release fino alla 1.2.1 non ne hanno.
