# 🩹 Post-Migration Fixes {: #post-migration-fixes }

At every start, right after the pending migrations, the server runs the **post-migration fixes**: repairs that a migration cannot make. What they repair and what the log says: [Command-Line Tools → Post-Migration Fixes](../cli_tools/post_migration_fixes.md#post-migration-fixes). In Docker:

- the log is the container output (`./dev.py docker logs` or `docker compose logs`), also saved in `LibreFolio-data/logs/`;
- the copy kept by a failed fix sits next to the database, in `LibreFolio-data/sqlite/`, for example `app.db.pre-autoincrement-20261008T101500Z.bak`.

---

## ⏹️ Running the Fixes with the Server Stopped {: #running-the-fixes-with-the-server-stopped }

To preview the fixes, or to retry one that failed at startup and read its error.
`docker exec` needs the running container: `docker compose run` replaces the server with your command instead, in a one-off container.

**Where: folder of `docker-compose.yml`.** Always preview with `--dry-run` first:

```bash
docker compose stop librefolio
docker compose run --rm librefolio python -m backend.app.db.post_migration --dry-run   # preview: changes nothing
docker compose run --rm librefolio python -m backend.app.db.post_migration             # apply the fixes
docker compose start librefolio
```

Result: the script works on the same database and data directory as the server and reports what it finds:

```text
Database: /app/backend/data/prod-docker/sqlite/app.db
Integrity check: ok
Fix autoincrement: would_apply
Orphan broker folder: broker_reports/uploaded/broker_7
```

Each fix is `clean` (nothing to do), `would_apply` (dry run), `applied` or `failed`; it also lists a kept backup, the errors and each transfer of securities sent to a deleted broker, with the cost it takes or the reason it stays as it is ([details](../cli_tools/post_migration_fixes.md#post-migration-fixes)).

Exit code `0` when nothing failed, dry run included; `1` if a fix, the integrity check or the conversion of those transfers failed.
