# 💾 Backup del database {: #3-database-backup }

Il database sta in `LibreFolio-data/` accanto a `docker-compose.yml`: un bind mount leggibile dall'host, nessun `docker cp`.

!!! warning "Non copiare `app.db` da un container in esecuzione"

    SQLite gira in **modalità WAL** (`PRAGMA journal_mode=WAL`): le transazioni recenti stanno in `app.db-wal`, quindi un `cp` del solo `app.db` con il server attivo può dare un backup incoerente o obsoleto. Usa una delle procedure sotto.

Il modo consigliato è un archivio di backup, l'opzione C: una copia coerente del database e dei file, fatta mentre LibreFolio continua a funzionare. Le opzioni A e B copiano solo il database.

**Dove: sull'host, cartella di `docker-compose.yml`.**

**Opzione A — Ferma il container, poi copia** (LibreFolio si ferma per la copia):

```bash
#!/bin/bash
docker compose stop librefolio
cp ./LibreFolio-data/sqlite/app.db /path/to/backups/app.db-$(date +%F)
docker compose start librefolio
```

**Opzione B — Backup online con la CLI SQLite** (nessun downtime; richiede `sqlite3` sull'host):

```bash
#!/bin/bash
sqlite3 ./LibreFolio-data/sqlite/app.db ".backup '/path/to/backups/app.db-$(date +%F)'"
```

`.backup` usa l'API di backup online di SQLite, sicura con un database WAL attivo.

**Opzione C — `backup create`** (consigliata), senza arresto né `sqlite3` sull'host. Dentro il container, dalla cartella di `docker-compose.yml`:

```bash
docker compose exec librefolio python dev.py backup create
```

Risultato: una copia coerente di database, file caricati, report dei broker e scenari di stress in un unico archivio, in una propria cartella di `LibreFolio-data/backups/`, con il server in funzione ([Backup con Docker](../cli_backup/docker.md#backup-docker)).

Un archivio in chiaro esclude `secrets/`, che contiene la chiave dell'istanza: salva quella cartella come spiega [Cosa sottoporre a backup](../filesystem.md#what-to-back-up). Un [archivio sicuro](../backup_restore/secure.md#secure), con `--encrypt`, contiene la chiave, cifrata con la tua password.

Elenco completo di ciò che vale la pena salvare (file caricati, report originali dei broker): [Struttura del filesystem](../filesystem.md).

File che puoi trovare accanto al database:

| File | Cosa fare |
| --- | --- |
| `app.db.pre-<fix>-<UTC time>.bak` | Copia conservata da una [correzione post-migrazione](post_migration.md#post-migration-fixes) fallita: cancellala quando non serve più |
| `app.db.post-migration.lock` | File di lock vuoto delle [correzioni post-migrazione](post_migration.md#post-migration-fixes), riutilizzato a ogni avvio. Lascialo: cancellarlo mentre il server parte potrebbe far sovrapporre due esecuzioni |
