# 💾 Copia de seguridad de la base de datos {: #3-database-backup }

La base de datos está en `LibreFolio-data/`, junto a `docker-compose.yml`: un montaje bind legible desde el host, sin `docker cp`.

!!! warning "No copies `app.db` de un contenedor en marcha"

    SQLite funciona en **modo WAL** (`PRAGMA journal_mode=WAL`): las transacciones recientes están en `app.db-wal`, así que un `cp` de `app.db` solo, con el servidor en marcha, puede dar una copia de seguridad inconsistente u obsoleta. Usa uno de los procedimientos siguientes.

La forma recomendada es un archivo de copia de seguridad, la opción C: una copia consistente de la base de datos y de los archivos, hecha mientras LibreFolio sigue funcionando. Las opciones A y B copian solo la base de datos.

**Dónde: en el host, carpeta de `docker-compose.yml`.**

**Opción A — Detener el contenedor y luego copiar** (LibreFolio se detiene durante la copia):

```bash
#!/bin/bash
docker compose stop librefolio
cp ./LibreFolio-data/sqlite/app.db /path/to/backups/app.db-$(date +%F)
docker compose start librefolio
```

**Opción B — Copia en línea con la CLI de SQLite** (sin tiempo de inactividad; requiere `sqlite3` en el host):

```bash
#!/bin/bash
sqlite3 ./LibreFolio-data/sqlite/app.db ".backup '/path/to/backups/app.db-$(date +%F)'"
```

`.backup` usa la API de copia en línea de SQLite, segura con una base de datos WAL en uso.

**Opción C — `backup create`** (recomendada), sin detener nada ni `sqlite3` en el host. Dentro del contenedor, desde la carpeta de `docker-compose.yml`:

```bash
docker compose exec librefolio python dev.py backup create
```

Resultado: una copia consistente de la base de datos, los archivos subidos, los informes de brókers y los escenarios de estrés en un solo archivo, en su propia carpeta de `LibreFolio-data/backups/`, con el servidor en marcha ([Copia de seguridad con Docker](../cli_backup/docker.md#backup-docker)).

Un archivo claro deja fuera `secrets/`, que contiene la clave de instancia: respalda esa carpeta como explica [Qué respaldar](../filesystem.md#what-to-back-up). Un [archivo seguro](../backup_restore/secure.md#secure), con `--encrypt`, contiene la clave, cifrada con tu contraseña.

Lista completa de lo que conviene respaldar (archivos subidos, informes originales de brókers): [Estructura del sistema de archivos](../filesystem.md).

Archivos que puedes encontrar junto a la base de datos:

| Archivo | Qué hacer |
| --- | --- |
| `app.db.pre-<fix>-<UTC time>.bak` | Copia conservada por una [corrección posterior a la migración](post_migration.md#post-migration-fixes) fallida: elimínala cuando ya no la necesites |
| `app.db.post-migration.lock` | Archivo de bloqueo vacío de las [correcciones posteriores a la migración](post_migration.md#post-migration-fixes), reutilizado en cada arranque. Déjalo: eliminarlo mientras el servidor arranca podría hacer que se solapen dos ejecuciones |
