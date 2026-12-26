# 🔎 Comprobar una copia de seguridad {: #check }

Dos comandos comprueban un archivo sin cambiar nada: `backup inspect` dice si el archivo está íntegro, `backup restore --dry-run` si esta instalación puede restaurarlo. Ejecuta `inspect` de vez en cuando sobre las copias que conserves, y `--dry-run` antes de un traslado, en la instalación que recibirá el archivo.

---

## ⌨️ Ejecutar las comprobaciones {: #run }

**En el terminal del servidor**, dentro del contenedor con Docker: un archivo en `LibreFolio-data/backups/` está allí en `/app/backend/data/prod-docker/backups/`, y una copia de seguridad [conservada](kept.md#kept-backups) está en su propia carpeta.

```bash
# ¿Está íntegro el archivo y qué contiene?
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# ¿Puede esta instalación restaurarlo? Una restauración probada sobre una copia
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip --dry-run
```

Instalación en el host: `pipenv run ./dev.py backup …` con la ruta del archivo en el host.

!!! tip "🖱️ La misma comprobación desde la app"

    **Restaurar un archivo**, en Configuración › Administración › Copia de seguridad, ejecuta la misma comprobación que `--dry-run` sobre un archivo de tu ordenador: lee el informe y luego pulsa **Descartar este archivo**, y nada cambia ([Restaurar desde la app](restore_app.md#restore-settings)).

---

## 📋 Qué dice cada comprobación {: #compare }

| | `backup inspect` | `backup restore --dry-run` |
| --- | --- | --- |
| Responde | Si el archivo está íntegro: tamaño y SHA-256 de cada entrada, comparados con el manifiesto | Si esta instalación puede restaurarlo: archivo descomprimido en una copia, actualizado y comprobado |
| Muestra | Quién creó el archivo y cuándo, revisión de la base de datos, filas y tablas, archivos, y si se incluye la clave de instancia | Lo mismo, además de: las migraciones que aplicaría una restauración, los totales del libro mayor de la copia comparados con los del archivo, las claves de proveedores vueltas a cifrar con la clave de esta instalación o pendientes de introducir de nuevo, y los administradores con los que iniciarías sesión |
| Necesita | Cualquier LibreFolio, con el servidor en marcha o detenido; ningún directorio de datos, excepto para una copia de seguridad segura, que descifra en su [carpeta de trabajo](../filesystem.md#work-folder) | La instalación que recibiría el archivo (el servidor puede seguir en marcha) y espacio libre en su [carpeta de trabajo](../filesystem.md#work-folder): archivo descomprimido + el doble de su base de datos + 64 MB |
| Termina con | `✅ Every entry matches the manifest` | `✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.` |

- 🗝️ `--dry-run` indica qué ocurre con las claves guardadas de los proveedores de datos: `Saved provider keys: 2 re-encrypted with this instance's key` si la copia de seguridad incluye la clave que las cifró, `⚠️ 1 saved provider key cannot be read with this instance's key: enter it again after the restore` para las que no puede leer ([La clave de instancia](instance_key.md#instance-key)).
- ❌ Un rechazo termina con un código entre paréntesis: [Cuando algo va mal](../backup_moving.md#troubleshooting). Listas completas en «Comprobar un archivo» y [Probar una restauración sobre una copia](../cli_backup/dry_run.md#backup-restore-dry-run), en Herramientas de administración de la CLI: copias de seguridad.

---

## 🔐 Una copia de seguridad segura {: #check-secure }

Ambos comandos piden primero la contraseña de un `.lfbk`, en el terminal o con `--password-file FILE` / `--password-stdin`, como `backup create`; un `.zip` ignora las dos opciones.

```bash
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.lfbk
```

- 📂 La descifran en una carpeta privada de la [carpeta de trabajo](../filesystem.md#work-folder), fuera del directorio de datos, que solo el usuario del servidor puede abrir, y eliminan el archivo descifrado al final: también hace falta espacio allí, aproximadamente el tamaño del `.lfbk`.
- ✅ El informe añade `Secure backup: decrypted with its password`. Contraseña incorrecta: `❌ The password does not open this backup (wrong_password)`.

??? info "⚡ Tras una interrupción abrupta"

    Tras un corte de luz o un `kill -9`, el siguiente inicio de LibreFolio elimina lo que quedó sin cifrar: el archivo de `--dry-run` de inmediato, la carpeta de `inspect` después de una hora, que el siguiente `inspect` también elimina.

---

<nav class="lf-step-nav" markdown>
[← 1. Hacer una copia de seguridad](create_app.md){ .lf-step-nav__prev }
[3. Restaurar →](restore_app.md){ .lf-step-nav__next }
</nav>
