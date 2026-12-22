# 🐳 Docker Image {: #docker-image }

The production image is **runtime-only**: the frontend (SvelteKit) and the documentation (MkDocs) are built on the host
and copied in, so the image carries neither Node.js nor the documentation toolchain. Part of the
[System Architecture Overview](index.md).

- `./dev.py docker build` prepares those builds first (see
  [Developer Workflow → Docker Integration](../../dev_workflow.md#docker-integration)).
- The release workflow builds and tags the published images (see
  [Release & CI/CD Pipeline](../../docs/release-pipeline/docker-images.md#docker-images-and-tags)).

```mermaid
graph LR
    subgraph "Host (build)"
        FE["frontend/src"]
        MK["mkdocs_src/"]
        BE["backend/"]
        PF["Pipfile*"]
    end
    subgraph "Docker Image (runtime)"
        FB["frontend/build/"]
        MS["mkdocs_src/site/"]
        BC["backend/"]
        PP["Python packages"]
    end
    FE -- "npm run build" --> FB
    MK -- "mkdocs build" --> MS
    BE -- "copy" --> BC
    PF -- "pipenv requirements" --> PP
```

---

## 🧱 Build Stages {: #build-stages }

The stages of the `Dockerfile`:

| Stage | What it does |
|---|---|
| `docs-full`, `docs-light` | Take the pre-built `mkdocs_src/site/`; `docs-light` deletes the gallery images. The `DOCS_VARIANT` build argument picks one |
| `avatars-webp` | Converts a copy of the 30 default avatars to WebP (`scripts/docker/png_to_webp.py`, quality 85) |
| `backend-src` | `backend/` without the avatar PNGs, so the final stage takes only the WebP |
| `frontend` | Runs `scripts/docker/check_frontend_build.sh`, which refuses a debug, coverage-instrumented or sourcemapped `frontend/build/` |
| `pybuilder` | Installs `requirements.txt` with the compiler toolchain; only the installed packages reach the final stage |
| final | `python:3.13-slim`, plus `gosu`, `sqlite3`, `tzdata` and `tzdata-legacy` |

!!! example "Why the avatars are converted"

    About 24.7 MB of PNG become 2.6 MB of WebP. The repository keeps the full-size PNG, which the tests and a
    development server read; `seed_default_avatars()` reads either format.

??? info "Why `tzdata-legacy` is installed"

    `zoneinfo` reads the system's time zone database first; the PyPI `tzdata` package (a dependency in the `Pipfile`)
    is only a fallback. Debian keeps old names such as `Asia/Calcutta` and `US/Eastern` in `tzdata-legacy`: without
    it, a [scheduler](../../backend/scheduler/index.md#configuration-integration) time zone saved under such a name would
    fall back to UTC.

---

## 📦 Contents {: #image-contents }

- **In the image**: `backend/`, `scripts/`, `dev.py`, the checked frontend build, the documentation site, `VERSION`
  (the git version frozen at build time, since the image has no `.git/`) and `.env.example` copied as `/app/.env`.
- **Kept out** by `.dockerignore`, among others: `backend/data/`, `backend/test_scripts/`, the documentation sources
  and the developer journal.
- **`dev.py` command groups**: a group is registered only when the directories it needs exist. In the image `test`,
  `i18n`, `mkdocs translate` and `mkdocs translate-validate` stay listed but answer *not available in this
  installation* and exit with `2` (see [Test Mode in the Container](../../dev_workflow.md#docker-test-mode)).

---

## ▶️ Startup in the Container {: #container-startup }

1. `entrypoint.sh` starts as root, creates the data directory and hands it to the numeric
   `LIBREFOLIO_UID:LIBREFOLIO_GID` (the `UID`/`GID` build arguments, default `1000:1000`).
2. Only with `LIBREFOLIO_IDLE_SUSPEND_MODE=fly`, it gives that user the [API socket of Fly.io](#fly-api-socket).
3. `exec gosu` replaces it with the command. The default command is
   `python -m backend.app.launcher backend.app.main:app --host 0.0.0.0 --port 6040`: one worker, run by the
   [launcher](../security/backup-restore.md#backup-restore-launcher) as PID 1 of the container, which starts it again
   in place to apply a restore.
4. The server runs the same [startup steps](startup.md#startup-steps) as any server, so pending migrations and the
   post-migration fixes are applied before the first request: a container never needs a manual `db upgrade`.

- **The port** is always `6040`, the only port the image `EXPOSE`s. `PORT` only changes the host side of the Compose
  port mapping. Both Compose files set `PORT=6040` in `environment:`, so the `dev.py` commands run in the container
  read the port the server listens on.
- **The health check**: the image's `HEALTHCHECK` probes `/api/v1/system/health` on `6040`.
- **`./dev.py docker exec`** runs its command through `gosu` with the same numeric ids, so what it creates in the data
  directory belongs to the server's user.
- **`dev.py` started as root** (`docker exec`, `fly ssh console`) drops by itself: its first statement,
  `scripts/privilege_drop.py`, re-execs the same command through `gosu <uid>:<gid>` with the ids of the owner of
  `LIBREFOLIO_DATA_DIR`, when that directory exists, is owned by a non-root uid and `gosu` is on `PATH`. It sets
  `LIBREFOLIO_PRIVILEGES_DROPPED=1` before the exec, so the second pass never re-execs; `LIBREFOLIO_ALLOW_ROOT=1`
  keeps root. `dev.py backup` is skipped: `scripts/backup_cli.py` reads root-only secrets first, then switches to
  the data directory's owner in-process. Outside the image (not root, no variable, no `gosu`) it changes nothing. The call sits under
  `if __name__ == "__main__"`, so the tests that import `dev.py` never trigger it.

### 💤 The API socket of Fly.io {: #fly-api-socket }

The idle suspension asks Fly.io's Machines API to suspend the machine, on the Unix socket `/.fly/api`. Connecting to a
Unix socket takes write permission on it, and Fly creates this one `root:root 0755` at every boot. Only root can give it,
so the entrypoint does, before `gosu`.

| At `/.fly/api` | What `entrypoint.sh` does |
|---|---|
| A socket | `chown -h` to `LIBREFOLIO_UID`; group and permissions stay, so no other user can connect |
| Nothing | Waits 5 seconds at most, writes one line on stderr, goes on |
| A link, a file or a folder | Leaves it as it is, writes one line on stderr, goes on |
| A socket it cannot give | Writes why on stderr, goes on |

- **It never stops the boot**: a machine that cannot suspend itself still serves its users.
- **The wait is short but not zero**: once root is gone, a socket that comes late cannot be given until the next boot.
- **A container started as a non-root user** has nothing to give. The first attempt then logs `Idle suspend failed` with
  the reason `permission_denied`; `connection` is any other failure to reach the API.

!!! warning "One Fly app per instance"

    The socket speaks to the Machines API of the Fly app the machine belongs to, and whatever runs as the server's user
    can use it. Keep nothing else in that app.

    | On that socket, the server's user | What |
    |---|---|
    | Can | Suspend and stop this machine; read and write its metadata; list the names of the app's secrets |
    | Is refused (403) | Reading this machine, running a command in it, changing its configuration, deleting it; creating a machine; listing machines or volumes; reading or stopping a machine of another app |
    | Not known | Whether it can read the values of the secrets or write them; whether it can suspend a machine of another app, or reach that app's metadata or secrets |

    This is what a running machine answered, not a promise of Fly.io: it can change.

`utils entrypoint-fly-socket` runs the real entrypoint against a real `root:root 0755` socket, in containers of a
LibreFolio image already on the machine. Without Docker or an image its tests are skipped, and say so.
