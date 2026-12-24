# 🩺 Una base de datos dañada {: #damaged-database }

Un disco que falla puede estropear parte del archivo de la base de datos. LibreFolio nunca la repara: una reparación descartaría lo que no puede leer, y tus cuentas estarían mal sin que nada lo avisara. La salida es tu última copia de seguridad sana. Es un caso raro: esta página está aquí para el día en que la necesites.

---

## 🔎 Cómo se manifiesta {: #damaged-signs }

- ⛔ Una copia de seguridad falla con *La copia ha fallado: la base de datos está dañada*, `(backup_database_damaged)` en la línea de comandos: la base de datos ni siquiera se puede copiar.
- 💾 Una copia de seguridad termina con *La base de datos no superó la comprobación de integridad*.
- 📝 El registro de un inicio dice `Post-migration fixes skipped`, o LibreFolio no arranca y el registro dice `Failed to apply database migrations` (una actualización también puede causar esto último).

Para asegurarte, **en la terminal del servidor**: `./dev.py db check --integrity` lee el archivo entero, no cambia nada y termina con código de salida `1` si encuentra daños ([Aplicar migraciones](../cli_tools/database.md#apply-migrations)).

---

## 🛟 Antes de tocar nada {: #damaged-before }

1. **Copia tu última copia de seguridad sana a otro disco**: el disco en el que está puede ser el que está fallando. LibreFolio no conserva una copia de seguridad de una base de datos dañada, y su limpieza nunca elimina la última sana ([Copias de seguridad en el servidor](kept.md#backup-cleanup)).
2. **Descarga también una copia de seguridad de hoy**, si todavía se puede hacer: puede contener lo que introdujiste después de la sana.
3. **Comprueba el disco**: en un disco que falla, el daño vuelve.

---

## ♻️ 1. Restaura la copia de seguridad sana {: #damaged-restore }

Restáurala como cualquier otra, [desde la aplicación](restore_app.md#restore-settings) o [desde la línea de comandos](restore_cli.md#restore-command). Un daño leve no impide una restauración: la copia de seguridad previa se hace de todos modos.

Si la restauración se revierte con `(swap_failed)`, o LibreFolio no arranca, la base de datos ni siquiera se puede copiar: sigue con el paso 2.

---

## 🧰 2. Aparta la base de datos dañada {: #damaged-aside }

LibreFolio arranca con una base de datos vacía y luego restaura la copia de seguridad encima. Los archivos, las copias de seguridad del servidor y `secrets/` se quedan donde están.

!!! warning "Mantén LibreFolio fuera de internet hasta la restauración"

    Con una base de datos vacía, quien se registre primero es el administrador, y puede descargar las copias de seguridad del servidor.

**En el host, en la carpeta de `docker-compose.yml`** (el nombre del archivo es un ejemplo: lista los tuyos con `ls LibreFolio-data/backups/`):

```bash
# 1. Detén LibreFolio
docker compose stop librefolio

# 2. Saca la base de datos de la carpeta de datos, con los archivos que la acompañan
mkdir damaged-database
mv LibreFolio-data/sqlite/app.db* damaged-database/

# 3. Arranca con una base de datos vacía y restaura la copia de seguridad: LibreFolio se reinicia para aplicarla
docker compose start librefolio
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

- 🖥️ Instalación en el host: los mismos pasos en el [directorio de datos](../filesystem.md), con `pipenv run ./dev.py backup restore <archive>`.
- 🔐 Si `mv` responde *Permission denied*, los archivos pertenecen al usuario del contenedor: pon `sudo` delante.
- 📁 Saca los archivos **fuera** de `sqlite/`: la restauración reemplaza esa carpeta, y se detiene si encuentra en ella archivos que no son de LibreFolio.
- 🗃️ Conserva `damaged-database/` hasta que hayas comprobado qué falta.

---

## 🏠 O una instalación nueva {: #damaged-new }

Si el problema es el disco, instala LibreFolio en otro y restaura allí la copia de seguridad: [Lleva tu LibreFolio a casa](../backup_moving.md#bring-home). Lleva también `secrets/`, a menos que la copia de seguridad sea segura: contiene la clave de los secretos guardados ([La clave de instancia](instance_key.md#instance-key)).

---

## 🧾 Qué falta {: #damaged-missing }

Lo que se introdujo después de la copia de seguridad no está en ella: introdúcelo de nuevo, o importa los informes de tus brókeres a partir de la fecha de la copia de seguridad.

!!! example "Una copia de seguridad del domingo"

    El daño aparece el miércoles, y la última copia de seguridad sana es del domingo. Tras la restauración, faltan las transacciones del lunes y del martes: las importas de nuevo desde el informe de tu bróker.
