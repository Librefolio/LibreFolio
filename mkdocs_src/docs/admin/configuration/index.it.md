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

Una riga `PORTFOLIO_BASE_CURRENCY` nel file `.env` viene ignorata: i nuovi utenti partono dalla **Valuta predefinita** in [Impostazioni globali](../settings/index.md).

---

## 🔝 Quale valore prevale {: #which-value-wins }

Dalla priorità più alta alla più bassa:

1. Le opzioni `--host`, `--port` e `--data-dir` di `./dev.py server`.
2. Le variabili impostate nella shell.
3. Il file `.env`.
4. I valori predefiniti elencati in questa pagina.

Con Docker Compose, il blocco `environment:` di `docker-compose.yml` prevale su `.env`: fissa `HOST`, `LIBREFOLIO_DATA_DIR` e, all'interno del container, `PORT=6040` (il tuo `PORT` continua a impostare la porta sull'host). Vedi [Docker avanzato](../docker_advanced/compose.md#resolution-priority).

Per un'[impostazione di un plugin](../configuration_secrets/plugin_settings.md#plugin-settings), dalla priorità più alta alla più bassa:

1. La sua variabile: `LIBREFOLIO_PLUGIN_…` prima del vecchio nome usato dal plugin per essa, e ciascuna prima della rispettiva forma `_FILE`.
2. Il valore salvato dentro LibreFolio.
3. Il valore predefinito del plugin.

Una variabile con un valore errato prevale comunque e lascia il plugin non configurato. Un'impostazione personale non ha variabile: il valore salvato dall'utente, poi il valore predefinito.

---

## 📂 Dove vanno i dati {: #where-the-data-goes }

- **Produzione**: `backend/data/prod/`, oppure `LIBREFOLIO_DATA_DIR`. Contiene il database (`sqlite/app.db`), `custom-uploads/`, `broker_reports/`, `logs/` e, una volta che LibreFolio ha creato la [chiave dell'istanza](../configuration_secrets/instance_key.md#instance-key), `secrets/`.
- **Test**: `backend/data/test/`, oppure `LIBREFOLIO_TEST_DATA_DIR`. Stessa struttura, tenuta separata.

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
