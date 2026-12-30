# 🧪 Probar una restauración sobre una copia {: #backup-restore-dry-run }

**Dónde: terminal del servidor, carpeta de LibreFolio** (Docker: [dentro del contenedor](docker.md#backup-docker)). Funciona en cualquier instalación con un directorio de datos, incluida una nueva: nunca usa la base de datos de la instancia, y el servidor puede seguir en marcha.

```bash
# Check an archive for a restore, on a copy: the instance stays as it is
pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --dry-run
```

Resultado: la copia de seguridad se descomprime en una copia, `jobs/stage-<id>/` en la [carpeta de trabajo](../filesystem.md#work-folder), se pone al día y se comprueba. Luego el informe dice qué haría una restauración y la copia se elimina.

```mermaid
flowchart LR
    A["Copia de seguridad"] --> D{"¿Segura?"}
    D -- sí --> P["Descifrar<br/>con la contraseña"]
    D -- no --> C
    P --> C["Comprobar entradas<br/>y espacio"]
    C --> U["Descomprimir<br/>en la copia"]
    U --> R{"Revisión"}
    R -- igual --> V
    R -- más antigua --> M["Actualizar<br/>la copia"]
    M --> V["Verificar base de datos,<br/>administradores,<br/>secretos, espacio"]
    V --> O["Informe"]
    O --> X["Copia eliminada"]
    R -- desconocida --> F["Rechazada<br/>con un código"]
    C -. refused .-> F
    U -. refused .-> F
    V -. blocked .-> F
```

Las flechas de puntos del diagrama son la razón por la que una prueba es segura: lo que detenga la comprobación, la detiene sobre la copia, y la instancia nunca se toca.

- ✅ Termina con `✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.`, código de salida `0`.
- ❌ Código de salida `1` cuando se rechaza la copia de seguridad o se bloquea la restauración: una línea con un código entre paréntesis, como `❌ The file is not a LibreFolio backup (not_a_backup)`. No queda nada de la copia ([los códigos](#dry-run-refusals)).
- ♻️ Sin `--dry-run`, la misma comprobación es la primera mitad de una restauración: [Restaurar una copia de seguridad](restore.md#backup-restore).
- 🔐 Un [archivo seguro](secure.md#backup-secure) pide la contraseña primero, como hace `inspect`, y se descifra en la carpeta de trabajo como `jobs/check-<id>/archive.zip`, que se elimina una vez descomprimido.
- 🧹 Una comprobación interrumpida abruptamente deja ese archivo, o su parte `archive.zip.part`: el siguiente inicio de LibreFolio lo elimina.

---

## 🔎 Qué comprueba {: #dry-run-checks }

Siete pasos, que se detienen en el primero que rechace la copia de seguridad. El terminal muestra la fase: `… decrypting` para un archivo seguro, `… checking`, `… unpacking`, `… upgrading`, `… verifying`.

1. **Una copia de seguridad de LibreFolio**, con su `manifest.json`: un directorio de datos comprimido a mano no lo es. Antes de escribir un byte, cada entrada está enumerada por el manifiesto (o anunciada, para la clave de instancia) y tiene el tamaño del manifiesto.
    - Cada entrada es un archivo normal: no una carpeta, un enlace ni una entrada cifrada.
    - Cada nombre es único, incluso ignorando mayúsculas y minúsculas.
    - El conjunto cabe en el espacio libre.
2. **Descomprimida**: cada entrada va a un archivo nuevo de la copia, nunca a través de un enlace ni sobre otro archivo, y su SHA-256 se compara con el manifiesto. El esquema de la base de datos se lee sin ejecutar nada de él: un desencadenador, una vista o una tabla virtual, que LibreFolio nunca crea, rechaza la copia de seguridad (`database_foreign_objects`).
3. **La revisión decide**: la revisión de migración (Alembic), del manifiesto y confirmada por la base de datos.
    - la misma que la de este LibreFolio: se restaura tal cual;
    - más antigua: la copia se actualiza a la revisión de este LibreFolio, en un proceso aparte, detenido tras una hora;
    - desconocida, muy probablemente más reciente: `revision_unknown`. Actualiza LibreFolio primero: una base de datos nunca se degrada.

    Luego se ejecutan en la copia las [correcciones posteriores a la migración](../cli_tools/post_migration_fixes.md#post-migration-fixes), como en cada inicio.

4. **Comprobada antes y después**: antes de la actualización, la copia pasa la comprobación de integridad de SQLite, contiene exactamente las filas que contó el manifiesto y ningún texto que no sea UTF-8 (LibreFolio no escribe ninguno, y el servidor no podría leerlo). Después de la actualización, vuelve a pasar la comprobación de integridad.
    - Las filas cambiadas por una migración y las referencias rotas (claves externas), mantenidas tal cual, son advertencias, no rechazos.
5. **Administradores**: sin un administrador activo en la copia de seguridad, se bloquea la restauración: nadie podría gestionar la instancia después.
6. **Secretos guardados**: la instancia conserva su propia [clave de instancia](../configuration_secrets/instance_key.md#instance-key). Los secretos de plugins guardados, como la clave de API de una fuente de datos, se vuelven a cifrar en la copia con ella cuando se conoce su clave:
    - la copia de seguridad contiene la clave que los cifró, o
    - la das con `--instance-key-file` ([La clave de instancia de otra instalación](instance_key.md#backup-restore-instance-key)).

    Los demás se cuentan, para volver a introducirlos después de la restauración. Una copia sin secretos ni siquiera lee la clave de esta instancia.

7. **Límite de espacio**: cuando la instancia tiene un límite de espacio y los datos tras la restauración (la base de datos y los archivos de la copia, más lo que se queda) lo superarían, la restauración se bloquea. Sube el límite para el comando con `LIBREFOLIO_STORAGE_LIMIT_MB` (`0` para ningún límite), o en **Archivos › Avanzado**. Con límite o sin él, la restauración también se bloquea cuando su inicio dejaría menos de 64 MB libres en el disco de los datos: ese inicio escribe la copia de seguridad previa de los datos actuales y, con la carpeta de trabajo en otro disco, copia allí los datos restaurados ([La reserva del disco](../backup_restore/space.md#disk-reserve)).

---

## 📋 El informe: qué significa cada línea {: #dry-run-report }

- 📦 Quién hizo la copia de seguridad y cuándo (`Made by LibreFolio <version> (<how>) on <date> UTC`), y qué hace una restauración con la base de datos: `this LibreFolio's own: restored as it is`, o `upgraded on the copy to <revision> (<n> migrations)`, luego cada migración con la primera línea de su descripción.
- 🩹 Las correcciones posteriores a la migración que cambiaron algo en la copia, si las hubo.
- 🔢 Filas, tablas y tamaño de la base de datos, luego las tablas cuyas filas cambiaron con la actualización, como `<table> (<before> → <after>)`, con `—` para una tabla que no existía.
- 📁 Número y tamaño de los archivos, y `Secure backup: decrypted with its password` para un archivo seguro.
- 🗝️ La clave de instancia: `Instance key: included` o `Instance key: not included`, o `Instance key: not included; given with --instance-key-file` con esa opción.
- 🔑 Las claves guardadas de los proveedores de datos: `Saved provider keys: <n> re-encrypted with this instance's key`. Aquellas que la clave de la copia de seguridad, o la clave dada, no leyó, o todas cuando no hay clave: `⚠️ <n> saved provider keys cannot be read with this instance's key: enter them again after the restore`.
- 👑 Los administradores, y qué significará una restauración para todos: `After a restore you sign in with one of them, with the password of then; every session open now ends.` y `Invitations and links sent before the restore will have expired: send them again if needed.`

### ⚖️ Los totales de control del libro mayor {: #dry-run-ledger }

El efectivo de cada bróker en cada moneda y la cantidad de cada posición, a partir solo de las transacciones, sin precio, tipo de cambio, coste ni fecha. Se registran en el manifiesto al crear la copia, y se leen de nuevo en la copia una vez actualizada. Una diferencia es una advertencia, nunca un rechazo: una migración puede corregir datos.

| Línea | Significado |
| --- | --- |
| `Ledger totals: the same as when the backup was made` | Nada ha cambiado |
| `⚠️ Ledger totals differ from the backup's (<n> lines):` | Siguen las líneas que difieren, el efectivo primero, como máximo 20; `… and <n> more` cuenta las omitidas |
| `Ledger totals: not recorded in this archive` | Una copia hecha sin ellos, o cuyos totales no se pudieron leer al crearla |
| `Ledger totals: recorded by another version of the method, not compared` | Los dos métodos no se pueden comparar |
| `⚠️ Ledger totals: could not be read on the copy` | No se pudieron calcular los totales de la copia |

Cada línea que difiere se lee `broker <id>, <currency> cash: <before> → <after>` o `broker <id>, asset <id> quantity: <before> → <after>`: el importe de la copia de seguridad antes de la flecha, el de la copia después, `—` para cero. Los números son los de las direcciones `/brokers/<id>` y `/assets/<id>` de la aplicación: compara las líneas con la instancia de la que viene la copia de seguridad.

!!! example "Una línea que difiere"

    `broker 3, EUR cash: 1000.00 → 950.00`: en la copia de seguridad, el bróker 3 tenía 1.000,00 EUR de efectivo; en la copia puesta al día tiene 950,00 EUR. Falta una transacción de 50,00 EUR o se cambió entre las dos.

### ⚠️ Advertencias y bloqueos {: #dry-run-warnings }

Las advertencias permiten que la restauración continúe:

- `The upgrade changed the rows of some tables (listed above)`
- `The backup's database has broken references: they are kept as they are`
- `The upgrade added broken references to the copy`
- `The ledger's totals differ from those the backup recorded (listed above)`
- `The ledger's totals could not be read on the copy`
- `Some currency codes in the backup are not ISO 4217 codes, names or numbers an earlier version saved: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them after the restore)`, como explica [Códigos de moneda que no son códigos ISO](../cli_tools/currency_codes.md#currency-codes).

👥 Una copia de seguridad con más cuentas activas de las que permite `LIBREFOLIO_MAX_USERS` añade una línea, una vez, sin nombres ni direcciones: `⚠️ The backup holds <n> active accounts; this instance accepts <m> (LIBREFOLIO_MAX_USERS): at the first sign-in the administrator chooses who keeps access, the others are deactivated (not deleted)`.

Esta línea solo informa: `backup restore --yes` confirma y `--dry-run` sale con `0`, como con cualquier copia de seguridad.

Los bloqueos detienen la restauración:

- `❌ The backup has no active administrator: after a restore nobody could manage the instance`;
- `❌ The data after the restore would take <size>, past the space limit of <n> MB: set LIBREFOLIO_STORAGE_LIMIT_MB to at least <m> for this command (0 for no limit), or raise the limit in Files › Advanced, and check again`, con `; the disk also needs at least <size> more free` cuando también falta espacio en el disco;
- `❌ The restore would leave the disk with less free than the 64.0 MB LibreFolio always keeps: free at least <size> on it, and check again`, cuando solo falta espacio en el disco.

---

## 💡 Conviene saber {: #dry-run-good-to-know }

- 💽 La copia necesita espacio libre en el disco de la carpeta de trabajo: el contenido descomprimido de la copia de seguridad, más el doble de su base de datos para la actualización, más 64 MB (`backup inspect` muestra esos tamaños). La copia de seguridad se lee donde está, nunca se copia.
- 🔐 Un archivo seguro también necesita espacio para la copia de seguridad descifrada, aproximadamente su propio tamaño, en la misma carpeta de trabajo, hasta que se descomprime.
- ⛔ Si no hay espacio suficiente → la comprobación se detiene antes de descomprimir, con los bytes necesarios (`no_space`); un disco que se llena durante la comprobación también la detiene.
- 📦 Una copia de seguridad que descomprimida supera `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` se rechaza con `unpacked_too_large`, antes de descomprimir nada: [Limitar el tamaño descomprimido](../backup_restore/restore_limits.md#restore-size-limit). Para levantar el límite en un comando, pon `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` delante de él:

    ```bash
    # Host
    LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0 pipenv run ./dev.py backup restore <archive>
    
    # Docker
    docker compose exec -e LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0 librefolio python dev.py backup restore <archive>
    ```

    Un límite ilegible detiene el comando antes de `🔎 Checking … on a copy`, código de salida `1`: `❌ LIBREFOLIO_BACKUP_MAX_RESTORE_MB: expected a whole number of megabytes, 0 for no limit (backup_restore_unavailable)`.

- 🚦 Una copia de seguridad a la vez: si hay otra comprobación en curso, `❌ Another archive is being checked (from the web interface or another command): try again when it ends`.
- 🆕 Solo se necesita el directorio de datos; de lo contrario, `❌ No data directory at <path>`. Como con `-o`, una ruta relativa empieza en la raíz del proyecto.
- 🔗 Mantén como carpetas reales `.restore/` y `.restore/stage/` en el directorio de datos, y `jobs/` en la [carpeta de trabajo](../filesystem.md#work-folder): un enlace, o un archivo, en su lugar → `❌ <path> is not a plain folder (a link, or a file): the check needs plain folders in the data and work folders`.

---

## ❌ Rechazos: qué significan los códigos {: #dry-run-refusals }

| Código | Por qué se rechaza la copia de seguridad |
| --- | --- |
| `not_a_backup` | No es un zip, o un zip sin el manifiesto que escribe LibreFolio, como un directorio de datos comprimido a mano |
| `password_required` | Un archivo seguro, y ninguna contraseña: no hay terminal donde preguntar, y ni `--password-file` ni `--password-stdin` |
| `wrong_password` | La contraseña no abre el archivo seguro: no es la que se usó para crearlo, o se cambió el inicio del archivo |
| `envelope_damaged` | El archivo seguro está dañado, cortado o se cambió después de crearlo |
| `envelope_unsupported` | El archivo seguro viene de un LibreFolio más reciente, o pide parámetros que este no acepta: actualiza LibreFolio primero |
| `instance_key_unreadable`, `instance_key_invalid` | El archivo dado con `--instance-key-file` no puede dar la clave, o la clave tiene menos de 32 caracteres: [La clave de instancia de otra instalación](instance_key.md#backup-restore-instance-key) |
| `archive_unreadable`, `archive_damaged` | El archivo no se puede leer, o el zip está dañado |
| `manifest_newer_format` | El formato de la copia de seguridad es más reciente que el que lee este LibreFolio: actualiza LibreFolio primero |
| `manifest_invalid`, `manifest_unreadable`, `manifest_too_large` | El manifiesto está dañado o no es válido |
| `unexpected_entry`, `missing_entry` | La copia de seguridad contiene una entrada que el manifiesto no enumera, o le faltan entradas que enumera; para la clave de instancia, una entrada que el manifiesto no anuncia, o una que anuncia y falta en la copia de seguridad |
| `duplicate_entry` | Una entrada aparece dos veces, incluso cuando solo cambia el uso de mayúsculas y minúsculas de su nombre, o está donde debe estar la carpeta de otra entrada |
| `not_a_file`, `encrypted_entry`, `unsupported_entry` | Una entrada es una carpeta o un enlace, está cifrada, o usa una compresión que LibreFolio no escribe |
| `too_many_entries` | La copia de seguridad contiene más de 500.000 entradas |
| `checksum_mismatch` | El tamaño o el SHA-256 de una entrada difiere del manifiesto: la copia de seguridad está dañada o se cambió |
| `unpacked_too_large` | Descomprimida, la copia de seguridad superaría lo que esta instalación acepta para una restauración, según los tamaños del manifiesto: `LIBREFOLIO_BACKUP_MAX_RESTORE_MB`. No se descomprime nada |
| `no_space` | No hay suficiente espacio libre para la copia |
| `stage_failed` | No se pudo escribir la copia: el error impreso justo arriba da la causa |
| `database_damaged` | La base de datos de la copia de seguridad no pasa la comprobación de integridad de SQLite, antes o después de la actualización, SQLite no puede leer su esquema, o contiene texto que no es UTF-8 (otro programa escribió en ella, o se cambió) |
| `database_foreign_objects` | La base de datos de la copia de seguridad contiene un desencadenador, una vista o una tabla virtual, que LibreFolio nunca crea: no la hizo LibreFolio, o se cambió. Usa otra copia de seguridad |
| `manifest_mismatch` | La base de datos de la copia de seguridad no es la que describe su manifiesto |
| `revision_missing` | La base de datos de la copia de seguridad no registra ninguna revisión de migración |
| `revision_unknown` | La copia de seguridad viene de un LibreFolio más reciente, o no de este: actualiza LibreFolio y vuelve a comprobarla |
| `upgrade_failed` | La actualización de la copia falló o duró más de una hora (el error impreso justo arriba da la causa), o no alcanzó la revisión de este LibreFolio |
| `post_migration_failed` | Una corrección posterior a la migración falló en la copia: el error impreso justo arriba da la causa |
| `head_unknown` | Este LibreFolio no puede leer sus propios scripts de migración |
