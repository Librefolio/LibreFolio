# 🛠️ Comandi CLI {: #cli-commands }

**Dove: radice di un checkout del repository.** `dev.py` incapsula le operazioni Docker:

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

**Senza checkout**, nella cartella di `docker-compose.yml`, il lavoro quotidiano:

| Azione | Comando |
| --- | --- |
| Avviare | `docker compose up -d` |
| Fermare | `docker compose down` |
| Seguire il log | `docker compose logs -f` |
| Stato del container | `docker compose ps` |

Varianti dell'immagine:

- `--light` compila l'immagine senza gli screenshot della documentazione, caricati poi dal sito online ([Varianti dell'immagine](../../user/installation.md#image-variants-full-and-light)).
- Tag locali: `librefolio:<version>` e `librefolio:latest` per l'immagine completa, `librefolio:<version>-light` e `librefolio:latest-light` per la light; `<version>` è la versione git del checkout. Sul registry, invece, `latest` è la variante light e `latest-light` non esiste.
- Per eseguire la tua build light con il file Compose del repository, **in `.env`**: `LIBREFOLIO_IMAGE=librefolio:latest-light`.

??? warning "🧱 Quando `./dev.py docker build` si ferma"

    **Una risorsa non può essere scaricata.** La build mette in cache risorse esterne (font Noto Color Emoji per le bandiere su Windows, MathJax per le formule, Mermaid per i diagrammi) così che l'immagine funzioni offline. Se una manca e non c'è copia in cache, la build si ferma:

    ```text
    ❌ Resource cache incomplete — the build would ship without these:
       - noto-color-emoji: ...
    ```

    L'immagine del pulsante *Buy Me a Coffee* è facoltativa: se manca, la build va avanti e il pulsante resta un link di testo.

    La **prima build richiede internet** (o una cache precaricata). Con la rete, rilancia la build; `./dev.py cache js` aggiorna la cache a mano (`--force` riscarica tutto).

    **Il frontend è una build di debug.** L'immagine deve contenere la build di produzione dell'applicazione web.

    `./dev.py docker build` ricompila `frontend/build/` in produzione quando l'ultima build era di debug (`./dev.py server --test`, `./dev.py server --debug`, test runner), quando le sorgenti sono cambiate o quando non è stata compilata per questa versione ([dettagli](../../developer/dev_workflow.md#docker-build-steps)).

    `docker build` o `docker compose build` saltano quel passo: con `frontend/build/` in debug o strumentata per la copertura, la build si ferma:

    ```text
    ERROR: /build is not a production frontend build: it is a debug build (.build-debug = 1)
    Rebuild it with './dev.py front build', then build the image again.
    ```

    Esegui `./dev.py front build`, poi ricompila l'immagine; oppure compila con `./dev.py docker build`.

??? tip "🖼️ Compilare un'immagine completa con gli screenshot della documentazione"

    Un'immagine completa contiene gli screenshot solo se generati, e documentazione ricompilata con essi, **prima** della build: altrimenti completa e light locali sono identiche a parte il tag. Nel checkout:

    ```bash
    ./dev.py mkdocs gallery   # generate the screenshots
    ./dev.py mkdocs build     # rebuild the documentation with the screenshots
    ./dev.py docker build     # build the full image; it rebuilds for production the debug frontend the gallery leaves
    ```

    `./dev.py mkdocs gallery` richiede un ambiente completo (`pipenv`) e i browser Playwright. Avvia un proprio server di test e popola il database di test (`--no-populate` salta il ripopolamento). Richiede alcuni minuti.

---

## 📡 `docker exec` — Eseguire comandi dentro il container {: #docker-exec }

**Dove: dal checkout; il comando gira nel container in esecuzione**, con l'utente del server: il `LIBREFOLIO_UID:LIBREFOLIO_GID` numerico dell'immagine ([Utente e permessi](permissions.md#user-and-permissions)), non root. I file creati in `LibreFolio-data/` appartengono subito a quell'utente. Per esempio:

```bash
./dev.py docker exec user create admin admin@example.com Pass123!
./dev.py docker exec user list
```

**Senza checkout**, nella cartella di `docker-compose.yml`, `./dev.py docker exec user list` equivale a questa riga (`gosu`, usato anche dall'entrypoint, passa agli id dell'immagine prima che `dev.py` parta):

```bash
docker compose exec librefolio sh -c 'exec gosu "${LIBREFOLIO_UID:-1000}:${LIBREFOLIO_GID:-1000}" python dev.py "$@"' sh user list
```

Un semplice `docker compose exec librefolio python dev.py <cmd>` parte come root, e così anche `python dev.py <cmd>` digitato in una shell del container o di una macchina Fly (`fly ssh console`). `dev.py` poi passa da solo: prima di ogni altra cosa riavvia lo stesso comando tramite `gosu` come proprietario della directory dei dati (`LIBREFOLIO_DATA_DIR`). Ciò che crea in `LibreFolio-data/` appartiene all'utente del server.

`dev.py backup` passa più tardi, da solo: legge prima come root i file indicati con `--password-file` e `--instance-key-file`, così funziona anche un segreto leggibile solo da root, poi continua come proprietario della directory dei dati ([Backup sicuro](../cli_backup/secure.md#backup-secure)).

`LIBREFOLIO_ALLOW_ROOT=1` mantiene root di proposito; è disattivato per impostazione predefinita. Impostalo per un solo comando, ad es. `docker compose exec -e LIBREFOLIO_ALLOW_ROOT=1 librefolio python dev.py <cmd>`: ciò che quel comando crea appartiene a root fino al successivo avvio, quando l'entrypoint restituisce la directory all'utente dell'immagine.

| Comando | Nell'immagine |
| --- | --- |
| `user`, `db`, `info`, `backup` | Funzionano ([Backup con Docker](../cli_backup/docker.md#backup-docker)) |
| `test`, `i18n`, `mkdocs translate`, `mkdocs translate-validate` | Elencati, ma rispondono solo che *non sono disponibili in questa installazione*: l'immagine contiene l'applicazione, non l'albero di sviluppo |
| `./dev.py docker exec test db populate` | Stessa risposta *non disponibile* di ogni comando `test` |
| `./dev.py docker exec server --test` | Si ferma con `Frontend build failed. Server not started.`: la modalità test ricompila l'applicazione web in debug, che richiede Node.js e le sorgenti; l'immagine ha solo la build di produzione, senza Node.js. Come `./dev.py mkdocs gallery`, appartiene a un checkout di sviluppo |

---

## 🔁 Le migrazioni del database non richiedono alcun comando {: #database-migrations }

Il server applica quelle in sospeso a ogni avvio: dopo `docker compose pull` e `docker compose up -d` non c'è altro da fare. `docker compose restart librefolio` le riprova dopo un errore.

Non usare `./dev.py docker exec db upgrade`: `db upgrade` richiede il server fermo, e nel container il server è il processo principale, sempre in esecuzione.

??? info "Dati di una versione precedente"

    Un database con due account i cui indirizzi email differiscono solo per le maiuscole ferma l'aggiornamento, e un riavvio non aiuta. Assegna prima un altro indirizzo a uno dei due: [Due account con lo stesso indirizzo email](../cli_tools/email_case_conflict.md#email-case-conflict).

---

## 🧪 Modalità test {: #test-mode }

L'immagine non ha una modalità test: ascolta solo su `6040`, il server di produzione, ed entrambi i file Compose pubblicano solo quella porta.

Il server di test (`./dev.py server --test`, porta `6041` per impostazione predefinita) è uno strumento per sviluppatori: **sull'host, da un checkout dei sorgenti**. Il suo database, `backend/data/test/sqlite/app.db` per impostazione predefinita, è separato da `LibreFolio-data/`; `./dev.py test db populate --force` lo cancella e lo ricrea con dati fittizi.

Come avviarlo, e perché non parte nel container: [Flusso di lavoro dello sviluppatore](../../developer/dev_workflow.md#docker-test-mode).
