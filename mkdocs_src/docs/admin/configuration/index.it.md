# 📝 Configurazione

Le opzioni di avvio di LibreFolio stanno in un file `.env`: porte, cartella dei dati, logging, sessioni di accesso, registrazioni, segreti e alcune funzionalità opzionali.

**Dove si scrive**: nel file `.env` nella cartella di LibreFolio (la radice del progetto; con Docker, la cartella di `docker-compose.yml`). Con Docker, le stesse variabili valgono anche nel blocco `environment:` di `docker-compose.yml`, che prevale su `.env`. LibreFolio legge `.env` all'avvio.

Le opzioni che modifichi dall'interno dell'app sono invece le [Impostazioni globali](../settings/index.md).

!!! info "📚 Questa guida è in più pagine"

    - [Configurazione: Segreti e impostazioni dei plugin](../configuration_secrets/index.md): le opzioni che sono segreti, come leggerle dai file, la chiave dell'istanza e le impostazioni dei plugin.
    - [Configurazione: Controlli e protezioni](../configuration_security/index.md): ciò che LibreFolio controlla all'avvio, le protezioni del browser (Content-Security-Policy, protezione dei frame) e come si arresta.
    - [Configurazione: Account e ricerca degli asset](../configuration_accounts/index.md): chi può registrarsi, il limite sugli accessi non riusciti, l'amministratore iniziale, l'ordine dei provider di prezzi nella ricerca e la ricerca web.

---

## 🔧 Creare il file `.env` {: #create-the-env-file }

**Nella cartella di LibreFolio**, da terminale:

1. Copia il file di esempio:

    ```bash
    cp .env.example .env
    ```

    Ottieni un `.env` con tutte le opzioni, raggruppate per ciò che fanno. Con l'immagine Docker precompilata, la guida all'[installazione con Docker](../../user/installation.md) scarica lo stesso esempio come `.env`.

2. Modifica i valori che ti servono. Un'opzione commentata, come `# SESSION_COOKIE_SECURE=auto`, mostra il predefinito: rimuovi il `#` solo per cambiare il valore. I nomi distinguono maiuscole e minuscole.

3. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

---

## ✏️ Opzioni principali {: #main-options }

**Dove**: nel `.env` di LibreFolio, oppure nell'ambiente del container (blocco `environment:` di `docker-compose.yml`). Poi riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

Un valore del tipo sbagliato o fuori intervallo arresta il server all'avvio con un errore. Le eccezioni sono scritte sotto ogni opzione, con ciò che compare nel log.

