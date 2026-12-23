# 🔍 Comprobar una copia de seguridad {: #check-an-archive }

**Dónde: cualquier instalación**, con el servidor en marcha o detenido; no necesita directorio de datos, excepto para un archivo seguro (más abajo). Docker: [dentro del contenedor](docker.md#backup-docker), con la ruta del contenedor.

```bash
# Check every entry against the manifest, and show what the archive holds
pipenv run ./dev.py backup inspect /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip

# Faster: compare the entry names with the manifest, without reading the entries
pipenv run ./dev.py backup inspect /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --no-verify
```

Resultado: el informe de la copia de seguridad, y `✅ Every entry matches the manifest` una vez comparados el tamaño y el SHA-256 de cada entrada con el manifiesto.

- 📋 El informe: quién hizo la copia de seguridad y cuándo (`Made by LibreFolio <version> (cli) on <date> UTC`), la revisión de migración de la base de datos, su tamaño y comprobación de integridad, filas y tablas, número y tamaño de los archivos, y si se incluye la clave de instancia.
- 🔐 Un archivo seguro, reconocido por sus primeros bytes sea cual sea su nombre, pide la contraseña primero, una vez. El informe añade `Secure backup: decrypted with its password`.
    - Se descifra (`🔓 Decrypting <path>`) en una carpeta privada `inspect-…` de la [carpeta de trabajo](../filesystem.md#work-folder), fuera del directorio de datos, que se elimina al final incluso si el comando falla: se necesita el directorio de datos, y espacio en la carpeta de trabajo para la copia de seguridad descifrada, aproximadamente el tamaño del `.lfbk`.
    - Una carpeta dejada por un `inspect` interrumpido abruptamente (corte de corriente, `kill -9`) la elimina el siguiente `inspect`, o el siguiente inicio de LibreFolio, cuando tiene una hora: una más reciente puede ser de otro `inspect` que sigue en ejecución.
    - Contraseña incorrecta: `❌ The password does not open this backup (wrong_password)`; `password_required`, `envelope_damaged` y `envelope_unsupported` están entre los [rechazos de una comprobación de restauración](dry_run.md#dry-run-refusals).
- ❌ Sale con `1` cuando faltan entradas, difieren del manifiesto o no están en él (las cinco primeras de cada tipo).
- ❌ Sale con `1` también cuando el archivo no es una copia de seguridad legible: el mensaje termina con un código, como `archive_unreadable` (no es un zip, o está cortado), `manifest_missing`, `manifest_unknown_format` (no es una copia de seguridad de LibreFolio) o `manifest_newer_format` (hecho por un LibreFolio más reciente: compruébalo con esa versión o una más reciente).

---

## ⚙️ Opciones {: #inspect-options }

### `--no-verify` {: #inspect-no-verify }

Compara solo los nombres de las entradas, sin leerlas: `ℹ️ The entry names match the manifest; their contents were not read (--no-verify)`.

**Valor predeterminado**: desactivado: el tamaño y el SHA-256 de cada entrada se comparan con el manifiesto.

### `--password-file FILE`, `--password-stdin` {: #inspect-password }

La contraseña de un archivo seguro, de las mismas fuentes que `create` ([De dónde viene la contraseña](secure.md#secure-password)); un `.zip` las ignora.

**Valor predeterminado**: se pide en el terminal.

### `--identity-file FILE` {: #inspect-identity }

La clave privada de un [archivo sellado](sealed.md#backup-sealed).

**Valor predeterminado**: ninguno.

---

## 🗂️ Qué contiene la copia de seguridad {: #what-the-archive-holds }

La copia de seguridad tiene la estructura del directorio de datos y solo contiene:

| Entrada | Qué es |
| --- | --- |
| `manifest.json` | La descripción de la copia de seguridad, más abajo |
| `sqlite/app.db` | La copia de la base de datos |
| `custom-uploads/` | Los archivos subidos en la aplicación |
| `broker_reports/` | Los informes del bróker |
| `scenario_catalog/` | Tus propios escenarios de estrés, si has añadido alguno |
| `secrets/instance.key` | Solo en un [archivo seguro](secure.md#backup-secure), cuando LibreFolio generó la clave de instancia: su texto, fuera de la lista de archivos del manifiesto. Una restauración lo lee para volver a cifrar los secretos guardados, y nunca lo descomprime |

Todo lo demás queda fuera:

- `secrets/` (pero `secrets/instance.key` en un archivo seguro), `logs/`, `scheduler_state.json`, la carpeta `backups/` y el marcador `.librefolio-production-data`;
- los archivos de trabajo de SQLite junto a la base de datos: `app.db-wal`, `app.db-shm`, `app.db.migrate.lock`, `app.db.post-migration.lock` y las copias `.bak` de las [correcciones posteriores a la migración](../cli_tools/post_migration_fixes.md#post-migration-fixes). La copia de la base de datos ya contiene lo que esperaba en `app.db-wal`;
- los enlaces simbólicos y los archivos especiales, nunca seguidos ni archivados.

!!! warning "🔑 La clave de instancia solo está en un archivo seguro"

    Una copia de seguridad sin cifrar deja fuera `secrets/`, con la [clave de instancia](../configuration_secrets/instance_key.md#instance-key). Haz una copia de seguridad por separado ([Estructura del sistema de archivos → Qué incluir en la copia de seguridad](../filesystem.md#what-to-back-up)) y mantén la copia tan privada como las copias de seguridad.

    Antes de iniciar LibreFolio con los datos de una copia de seguridad sin cifrar, vuelve a poner `secrets/` con ellos: sin su clave, lo que LibreFolio cifró ya no se podrá leer.

    Un [archivo seguro](secure.md#backup-secure) contiene la clave que generó LibreFolio, nunca una de `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE`: guarda esa donde la estableciste. Con una copia de la clave, una restauración en otra instalación sigue leyendo los secretos guardados de una copia de seguridad sin cifrar: [La clave de instancia de otra instalación](instance_key.md#backup-restore-instance-key).

??? info "📋 `manifest.json` — qué registra"

    - el formato, `librefolio-backup`, y su versión;
    - la versión de LibreFolio que hizo la copia de seguridad, cómo (`cli` para este comando, `ui` para la interfaz web) y cuándo, en UTC;
    - la base de datos: la revisión de migración (Alembic), el resultado de la comprobación de integridad de SQLite, el número de violaciones de claves externas, las filas de cada tabla y los totales de control del libro mayor, el efectivo de cada bróker en cada moneda y la cantidad de cada posición (una copia de seguridad hecha antes de ellos no tiene ninguno);
    - cada entrada, la base de datos primero, con ruta, tamaño y SHA-256;
    - si la copia de seguridad contiene la clave de instancia, y el SHA-256 de esa entrada: solo un archivo seguro la contiene.
