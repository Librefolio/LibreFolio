# ✅ Verificar la imagen que descargas {: #verify-image }

Cada imagen de GHCR (`ghcr.io/librefolio/librefolio`, completa y ligera) tiene una **atestación de compilación**, firmada por el pipeline de publicación del repositorio del proyecto: esta imagen exacta se compiló allí a partir de este código. No hay ninguna clave nuestra que guardar ni perder (GitHub prueba la identidad de la ejecución, Sigstore la registra): cualquiera puede verificarla.

**Dónde: donde tengas Docker y la [CLI de GitHub](https://cli.github.com/).**

1. Obtén el digest de la imagen que descargaste:

    ```bash
    # The digest of a tag (the line "Digest: sha256:…")
    docker buildx imagetools inspect ghcr.io/librefolio/librefolio:1.4.0
    ```

2. Pide a GitHub que la verifique, indicando la versión que esperas:

    ```bash
    # Verify the attestation of that digest, for one version
    gh attestation verify oci://ghcr.io/librefolio/librefolio@sha256:<digest> \
      --repo Librefolio/LibreFolio \
      --signer-workflow Librefolio/LibreFolio/.github/workflows/release.yml \
      --source-ref refs/tags/v<version>
    ```

    - `--repo`: compilada por el repositorio del proyecto.
    - `--signer-workflow`: por su workflow de publicación.
    - `--source-ref`: a partir de la versión que querías descargar. `<version>` es la versión publicada, por ejemplo `1.4.0`, también para una imagen `-light`.

    **Una nightly** (`nightly`, `nightly-light`) se compila desde la rama de desarrollo: usa `--source-ref refs/heads/dev`.

    En Windows PowerShell, escribe el comando en una sola línea, sin las `\`.

    Resultado: `✓ Verification succeeded!` con el repositorio y el workflow que la compiló. Si hay un error, no ejecutes la imagen:

    - `expected SourceRepositoryRef to be …, got …`: la compiló LibreFolio, pero no a partir de esa versión. Después de `got` lees a partir de qué se compiló.
    - Cualquier otro error: la imagen no está verificada.

La atestación cubre cada etiqueta que apunta al mismo digest, como hacen `latest` y la versión `-light` más reciente. Las versiones hasta la 1.2.1 no la tienen.
