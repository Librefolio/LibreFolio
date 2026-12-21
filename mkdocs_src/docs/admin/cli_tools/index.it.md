# 🛠️ Strumenti da riga di comando

`dev.py` esegue le attività amministrative: avvia il server, gestisce utenti e inviti, mantiene il database, esegue il backup dell'istanza. Ogni pagina indica **dove** eseguire il comando e quando è necessario che il server sia fermo.

!!! tip "Dove eseguire i comandi"

    | Installazione | Dove | Forma del comando |
    | --- | --- | --- |
    | **Sull'host** | Terminale sul server, nella cartella di LibreFolio (la radice del progetto), ambiente Pipenv | `pipenv run ./dev.py <command>` — oppure `./dev.py <command>` dopo `pipenv shell` |
    | **Docker, server in esecuzione** | Terminale sull'host, nella cartella di `docker-compose.yml` | `docker compose exec librefolio python dev.py <command>` |
    | **Docker, server fermo** | Stesso terminale | `docker compose stop librefolio`, poi `docker compose run --rm librefolio python dev.py <command>` (contenitore usa e getta), poi `docker compose start librefolio` |

    - Nel contenitore `pipenv run` non esiste: l'immagine installa le dipendenze a livello globale.
    - `docker compose exec` avvia il comando come root, e `dev.py` passa poi da solo all'utente del server, così i file che crea restano scrivibili dal server; `LIBREFOLIO_ALLOW_ROOT=1` mantiene root ([dettagli](../docker_advanced/commands.md#docker-exec)).
    - I comandi `user`, `db current`, `db check`, `db currencies`, `backup create`, `backup inspect`, `backup restore`, `backup decrypt` e `backup pending` funzionano nell'immagine ([Backup con Docker](../cli_backup/docker.md#backup-docker)). `db upgrade` e `db downgrade` richiedono che il server sia fermo, quindi serve la terza forma ([Applicare le migrazioni](database.md#apply-migrations)). I comandi di sviluppo come `test` non fanno parte dell'immagine.

!!! info "📚 Questa guida è su più pagine"

    | Pagina | Comandi |
    | --- | --- |
    | [Avviare il server](server.md) | `server` e le sue opzioni |
    | [Mantenere il database](database.md) | `db upgrade`, `db current`, `db check`, `db currencies`, `user init-settings`, `db create-clean` |
    | [Utenti dalla riga di comando](../users/command_line/index.md) | `user …`: account, inviti, link di reimpostazione |
    | [Strumenti di amministrazione CLI: backup](../cli_backup/index.md) | `backup …` |

    Ciò su cui un aggiornamento può fermarsi: [Due account con lo stesso indirizzo email](email_case_conflict.md),
    [Correzioni post-migrazione](post_migration_fixes.md), [Codici valuta che non sono codici ISO](currency_codes.md).

---

## 📋 Albero completo dei comandi {: #full-command-tree }

```bash
# Ogni comando, per categoria
pipenv run ./dev.py --help

# Le opzioni di un comando
pipenv run ./dev.py server --help
```

??? info "👩‍💻 Comandi per sviluppatori e documentazione"

    - **Frontend**: `pipenv run ./dev.py front build`, `front dev`, `front check` — [Sviluppo frontend](../../developer/frontend/index.md)
    - **Test**: `pipenv run ./dev.py test all` — [Guida ai test](../../developer/test-walkthrough/index.md)
    - **Client API**: `pipenv run ./dev.py api sync` — [Panoramica API](../../developer/api/overview.md)
    - **i18n**: `pipenv run ./dev.py i18n audit` — [Internazionalizzazione](../../developer/frontend/i18n/index.md)
    - **Documentazione**: `pipenv run ./dev.py mkdocs deploy` pubblica questa documentazione su GitHub Pages; `pipenv run ./dev.py mkdocs gallery` rigenera gli screenshot con Playwright su un server di test (`--no-populate` mantiene i dati di test attuali).

    Il kit completo per sviluppatori: [Guida al flusso di lavoro per sviluppatori](../../developer/dev_workflow.md).

---

## 🔗 Correlati {: #related }

- 📄 **[Strumenti di amministrazione CLI: backup](../cli_backup/index.md)** — Eseguire il backup dell'istanza