| Pagina | Opzioni |
| --- | --- |
| [Server, dati e log](server.md) | [`PORT`](server.md#port), [`TEST_PORT`](server.md#test-port), [`LIBREFOLIO_DATA_DIR`](server.md#librefolio-data-dir), [`LIBREFOLIO_WORK_DIR`](server.md#librefolio-work-dir), [`LIBREFOLIO_CACHE_DIR`](server.md#librefolio-cache-dir), [`SQLITE_TMPDIR`](server.md#sqlite-tmpdir), [`LOG_LEVEL`](server.md#log-level), [`PREVIEW_CACHE_MAX_MB`](server.md#preview-cache-max-mb), [`LIBREFOLIO_AI_EXPORT_PROCESSES`](server.md#librefolio-ai-export-processes) |
| [Sessioni di accesso e reverse proxy](sessions.md) | [`JWT_SECRET`](sessions.md#jwt-secret), [`SESSION_COOKIE_SECURE`](sessions.md#session-cookie-secure), [`LIBREFOLIO_CLIENT_IP_HEADER`](sessions.md#librefolio-client-ip-header) |
| [Protezioni del browser e documentazione dell'API](protections.md) | [`LIBREFOLIO_FRAME_PROTECTION`](protections.md#librefolio-frame-protection), [`LIBREFOLIO_FRAME_ANCESTORS`](protections.md#librefolio-frame-ancestors), [`LIBREFOLIO_CSP_REPORT_ONLY`](protections.md#librefolio-csp-report-only), [`LIBREFOLIO_API_DOCS`](protections.md#librefolio-api-docs) |
| [Link dell'istanza: supporto, termini di servizio, privacy](instance_links.md) | [`LIBREFOLIO_SUPPORT_URL`](instance_links.md#librefolio-support-url), [`LIBREFOLIO_TOS_URL`](instance_links.md#librefolio-tos-url), [`LIBREFOLIO_PRIVACY_URL`](instance_links.md#librefolio-privacy-url) |
| [Backup e spazio](backup_space.md) | [`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`](backup_space.md#librefolio-backup-max-upload-mb), [`LIBREFOLIO_BACKUP_MAX_RESTORE_MB`](backup_space.md#librefolio-backup-max-restore-mb), [`LIBREFOLIO_BACKUP_RECIPIENTS`](backup_space.md#librefolio-backup-recipients), [`LIBREFOLIO_STORAGE_LIMIT_MB`](backup_space.md#librefolio-storage-limit-mb) |
| [Provider di prezzi e importazione dai broker](providers.md) | [`LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS`](providers.md#librefolio-provider-cooldown-base-seconds), [`LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS`](providers.md#librefolio-provider-cooldown-max-seconds), [`LIBREFOLIO_PROBE_RATE_LIMIT`](providers.md#librefolio-probe-rate-limit), [`LIBREFOLIO_BRIM_PREWARM`](providers.md#librefolio-brim-prewarm) |
| [Email](email.md) | `LIBREFOLIO_SMTP_*` e `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS`: il server SMTP, il suo login, il mittente, i limiti orari |
| [Worker del motore di rischio — regolazione avanzata](risk_workers.md) | [`RISK_SIMULATION_WORKERS`](risk_workers.md#risk-simulation-workers), [`RISK_OPTIMIZATION_WORKERS`](risk_workers.md#risk-simulation-workers), [`RISK_SIMULATION_QUEUE_CAPACITY`](risk_workers.md#risk-simulation-queue-capacity), [`RISK_OPTIMIZATION_QUEUE_CAPACITY`](risk_workers.md#risk-simulation-queue-capacity), [`RISK_SIMULATION_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-timeout-seconds), [`RISK_OPTIMIZATION_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-timeout-seconds), [`RISK_SIMULATION_IDLE_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-idle-timeout-seconds), [`RISK_OPTIMIZATION_IDLE_TIMEOUT_SECONDS`](risk_workers.md#risk-simulation-idle-timeout-seconds) |

Una riga `PORTFOLIO_BASE_CURRENCY` nel file `.env` viene ignorata: i nuovi utenti partono dalla **Valuta predefinita** in [Impostazioni globali](../settings/index.md).

Le variabili che `./dev.py` e Docker Compose impostano per te: [Parametri impostati dagli strumenti](tool_parameters.md).

---

## 🔝 Quale valore prevale {: #which-value-wins }

Dalla priorità più alta alla più bassa:

1. Le opzioni `--host`, `--port` e `--data-dir` di `./dev.py server`.
2. Le variabili impostate nella shell.
3. Il file `.env`.
4. I valori predefiniti elencati in questa pagina.

Con Docker Compose, il blocco `environment:` di `docker-compose.yml` prevale su `.env`: fissa `HOST`, `LIBREFOLIO_DATA_DIR` e, all'interno del container, `PORT=6040` (il tuo `PORT` continua a impostare la porta sull'host). Vedi [Docker avanzato](../docker_advanced/compose.md#resolution-priority).

Per un'[impostazione di un plugin](../configuration_secrets/plugin_settings.md#plugin-settings), dalla priorità più alta alla più bassa:

1. La sua variabile: `LIBREFOLIO_PLUGIN_…` prima dell'altro nome che il plugin usa per essa, e ciascuna prima della rispettiva forma `_FILE`.
2. Il valore salvato dentro LibreFolio.
3. Il valore predefinito del plugin.

Una variabile con un valore errato prevale comunque e lascia il plugin non configurato. Un'impostazione personale non ha variabile: il valore salvato dall'utente, poi il valore predefinito.

---

## 📂 Dove vanno i dati {: #where-the-data-goes }

- **Produzione**: `backend/data/prod/`, oppure `LIBREFOLIO_DATA_DIR`. Contiene il database (`sqlite/app.db`), `custom-uploads/`, `broker_reports/`, `logs/` e, una volta che LibreFolio ha creato la [chiave dell'istanza](../configuration_secrets/instance_key.md#instance-key), `secrets/`.
- **Test**: `backend/data/test/`, oppure `LIBREFOLIO_TEST_DATA_DIR`. Stessa struttura, tenuta separata.
- **Lavoro e cache**: fuori dalla directory dei dati, nella cartella temporanea del sistema, oppure `LIBREFOLIO_WORK_DIR` e `LIBREFOLIO_CACHE_DIR`.

[Struttura del filesystem](../filesystem.md) descrive in dettaglio ogni cartella e come eseguirne il backup.

---

## 🔗 Vedi anche {: #related }

- 📄 **[Configurazione: Segreti e impostazioni dei plugin](../configuration_secrets/index.md)** — Segreti, impostazioni dei plugin
- 📄 **[Configurazione: Controlli e protezioni](../configuration_security/index.md)** — Controlli all'avvio, Protezioni del browser, Arresto del server
- 📄 **[Configurazione: Account e ricerca degli asset](../configuration_accounts/index.md)** — Account e registrazioni, L'ordine dei provider di prezzi nella ricerca, Opzionale: ricerca web per nuovi asset
- ⚙️ **[Impostazioni globali](../settings/index.md)** — Opzioni modificate dall'interno dell'app
- 🐳 **[Docker avanzato](../docker_advanced/index.md)** — File Compose, volumi, ID utente e gruppo
- 🧑‍💻 Per gli sviluppatori: **[Sistema delle impostazioni](../../developer/architecture/settings/index.md)** — Come vengono caricati questi valori
- 🔒 Per gli sviluppatori: **[Architettura della sicurezza](../../developer/architecture/security/index.md)** — Segreti, la chiave dell'istanza, i controlli all'avvio e il limite sugli accessi non riusciti
- 🧩 Per gli sviluppatori: **[Impostazioni dei plugin](../../developer/architecture/patterns/plugin_settings/index.md)** — Come i plugin dichiarano le impostazioni e come vengono protetti i segreti
