# ✅ Verificare l'immagine che scaricate {: #verify-image }

Ogni immagine su GHCR (`ghcr.io/librefolio/librefolio`, completa e light) ha una **attestazione di build**, firmata dalla pipeline di rilascio del repository del progetto: questa esatta immagine è stata compilata lì da questo codice. Nessuna nostra chiave da conservare o perdere (GitHub dimostra l'identità dell'esecuzione, Sigstore la registra): chiunque può verificarla.

**Dove: dove hai Docker e la [GitHub CLI](https://cli.github.com/).**

1. Prendi il digest dell'immagine scaricata:

    ```bash
    # The digest of a tag (the line "Digest: sha256:…")
    docker buildx imagetools inspect ghcr.io/librefolio/librefolio:1.3.0
    ```

2. Chiedi a GitHub di verificarlo:

    ```bash
    # Verify the attestation of that digest
    gh attestation verify oci://ghcr.io/librefolio/librefolio@sha256:<digest> --owner Librefolio
    ```

    Risultato: `✓ Verification succeeded!` con repository e workflow che l'hanno compilata. Solo un errore → questo digest non viene dalla pipeline di LibreFolio: non eseguirlo.

L'attestazione copre ogni tag che punta allo stesso digest (`1.3.0`, `latest`...). Le release più vecchie non ne hanno.
