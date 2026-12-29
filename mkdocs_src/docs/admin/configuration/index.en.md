# 📝 Configuration

LibreFolio's startup options live in a `.env` file: ports, the data folder, logging, login sessions, sign-ups, secrets and a few optional features.

**Where it goes**: in the `.env` file in LibreFolio's folder (the root of the project; with Docker, the folder of `docker-compose.yml`). With Docker, the same variables also work in the `environment:` block of `docker-compose.yml`, which wins over `.env`. LibreFolio reads `.env` when it starts.

The options you change from inside the app are the [Global Settings](../settings/index.md) instead.

!!! info "📚 This guide is in several pages"

    - [Configuration: Secrets and Plugin Settings](../configuration_secrets/index.md): the options that are secrets, how to read them from files, the instance key and the settings of the plugins.
    - [Configuration: Checks and Protections](../configuration_security/index.md): what LibreFolio checks at startup, the browser protections (Content-Security-Policy, frame protection) and how it stops.
    - [Configuration: Accounts and Asset Search](../configuration_accounts/index.md): who can sign up, the limit on failed sign-ins, the initial administrator, the order of the price providers in the search and the web search.

---

## 🔧 Create the `.env` File {: #create-the-env-file }

**In LibreFolio's folder**, from a terminal:

1. Copy the sample file:

    ```bash
    cp .env.example .env
    ```

    You get a `.env` with every option, grouped by what they do. With the pre-built Docker image, the [Docker installation](../../user/installation.md) guide downloads the same sample as `.env`.

2. Edit the values you need. A commented option, such as `# SESSION_COOKIE_SECURE=auto`, shows the default: remove the `#` only to change the value. Names are case-sensitive.

3. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

---

## ✏️ Main Options {: #main-options }

**Where**: in LibreFolio's `.env`, or in the container's environment (`environment:` block of `docker-compose.yml`). Then restart LibreFolio. With Docker Compose, run `docker compose up -d`.

A value of the wrong type or out of range stops the server at startup with an error. The exceptions are written under each option, with what appears in the log.

