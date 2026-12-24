# 🗄️ Mantenere il database {: #maintain-the-database }

I comandi che mantengono il database in forma. Ciò su cui un aggiornamento può fermarsi ha una pagina propria:

- [Due account con lo stesso indirizzo email](email_case_conflict.md);
- [Correzioni post-migrazione](post_migration_fixes.md);
- [Codici valuta che non sono codici ISO](currency_codes.md).

---

## ⬆️ Applicare le migrazioni {: #apply-migrations }

Ogni avvio del server applica da solo le migrazioni in sospeso: raramente è necessario farlo a mano.

**Sull'host**, nel terminale del server, cartella di LibreFolio, **con il server fermo**: `db upgrade` rifiuta di essere eseguito mentre il server risponde sulla porta configurata. `db current`, `db check` e `db currencies` non cambiano nulla e funzionano anche con il server attivo.

```bash
# Applica le migrazioni in sospeso
pipenv run ./dev.py db upgrade

# Mostra la migrazione a cui si trova il database
pipenv run ./dev.py db current

# Cerca i vincoli CHECK mancanti: non cambia nulla, esce con 1 se ce ne sono
pipenv run ./dev.py db check

# Controlla il file alla ricerca di danni, come un ripristino controlla un archivio (integrità, chiavi esterne,
# testo non UTF-8, migrazione): sola lettura, esce con 1 se trova qualcosa
pipenv run ./dev.py db check --integrity

# Elenca i codici valuta che non sono codici ISO: non cambia nulla, esce con 1 se ce ne sono
pipenv run ./dev.py db currencies

# Aggiorna e controlla un altro file di database, ad esempio una copia
pipenv run ./dev.py db upgrade /path/to/copy/app.db
pipenv run ./dev.py db check /path/to/copy/app.db
```

`db upgrade` porta il database all'ultima migrazione; `db current` stampa quella a cui si trova.

- 📄 Senza un percorso, i comandi usano il database configurato: quello di test quando [`LIBREFOLIO_TEST_MODE`](../configuration/tool_parameters.md#librefolio-test-mode) è attiva. Un percorso indica un altro file SQLite: uno relativo parte dalla radice del progetto, qualunque sia la cartella da cui esegui il comando. Il file deve esistere, tranne per `db upgrade`, che lo crea (cartella compresa) e lo porta aggiornato.
- 🐳 **In Docker**, il percorso è all'interno del contenitore: `LibreFolio-data/` è `/app/backend/data/prod-docker`, il database è `sqlite/app.db` al suo interno.
    - `db current`, `db check` e `db currencies`: server in esecuzione, `docker compose exec librefolio python dev.py db current <path>`.
    - `db upgrade` e `db downgrade`: server fermo (`docker compose stop librefolio`), poi un contenitore usa e getta, `docker compose run --rm librefolio python dev.py db upgrade <path>` ([dettagli](../docker_advanced/commands.md#docker-exec)).
- 🔒 Quando un server che si avvia o un altro comando sta già creando o migrando lo stesso database, `db upgrade` aspetta e poi prosegue (Ctrl+C lo interrompe); `db downgrade` rifiuta e non cambia nulla. Una copia riceve accanto a sé un file vuoto `.migrate.lock`: puoi eliminarlo quando nessun comando è in esecuzione sulla copia.

---

## 🔧 Aggiungere le impostazioni globali mancanti {: #add-missing-global-settings }

**Sull'host** o **in Docker con il server in esecuzione**:

```bash
pipenv run ./dev.py user init-settings
```

Aggiunge le [Impostazioni globali](../settings/index.md) mancanti con i loro valori predefiniti, come fa ogni avvio, ma senza avviare il server; non cambia mai un valore già impostato.

---

## 🧹 Reimpostare il database {: #reset-the-database }

**Sull'host**, nel terminale del server, cartella di LibreFolio, **con il server fermo**:

```bash
pipenv run ./dev.py db create-clean
```

Con `LIBREFOLIO_TEST_MODE` attiva, il database eliminato e ricreato è quello di test.

!!! warning "Tutti i dati andranno persi"

    `db create-clean` elimina il database e ne crea uno vuoto. Come `db upgrade`, rifiuta di essere eseguito mentre il server è attivo. Rifiuta anche, senza eliminare nulla, mentre un server che si avvia o un altro comando sta creando o migrando il database. I file caricati e i report dei broker restano sul disco: [Inizializzazione e reimpostazione del database](../host_installation.md#database-reset).
