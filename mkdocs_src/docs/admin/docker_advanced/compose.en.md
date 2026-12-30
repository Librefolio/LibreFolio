# 📄 The Compose File: `docker-compose.yml` {: #docker-composeyml }

It defines the `librefolio` service and its persistent data directory.

---

## 🔝 Resolution Priority {: #resolution-priority }

From lowest to highest:

```mermaid
graph LR
    CodeDefaults[1. Code Defaults] --> EnvFile[2. .env File]
    HostShell[3. Host Env Variables]
    DockerCompose[4. docker-compose.yml environment block]

    EnvFile --> HostShell
    HostShell --> DockerCompose
```

`.env` reaches the container through `env_file`; the `environment:` block overrides it.
For the `${…}` placeholders of the Compose file, such as `${PORT:-6040}`, a variable of your shell wins over `.env`.

---

## 🔧 Service: `librefolio` {: #service-librefolio }

| Key | Value | Good to know |
| --- | --- | --- |
| 🏷️ `image` | `ghcr.io/librefolio/librefolio:latest` (production file) or your local `librefolio:latest` (repository file) | `LIBREFOLIO_IMAGE` in `.env` picks another tag |
| 🏗️ `build` | Repository file only: builds the `Dockerfile` in the root | Arguments `UID`, `GID` and `DOCS_VARIANT` |
| 🔌 `ports` | host `${PORT:-6040}` → container `6040` | `PORT` chooses the host side; inside the container the server always listens on `6040`, the only port of the image |
| 📂 `volumes` | bind mount `./LibreFolio-data` → `/app/backend/data/prod-docker` | |
| 📝 `env_file: .env` | Your configuration (copied from `.env.example`) | |
| 🌍 `environment` | `LIBREFOLIO_DATA_DIR` (path in the container), `HOST=0.0.0.0`, `PORT=6040` | Leave them as they are. `PORT=6040` replaces the host port of your `.env`: the `dev.py` commands in the container ([`docker exec`](commands.md#docker-exec)) look for the server on the right port, and `db upgrade` sees it running and refuses to start |
| 🩺 `healthcheck` | `GET /api/v1/system/health` every 30 seconds | It only tells Docker that the server answers |

---

## 💾 Data Directory: `LibreFolio-data/` {: #data-directory-librefolio-data }

**Bind mount** next to the Compose file: SQLite database, custom uploads, broker reports, logs.
It survives container stop, restart and removal; you back it up straight from the host.

The work folder of the backups and the cache stay in the container's `/tmp`, on the disk of Docker, not in RAM: the space a backup needs is taken there ([Folders Outside the Data Directory](../filesystem.md#outside-folders)).

---

## 🎮 Customizing `docker-compose.yml` {: #1-customizing-docker-composeyml }

The Compose file reads these variables from `.env`: change them there, not in the file. After a change, restart LibreFolio. With Docker Compose, run `docker compose up -d`.

### `PORT` {: #compose-port }

The port of the host that reaches LibreFolio, for example `PORT=3000`. Inside the container the server always listens on `6040`.

**Default**: `6040`. See [`PORT`](../configuration/server.md#port).

### `LIBREFOLIO_IMAGE` {: #compose-image }

The image tag to run, for example `LIBREFOLIO_IMAGE=ghcr.io/librefolio/librefolio:1.1.0`.

**Default**: `ghcr.io/librefolio/librefolio:latest` in `docker-compose.prod.yml`; `librefolio:latest`, built by `./dev.py docker build`, in the repository's file. The tags: [Image Variants](../../user/installation.md#image-variants-full-and-light).

### `UID`, `GID` {: #compose-uid-gid }

The user and group that own the data files, read only when the image is built from the repository's file. To match the host's: `./dev.py docker build` as the user who must own the files, or `UID=1001` and `GID=1001` in `.env`, then `docker compose build`.

**Default**: `1000`. See [User and Permissions](permissions.md#user-and-permissions).

### `DOCS_VARIANT` {: #compose-docs-variant }

`light` builds the image without the screenshots of this documentation; read only when the image is built from the repository's file.

**Default**: `full`. The two variants: [Image Variants](../../user/installation.md#image-variants-full-and-light).

Three changes are not variables:

- 📂 **The data path**: the bind mount in `docker-compose.yml`, for example `./my-data:/app/backend/data/prod-docker`.
- 📝 **All the configuration**: in `.env`, copied from `.env.example` ([Environment Variables](#4-environment-variables)).
- 🧠 **A memory limit**, optional: see [Memory](../../user/installation.md#memory).

The first account created in the browser becomes the administrator: no command. To have LibreFolio create it at the first start, from `LIBREFOLIO_ADMIN_EMAIL`: [The Initial Administrator](../configuration_accounts/initial_admin.md#initial-admin).

??? example "📄 The repository's `docker-compose.yml`, annotated"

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

    `docker-compose.prod.yml` has the same service without `build:`; its default image is `ghcr.io/librefolio/librefolio:latest`.

---

## 🔑 Environment Variables {: #4-environment-variables }

All configuration is **in `.env`** (copied from `.env.example`); leave the Docker variables of the `environment:` block as they are. Every variable and its effect: [Configuration Guide](../configuration/index.md).

🔐 **Users signed in across restarts.** In `.env`, `JWT_SECRET` to a long random string, for example the output of `openssl rand -hex 32`:

```bash
JWT_SECRET=<output of openssl rand -hex 32>
```

Restart LibreFolio. With Docker Compose, run `docker compose up -d`.
Without it, LibreFolio generates a new key at every start: every restart or update of the container signs everyone out.