| Page | Options |
| --- | --- |
| [Server, data and logs](server.md) | [`PORT`](server.md#port), [`TEST_PORT`](server.md#test-port), [`LIBREFOLIO_DATA_DIR`](server.md#librefolio-data-dir), [`LIBREFOLIO_WORK_DIR`](server.md#librefolio-work-dir), [`LIBREFOLIO_CACHE_DIR`](server.md#librefolio-cache-dir), [`SQLITE_TMPDIR`](server.md#sqlite-tmpdir), [`LOG_LEVEL`](server.md#log-level), [`PREVIEW_CACHE_MAX_MB`](server.md#preview-cache-max-mb), [`LIBREFOLIO_AI_EXPORT_PROCESSES`](server.md#librefolio-ai-export-processes) |
| [Login sessions and reverse proxies](sessions.md) | [`JWT_SECRET`](sessions.md#jwt-secret), [`SESSION_COOKIE_SECURE`](sessions.md#session-cookie-secure), [`LIBREFOLIO_CLIENT_IP_HEADER`](sessions.md#librefolio-client-ip-header) |
| [Browser protections and API documentation](protections.md) | [`LIBREFOLIO_FRAME_PROTECTION`](protections.md#librefolio-frame-protection), [`LIBREFOLIO_FRAME_ANCESTORS`](protections.md#librefolio-frame-ancestors), [`LIBREFOLIO_CSP_REPORT_ONLY`](protections.md#librefolio-csp-report-only), [`LIBREFOLIO_API_DOCS`](protections.md#librefolio-api-docs) |
| [Instance links: support, terms of service, privacy](instance_links.md) | [`LIBREFOLIO_SUPPORT_URL`](instance_links.md#librefolio-support-url), [`LIBREFOLIO_TOS_URL`](instance_links.md#librefolio-tos-url), [`LIBREFOLIO_PRIVACY_URL`](instance_links.md#librefolio-privacy-url) |
| [Backup and space](backup_space.md) | [`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`](backup_space.md#librefolio-backup-max-upload-mb), [`LIBREFOLIO_BACKUP_MAX_RESTORE_MB`](backup_space.md#librefolio-backup-max-restore-mb), [`LIBREFOLIO_BACKUP_RECIPIENTS`](backup_space.md#librefolio-backup-recipients), [`LIBREFOLIO_STORAGE_LIMIT_MB`](backup_space.md#librefolio-storage-limit-mb) |
| [Price providers and broker imports](providers.md) | [`LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS`](providers.md#librefolio-provider-cooldown-base-seconds), [`LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS`](providers.md#librefolio-provider-cooldown-max-seconds), [`LIBREFOLIO_PROBE_RATE_LIMIT`](providers.md#librefolio-probe-rate-limit), [`LIBREFOLIO_BRIM_PREWARM`](providers.md#librefolio-brim-prewarm) |
| [Email](email.md) | `LIBREFOLIO_SMTP_*` and `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS`: the SMTP server, its login, the sender, the hourly limits |
| [Risk engine workers — advanced tuning](risk_workers.md) | [`RISK_SIMULATION_WORKERS`](risk_workers.md#risk-simulation-workers), [`RISK_OPTIMIZATION_WORKERS`](risk_workers.md#risk-simulation-workers), [`RISK_SIMULATION_QUEUE_CAPACITY`](risk_workers.md#risk-simulation-queue-capacity), [`RISK_OPTIMIZATION_QUEUE_CAPACITY`](risk_workers.md#risk-simulation-queue-capacity), [`RISK_SIMULATION_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-timeout-seconds), [`RISK_OPTIMIZATION_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-timeout-seconds), [`RISK_SIMULATION_IDLE_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-idle-timeout-seconds), [`RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-idle-timeout-seconds) |

A `PORTFOLIO_BASE_CURRENCY` line in the `.env` file is ignored: new users start from the **Default Currency** in [Global Settings](../settings/index.md).

The variables that `./dev.py` and Docker Compose set for you: [Parameters Set by the Tools](tool_parameters.md).

---

## 🔝 Which Value Wins {: #which-value-wins }

From the highest priority to the lowest:

1. The `--host`, `--port` and `--data-dir` options of `./dev.py server`.
2. The variables set in the shell.
3. The `.env` file.
4. The defaults listed on this page.

With Docker Compose, the `environment:` block of `docker-compose.yml` wins over `.env`: it fixes `HOST`, `LIBREFOLIO_DATA_DIR` and, inside the container, `PORT=6040` (your `PORT` still sets the port on the host). See [Advanced Docker](../docker_advanced/compose.md#resolution-priority).

For a [plugin setting](../configuration_secrets/plugin_settings.md#plugin-settings), from the highest priority to the lowest:

1. Its variable: `LIBREFOLIO_PLUGIN_…` before the plugin's other name for it, and each before its `_FILE` form.
2. The value saved inside LibreFolio.
3. The plugin's default.

A variable with a wrong value still wins and leaves the plugin not configured. A personal setting has no variable: the value saved by the user, then the default.

---

## 📂 Where the Data Goes {: #where-the-data-goes }

- **Production**: `backend/data/prod/`, or `LIBREFOLIO_DATA_DIR`. It holds the database (`sqlite/app.db`), `custom-uploads/`, `broker_reports/`, `logs/` and, once LibreFolio has created the [instance key](../configuration_secrets/instance_key.md#instance-key), `secrets/`.
- **Test**: `backend/data/test/`, or `LIBREFOLIO_TEST_DATA_DIR`. Same layout, kept apart.
- **Work and cache**: outside the data directory, in the system's temporary folder, or `LIBREFOLIO_WORK_DIR` and `LIBREFOLIO_CACHE_DIR`.

[Filesystem Structure](../filesystem.md) details each folder and how to back it up.

---

## 🔗 Related {: #related }

- 📄 **[Configuration: Secrets and Plugin Settings](../configuration_secrets/index.md)** — Secrets, Plugin Settings
- 📄 **[Configuration: Checks and Protections](../configuration_security/index.md)** — Startup Checks, Browser Protections, Stopping the Server
- 📄 **[Configuration: Accounts and Asset Search](../configuration_accounts/index.md)** — Accounts and Sign-ups, The Order of the Price Providers in the Search, Optional: Web Search for New Assets
- ⚙️ **[Global Settings](../settings/index.md)** — Options changed from inside the app
- 🐳 **[Advanced Docker](../docker_advanced/index.md)** — Compose file, volumes, user and group IDs
- 🧑‍💻 For developers: **[Settings System](../../developer/architecture/settings/index.md)** — How these values are loaded
- 🔒 For developers: **[Security Architecture](../../developer/architecture/security/index.md)** — Secrets, the instance key, the startup checks and the limit on failed sign-ins
- 🧩 For developers: **[Plugin Settings](../../developer/architecture/patterns/plugin_settings/index.md)** — How plugins declare settings and how secrets are protected
