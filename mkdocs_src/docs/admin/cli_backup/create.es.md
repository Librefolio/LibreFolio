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

| Opción | Efecto |
| --- | --- |
| ninguna | **La copia de seguridad se queda en el servidor**, en una carpeta propia dentro de `backups/`: `backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip` (momento, origen `cli`, código corto). No se copia ni se mueve nada. Aparece en **Configuración › Administración › Copia de seguridad** y en la limpieza automática: [Copias de seguridad conservadas en el servidor](../backup_restore/kept.md#kept-backups) |
| `-o`, `--output PATH` | **La copia de seguridad se copia allí**, no se queda nada en `backups/`. Una carpeta existente: la copia de seguridad con su nombre predeterminado dentro. Cualquier otra ruta, incluso con una `/` final: el archivo de la copia, que no debe existir y nunca se renombra; las carpetas que faltan se crean solo al mover, así que una copia fallida no deja una carpeta vacía. Se comprueba antes de que empiece la copia: el comando debe poder escribir allí |
| `--encrypt` | [Archivo seguro](secure.md#backup-secure) `.lfbk`, contraseña pedida dos veces |
| `--password-file FILE`, `--password-stdin` | Archivo seguro con la contraseña de un archivo o de la entrada estándar, sin `--encrypt` |
| `--recipient age1…`, `--sealed` | [Archivo sellado](sealed.md#backup-sealed) `.tar`, sin contraseña |

Conviene saber:

- ✅ Termina con `✅ Backup written: <path>`, el tamaño y el tiempo empleado, `SHA-256: <checksum>`, las advertencias que haya y el recordatorio `🔒 The archive holds every user's data: keep it private.` (archivo seguro: `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.`). Sale con `0` cuando la copia de seguridad está donde la pediste, advertencias incluidas; `1` en caso contrario.
- 🟢 El servidor sigue funcionando, y escribiendo: la base de datos se copia con `VACUUM INTO` de SQLite, una instantánea consistente, y luego la copia pasa la comprobación de integridad y la de claves externas.
- 🏷️ El nombre viene del momento en que empieza la copia, en UTC: `librefolio-backup-20261015-121500.zip`, `.lfbk` para un archivo seguro. En una carpeta de `--output` que ya contenga ese nombre, por ejemplo tras dos copias en el mismo segundo: `librefolio-backup-20261015-121500-2.zip`, luego `-3`, y así sucesivamente. Una copia de seguridad nunca reemplaza a un archivo existente.
- 🧾 Después de la ruta, el comando imprime `SHA-256: <64 hexadecimal digits>`, la suma de comprobación de la copia de seguridad: compárala con la del archivo una vez que esté en otro disco.
- 💽 **Espacio**: comprobado antes de escribir, en `backups/` del directorio de datos, incluso con `-o`: aproximadamente el doble de la base de datos, más los archivos, más un pequeño margen. Si es insuficiente, o un disco o una cuota se llena durante la copia → `❌ Backup failed (backup_no_space): not enough free space`. Con `-o` en otro disco, el espacio allí se comprueba una vez construida la copia de seguridad y conocido su tamaño.
- 🛟 Si la copia de seguridad terminada no puede ir a `-o` (un archivo con ese nombre apareció mientras tanto, carpetas que no se pueden crear, el otro disco lleno, un error de escritura) → se queda en `backups/` como un archivo suelto: fuera de la lista de copias conservadas, nunca lo elimina la limpieza automática. El comando sale con `1`. Un movimiento que falla a mitad no deja ningún archivo parcial.
- 🚦 Una copia a la vez: si hay otra en curso, el comando se detiene y te pide que lo intentes de nuevo cuando la otra haya terminado.
- 🔒 Sin contraseña, la copia de seguridad no se cifra: se escribe con `0600`, legible y escribible solo por su propietario. Consérvala, junto con cada copia, tan privada como el directorio de datos.
- 🗑️ Las copias en `backups/` se quedan hasta que las elimines desde **Configuración › Administración › Copia de seguridad** o desde la carpeta, o hasta que las elimine la [limpieza automática](../backup_restore/kept.md#backup-cleanup), excepto la más reciente. Archivos sueltos de una versión anterior: [Copias de seguridad conservadas en el servidor](../backup_restore/kept.md#kept-backups). `backups/` está en el disco de datos: copia las copias de seguridad a otro disco, a un NAS o fuera de las instalaciones, o escríbelas allí directamente con `-o`.
- 🔗 Mantén `backups/` como una carpeta real, nunca un enlace a un NAS u otro disco: cada copia de seguridad se construye allí, incluso con `-o`. Un enlace, o un archivo, en su lugar → `❌ <data dir>/backups is not a plain folder (a link, or a file): …`.

??? note "⚠️ Advertencias y errores — qué significan los mensajes"

    **Advertencias**: la copia de seguridad se escribe de todos modos.

    - `The database failed its integrity check` o `The database has foreign-key violations`: la base de datos está en la copia de seguridad tal cual; `backup inspect` muestra el resultado de la comprobación.
    - `Left out (<n>): links, special files, files or folders that could not be read, or files removed during the backup`, luego las entradas, como máximo 50: no están en la copia de seguridad. Nunca se siguen los enlaces, incluso cuando una carpeta entera como `custom-uploads/` es un enlace a otro disco.
    - `The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`: un [archivo seguro](secure.md#backup-secure) sin la clave.

    **No donde lo pediste**: la copia de seguridad se escribe, código de salida `1`.

    - `⚠️ <reason>: the archive was written to <path> instead`, luego las líneas habituales: `-o` no pudo recibir la copia de seguridad, que está en `backups/` como un archivo suelto, fuera de la lista de copias conservadas. Muévela donde quieras.
    - `❌ <reason>: the archive stays in <path>. Move it within the hour: the next backup after that removes it.`: `backups/` tampoco pudo recibirla. Está en la carpeta de trabajo, dentro de `backups/.jobs/`, que la primera copia o el primer inicio de LibreFolio después de esa hora elimina: muévela antes de entonces.

    **Errores**: no se escribe ninguna copia de seguridad, código de salida `1`.

    - `❌ No data directory at <path>` o `❌ No database at <path>: nothing to back up`: el comando usa el [directorio de datos](../filesystem.md) con el que está configurado LibreFolio; comprueba `LIBREFOLIO_DATA_DIR`.
    - `❌ <path> already exists: choose another name or folder`, `❌ <path> is not a folder: choose another path` (un archivo ocupa el lugar donde la ruta necesita una carpeta) o `❌ cannot write into <folder>: choose another folder, or run the command as a user who can`: `-o` no puede recibir la copia de seguridad. La copia no ha empezado.
    - `❌ <data dir>/backups is not a plain folder (a link, or a file): …`: vuelve a convertir `backups/` en una carpeta real. `❌ The backup could not run in <data dir>/backups: <reason>`: la carpeta de trabajo no se puede preparar allí, por ejemplo porque el directorio de datos no es escribible.
    - `❌ Backup failed (backup_no_space): not enough free space`: no hay espacio suficiente al empezar, o un disco o una cuota se llenó durante la copia, incluso a mitad de un archivo. Libera espacio en el disco del directorio de datos.
    - `❌ Backup failed (backup_failed): the cause is in the log above`: cualquier otro error, por ejemplo un archivo que falla mientras se copia en la copia de seguridad (un error de lectura a mitad): parte de un archivo no se puede sacar de un zip, así que se detiene toda la copia. Un archivo que falla antes de la copia se deja fuera con la advertencia de arriba.

## 🗃️ Dónde se guardan las copias de seguridad {: #backup-kept }

El comando, la aplicación y el panel de alojamiento dejan las copias terminadas en `backups/`, una carpeta para cada una: `librefolio-backup-<date>-<time>-<origin>-<id>`, origen `cli` para el comando, `ui` para la aplicación y `panel` para el panel de alojamiento. `backups/.jobs/` solo contiene una copia en curso o una que falló.

| Qué hacer con ellas | Dónde |
| --- | --- |
| Listarlas, descargarlas y eliminarlas | **Configuración › Administración › Copia de seguridad**, o **Archivos › Copias de seguridad** (solo administradores): [Copias de seguridad conservadas en el servidor](../backup_restore/kept.md#kept-backups) |
| Eliminar las más antiguas por sí solas, nunca la más reciente: tamaño total y antigüedad máxima, ambos opcionales | [Limpieza automática](../backup_restore/kept.md#backup-cleanup). El comando las aplica después de cada copia, como hace la aplicación |
| Comprobar o restaurar una copia de seguridad conservada desde la línea de comandos | `backup inspect` o `backup restore`, con la ruta impresa por `backup create` |

💽 Una copia en el disco de tus datos no es una copia de seguridad real: copia esa copia de seguridad a otro disco o usa `--output`.
