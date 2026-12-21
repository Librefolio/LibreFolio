# 🛠️ Comandos CLI {: #cli-commands }

**Dónde: raíz de una copia del repositorio.** `dev.py` envuelve las operaciones de Docker:

```bash
./dev.py docker build          # Build image (auto-builds frontend + docs)
./dev.py docker build --light  # Light variant: no documentation screenshots (tagged *-light)
./dev.py docker build --no-cache  # Full rebuild without Docker cache
./dev.py docker rebuild        # Build → stop → restart (one-step deploy)
./dev.py docker up             # Start containers
./dev.py docker down           # Stop containers
./dev.py docker logs -f        # Follow container logs
./dev.py docker status         # Show container status
./dev.py docker exec <cmd>     # Run a dev.py command inside the container
```

**Sin una copia del repositorio**, en la carpeta de `docker-compose.yml`, el trabajo del día a día:

| Acción | Comando |
| --- | --- |
| Iniciar | `docker compose up -d` |
| Detener | `docker compose down` |
| Seguir el registro | `docker compose logs -f` |
| Estado del contenedor | `docker compose ps` |

Variantes de la imagen:

- `--light` compila la imagen sin las capturas de pantalla de la documentación, que entonces se cargan desde el sitio en línea ([Variantes de la imagen](../../user/installation.md#image-variants-full-and-light)).
- Etiquetas locales: `librefolio:<version>` y `librefolio:latest` para la imagen completa, `librefolio:<version>-light` y `librefolio:latest-light` para la ligera; `<version>` es la versión git de la copia del repositorio. En el registro, en cambio, `latest` es la variante ligera y `latest-light` no existe.
- Para ejecutar tu compilación ligera con el archivo Compose del repositorio, **en `.env`**: `LIBREFOLIO_IMAGE=librefolio:latest-light`.

??? warning "🧱 Cuando `./dev.py docker build` se detiene"

    **No se puede descargar un recurso.** La compilación guarda en caché recursos externos (la fuente Noto Color Emoji para las banderas en Windows, MathJax para las fórmulas, Mermaid para los diagramas) para que la imagen funcione sin conexión. Si falta uno y no hay copia en caché, la compilación se detiene:

    ```text
    ❌ Resource cache incomplete — the build would ship without these:
       - noto-color-emoji: ...
    ```

    La imagen del botón *Buy Me a Coffee* es opcional: sin ella, la compilación sigue y el botón queda como un enlace de texto.

    La **primera compilación requiere internet** (o una caché precalentada). Cuando vuelva la red, ejecuta de nuevo la compilación; `./dev.py cache js` actualiza la caché a mano (`--force` vuelve a descargar todo).

    **El frontend es una compilación de depuración.** La imagen debe contener la compilación de producción de la aplicación web.

    `./dev.py docker build` vuelve a compilar `frontend/build/` en producción cuando la última compilación fue de depuración (`./dev.py server --test`, `./dev.py server --debug`, el ejecutor de pruebas), cuando las fuentes han cambiado o cuando no se compiló para esta versión ([detalles](../../developer/dev_workflow.md#docker-build-steps)).

    `docker build` o `docker compose build` se saltan ese paso: con `frontend/build/` en depuración o instrumentado para cobertura, la compilación se detiene:

    ```text
    ERROR: /build is not a production frontend build: it is a debug build (.build-debug = 1)
    Rebuild it with './dev.py front build', then build the image again.
    ```

    Ejecuta `./dev.py front build` y vuelve a compilar la imagen; o compila con `./dev.py docker build`.

??? tip "🖼️ Compilar una imagen completa con las capturas de pantalla de la documentación"

    Una imagen completa contiene las capturas solo si se generaron, y la documentación se recompiló con ellas, **antes** de la compilación: de lo contrario, una imagen completa local y una ligera son iguales salvo por la etiqueta. En la copia del repositorio:

    ```bash
    ./dev.py mkdocs gallery   # generate the screenshots
    ./dev.py mkdocs build     # rebuild the documentation with the screenshots
    ./dev.py docker build     # build the full image; it rebuilds for production the debug frontend the gallery leaves
    ```

    `./dev.py mkdocs gallery` requiere un entorno completo (`pipenv`) y los navegadores de Playwright. Inicia su propio servidor de pruebas y puebla la base de datos de pruebas (`--no-populate` omite volver a sembrarla). Tarda unos minutos.

---

## 📡 `docker exec` — Ejecutar comandos dentro del contenedor {: #docker-exec }

**Dónde: desde la copia del repositorio; el comando se ejecuta en el contenedor en marcha**, como el usuario del servidor: el `LIBREFOLIO_UID:LIBREFOLIO_GID` numérico de la imagen ([Usuario y permisos](permissions.md#user-and-permissions)), no root. Los archivos creados en `LibreFolio-data/` pertenecen a ese usuario desde el primer momento. Por ejemplo:

```bash
./dev.py docker exec user create admin admin@example.com Pass123!
./dev.py docker exec user list
```

**Sin una copia del repositorio**, en la carpeta de `docker-compose.yml`, `./dev.py docker exec user list` equivale a esta línea (`gosu`, que también usa el entrypoint, cambia a los ids de la imagen antes de que arranque `dev.py`):

```bash
docker compose exec librefolio sh -c 'exec gosu "${LIBREFOLIO_UID:-1000}:${LIBREFOLIO_GID:-1000}" python dev.py "$@"' sh user list
```

Un simple `docker compose exec librefolio python dev.py <cmd>` arranca como root, y también `python dev.py <cmd>` escrito en una shell del contenedor o de una máquina de Fly (`fly ssh console`). Entonces `dev.py` cambia por sí solo: antes de nada reinicia el mismo comando mediante `gosu` como propietario del directorio de datos (`LIBREFOLIO_DATA_DIR`). Lo que crea en `LibreFolio-data/` pertenece al usuario del servidor.

`dev.py backup` cambia más tarde, por sí solo: primero lee como root los archivos indicados con `--password-file` y `--instance-key-file`, así que funciona un secreto que solo root puede leer, y después continúa como propietario del directorio de datos ([Copia de seguridad segura](../cli_backup/secure.md#backup-secure)).

`LIBREFOLIO_ALLOW_ROOT=1` mantiene root a propósito; está desactivado por defecto. Actívalo para un solo comando, p. ej. `docker compose exec -e LIBREFOLIO_ALLOW_ROOT=1 librefolio python dev.py <cmd>`: lo que ese comando crea pertenece a root hasta el siguiente arranque, cuando el entrypoint devuelve el directorio al usuario de la imagen.

| Comando | En la imagen |
| --- | --- |
| `user`, `db`, `info`, `backup` | Funcionan ([Copia de seguridad con Docker](../cli_backup/docker.md#backup-docker)) |
| `test`, `i18n`, `mkdocs translate`, `mkdocs translate-validate` | Aparecen listados, pero solo responden que *no están disponibles en esta instalación*: la imagen contiene la aplicación, no el árbol de desarrollo |
| `./dev.py docker exec test db populate` | La misma respuesta *no disponible* que todos los comandos `test` |
| `./dev.py docker exec server --test` | Se detiene con `Frontend build failed. Server not started.`: el modo de pruebas recompila la aplicación web en depuración, lo que necesita Node.js y las fuentes; la imagen solo tiene la compilación de producción, sin Node.js. Como `./dev.py mkdocs gallery`, pertenece a una copia de desarrollo |

---

## 🔁 Las migraciones de la base de datos no necesitan ningún comando {: #database-migrations }

El servidor aplica las pendientes en cada arranque: después de `docker compose pull` y `docker compose up -d` no hay nada más que hacer. `docker compose restart librefolio` las reintenta tras un fallo.

No uses `./dev.py docker exec db upgrade`: `db upgrade` necesita el servidor detenido, y en el contenedor el servidor es el proceso principal, siempre en marcha.

??? info "Datos de una versión anterior"

    Una base de datos con dos cuentas cuyas direcciones de correo electrónico solo difieren en las mayúsculas detiene la actualización, y un reinicio no ayuda. Da primero otra dirección a una de ellas: [Dos cuentas con la misma dirección de email](../cli_tools/email_case_conflict.md#email-case-conflict).

---

## 🧪 Modo de pruebas {: #test-mode }

La imagen no tiene modo de pruebas: escucha solo en `6040`, el servidor de producción, y ambos archivos Compose publican solo ese puerto.

El servidor de pruebas (`./dev.py server --test`, puerto `6041` por defecto) es una herramienta de desarrollo: **en el host, desde una copia del código fuente**. Su base de datos, `backend/data/test/sqlite/app.db` por defecto, está separada de `LibreFolio-data/`; `./dev.py test db populate --force` la elimina y la vuelve a crear con datos de ejemplo.

Cómo iniciarlo y por qué no arranca en el contenedor: [Flujo de trabajo de desarrollo](../../developer/dev_workflow.md#docker-test-mode).
