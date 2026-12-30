# 📄 El archivo Compose: `docker-compose.yml` {: #docker-composeyml }

Define el servicio `librefolio` y su directorio de datos persistentes.

---

## 🔝 Prioridad de resolución {: #resolution-priority }

De menor a mayor:

```mermaid
graph LR
    CodeDefaults[1. Valores predeterminados del código] --> EnvFile[2. Archivo .env]
    HostShell[3. Variables de entorno del host]
    DockerCompose[4. Bloque environment de docker-compose.yml]

    EnvFile --> HostShell
    HostShell --> DockerCompose
```

`.env` llega al contenedor mediante `env_file`; el bloque `environment:` lo sobrescribe.
Para los marcadores de posición `${…}` del archivo Compose, como `${PORT:-6040}`, una variable de tu shell prevalece sobre `.env`.

---

## 🔧 Servicio: `librefolio` {: #service-librefolio }

| Clave | Valor | Conviene saber |
| --- | --- | --- |
| 🏷️ `image` | `ghcr.io/librefolio/librefolio:latest` (archivo de producción) o tu `librefolio:latest` local (archivo del repositorio) | `LIBREFOLIO_IMAGE` en `.env` elige otra etiqueta |
| 🏗️ `build` | Solo el archivo del repositorio: compila el `Dockerfile` de la raíz | Argumentos `UID`, `GID` y `DOCS_VARIANT` |
| 🔌 `ports` | host `${PORT:-6040}` → contenedor `6040` | `PORT` elige el lado del host; dentro del contenedor el servidor siempre escucha en `6040`, el único puerto de la imagen |
| 📂 `volumes` | montaje bind `./LibreFolio-data` → `/app/backend/data/prod-docker` | |
| 📝 `env_file: .env` | Tu configuración (copiada de `.env.example`) | |
| 🌍 `environment` | `LIBREFOLIO_DATA_DIR` (ruta dentro del contenedor), `HOST=0.0.0.0`, `PORT=6040` | Déjalas como están. `PORT=6040` reemplaza el puerto del host de tu `.env`: los comandos de `dev.py` dentro del contenedor ([`docker exec`](commands.md#docker-exec)) buscan el servidor en el puerto correcto, y `db upgrade` lo ve en ejecución y se niega a iniciarse |
| 🩺 `healthcheck` | `GET /api/v1/system/health` cada 30 segundos | Solo le dice a Docker que el servidor responde |

---

## 💾 Directorio de datos: `LibreFolio-data/` {: #data-directory-librefolio-data }

**Montaje bind** junto al archivo Compose: base de datos SQLite, subidas personalizadas, informes de brókers, registros.
Sobrevive a detener, reiniciar y eliminar el contenedor; haces la copia de seguridad directamente desde el host.

La carpeta de trabajo de las copias de seguridad y la caché se quedan en el `/tmp` del contenedor, en el disco de Docker, no en la RAM: el espacio que necesita una copia de seguridad se toma ahí ([Carpetas fuera del directorio de datos](../filesystem.md#outside-folders)).

---

## 🎮 Personalizar `docker-compose.yml` {: #1-customizing-docker-composeyml }

El archivo Compose lee estas variables de `.env`: cámbialas allí, no en el archivo. Después de un cambio, reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

### `PORT` {: #compose-port }

El puerto del host que llega a LibreFolio, por ejemplo `PORT=3000`. Dentro del contenedor el servidor siempre escucha en `6040`.

**Predeterminado**: `6040`. Consulta [`PORT`](../configuration/server.md#port).

### `LIBREFOLIO_IMAGE` {: #compose-image }

La etiqueta de la imagen que se ejecuta, por ejemplo `LIBREFOLIO_IMAGE=ghcr.io/librefolio/librefolio:1.1.0`.

**Predeterminado**: `ghcr.io/librefolio/librefolio:latest` en `docker-compose.prod.yml`; `librefolio:latest`, compilada por `./dev.py docker build`, en el archivo del repositorio. Las etiquetas: [Variantes de la imagen](../../user/installation.md#image-variants-full-and-light).

### `UID`, `GID` {: #compose-uid-gid }

El usuario y el grupo propietarios de los archivos de datos, leídos solo cuando la imagen se compila desde el archivo del repositorio. Para hacerlos coincidir con los del host: `./dev.py docker build` como el usuario que debe ser el propietario de los archivos, o `UID=1001` y `GID=1001` en `.env`, y luego `docker compose build`.

**Predeterminado**: `1000`. Consulta [Usuario y permisos](permissions.md#user-and-permissions).

### `DOCS_VARIANT` {: #compose-docs-variant }

`light` compila la imagen sin las capturas de pantalla de esta documentación; se lee solo cuando la imagen se compila desde el archivo del repositorio.

**Predeterminado**: `full`. Las dos variantes: [Variantes de la imagen](../../user/installation.md#image-variants-full-and-light).

Tres cambios no son variables:

- 📂 **La ruta de datos**: el montaje bind en `docker-compose.yml`, por ejemplo `./my-data:/app/backend/data/prod-docker`.
- 📝 **Toda la configuración**: en `.env`, copiado de `.env.example` ([Variables de entorno](#4-environment-variables)).
- 🧠 **Un límite de memoria**, opcional: consulta [Memoria](../../user/installation.md#memory).

La primera cuenta creada en el navegador se convierte en la administradora: ningún comando. Para que LibreFolio la cree en el primer arranque, a partir de `LIBREFOLIO_ADMIN_EMAIL`: [El administrador inicial](../configuration_accounts/initial_admin.md#initial-admin).

??? example "📄 El `docker-compose.yml` del repositorio, anotado"

    ```yaml
    services:
      librefolio:
        image: ${LIBREFOLIO_IMAGE:-librefolio:latest}  # Built by ./dev.py docker build
        build:
          context: .
          args:
            UID: ${UID:-1000}              # UID owning the data files (build time only)
            GID: ${GID:-1000}              # GID owning the data files (build time only)
            DOCS_VARIANT: ${DOCS_VARIANT:-full}  # light = no documentation screenshots
        container_name: librefolio
        # No 'user:' directive — entrypoint starts as root, fixes permissions,
        # then drops to the numeric LIBREFOLIO_UID:LIBREFOLIO_GID via gosu, like ./dev.py docker exec.
        restart: unless-stopped
        ports:
          - "${PORT:-6040}:6040"           # Production port — change via PORT in .env
        volumes:
          - ./LibreFolio-data:/app/backend/data/prod-docker  # Persistent data (bind mount)
        env_file: .env                     # All config from .env file
        environment:
          - LIBREFOLIO_DATA_DIR=/app/backend/data/prod-docker  # Docker-specific override
          - HOST=0.0.0.0
          - PORT=6040                      # The container's port; PORT in .env sets the host side
        healthcheck:
          test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:6040/api/v1/system/health')"]
          interval: 30s
          timeout: 10s
          start_period: 15s
          retries: 3
    ```

    `docker-compose.prod.yml` tiene el mismo servicio sin `build:`; su imagen predeterminada es `ghcr.io/librefolio/librefolio:latest`.

---

## 🔑 Variables de entorno {: #4-environment-variables }

Toda la configuración está **en `.env`** (copiado de `.env.example`); deja las variables de Docker del bloque `environment:` como están. Cada variable y su efecto: [Guía de configuración](../configuration/index.md).

🔐 **Usuarios con la sesión iniciada tras los reinicios.** En `.env`, `JWT_SECRET` con una cadena aleatoria larga, por ejemplo la salida de `openssl rand -hex 32`:

```bash
JWT_SECRET=<output of openssl rand -hex 32>
```

Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
Sin ella, LibreFolio genera una clave nueva en cada arranque: cada reinicio o actualización del contenedor desconecta a todos.
