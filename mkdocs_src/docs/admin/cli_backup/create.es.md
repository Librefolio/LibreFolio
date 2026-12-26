# 📦 Crear una copia de seguridad {: #create-an-archive }

**Dónde: terminal del servidor, carpeta de LibreFolio** (Docker: [dentro del contenedor](docker.md#backup-docker)).

```bash
# Keep an archive in its own folder of <data dir>/backups/, and print its SHA-256
pipenv run ./dev.py backup create

# Copy it into another folder instead, which must already exist
pipenv run ./dev.py backup create -o /mnt/nas/librefolio/

# Or give the archive a name of your own
pipenv run ./dev.py backup create -o /mnt/nas/librefolio/before-update.zip

# A secure archive (.lfbk): the password is asked twice
pipenv run ./dev.py backup create --encrypt -o /mnt/nas/librefolio/
```

Resultado: el archivo zip, en el lugar elegido con las opciones de abajo, y su suma de comprobación impresa.

---

## ⚙️ Opciones {: #create-options }

### `-o`, `--output PATH` {: #create-output }

**La copia de seguridad se copia allí**, y no se queda nada en `backups/`. Una carpeta existente recibe la copia con su nombre predeterminado; cualquier otra ruta, incluso con una `/` final, es el archivo de la copia, que no debe existir y nunca se renombra.

**Predeterminado**: **la copia se queda en el servidor**, en una carpeta propia dentro de `backups/`: `backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip` (momento, origen `cli`, código corto), movida allí desde la [carpeta de trabajo](../filesystem.md#work-folder) una vez construida. Aparece en **Configuración › Administración › Copia de seguridad** y en la limpieza automática: [Copias de seguridad conservadas en el servidor](../backup_restore/kept.md#kept-backups).

La ruta se comprueba antes de que empiece la copia: el comando debe poder escribir allí.

```mermaid
flowchart LR
    B["Construida en<br/>la carpeta de trabajo"] --> O{"¿Se indicó -o?"}
    O -- no --> K["Conservada en su carpeta<br/>de backups/"]
    O -- sí --> M{"¿-o la recibe?"}
    M -- sí --> X["Movida allí"]
    M -- no --> L["Archivo suelto<br/>en backups/, exit 1"]
    L -. backups/ refuses too .-> J["Se queda en la carpeta de trabajo:<br/>muévela ya"]
```

Cada copia se construye primero en la [carpeta de trabajo](../filesystem.md#work-folder), fuera del directorio de datos, diga lo que diga `-o`; su estado se escribe en `backups/.jobs/`, así que `backups/` debe ser una carpeta real incluso con `-o`.

### `--encrypt` {: #create-encrypt }

Un [archivo seguro](secure.md#backup-secure) `.lfbk`, con la contraseña pedida dos veces en el terminal.

**Predeterminado**: desactivado, un archivo zip.

### `--password-file FILE`, `--password-stdin` {: #create-password }

Un archivo seguro con la contraseña de un archivo o de la entrada estándar, sin `--encrypt`.

**Predeterminado**: desactivado. De dónde puede venir la contraseña: [Un archivo seguro](secure.md#secure-password).

### `--recipient age1…`, `--sealed` {: #create-sealed }

Un [archivo sellado](sealed.md#backup-sealed) `.tar`, sin contraseña que dar.

**Predeterminado**: desactivado.

---

## 💡 Conviene saber {: #create-good-to-know }

- ✅ Termina con `✅ Backup written: <path>`, el tamaño, el tiempo empleado y `SHA-256: <checksum>`: compara esa suma de comprobación con la del archivo una vez que esté en otro disco. Código de salida `0` cuando la copia está donde la pediste, advertencias incluidas; `1` en caso contrario, y para una [base de datos dañada](#create-damaged) sin `-o`.
- 🟢 El servidor sigue funcionando, y escribiendo: la base de datos se copia con `VACUUM INTO` de SQLite, una instantánea consistente, y luego la copia pasa por la comprobación de integridad y la de claves externas. Una copia que no supera la comprobación de integridad se vuelve a hacer, hasta tres copias.
- 🏷️ El nombre es el momento en que empieza la copia, en UTC: `librefolio-backup-20261015-121500.zip` (`.lfbk` para un archivo seguro). Un nombre que ya existe en una carpeta de `--output` pasa a `…-2.zip`, luego `-3`: una copia nunca reemplaza a un archivo.
- 🚦 Una copia a la vez: si hay otra en curso, el comando se detiene y te pide que lo intentes de nuevo más tarde.
- 🔒 Sin contraseña, la copia no se cifra: se escribe con `0600`, solo para su propietario. Consérvala, junto con cada copia, tan privada como el directorio de datos. El comando te lo recuerda: `🔒 The archive holds every user's data: keep it private.`

??? info "💽 Espacio, y un `-o` que falla"

    - **Espacio**: se comprueba antes de escribir, en la carpeta de trabajo, y de nuevo antes de que una copia conservada se mueva a `backups/`: [El espacio que necesita una copia de seguridad](../backup_restore/space.md#backup-space). Para una copia que se conserva, la [limpieza automática](../backup_restore/kept.md#backup-cleanup) puede liberar espacio primero. Si es insuficiente, o un disco o una cuota se llena durante la copia → `❌ Backup failed (backup_no_space): not enough free space`.
    - Con `-o` en otro disco distinto de la carpeta de trabajo, el espacio allí se comprueba una vez construida la copia y conocido su tamaño. Las carpetas que faltan de `-o` se crean solo al mover, así que una copia fallida no deja una carpeta vacía.
    - **Un `-o` que no puede recibir la copia terminada**: apareció mientras tanto un archivo con ese nombre, carpetas que no se pueden crear, el otro disco lleno, un error de escritura. La copia se queda en `backups/` como un archivo suelto, fuera de la lista de copias conservadas y nunca la elimina la limpieza automática. Código de salida `1`.
    - Un movimiento que falla a mitad no deja ningún archivo parcial.
    - **`backups/` debe ser una carpeta real**, nunca un enlace a un NAS u otro disco: cada copia registra allí su estado, incluso con `-o`. Un enlace, o un archivo, en su lugar → `❌ <data dir>/backups is not a plain folder (a link, or a file): …`.
    - Un archivo seguro termina con `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.`

### 🩺 Una base de datos dañada {: #create-damaged }

Cuando tres copias de tres no superan la comprobación de integridad, algo está dañado en la base de datos:

- **Sin `-o`** la copia no se conserva en `backups/`, así que nunca ocupa el lugar de una sana. El comando imprime `❌ Backup not kept: the database failed its integrity check, three copies out of three`, luego la ruta del archivo en la [carpeta de trabajo](../filesystem.md#work-folder), y termina con código de salida `1`. Mueve el archivo ahora si lo quieres: el siguiente inicio del servidor lo elimina, y también la siguiente copia de seguridad después de una hora.
- **Con `-o`** el archivo va donde lo pediste, con una advertencia y código de salida `0`.

Cómo volver a una base de datos sana: [Una base de datos dañada](../backup_restore/damaged_database.md#damaged-database).

??? note "⚠️ Advertencias y errores — qué significan los mensajes"

    **Advertencias**: la copia de seguridad se escribe de todos modos.

    - `The database failed its integrity check` (con `-o`; sin él, consulta [Una base de datos dañada](#create-damaged)) o `The database has foreign-key violations`: la base de datos está en la copia de seguridad tal cual; `backup inspect` muestra el resultado de la comprobación.
    - `Left out (<n>): links, special files, files or folders that could not be read, or files removed during the backup`, luego las entradas, como máximo 50: no están en la copia de seguridad. Nunca se siguen los enlaces, incluso cuando una carpeta entera como `custom-uploads/` es un enlace a otro disco.
    - `The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`: un [archivo seguro](secure.md#backup-secure) sin la clave.

    **No donde lo pediste**: la copia de seguridad se escribe, código de salida `1`.

    - `⚠️ <reason>: the archive was written to <path> instead`, luego las líneas habituales: `-o` no pudo recibir la copia de seguridad, que está en `backups/` como un archivo suelto, fuera de la lista de copias conservadas. Muévela donde quieras.
    - `❌ The archive could not be moved to --output`: `backups/` tampoco pudo recibirla. Está en la [carpeta de trabajo](../filesystem.md#work-folder): muévela ahora, porque el siguiente inicio del servidor la elimina, y también la siguiente copia de seguridad después de una hora.

    **Errores**: no se escribe ninguna copia de seguridad, código de salida `1`.

    - `❌ No data directory at <path>` o `❌ No database at <path>: nothing to back up`: el comando usa el [directorio de datos](../filesystem.md) con el que está configurado LibreFolio; comprueba `LIBREFOLIO_DATA_DIR`.
    - `❌ <path> already exists: choose another name or folder`, `❌ <path> is not a folder: choose another path` (un archivo ocupa el lugar donde la ruta necesita una carpeta) o `❌ cannot write into <folder>: choose another folder, or run the command as a user who can`: `-o` no puede recibir la copia de seguridad. La copia no ha empezado.
    - `❌ <data dir>/backups is not a plain folder (a link, or a file): …`: vuelve a convertir `backups/` en una carpeta real. `❌ The backup could not run in <data dir>/backups: <reason>`: la carpeta de la copia no se puede crear allí, por ejemplo porque el directorio de datos no es escribible.
    - Una línea `❌` que nombra una carpeta de la carpeta de trabajo: incumple una de las reglas de [`LIBREFOLIO_WORK_DIR`](../configuration/server.md#librefolio-work-dir) (un enlace, un archivo, de otro usuario, legible por otros).
    - `❌ Backup failed (backup_no_space): not enough free space`: no hay espacio suficiente al empezar, o un disco o una cuota se llenó durante la copia, incluso a mitad de un archivo. Libera espacio en el disco de la carpeta de trabajo o, para una copia conservada, en el disco del directorio de datos.
    - `❌ Backup failed: the database is damaged (backup_database_damaged)`: una parte del archivo de la base de datos no se puede leer, así que no se puede hacer ninguna copia. Sigue [Una base de datos dañada](../backup_restore/damaged_database.md#damaged-database).
    - `❌ Backup failed (backup_failed): the cause is in the log above`: cualquier otro error, por ejemplo un error de lectura a mitad de un archivo que se está copiando en la copia.
    - Parte de un archivo no se puede sacar de un zip, así que se detiene toda la copia; un archivo que falla antes de la copia se deja fuera con la advertencia de arriba.

## 🗃️ Dónde se guardan las copias de seguridad {: #backup-kept }

El comando y la aplicación dejan las copias terminadas en `backups/`, una carpeta para cada una: `librefolio-backup-<date>-<time>-<origin>-<id>`, origen `cli` para el comando y `ui` para la aplicación.

`backups/.jobs/` contiene el estado de una copia en curso, de una que falló y de la de un panel de alojamiento hasta que el panel la elimina, como máximo una hora después de su final. Sus archivos están en la [carpeta de trabajo](../filesystem.md#work-folder).

| Qué hacer con ellas | Dónde |
| --- | --- |
| Listarlas, descargarlas y eliminarlas | **Configuración › Administración › Copia de seguridad**, o **Archivos › Copias de seguridad** (solo administradores): [Copias de seguridad conservadas en el servidor](../backup_restore/kept.md#kept-backups) |
| Eliminar las más antiguas por sí solas, nunca la más reciente ni la más reciente sana: tamaño total y antigüedad máxima, ambos opcionales | [Limpieza automática](../backup_restore/kept.md#backup-cleanup). El comando las aplica después de cada copia, como hace la aplicación |
| Comprobar o restaurar una copia de seguridad conservada desde la línea de comandos | `backup inspect` o `backup restore`, con la ruta impresa por `backup create` |

💽 Una copia en el disco de tus datos no es una copia de seguridad real: copia esa copia de seguridad a otro disco o usa `--output`.

??? info "Datos de una versión anterior"

    Una carpeta cuyo origen es `panel` contiene la copia de un panel de alojamiento conservada por una versión anterior: la lista la muestra como **Panel de alojamiento** ([En el disco](../backup_restore/kept.md#on-disk)).
