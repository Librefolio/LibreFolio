# 📂 Struttura del filesystem

Tutto ciò che LibreFolio memorizza risiede in un'unica **directory dati**: database, file caricati, report del broker, log e la chiave dell'istanza.
Conoscerla è tutto ciò che serve per i backup e la manutenzione. Ciò di cui un backup ha bisogno solo mentre è in corso, e le copie che possono essere scaricate di nuovo, stanno fuori: [Cartelle fuori dalla directory dati](#outside-folders).

**Dove si trova.** Nel resto della pagina, `<data>` è questa cartella:

| Installazione | `<data>` sull'host | `<data>` all'interno del container |
| --- | --- | --- |
| Host (Pipenv) | `backend/data/prod/` nella cartella del progetto, oppure il percorso in `LIBREFOLIO_DATA_DIR` | — |
| Docker Compose | `LibreFolio-data/` accanto a `docker-compose.yml` | `/app/backend/data/prod-docker` |

---

## 🗂️ Struttura delle directory

```text
backend/data/
├── 📂 prod/                          # Production data (default)
│   ├── 🗃️ sqlite/
│   │   └── 📄 app.db                 # Main SQLite database (WAL mode)
│   ├── 🖼️ custom-uploads/            # Files uploaded in the app
│   ├── 📊 broker_reports/
│   │   ├── 📥 uploaded/              # Reports waiting to be read
│   │   ├── ✅ parsed/                # Reports read successfully
│   │   └── ❌ failed/                # Reports that could not be read
│   ├── 📝 logs/                      # Application log files
│   ├── 💾 backups/                   # Backups kept by LibreFolio, one folder each
│   ├── ♻️ .restore/                  # Created by a restore check, not part of any backup
│   ├── 🎭 scenario_catalog/          # Optional: your own stress scenarios
│   ├── 🧮 .sqlite-tmp/               # SQLite's temporary files, emptied at every start
│   ├── 🔐 secrets/                   # Created when LibreFolio first needs the key
│   │   └── 🔑 instance.key           # The instance key: back it up, never change it
│   ├── 📋 scheduler_state.json       # Scheduled syncs: last run, pending retry
│   ├── 🕒 data_changed.json          # When your data last changed, not part of any backup
│   ├── 🚦 attempt_limits.sqlite3     # Recent attempts the limits count, not part of any backup
│   └── 🎫 panel_tickets.sqlite3      # Only with a hosting panel: tickets already used
│
└── 🧪 test/                          # Test data (completely isolated)
    ├── 🗃️ sqlite/app.db
    ├── 🖼️ custom-uploads/
    ├── 📊 broker_reports/
    └── 📝 logs/
```

| Cartella | Cosa contiene | Chi la scrive o la legge |
| --- | --- | --- |
| 🗃️ `sqlite/` | `app.db`: utenti, broker, transazioni, asset, prezzi, tassi FX, impostazioni | Il server |
| 🖼️ `custom-uploads/` | File caricati nell'app (come quelli della pagina **File**) e avatar predefiniti | L'app |
| 📊 `broker_reports/` | I report del broker caricati, ordinati per stato e poi per broker | L'importazione |
| 📝 `logs/` | `librefolio.log` e i suoi archivi settimanali | Il server scrive, tu leggi |
| 💾 `backups/` | I backup conservati sul server, una cartella ciascuno | Backup e ripristino |
| 🎭 `scenario_catalog/` | I tuoi scenari di stress, se ne hai aggiunti | Tu |
| 🧮 `.sqlite-tmp/` | I file temporanei di SQLite, durante le query grandi | Il server e la riga di comando |
| 🔐 `secrets/` | `instance.key`, la chiave dell'istanza | LibreFolio, la prima volta che ha bisogno della chiave |
| ♻️ `.restore/` | I rapporti degli archivi controllati per un ripristino, il ripristino in attesa del prossimo avvio | Il ripristino |
| 📋 `scheduler_state.json` | Ultima esecuzione e nuovo tentativo in sospeso delle sincronizzazioni pianificate | Le sincronizzazioni pianificate |
| 🕒 `data_changed.json` | Quando i tuoi dati sono cambiati l'ultima volta, così che un servizio di hosting sappia se copiarli di nuovo (con il suo file di lock vuoto `.data_changed.lock`) | Il server e la riga di comando |
| 🚦 `attempt_limits.sqlite3` | Gli accessi falliti e le email recenti che i limiti contano (piccolo file SQLite, `0600`) | Il server, al primo accesso o alla prima email |
| 🎫 `panel_tickets.sqlite3` | Il registro dei ticket già accettati da un pannello di hosting (piccolo file SQLite, `0600`) | Il server, al primo uso di un ticket del pannello |

---

## 📖 Cosa c'è in ciascuna directory

### 🗃️ `sqlite/`

- 📎 `app.db-wal` e `app.db-shm`: i file di lavoro di SQLite (modalità WAL), presenti mentre il server è in esecuzione. Non copiare mai `app.db` da solo mentre il server è attivo.
- 🔒 `app.db.migrate.lock`: file vuoto usato all'avvio e dai comandi `db` che cambiano il database, perché un solo processo alla volta lo crei o lo migri; lascialo al suo posto.
- 🔒 `app.db.post-migration.lock`: file vuoto usato all'avvio, lascialo al suo posto.
- 🗑️ `app.db.pre-<fix>-<UTC time>.bak`: copia conservata dopo una [correzione post-migrazione](cli_tools/post_migration_fixes.md#post-migration-fixes) fallita. Eliminala quando non ti serve più.

### 🖼️ `custom-uploads/`

Ogni file ha un nome casuale e un `.json` accanto che lo descrive: tieni insieme le coppie.

### 📊 `broker_reports/`

Un report passa da `uploaded/` a `parsed/` o `failed/`: l'originale si trova sempre in una delle tre. All'interno di ciascuna c'è una cartella `broker_<id>/` per broker, che contiene il report come `<uuid>.<ext>` con un `<uuid>.json` accanto.

- **📥 `uploaded/`** — in attesa di essere letto
- **✅ `parsed/`** — letto con successo
- **❌ `failed/`** — non è stato possibile leggerlo, conservato per controllare il motivo

### 📝 `logs/`

- 📄 `librefolio.log`: un record JSON per riga; il server stampa il log anche sulla console.
- 🗓️ Ogni lunedì (UTC) il file viene archiviato e compresso (`.gz`); vengono conservati gli ultimi 52 archivi, cioè un anno.

**Quanto scrivere.** Nel **`.env`** di LibreFolio (predefinito `INFO`):

```env
LOG_LEVEL=INFO
```

??? info "📶 Livelli di log — cosa registra ciascuno"

    Ogni livello registra anche tutti quelli più gravi.

    | Livello | Cosa cattura |
    |-------|-----------------|
    | 🔬 `TRACE` | Dati granulari ad alta frequenza: singoli tassi FX analizzati, punti di prezzo per asset |
    | 🐛 `DEBUG` | Interni operativi: quale provider è stato usato, risultati intermedi, decisioni algoritmiche |
    | ℹ️ `INFO` *(predefinito)* | Operazioni significative dell'utente: sincronizzazione completata, importazione, accesso, risorsa creata/eliminata |
    | ⚠️ `WARNING` | Anomalie recuperabili: fallback attivato, dati opzionali mancanti, modalità degradata |
    | ❌ `ERROR` | Errori gestiti: operazioni fallite, corruzione dei dati, provider non raggiungibile |
    | 💀 `CRITICAL` | Errori fatali che arrestano il processo |

    - **Produzione**: `LOG_LEVEL=INFO` — segnale pulito, senza rumore
    - **Risoluzione dei problemi**: `LOG_LEVEL=DEBUG` — vedi cosa sta decidendo il sistema
    - **Debug approfondito di FX/prezzi**: `LOG_LEVEL=TRACE` — vedi ogni singolo punto dati

**Leggere il log.** Ogni riga è un oggetto JSON: messaggio in `event`, livello in `level`, ora (UTC) in `timestamp`, traceback in `exception`.

Una riga scritta durante una richiesta porta il suo `request_id`; quando qualcosa fallisce, lo stesso id arriva al browser: header `X-Request-Id` della risposta, corpo dell'errore del server, riga `[API]` nella console del browser (strumenti per sviluppatori, **Console**).

1. **Chiedi l'id** all'utente che segnala l'errore.
2. **Nella cartella `<data>/logs/`**, leggi le sue righe con [jq](https://jqlang.org/):

    ```bash
    # Every line of one request
    jq -cR 'fromjson? | select(.request_id == "3f2a9c0d41b7e865")' librefolio.log

    # The errors, each followed by its traceback
    jq -rR 'fromjson? | select(.level == "ERROR" or .level == "CRITICAL") | "\(.timestamp) \(.request_id // "-") \(.event)", (.exception // empty)' librefolio.log
    ```

    Una riga di richiesta fallita indica metodo e percorso, mai query string, header o corpo.

- `fromjson?` salta le righe che non sono JSON, come quelle delle librerie usate da LibreFolio.
- Settimana archiviata: `gzip -dc librefolio.log.2026-10-12.gz | jq -cR …`.

### ♻️ `.restore/`

Creata la prima volta che un archivio viene controllato per un ripristino, con permessi `0700`. Contiene i rapporti degli archivi controllati e il ripristino confermato per il prossimo avvio; le copie aperte sono nella [cartella di lavoro](#work-folder). Non fa mai parte di un [backup](backup_restore/index.md): lasciala stare.

Il backup di sicurezza che l'avvio di un ripristino fa prima di sostituire i dati è un normale backup in `backups/`, con `pre-restore` nel nome della sua cartella, eliminato una volta concluso il ripristino ([L'avvio dopo un ripristino](backup_restore/next_start.md#what-changes)).

### 🚦 `attempt_limits.sqlite3` {: #attempt-limits }

I tentativi su cui si basano i limiti sugli [accessi falliti](configuration_accounts/login_limit.md#login-limit) e sulle [email](configuration/email.md#librefolio-smtp-max-per-hour), conservati finché contano. Non contiene nomi utente, email o indirizzi in forma leggibile. Non è in un [backup](backup_restore/index.md) e un ripristino non lo tocca; può essere escluso da una copia manuale.

Se LibreFolio non può usare il file, i limiti valgono comunque, contati in memoria finché non ci riesce, e il log contiene un avviso: *The file of the counted attempts cannot be used*.

### 🎫 `panel_tickets.sqlite3`

Presente solo quando un pannello di hosting apre la tua istanza. Non è in un [backup](backup_restore/index.md) e un ripristino non lo tocca; può essere escluso da una copia manuale.

### 🧮 `.sqlite-tmp/` {: #sqlite-tmp }

SQLite vi scrive i file temporanei di una query grande. Contengono i tuoi dati, quindi restano nella directory dei dati, `0700`. LibreFolio svuota la cartella a ogni avvio; con [`SQLITE_TMPDIR`](configuration/server.md#sqlite-tmpdir) impostata, SQLite usa invece quella cartella.

### 🔐 `secrets/`

- 🔑 `instance.key` è la [chiave dell'istanza](configuration_secrets/instance_key.md#instance-key), da cui LibreFolio deriva le sue chiavi di crittografia. Se manca, LibreFolio la tratta come un primo utilizzo: crea una nuova chiave e ciò che era stato cifrato con quella vecchia non può più essere letto.
- 🔒 Cartella con permessi `0700`, file con permessi `0600`, di proprietà dell'utente che esegue LibreFolio. Altrimenti il [log di avvio](configuration_security/startup_checks.md#startup-checks) mostra un avviso, o un errore se LibreFolio stesso non riesce ad aprirli.
- ⛔ Non modificare, sostituire o eliminare mai l'`instance.key` in uso. Se è danneggiata, o se LibreFolio ha già sostituito una chiave persa con una nuova: ferma LibreFolio e rimetti la tua copia prima che qualcuno inserisca di nuovo un segreto di un plugin, vedi [La chiave dell'istanza](configuration_secrets/instance_key.md#instance-key).
- ♻️ Quando ripristini la directory dati, rimetti `secrets/` insieme ad essa prima di avviare LibreFolio. Non avviare mai LibreFolio su dati ripristinati senza il suo `secrets/`.
- ⚙️ Con la chiave in `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE`, LibreFolio non usa questa cartella.

🔗 Per gli sviluppatori: [Directory dati su disco](../developer/architecture/database/data_directory.md#data-directory) — ogni file, il suo formato e il codice che lo scrive, `scenario_catalog/` incluso.

---

## 📁 Cartelle fuori dalla directory dati {: #outside-folders }

Due cartelle non contengono nulla che tu possa perdere, quindi restano fuori dal disco dei tuoi dati. Ognuna ha una sottocartella per istanza; dove si trovano, e le regole che seguono: [`LIBREFOLIO_WORK_DIR`](configuration/server.md#librefolio-work-dir) e [`LIBREFOLIO_CACHE_DIR`](configuration/server.md#librefolio-cache-dir).

### 🛠️ La cartella di lavoro {: #work-folder }

Predefinita `/tmp/librefolio-<user id>/<instance>/`. La sua cartella `jobs/` contiene, finché il lavoro è in corso:

- 💾 un backup in costruzione (`backup-<id>/`): la copia del database, l'archivio e, per un backup protetto o sigillato, il suo `.lfbk` o `.tar`;
- ♻️ gli archivi caricati per una verifica di ripristino (`upload/`), un archivio protetto decifrato per essere controllato (`check-<id>/`) e la copia aperta di un archivio controllato (`stage-<id>/`);
- 🔎 l'archivio decifrato di `./dev.py backup inspect` (`inspect-<random>/`).

Ogni avvio di LibreFolio svuota `jobs/`, tranne ciò che un backup o una verifica in corso usa ancora e la copia di un ripristino confermato: una verifica non confermata non sopravvive a un riavvio. Un riavvio che svuota la cartella di lavoro stessa, come un container ricreato, perde anche la copia di un ripristino confermato, e il suo avvio lo riporta indietro (`stage_missing`). Un backup conservato sul server passa in `backups/` una volta costruito; uno non conservato, come `backup create -o`, resta fuori dal disco dei tuoi dati. Quanto spazio richiede un backup, e dove: [Lo spazio che richiede un backup](backup_restore/space.md#backup-space).

### 🗄️ La cartella della cache {: #cache }

Predefinita `/tmp/librefolio-cache-<user id>/<instance>/`.

- 🔤 `pdf-fonts/`: i font cinesi, giapponesi e coreani che l'anteprima PDF scarica al primo uso, vedi [La Content-Security-Policy](configuration_security/csp.md#csp).
- 🖼️ `icons/`: le copie delle icone che stanno su altri siti (broker, asset, fonti dei dati, avatar), che l'app mostra da qui. LibreFolio la tiene entro 20 MB.

Eliminare la cartella non fa perdere nulla: font e icone vengono scaricati di nuovo quando una pagina ne ha bisogno. Non fa parte di un [backup](backup_restore/index.md).

!!! info "🐳 Con Docker"

    `/tmp` è il disco proprio del container, non la RAM: entrambe le cartelle spariscono quando il container viene ricreato, per esempio a un aggiornamento. Una cartella dell'host montata per una di esse deve appartenere all'utente del container ([Utente e permessi](docker_advanced/permissions.md#user-and-permissions)), con permessi `0700`.

---

## 🌍 Variabili d'ambiente

**Host, nel `.env` di LibreFolio**. Un percorso relativo parte dalla cartella del progetto:

```env
LIBREFOLIO_DATA_DIR=/path/to/data        # production data directory
LIBREFOLIO_TEST_DATA_DIR=/path/to/test   # test data directory
```

**Docker Compose, in `docker-compose.yml`.** Il percorso all'interno del container è fisso: per conservare i dati altrove sull'host, cambia il lato sinistro del volume.

```yaml
- ./LibreFolio-data:/app/backend/data/prod-docker
```

Le altre variabili e il file `.env`: [Configurazione](configuration/index.md).

---

## 💾 Backup {: #backup }

Il modo consigliato è un archivio di backup, creato mentre LibreFolio continua a funzionare: [Backup, ripristino e spostamento dell'istanza](backup_restore/index.md).

```mermaid
flowchart LR
    subgraph A [In ogni archivio di backup]
        DB["sqlite/app.db"]
        UP["custom-uploads/"]
        BR["broker_reports/"]
        SC["scenario_catalog/"]
    end
    subgraph S [Solo in un archivio sicuro]
        K["secrets/instance.key"]
    end
    subgraph N [Mai in un archivio]
        L["logs/"]
        C[".sqlite-tmp/"]
        B["backups/"]
        R[".restore/"]
        T["scheduler_state.json<br/>attempt_limits.sqlite3<br/>panel_tickets.sqlite3"]
    end
```

Un archivio contiene ciò che non potresti riavere; il resto viene ricostruito, oppure appartiene solo a questo server. La chiave dell'istanza entra solo in un archivio sicuro, cifrata con la sua password.

- **Dalla riga di comando**, `./dev.py backup create`: uno zip di database, file caricati, report del broker e scenari di stress, per impostazione predefinita in una cartella dedicata dentro `<data>/backups/`. Vedi [Eseguire il backup dell'istanza](cli_backup/index.md#backup) e, per il comando nel container, [Eseguire il backup con Docker](cli_backup/docker.md#backup-docker).
- L'archivio **esclude `secrets/`**, di cui esegui il backup separatamente ([Cosa includere nel backup](#what-to-back-up)), a meno che tu non lo renda [sicuro](backup_restore/secure.md#secure) con `--encrypt`: un archivio sicuro contiene la chiave dell'istanza generata da LibreFolio.
- L'alternativa è copiare manualmente la directory dati, come qui sotto.

### 📦 Copia a mano {: #copy-by-hand }

1. **Ferma il server**, per la coerenza del database.
2. **Dalla cartella del progetto**, copia l'intera directory dati:

    ```bash
    # Stop the server first (to ensure database consistency)
    cp -r backend/data/prod/ /path/to/backup/librefolio-$(date +%Y%m%d)/
    ```

    Risultato: una copia completa e datata di `<data>`.

Questa copia, come quella Docker qui sotto, include anche `backups/`, con ogni backup che LibreFolio vi conserva ([Backup conservati sul server](backup_restore/kept.md#kept-backups)): elimina prima quelli che non ti servono più, imposta la [pulizia automatica](backup_restore/kept.md#backup-cleanup), oppure escludi la cartella.

### 🐳 Backup con Docker

La directory dati è la cartella `LibreFolio-data/` sull'host: nessun comando di copia Docker.

1. **Dalla cartella di `docker-compose.yml`**, ferma il container, copia, riavvia:

    ```bash
    docker compose stop librefolio
    cp -r ./LibreFolio-data/ /path/to/backup/librefolio-$(date +%Y%m%d)/
    docker compose start librefolio
    ```

    Risultato: una copia coerente; il server resta fermo solo per la durata della copia.

??? tip "🔄 Eseguire il backup del database senza fermare il server"

    Il backup online di SQLite crea una copia coerente mentre il server è in esecuzione. Richiede lo strumento `sqlite3`:

    ```bash
    sqlite3 backend/data/prod/sqlite/app.db ".backup '/path/to/backup/app.db'"
    ```

    Con Docker, il database è `./LibreFolio-data/sqlite/app.db`. Questo comando copia solo il database: copia le cartelle elencate qui sotto come al solito.

### ✅ Cosa includere nel backup {: #what-to-back-up }

Come minimo, esegui il backup di:

1. **`sqlite/app.db`** — Tutti i tuoi dati (utenti, transazioni, impostazioni, tassi FX)
2. **`custom-uploads/`** — File caricati dall'utente (avatar, documenti)
3. **`broker_reports/`** — I report originali del broker, nel caso tu debba importarli di nuovo
4. **`scenario_catalog/`** — I tuoi scenari di stress, se ne hai aggiunti
5. **`secrets/`** — La chiave dell'istanza, se LibreFolio l'ha creata

!!! warning "🔑 Tieni `secrets/` con i dati, e tienila privata"

    Salva `secrets/` insieme al database e conserva le copie private quanto il database. Non modificare né eliminare mai la chiave dell'istanza in uso: ciò che è cifrato con essa non può più essere letto. Quando ripristini, rimetti `secrets/` insieme ai dati prima di avviare LibreFolio.

    Solo l'utente che esegue LibreFolio può aprire `secrets/`. Lo stesso vale per `backups/`, creata al primo avvio, e `.restore/`, creata la prima volta che un archivio viene controllato per un ripristino: LibreFolio le crea entrambe con permessi `0700`, e gli archivi in `backups/` con permessi `0600`.

    Se `cp` segnala `Permission denied` in una di esse, per esempio con Docker quando il tuo utente host non è quello del container, copia come root e mantieni i permessi: `sudo cp -a`. Eliminare un vecchio archivio da `backups/` fallisce allo stesso modo: usa `sudo rm`.

Se lo spazio è limitato, conserva almeno `sqlite/app.db`, che contiene tutti i dati strutturati, e la piccola cartella `secrets/`: i file e i report possono essere caricati di nuovo se li hai ancora.
