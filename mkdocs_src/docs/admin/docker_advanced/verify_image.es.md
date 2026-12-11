# ✅ Verificar la imagen que descargas {: #verify-image }

Cada imagen de GHCR (`ghcr.io/librefolio/librefolio`, completa y ligera) tiene una **atestación de compilación**, firmada por el pipeline de publicación del repositorio del proyecto: esta imagen exacta se compiló allí a partir de este código. No hay ninguna clave nuestra que guardar ni perder (GitHub prueba la identidad de la ejecución, Sigstore la registra): cualquiera puede verificarla.

**Dónde: donde tengas Docker y la [CLI de GitHub](https://cli.github.com/).**

1. Obtén el digest de la imagen que descargaste:

    ```bash
    # The digest of a tag (the line "Digest: sha256:…")
    docker buildx imagetools inspect ghcr.io/librefolio/librefolio:1.3.0
    ```

2. Pide a GitHub que la verifique:

    ```bash
    # Verify the attestation of that digest
    gh attestation verify oci://ghcr.io/librefolio/librefolio@sha256:<digest> --owner Librefolio
    ```

    Resultado: `✓ Verification succeeded!` con el repositorio y el workflow que la compiló. Solo un error → este digest no procede del pipeline de LibreFolio: no la ejecutes.

La atestación cubre cada etiqueta que apunta al mismo digest (`1.3.0`, `latest`...). Las versiones más antiguas no la tienen.
