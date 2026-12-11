# 💾 Database Backup {: #3-database-backup }

The database is in `LibreFolio-data/` next to `docker-compose.yml`: a bind mount readable from the host, no `docker cp`.

!!! warning "Do not copy `app.db` from a running container"

    SQLite runs in **WAL mode** (`PRAGMA journal_mode=WAL`): recent transactions are in `app.db-wal`, so a `cp` of `app.db` alone with the server up can give an inconsistent or stale backup. Use one of the procedures below.

The recommended way is a backup archive, option C: one consistent copy of the database and the files, made while LibreFolio keeps running. Options A and B copy the database alone.

**Where: on the host, folder of `docker-compose.yml`.**

**Option A — Stop the container, then copy** (LibreFolio stops for the copy):

```bash
#!/bin/bash
docker compose stop librefolio
cp ./LibreFolio-data/sqlite/app.db /path/to/backups/app.db-$(date +%F)
docker compose start librefolio
```

**Option B — Online backup with the SQLite CLI** (no downtime; requires `sqlite3` on the host):

```bash
#!/bin/bash
sqlite3 ./LibreFolio-data/sqlite/app.db ".backup '/path/to/backups/app.db-$(date +%F)'"
```

`.backup` uses SQLite's online backup API, safe with a live WAL database.

**Option C — `backup create`** (recommended), without a stop or `sqlite3` on the host. Inside the container, from the folder of `docker-compose.yml`:

```bash
docker compose exec librefolio python dev.py backup create
```

Result: a consistent copy of the database, uploaded files, broker reports and stress scenarios in one archive, in its own folder of `LibreFolio-data/backups/`, with the server running ([Back Up with Docker](../cli_backup/docker.md#backup-docker)).

A clear archive leaves out `secrets/`, which holds the instance key: back that folder up as [What to Back Up](../filesystem.md#what-to-back-up) explains. A [secure archive](../backup_restore/secure.md#secure), with `--encrypt`, contains the key, encrypted with your password.

Full list of what is worth backing up (uploaded files, original broker reports): [Filesystem Layout](../filesystem.md).

Files you may find next to the database:

| File | What to do |
| --- | --- |
| `app.db.pre-<fix>-<UTC time>.bak` | Copy kept by a failed [post-migration fix](post_migration.md#post-migration-fixes): delete it when you no longer need it |
| `app.db.post-migration.lock` | Empty lock file of the [post-migration fixes](post_migration.md#post-migration-fixes), reused at every start. Leave it: deleting it while the server starts could let two runs overlap |
