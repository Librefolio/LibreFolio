# 🛠️ Docker Commands {: #cli-commands }

**Where: root of a checkout of the repository.** `dev.py` wraps the Docker operations:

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

**Without a checkout**, in the folder of `docker-compose.yml`, the day-to-day work:

| Action | Command |
| --- | --- |
| Start | `docker compose up -d` |
| Stop | `docker compose down` |
| Follow the log | `docker compose logs -f` |
| Container status | `docker compose ps` |

Image variants:

- `--light` builds the image without the documentation screenshots, which then load from the online site ([Image Variants](../../user/installation.md#image-variants-full-and-light)).
- Local tags: `librefolio:<version>` and `librefolio:latest` for the full image, `librefolio:<version>-light` and `librefolio:latest-light` for the light one; `<version>` is the git version of the checkout. On the registry, instead, `latest` is the light variant and `latest-light` does not exist.
- To run your light build with the repository's Compose file, **in `.env`**: `LIBREFOLIO_IMAGE=librefolio:latest-light`.

??? warning "🧱 When `./dev.py docker build` stops"

    **A resource cannot be downloaded.** The build caches external resources (the Noto Color Emoji font for flags on Windows, MathJax for formulas, Mermaid for diagrams) so that the image works offline. If one is missing and there is no cached copy, the build stops:

    ```text
    ❌ Resource cache incomplete — the build would ship without these:
       - noto-color-emoji: ...
    ```

    The image of the *Buy Me a Coffee* button is optional: without it the build goes on, and the button stays a text link.

    The **first build requires internet** (or a pre-warmed cache). With the network back, run the build again; `./dev.py cache js` refreshes the cache by hand (`--force` re-downloads everything).

    **The frontend is a debug build.** The image must contain the production build of the web app.

    `./dev.py docker build` rebuilds `frontend/build/` in production when the last build was a debug one (`./dev.py server --test`, `./dev.py server --debug`, test runner), when the sources have changed, or when it was not built for this version ([details](../../developer/dev_workflow.md#docker-build-steps)).

    `docker build` or `docker compose build` skip that step: with `frontend/build/` in debug or instrumented for coverage, the build stops:

    ```text
    ERROR: /build is not a production frontend build: it is a debug build (.build-debug = 1)
    Rebuild it with './dev.py front build', then build the image again.
    ```

    Run `./dev.py front build`, then build the image again; or build with `./dev.py docker build`.

??? tip "🖼️ Building a full image with the documentation screenshots"

    A full image contains the screenshots only if they were generated, and the documentation rebuilt with them, **before** the build: otherwise a local full image and a light one are the same apart from the tag. In the checkout:

    ```bash
    ./dev.py mkdocs gallery   # generate the screenshots
    ./dev.py mkdocs build     # rebuild the documentation with the screenshots
    ./dev.py docker build     # build the full image; it rebuilds for production the debug frontend the gallery leaves
    ```

    `./dev.py mkdocs gallery` requires a complete environment (`pipenv`) and the Playwright browsers. It starts its own test server and populates the test database (`--no-populate` skips reseeding). It takes a few minutes.

---

## 📡 `docker exec` — Running Commands Inside the Container {: #docker-exec }

**Where: from the checkout; the command runs in the running container**, as the server's user: the numeric `LIBREFOLIO_UID:LIBREFOLIO_GID` of the image ([User and Permissions](permissions.md#user-and-permissions)), not root. Files created in `LibreFolio-data/` belong to that user straight away. For example:

```bash
./dev.py docker exec user create admin admin@example.com Pass123!
./dev.py docker exec user list
```

**Without a checkout**, in the folder of `docker-compose.yml`, `./dev.py docker exec user list` is the same as this line (`gosu`, also used by the entrypoint, switches to the image's ids before `dev.py` starts):

```bash
docker compose exec librefolio sh -c 'exec gosu "${LIBREFOLIO_UID:-1000}:${LIBREFOLIO_GID:-1000}" python dev.py "$@"' sh user list
```

A plain `docker compose exec librefolio python dev.py <cmd>` starts as root, and so does `python dev.py <cmd>` typed in a shell of the container or of a Fly machine (`fly ssh console`). `dev.py` then switches by itself: before anything else it restarts the same command through `gosu` as the owner of the data directory (`LIBREFOLIO_DATA_DIR`). What it creates in `LibreFolio-data/` belongs to the server's user.

`dev.py backup` switches later, by itself: it first reads as root the files given with `--password-file` and `--instance-key-file`, so a secret only root can read works, then it continues as the owner of the data directory ([Secure backup](../cli_backup/secure.md#backup-secure)).

`LIBREFOLIO_ALLOW_ROOT=1` keeps root on purpose; it is off by default. Set it for one command, e.g. `docker compose exec -e LIBREFOLIO_ALLOW_ROOT=1 librefolio python dev.py <cmd>`: what that command creates belongs to root until the next start, when the entrypoint hands the directory back to the image's user.

| Command | In the image |
| --- | --- |
| `user`, `db`, `info`, `backup` | They work ([Back Up with Docker](../cli_backup/docker.md#backup-docker)) |
| `test`, `i18n`, `mkdocs translate`, `mkdocs translate-validate` | Listed, but they only answer that they are *not available in this installation*: the image contains the application, not the development tree |
| `./dev.py docker exec test db populate` | The same *not available* answer as every `test` command |
| `./dev.py docker exec server --test` | Stops with `Frontend build failed. Server not started.`: test mode rebuilds the web app in debug, which needs Node.js and the sources; the image has only the production build, without Node.js. Like `./dev.py mkdocs gallery`, it belongs to a development checkout |

---

## 🔁 Database Migrations Need No Command {: #database-migrations }

The server applies the pending migrations at every start: after `docker compose pull` and `docker compose up -d` there is nothing else to do. `docker compose restart librefolio` retries them after a failure.

Do not use `./dev.py docker exec db upgrade`: `db upgrade` needs the server stopped, and in the container the server is the main process, always running.

??? info "Data from an earlier version"

    A database with two accounts whose email addresses differ only in capitals stops the upgrade, and a restart does not help. Give one of them another address first: [Two Accounts with the Same Email Address](../cli_tools/email_case_conflict.md#email-case-conflict).

---

## 🧪 Test Mode {: #test-mode }

The image has no test mode: it listens only on `6040`, the production server, and both Compose files publish only that port.

The test server (`./dev.py server --test`, port `6041` by default) is a developer tool: **on the host, from a source checkout**. Its database, `backend/data/test/sqlite/app.db` by default, is separate from `LibreFolio-data/`; `./dev.py test db populate --force` deletes and recreates it with mock data.

How to start it, and why it does not start in the container: [Developer Workflow](../../developer/dev_workflow.md#docker-test-mode).
