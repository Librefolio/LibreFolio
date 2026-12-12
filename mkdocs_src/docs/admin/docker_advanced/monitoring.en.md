# 📈 Monitoring LibreFolio: `/api/v1/system/ready` {: #monitoring }

Point a monitor such as **Uptime Kuma** or an orchestrator at `GET /api/v1/system/ready`, for example `http://your-server:6040/api/v1/system/ready` (with your `PORT`). No sign-in needed; the status code is enough:

- **`200`**: ready. `{"status": "ready", "checks": {"database": "ok", "migrations": "ok"}, "database_revision": "…", "mode": "normal", "app_version": "…"}`. `database_revision`: the migration of the database; `app_version`: the running version, the same as the public `GET /api/v1/system/info`, so a monitor checks the version after an update.
- **`503`**: not ready. `status` is `not_ready`; `checks` shows what is not `ok`:

    | Check | Value | Meaning |
    | --- | --- | --- |
    | `database` | `unreachable` | The database does not answer |
    | `migrations` | `behind` | The database is at an older migration: one was not applied, or failed |
    | `migrations` | `ahead` | The database is at a migration this version does not know: the data comes from a newer LibreFolio. Use that version or a newer one: [Never Backwards](../backup_moving.md#never-backwards) |
    | `migrations` | `unknown` | It cannot tell, for example while the database is `unreachable` |

The answer never includes details or paths: LibreFolio writes them to its own log (`docker compose logs librefolio`) as `Instance not ready`, once for each change of state. `db current` shows the migration of the database ([Apply Migrations](../cli_tools/database.md#apply-migrations)).
