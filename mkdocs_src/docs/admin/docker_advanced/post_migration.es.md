# 🩹 Correcciones posteriores a la migración {: #post-migration-fixes }

En cada arranque, justo después de las migraciones pendientes, el servidor ejecuta las **correcciones posteriores a la migración**: reparaciones que una migración no puede hacer. Qué reparan y qué dice el registro: [Herramientas de línea de comandos → Correcciones posteriores a la migración](../cli_tools/post_migration_fixes.md#post-migration-fixes). En Docker:

- el registro es la salida del contenedor (`./dev.py docker logs` o `docker compose logs`), que también se guarda en `LibreFolio-data/logs/`;
- la copia que conserva una corrección fallida está junto a la base de datos, en `LibreFolio-data/sqlite/`, por ejemplo `app.db.pre-autoincrement-20261008T101500Z.bak`.

---

## ⏹️ Ejecutar las correcciones con el servidor detenido {: #running-the-fixes-with-the-server-stopped }

Para previsualizar las correcciones, o para reintentar una que falló al arrancar y leer su error.
`docker exec` necesita el contenedor en marcha: `docker compose run` sustituye en cambio el servidor por tu comando, en un contenedor de un solo uso.

**Dónde: carpeta de `docker-compose.yml`.** Previsualiza siempre primero con `--dry-run`:

```bash
docker compose stop librefolio
docker compose run --rm librefolio python -m backend.app.db.post_migration --dry-run   # preview: changes nothing
docker compose run --rm librefolio python -m backend.app.db.post_migration             # apply the fixes
docker compose start librefolio
```

Resultado: el script trabaja sobre la misma base de datos y el mismo directorio de datos que el servidor, e informa de lo que encuentra:

```text
Database: /app/backend/data/prod-docker/sqlite/app.db
Integrity check: ok
Fix autoincrement: would_apply
Orphan broker folder: broker_reports/uploaded/broker_7
```

Cada corrección es `clean` (nada que hacer), `would_apply` (simulacro), `applied` o `failed`; también lista una copia de seguridad conservada, los errores y cada traspaso de valores enviado a un bróker eliminado, con el coste que asume o el motivo por el que se queda como está ([detalles](../cli_tools/post_migration_fixes.md#post-migration-fixes)).

Código de salida `0` cuando nada falló, simulacro incluido; `1` si falló una corrección, la comprobación de integridad o la conversión de esos traspasos.
