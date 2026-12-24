# 🗄️ Mantener la base de datos {: #maintain-the-database }

Los comandos que mantienen la base de datos en forma. Lo que puede detener una actualización tiene su propia página:

- [Dos cuentas con la misma dirección de email](email_case_conflict.md);
- [Correcciones posteriores a las migraciones](post_migration_fixes.md);
- [Códigos de divisa que no son códigos ISO](currency_codes.md).

---

## ⬆️ Aplicar migraciones {: #apply-migrations }

Cada arranque del servidor aplica por sí mismo las migraciones pendientes: rara vez necesitarás hacerlo a mano.

**En el host**, en la terminal del servidor, en la carpeta de LibreFolio, **con el servidor detenido**: `db upgrade` se niega a ejecutarse mientras el servidor responda en el puerto configurado. `db current`, `db check` y `db currencies` no cambian nada y también se ejecutan con el servidor en marcha.

```bash
# Apply pending migrations
pipenv run ./dev.py db upgrade

# Show the migration the database is at
pipenv run ./dev.py db current

# Look for missing CHECK constraints: changes nothing, exits with 1 if any
pipenv run ./dev.py db check

# Check the file for damage, as a restore checks an archive (integrity, foreign keys,
# text that is not UTF-8, migration): read-only, exits with 1 if anything is found
pipenv run ./dev.py db check --integrity

# List the currency codes that are not ISO codes: changes nothing, exits with 1 if any
pipenv run ./dev.py db currencies

# Upgrade and check another database file, such as a copy
pipenv run ./dev.py db upgrade /path/to/copy/app.db
pipenv run ./dev.py db check /path/to/copy/app.db
```

`db upgrade` lleva la base de datos a la última migración; `db current` muestra en la que está.

- 📄 Sin una ruta, los comandos usan la base de datos configurada: la de prueba cuando [`LIBREFOLIO_TEST_MODE`](../configuration/tool_parameters.md#librefolio-test-mode) está activada. Una ruta nombra otro archivo SQLite: una relativa parte de la raíz del proyecto, sea cual sea la carpeta desde la que ejecutes el comando. El archivo debe existir, salvo para `db upgrade`, que lo crea (incluida la carpeta) y lo pone al día.
- 🐳 **En Docker**, la ruta está dentro del contenedor: `LibreFolio-data/` es `/app/backend/data/prod-docker`, y la base de datos es `sqlite/app.db` dentro de ella.
    - `db current`, `db check` y `db currencies`: con el servidor en ejecución, `docker compose exec librefolio python dev.py db current <path>`.
    - `db upgrade` y `db downgrade`: con el servidor detenido (`docker compose stop librefolio`), luego un contenedor puntual, `docker compose run --rm librefolio python dev.py db upgrade <path>` ([detalles](../docker_advanced/commands.md#docker-exec)).
- 🔒 Cuando un servidor que arranca u otro comando ya está creando o migrando la misma base de datos, `db upgrade` espera y luego continúa (Ctrl+C lo interrumpe); `db downgrade` se niega y no cambia nada. Una copia recibe a su lado un archivo vacío `.migrate.lock`: puedes borrarlo cuando ningún comando se esté ejecutando sobre la copia.

---

## 🔧 Añadir la configuración global que falta {: #add-missing-global-settings }

**En el host** o **en Docker con el servidor en ejecución**:

```bash
pipenv run ./dev.py user init-settings
```

Añade la [Configuración global](../settings/index.md) que falte con sus valores por defecto, como hace cada arranque, pero sin iniciar el servidor; nunca cambia un valor ya establecido.

---

## 🧹 Restablecer la base de datos {: #reset-the-database }

**En el host**, en la terminal del servidor, en la carpeta de LibreFolio, **con el servidor detenido**:

```bash
pipenv run ./dev.py db create-clean
```

Con `LIBREFOLIO_TEST_MODE` activada, la base de datos eliminada y creada de nuevo es la de prueba.

!!! warning "Se perderán todos los datos"

    `db create-clean` elimina la base de datos y crea una vacía. Como `db upgrade`, se niega a ejecutarse mientras el servidor está en marcha. También se niega, sin eliminar nada, mientras un servidor que arranca u otro comando está creando o migrando la base de datos. Los archivos subidos y los informes del bróker permanecen en el disco: [Inicialización y restablecimiento de la base de datos](../host_installation.md#database-reset).
