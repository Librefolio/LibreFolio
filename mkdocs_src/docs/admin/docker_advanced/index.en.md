# 🐳 Advanced Docker Guide

For those who customize the Docker deployment, build their own image or run maintenance on the container.
For a first installation, start from the [Installation guide](../../user/installation.md).

Two Compose files:

| File | Image it runs |
| --- | --- |
| `docker-compose.prod.yml` | The official image from GHCR. The installation guide saves it as `docker-compose.yml`. |
| `docker-compose.yml`, in the repository | An image you build yourself with `./dev.py docker build`. |

Where the commands of these pages are run:

| Command | Where |
| --- | --- |
| `docker compose …` | On the host, in the folder that holds `docker-compose.yml` and `.env`. No checkout needed. |
| `./dev.py docker …` | On the host, in the root of a checkout of the repository. |
| `./dev.py docker exec <cmd>` | From the checkout; the command runs **inside the running container** ([details](commands.md#docker-exec)). |
| `docker compose run --rm librefolio …` | In the folder of `docker-compose.yml`, with the server stopped: a one-off container ([fixes](post_migration.md#post-migration-fixes)). |

---

## 📚 The Pages of This Guide {: #pages }

- 📄 **[The Compose File](compose.md)** — what `docker-compose.yml` sets, which value wins, the data directory, customizing it, environment variables
- 👤 **[User and Permissions](permissions.md)** — who owns the files of `LibreFolio-data/`, and how to match the host user
- 🛠️ **[Docker Commands](commands.md)** — build and run the image, `docker exec`, test mode
- 📈 **[Monitoring LibreFolio](monitoring.md)** — the `/api/v1/system/ready` check for Uptime Kuma or an orchestrator
- 🩹 **[Post-Migration Fixes](post_migration.md)** — the repairs at every start, and how to run them with the server stopped
- 💾 **[Database Backup](database_backup.md)** — a consistent copy of the database, with or without a stop
- ✅ **[Verify the Image You Pull](verify_image.md)** — check that an image comes from LibreFolio's pipeline

---

## ⚠️ Prerequisites {: #prerequisites }

1. **Docker group (Linux)**, to use Docker without `sudo`. On the host:

    ```bash
    sudo usermod -aG docker $USER
    ```

    Then log out and back in, or run `newgrp docker`. Without it, every `docker` and `docker compose` fails with a permission error.

2. **`.env` file**, next to the Compose file. `./dev.py docker build` refuses to proceed without it. In a checkout:

    ```bash
    cp .env.example .env
    $EDITOR .env          # review and customize parameters
    ```

---

## 🏗️ Architecture {: #architecture }

The image is **runtime-only**: the web app (SvelteKit) and the documentation (MkDocs) are built on the host and copied into it; `./dev.py docker build` does it for you.
Build stages, contents and startup: [Architecture overview → Docker image](../../developer/architecture/overview/docker.md#docker-image).

---

## 🏭 Production Considerations {: #production-considerations }

Before you run LibreFolio for real: [customize the Compose file](compose.md#1-customizing-docker-composeyml), set the [environment variables](compose.md#4-environment-variables), plan the [database backup](database_backup.md) and [verify the image](verify_image.md). Then expose it:

### 🔒 Security and Exposure (Tailscale and Reverse Proxy) {: #2-security-and-exposure-tailscale-and-reverse-proxy }

| Way | When | Guide |
| --- | --- | --- |
| <span class="lf-recommended"></span>**Tailscale** (recommended, the simplest) | Automatic HTTPS, without router ports or public DNS | [Tailscale Exposure Guide](../service_exposure.md) |
| **Classic reverse proxy** (Nginx, Traefik) | You already have a web infrastructure, SSL/TLS certificates of your own, several applications on one server, custom security headers or rate limiting | Below |

Once exposed, [Checking Connection Security](../connection_checks.md) shows how to check that users connect securely and, [behind a reverse proxy](../connection_proxy/index.md#reverse-proxy), that the session cookie is `Secure`.

Behind a classic reverse proxy, **in `.env`** also say which proxy to trust (`FORWARDED_ALLOW_IPS`) or which header holds the visitor's address (`LIBREFOLIO_CLIENT_IP_HEADER`): otherwise LibreFolio sees every visitor with the proxy's address, and reports it in the log and in the security checks. See [The Visitor's Address](../connection_proxy/visitor_address.md#client-address).

In the proxy configuration, do not compress again: LibreFolio already compresses with gzip (API JSON, JavaScript and CSS, documentation pages) and sends images and the live stream of the asset search as they are.

---

## 🔗 Related {: #related }

- 📄 **[Installation guide](../../user/installation.md)** — First installation, Image Variants
- 📄 **[Command-Line Tools](../cli_tools/index.md)** — Apply Migrations, Post-Migration Fixes
- 📄 **[Backups](../cli_backup/docker.md#backup-docker)** — Back Up with Docker
- 📄 **[Filesystem Layout](../filesystem.md)** — What to Back Up
- 📄 **[Checking Connection Security](../connection_checks.md)** — Behind a Reverse Proxy, The Visitor's Address
