# 📈 Monitorizar LibreFolio: `/api/v1/system/ready` {: #monitoring }

Apunta un monitor como **Uptime Kuma**, o un orquestador, a `GET /api/v1/system/ready`, por ejemplo `http://your-server:6040/api/v1/system/ready` (con tu `PORT`). No hace falta iniciar sesión; basta el código de estado:

- **`200`**: listo. `{"status": "ready", "checks": {"database": "ok", "migrations": "ok"}, "database_revision": "…", "mode": "normal", "app_version": "…"}`. `database_revision`: la migración de la base de datos; `app_version`: la versión en ejecución, la misma que da el `GET /api/v1/system/info` público, de modo que un monitor comprueba la versión tras una actualización.
- **`503`**: no está listo. `status` es `not_ready`; `checks` muestra lo que no está `ok`:

    | Comprobación | Valor | Significado |
    | --- | --- | --- |
    | `database` | `unreachable` | La base de datos no responde |
    | `migrations` | `behind` | La base de datos está en una migración anterior: una no se aplicó, o falló |
    | `migrations` | `ahead` | La base de datos está en una migración que esta versión no conoce: los datos vienen de un LibreFolio más reciente. Usa esa versión o una más nueva: [Nunca hacia atrás](../backup_moving.md#never-backwards) |
    | `migrations` | `unknown` | No puede saberlo, por ejemplo mientras la base de datos está `unreachable` |

La respuesta nunca incluye detalles ni rutas: LibreFolio los escribe en su propio registro (`docker compose logs librefolio`) como `Instance not ready`, una vez por cada cambio de estado. `db current` muestra la migración de la base de datos ([Aplicar migraciones](../cli_tools/database.md#apply-migrations)).
