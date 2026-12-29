# 🏠 Copias de seguridad: traslado y solución de problemas

Esta página de la guía de copias de seguridad cubre el **traslado** de LibreFolio de una instalación a otra (de un alojamiento a un servidor tuyo, o al revés) y qué hacer **cuando algo va mal** con una copia de seguridad o una restauración.

El resto de la guía empieza en [Copia de seguridad, restauración y traslado de tu instancia](backup_restore/index.md).

---

## 🏠 Lleva tu LibreFolio a casa {: #bring-home }

Un archivo traslada tu LibreFolio de una instalación a otra. Dos formas:

| Forma | Cuándo | Dónde |
| --- | --- | --- |
| <span class="lf-recommended"></span>**Restauración** (recomendada) | La restauración comprueba el archivo sobre una copia antes de que cambie nada; con Docker toma una copia de seguridad segura (`.lfbk`) tal cual | Configuración › Administración › Copia de seguridad, o `backup restore` ([Restaurar en esta instalación](backup_restore/index.md#restore)) |
| **A mano** | La carpeta de datos del destino está vacía, o aún no existe: descomprime el zip allí antes del primer inicio | Terminal del servidor de destino, [más abajo](#by-hand) |

En ambos casos, el destino ejecuta la misma versión de LibreFolio o una más reciente ([Nunca hacia atrás](#never-backwards)).

### ✋ A mano: descomprime antes del primer inicio {: #by-hand }

Conviene saber antes de empezar:

- 🔎 **Nada comprueba el archivo antes.** Un archivo dañado, o de un LibreFolio más reciente, se nota cuando el inicio falla, y algunos daños solo más tarde, cuando una página lee los datos que toca. Una restauración lo comprueba sobre una copia antes de que cambie nada.
- 🧪 Para comprobarlo antes de descomprimirlo, usa una instalación de LibreFolio que **ya esté en marcha**: [`backup inspect <archive>`](cli_backup/inspect.md#check-an-archive) compara cada archivo con el manifiesto y, para un zip, no escribe nada.
- 🧪 [`backup restore <archive> --dry-run`](cli_backup/dry_run.md#backup-restore-dry-run) hace toda la comprobación de una restauración, sobre una copia, en la carpeta de datos de esa instalación: nunca lo apuntes a la carpeta vacía que vas a llenar.
- 📖 Los pasos para cualquier instalación, incluida la del host: [Usar un archivo en otra instalación](cli_backup/other_installation.md#use-an-archive-on-another-installation).

Los pasos, con Docker Compose:

1. **Servidor de origen — Configuración › Administración › Copia de seguridad, o terminal.** Haz una copia de seguridad y llévala al servidor de destino ([Hacer una copia de seguridad](backup_restore/index.md#create)). Si es una copia sin cifrar, lleva también la carpeta `secrets/` de su carpeta de datos: el archivo no la contiene.

    Resultado: el archivo (`.zip` o `.lfbk`) está en el servidor de destino.

2. **Servidor de destino — terminal, carpeta de `docker-compose.yml`.** La carpeta de datos `LibreFolio-data` debe estar vacía, o no existir todavía. Si LibreFolio ya se ha iniciado sobre ella, detenlo (`docker compose down`) y aparta antes `LibreFolio-data`.

    Resultado: ningún otro dato se mezcla con el del archivo.

3. **Solo para una copia de seguridad segura (`.lfbk`) — terminal de una instalación donde esté disponible la línea de comandos de LibreFolio.** Un `.lfbk` no es un zip: conviértelo en su zip con `backup decrypt`.

    ```bash
    # Host installation
    pipenv run ./dev.py backup decrypt librefolio-backup-20261015-121500.lfbk -o librefolio-backup-20261015-121500.zip

    # Docker, in a running LibreFolio container: the paths inside it, and the zip where the container's user can write
    docker compose exec librefolio python dev.py backup decrypt /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.lfbk -o /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.zip
    ```

    Resultado: el zip que se descomprime en el paso 4. Conviene saber:

    - 🔓 La contraseña se pide en el terminal, o se lee con `--password-file` o `--password-stdin`.
    - 🚫 Un `-o` que ya existe se rechaza y no se escribe nada: el comando nunca sustituye un archivo.
    - 🔒 Solo el propietario lee el zip (`0600`): el usuario que ejecutó el comando, o con Docker el usuario del contenedor.
    - 🗑️ El zip contiene los datos de todos los usuarios sin cifrar: bórralo una vez descomprimido.
    - 🔑 Si la copia contiene la clave de instancia, el comando añade `🔑 It also holds the instance key: with it, every saved provider key can be read.`: quien tenga ese zip lee también las claves guardadas de los proveedores de datos.

4. **Servidor de destino — terminal, carpeta de `docker-compose.yml`.** Descomprime el zip en la carpeta de datos.

    ```bash
    # In the folder of docker-compose.yml, before the first start
    unzip librefolio-backup-20261015-121500.zip -d LibreFolio-data
    ```

    Resultado: `LibreFolio-data/` contiene los datos del archivo. El `manifest.json` que queda allí es inofensivo: puedes borrarlo.

5. **Servidor de destino — carpeta `LibreFolio-data/secrets/`.** Antes del primer inicio:

    - 🗝️ **Copia sin cifrar**: vuelve a poner el `secrets/` del servidor de origen en `LibreFolio-data/`, y los secretos guardados siguen siendo legibles. Sin él, LibreFolio crea una nueva clave de instancia la primera vez que la necesita.
    - 🔐 **Copia segura que lleva la clave**: el zip ya contiene `secrets/instance.key`, y las claves guardadas de los proveedores de datos siguen siendo legibles. Haz privados la carpeta y el archivo, o el registro de inicio tendrá una advertencia («Comprobaciones de inicio» en [Variables de entorno](configuration_security/startup_checks.md#startup-checks)):

    ```bash
    chmod 700 LibreFolio-data/secrets
    chmod 600 LibreFolio-data/secrets/instance.key
    ```

    Resultado: la clave de instancia está en su sitio, y nada en el registro de inicio se refiere a ella.

    !!! warning "⛔ La clave de una copia, solo sobre una carpeta de datos vacía"

        Usa la clave de una copia solo así: sobre una carpeta de datos vacía, en una instalación que no establezca ni `LIBREFOLIO_INSTANCE_KEY` ni `LIBREFOLIO_INSTANCE_KEY_FILE`. Una clave establecida allí prevalece sobre `secrets/instance.key`, y las claves guardadas de los proveedores de datos seguirían siendo ilegibles.

        Nunca la pongas en lugar de una clave ya en uso: lo que se guardó con esa clave quedaría ilegible. Para llevar una copia segura a una instalación que tiene su propia clave, restáurala: la restauración vuelve a cifrar las claves guardadas con la clave de esa instalación.

6. **Servidor de destino — terminal, carpeta de `docker-compose.yml`.** Primer inicio, con la misma imagen que el origen o una más reciente.

    ```bash
    docker compose up -d
    ```

    Resultado: el inicio aplica por sí mismo las migraciones pendientes.

### ⛔ Nunca hacia atrás {: #never-backwards }

LibreFolio nunca hace retroceder una base de datos a una versión anterior: usa la versión que creó el archivo, o una más reciente. Un LibreFolio más antiguo rechaza un archivo cuya base de datos contiene una migración que no conoce.

- 🏷️ `backup inspect` muestra qué versión creó el archivo (`Made by LibreFolio <version>`); **Configuración › Acerca de** muestra la versión de una instancia.
- ❌ `backup restore` rechaza un archivo así con `revision_unknown`, antes de que cambie nada.
- 🛑 A mano, un LibreFolio más antiguo no arranca con esos datos: el registro contiene `Failed to apply database migrations`, y Docker sigue reiniciando el contenedor. Deténlo con `docker compose down`.

Actualiza primero el LibreFolio que recibe ([Actualizar LibreFolio](../user/installation.md#updating)) y luego restaura. Con Docker, la imagen `latest` es la versión más reciente.

---

## 🧯 Cuando algo va mal {: #troubleshooting }

### 🔐 Crear una copia de seguridad segura {: #secure-problems }

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)` | `backup create --encrypt` sin un terminal donde preguntar, como en cron | Da la contraseña con `--password-file` o `--password-stdin` ([Desde la línea de comandos](backup_restore/create_cli.md#command-line)) |
| `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: …)`, o en Configuración › Administración › Copia de seguridad *La contraseña no cumple las reglas de la contraseña de una copia.* | Las reglas se listan después de `password_too_weak:`. En Configuración, **Crear copia de seguridad** permanece desactivado hasta que se cumplan todas las reglas | Elige una contraseña más larga que cumpla todas las reglas. No se escribió nada |
| `❌ The two passwords differ (password_mismatch)` | La segunda contraseña escrita en el terminal no es la primera | Ejecuta el comando de nuevo |
| `❌ password file: <path> does not exist (password_unreadable)`, o `cannot be read`, `is empty or blank`, `is not UTF-8 text` | `--password-file` no puede dar la contraseña | Corrige el archivo: solo la contraseña, en UTF-8. Con Docker, la ruta dentro del contenedor, como `/run/secrets/backup_password` |
| `⚠️ The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`, o en Configuración › Administración › Copia de seguridad *La clave de la instancia no se puede usar: la copia se hizo sin ella, así que tras una restauración habrá que volver a introducir las claves de los proveedores de datos.* | `secrets/instance.key` está ahí, pero dañada o fuera de alcance. La copia está completa, sin la clave | Corrige la clave como dice el registro de inicio («Comprobaciones de inicio» en [Variables de entorno](configuration_security/startup_checks.md#startup-checks)) y luego haz una nueva copia segura |
| La misma advertencia, y el registro de inicio no dice nada de la clave | La clave supera los 4096 bytes que una restauración puede volver a leer (la clave que genera LibreFolio tiene 43 caracteres) | La clave es demasiado larga para viajar: guarda una copia de `secrets/` junto con la copia de seguridad, como para una copia sin cifrar |

Si Configuración no pudo leer del servidor las reglas de la contraseña de una copia (`GET /api/v1/backup/instance/options`), su medidor aplica las de la contraseña de una cuenta (8 caracteres); el servidor sigue rechazando menos de 12.

### 🧾 La comprobación rechaza el archivo {: #check-refused }

`backup restore`, con o sin `--dry-run`, termina con un rechazo y su código entre paréntesis, sin cambiar nada. Configuración › Administración › Copia de seguridad rechaza los mismos archivos y da el motivo en la tarjeta, sin el código: *El archivo está dañado.* para `archive_damaged`, por ejemplo.

| Código | Por qué | Qué hacer |
| --- | --- | --- |
| `revision_unknown` | El archivo procede de un LibreFolio más reciente | Actualiza esta instalación ([Nunca hacia atrás](#never-backwards)) y ejecuta el comando de nuevo |
| `manifest_newer_format` | El formato del archivo es más reciente que el que lee este LibreFolio | Actualiza primero LibreFolio |
| `checksum_mismatch`, `archive_damaged`, `missing_entry` | El archivo está dañado, cortado o modificado | `backup inspect` nombra las entradas que difieren. Copia de nuevo el archivo desde donde lo guardas, o usa otro |
| `database_damaged` | La base de datos no supera la comprobación de integridad de SQLite, SQLite no puede leer su esquema, o contiene texto que no es UTF-8 | Copia de nuevo el archivo, o usa otro. Texto que no es UTF-8 significa que otro programa escribió en la base de datos (LibreFolio nunca lo hace), o que el archivo se modificó |
| `database_foreign_objects` | La base de datos contiene un disparador, una vista o una tabla virtual, que LibreFolio nunca crea | El archivo no lo creó LibreFolio, o se modificó después: usa otra copia de seguridad |
| `not_a_backup` | No es un archivo escrito por LibreFolio, como una carpeta de datos comprimida a mano | Vuelve a poner una copia así [a mano](#by-hand), en una carpeta de datos vacía |
| `sealed_backup_needs_key` | Una copia nocturna sellada (`.tar`): su contraseña está dentro, cifrada para una clave que la comprobación no tiene | Restáurala donde esté su clave privada: `backup restore <archive>.tar --identity-file <key file>` ([Copias de seguridad selladas](backup_sealed.md#sealed)), o [ábrela a mano](backup_sealed.md#sealed-by-hand) |
| `sealed_no_identity`, `sealed_identity_invalid`, `sealed_tar_invalid`, `sealed_manifest_invalid`, `sealed_password_invalid` | Una [copia de seguridad sellada](backup_sealed.md#sealed) dada con `--identity-file` que no se abre | Consulta [Crear o abrir una copia de seguridad sellada](#sealed-problems) |
| `no_space` | La copia necesita más espacio libre del que tiene el disco de la carpeta de datos, o una copia segura más del que tiene el disco de la [carpeta de trabajo](filesystem.md#work-folder) para descifrarla | Libera espacio: en el disco de la carpeta de datos, el archivo descomprimido más el doble de su base de datos, más 64 MB; para una copia segura, en el disco de la carpeta de trabajo, el tamaño de su `.lfbk` más 64 MB |
| `archive_unreadable` | El archivo no se puede abrir, casi siempre porque el usuario del servidor no puede leerlo | Con Docker y la imagen oficial, `sudo chown 1000:1000 <archive>` en el host se lo da a ese usuario |
| `restore_already_pending` | Otra restauración espera al próximo inicio | Reinicia LibreFolio para aplicarla, o cancélala con `backup pending --cancel` o **Cancelar la restauración** en Configuración › Administración › Copia de seguridad |
| `wrong_password` | La contraseña no abre la copia segura: no es con la que se creó, o se modificó el principio del archivo. Configuración la pide de nuevo ([su fila](#restore-settings-problems)) | Vuelve a escribirla tal como se eligió, mayúsculas y minúsculas incluidas. Si es correcta, copia de nuevo el archivo desde donde lo guardas |
| `password_required` | Una copia segura y ninguna contraseña: el comando no tenía un terminal donde preguntar, ni `--password-file` ni `--password-stdin` | Ejecuta el comando en un terminal, o da la contraseña con una de las dos opciones |
| `envelope_damaged` | La copia segura está dañada, cortada o modificada después de crearse | Cópiala de nuevo desde donde la guardas, o usa otra: LibreFolio no lee ninguna parte de un `.lfbk` dañado |
| `envelope_unsupported` | La copia segura procede de un LibreFolio más reciente, o pide ajustes que este no acepta | Actualiza primero esta instalación ([Nunca hacia atrás](#never-backwards)) y ejecuta el comando de nuevo |

Tres de estos códigos tienen su propio mensaje en la tarjeta de Configuración › Administración › Copia de seguridad:

| Código | La tarjeta dice |
| --- | --- |
| `database_damaged` | *La base de datos de la copia de seguridad está dañada: no se puede restaurar.* |
| `database_foreign_objects` | *La base de datos de la copia de seguridad contiene disparadores, vistas u otros objetos que LibreFolio nunca crea: no procede de LibreFolio, o ha sido modificada, y no se puede restaurar.* |
| `sealed_backup_needs_key` | *Esta es una copia de seguridad sellada de un panel de alojamiento: su contraseña está cifrada para la clave del proveedor. Extrae backup.lfbk, abre password.age con age y luego restaura backup.lfbk con esa contraseña.* |

Dos mensajes más:

- `❌ No file at <path>`: con Docker, da la ruta dentro del contenedor, `/app/backend/data/prod-docker/…`.
- `❌ The backup has no active administrator: after a restore nobody could manage the instance`, o lo mismo en el informe de Configuración › Administración › Copia de seguridad, cuya confirmación permanece desactivada: en la instalación de la que procede la copia, haz administrador a una cuenta activa y luego haz una nueva copia.

Todos los códigos: [Rechazos: qué significan los códigos](cli_backup/dry_run.md#dry-run-refusals).

Dos avisos dejan seguir la restauración, pero léelos antes de confirmar:

- 🔑 *Tu cuenta no está entre los administradores de esta copia de seguridad: después del reinicio no podrás iniciar sesión con ella.*, en rojo, solo en Configuración › Administración › Copia de seguridad. Tras la restauración inicias sesión con un administrador de la copia, con la contraseña que tenía entonces: asegúrate de conocer una, o usa otra copia.
- ⚖️ `⚠️ Ledger totals differ from the backup's (<n> lines):`, o *Los totales del registro difieren de los de la copia de seguridad en 2 líneas:* en Configuración. El efectivo de un bróker o la cantidad de una posición en la copia actualizada no es lo que registró la copia de seguridad: se perdieron, añadieron o modificaron transacciones entre ambas, por una migración que corrige datos, por ejemplo.

    El aviso nunca bloquea la restauración: decides tú si confirmas. Compara las líneas que siguen con la instancia de la que procede la copia ([cómo leerlas](cli_backup/dry_run.md#dry-run-ledger)).

### 🔏 Crear o abrir una copia de seguridad sellada {: #sealed-problems }

Para crear una, con `backup create --sealed` o `--recipient`: no se escribe nada y el comando termina con `1`.

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS is not set: give the recipients there, or with --recipient age1…` | `--sealed` no encontró la variable: no está en `.env`, o el contenedor no se recreó tras añadirla | Establécela ([Sellar cada copia de seguridad](backup_sealed.md#sealed-recipients)) y luego `docker compose up -d`, o ejecuta el comando desde la carpeta del proyecto con `pipenv run`, que lee `.env` |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS: item 2 is not an age recipient: expected age1… as age-keygen prints it (BACKUP_RECIPIENTS_INVALID)` | La variable contiene algo distinto de una clave `age1…`: una clave privada, una clave SSH, una coma de más | Escribe solo las claves públicas, tal como las imprimen `keygen` o `age-keygen -y`. La pestaña **Seguridad** dice lo mismo (`backup.recipients`) |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS: expected at most 2 recipients, comma-separated (BACKUP_RECIPIENTS_TOO_MANY)` | Más de dos claves | Deja una o dos claves públicas |
| `❌ LIBREFOLIO_BACKUP_RECIPIENTS: item 2 repeats an earlier recipient (BACKUP_RECIPIENTS_DUPLICATE)` | La misma clave dos veces | Deja cada clave una sola vez |
| `❌ A --recipient is not an age recipient: expected age1…, as keygen or age-keygen prints it`, `❌ The same recipient is given twice`, `❌ At most 2 recipients: --recipient twice, while a key is being changed` | Las mismas reglas, para `--recipient` | Da una o dos claves públicas distintas |
| `❌ A sealed backup draws a password of its own: --sealed and --recipient go without --encrypt, --password-file or --password-stdin` | Una copia sellada no tiene contraseña que dar | Quita las opciones de contraseña |
| `❌ --sealed reads the recipients from LIBREFOLIO_BACKUP_RECIPIENTS: give them there or with --recipient, not both` | `--sealed` y `--recipient` juntos | Deja uno de los dos |
| `❌ <path> already exists: a key file is never written over` | `backup keygen` nunca sustituye una clave: la antigua aún puede abrir copias | Elige otro nombre de archivo, o aparta antes el archivo antiguo si estás seguro de que ninguna copia lo necesita |

Para abrir una, con `--identity-file`: el comando no cambia nada y termina con `1`. Lee primero el archivo de la clave y luego el `.tar`.

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| `(sealed_backup_needs_key)` | Un `.tar` dado sin `--identity-file`, en la línea de comandos o en Configuración › Administración › Copia de seguridad | Da el archivo de la clave, o [ábrela a mano](backup_sealed.md#sealed-by-hand) y restaura `backup.lfbk` con su contraseña |
| `❌ --identity-file opens a sealed backup (.tar) only: <path> is not one` | Un `.zip` o un `.lfbk` dado con `--identity-file` | Quita `--identity-file`: esos archivos se abren como siempre |
| `❌ The key file cannot be read (sealed_identity_invalid)`, `Line 3 of the key file is not an age key`, `The key file holds no age key` | No es una clave privada: solo la clave pública, una clave copiada con un carácter de menos, o un archivo que el comando no puede leer | Da el archivo que escribió `keygen` o `age-keygen`, con su línea `AGE-SECRET-KEY-1…`. Los comentarios (`#`) y las líneas en blanco pueden quedarse |
| `❌ None of the keys given opens the password of this backup (sealed_no_identity)` | La copia se selló para otra clave: una más antigua, antes de un [cambio de clave](backup_sealed.md#sealed-rotation) | Compara sus `recipients` (`tar xOf <archive>.tar manifest.json`) con la línea `# public key:` de tus archivos de clave, y da el que coincida |
| `(sealed_tar_invalid)`, como `The archive is cut short` o `The archive does not hold manifest.json, password.age and backup.lfbk, in this order` | No es el `.tar` que escribió LibreFolio: cortado por una copia, reconstruido a mano con `tar cf`, o no es una copia sellada | Copia de nuevo el original desde donde lo guardas, o usa la copia de otra noche |
| `(sealed_manifest_invalid)`, como `The manifest does not describe backup.lfbk: its size or SHA-256 differs` | Se modificó `manifest.json` o `backup.lfbk` | La copia está dañada: usa otra |
| `(sealed_password_invalid)` | La clave abrió `password.age`, pero lo que contiene no es una contraseña escrita por LibreFolio | No es una copia de LibreFolio, o se modificó: usa otra copia |
| `❌ The password does not open this backup (wrong_password)` | La clave abrió la contraseña, pero esa contraseña no abre `backup.lfbk`: los dos archivos proceden de copias distintas, o uno se modificó | Usa otra copia, conservada entera como la escribió LibreFolio |
| `(envelope_damaged)`, durante la comprobación o la restauración | Se modificó un byte de `backup.lfbk` después de hacer la copia: la contraseña era correcta | Usa otra copia: LibreFolio no lee ninguna parte de un `.lfbk` dañado |

### 🔁 La restauración no llega a completarse {: #restart-problems }

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| `backup pending` dice `The state of the restore cannot be read`, `(restore_state_unreadable: io)` | El sistema de archivos rechaza `.restore/restore.json`: permisos | Ejecuta el comando que imprime `backup pending`, que devuelve `.restore/` al usuario que ejecuta LibreFolio, y comprueba de nuevo |
| Lo mismo, con `not_a_file` o `invalid` | Un enlace o una carpeta ocupa el lugar de `.restore/restore.json`, o contiene algo que LibreFolio no escribió. Puede que una restauración se haya detenido a medias | Detén LibreFolio y ejecuta `backup pending --recover previous`: aparta el estado y no mueve ningún dato. Si la restauración había empezado, los datos de antes están en la copia **Antes de una restauración** de la lista: restáurala. Luego inicia LibreFolio ([Un estado de restauración ilegible](cli_backup/pending.md#backup-pending-unreadable)) |
| LibreFolio no arranca después de una actualización, estado de salida `78` | La actualización llegó mientras se estaba aplicando una restauración | Inicia una vez la versión que usabas antes y luego actualiza de nuevo ([Estado de salida](configuration_security/shutdown.md#exit-78)) |
| `backup pending` termina con `(server_running)` | En el último inicio, otro proceso servidor servía la carpeta de datos: un worker reiniciado por sí solo, o un segundo servidor | Reinicia todo el servidor, nunca un solo worker, y ejecuta un solo servidor por carpeta de datos |
| `backup pending` termina con `(other_data_directory)` | El servidor encontró su carpeta de datos bajo una ruta distinta de aquella para la que se confirmó la restauración, como una copia de la carpeta de datos | `backup pending --cancel`, o **Cancelar la restauración** en Configuración › Administración › Copia de seguridad, y luego restaura de nuevo el archivo: con `backup restore`, donde se ejecuta el servidor |
| `backup pending` termina con `(backup_running)` | Había una copia de seguridad en curso en el último inicio | Nada: el próximo inicio aplica la restauración |
| La restauración espera, `"waiting":"no_space"` en `backup pending --json` | El disco de los datos no tenía espacio para la copia de seguridad previa en el último inicio | `backup pending` dice cuánto liberar, o qué copias conservadas permitir eliminar: [Sin espacio para la copia de seguridad previa](cli_backup/pending.md#pending-no-space). También lo dice la [tarjeta de restauración](backup_restore/restore_app.md#restore-waiting-room) |
| `backup pending` dice que la restauración se deshizo, `(first_start_failed)` | El primer inicio con los datos restaurados no se completó | Los datos están como antes. El registro de ese inicio contiene la causa: corrígela y restaura de nuevo el archivo |
| … deshecha, `(swap_interrupted)` | El inicio que aplicó la restauración se interrumpió, y el siguiente volvió a poner los datos desde la copia de seguridad previa | Restaura de nuevo el archivo |
| … deshecha, `(swap_failed)` | No se pudo hacer la copia de seguridad previa, o una carpeta no se pudo colocar en su sitio: el registro de ese inicio dice cuál | Haz de `sqlite/`, `custom-uploads/`, `broker_reports/` y `scenario_catalog/` carpetas reales de la carpeta de datos, ni enlaces ni montajes separados, que contengan solo archivos de LibreFolio, y restaura de nuevo el archivo. Si la base de datos no se puede copiar: [Una base de datos dañada](backup_restore/damaged_database.md#damaged-aside) |
| … deshecha, `(stage_missing)` | La copia comprobada había desaparecido o se había modificado: un contenedor recreado, o un reinicio que vació la [carpeta de trabajo](filesystem.md#work-folder) | Restaura de nuevo el archivo, y reinicia sin recrear el contenedor |
| … deshecha, `(stage_expired)` | Ningún inicio la aplicó en las 24 horas siguientes a su confirmación: no se reinició LibreFolio, o cada inicio la dejó esperando. Los datos no se han tocado | Restaura de nuevo el archivo |
| `backup pending` dice que la restauración se canceló sola, `(allowed_backups_not_enough)` | Las copias de seguridad que permitiste eliminar no bastaban para la copia de seguridad previa, o una no se pudo eliminar. Los datos no se han tocado | Elimina las copias que lista el comando, o libera el espacio que indica, y restaura de nuevo el archivo ([Cuando la copia de seguridad previa no tiene espacio](backup_restore/next_start.md#safety-room)) |
| Un inicio se detiene, y su registro dice que otro servidor aplicó la restauración o sirve la carpeta de datos | Dos servidores LibreFolio usan la misma carpeta de datos | Detén el otro y vuelve a iniciar LibreFolio: `backup pending` dirá si la restauración se conservó |
| LibreFolio no arranca, y su registro contiene `The data could not be put back from the safety backup` | También falló la devolución de los datos anteriores, por un error de disco o de permisos, por ejemplo, o una copia de seguridad previa cambió en el disco | Corrige la causa que da el registro: cada inicio lo vuelve a intentar |
| `Failed to apply database migrations` tras descomprimir a mano | Un archivo de un LibreFolio más reciente, o una migración que falla: el registro contiene el error | Para un archivo más reciente, `docker compose down` y usa la versión que lo creó o una más reciente ([Nunca hacia atrás](#never-backwards)) |

En una instancia gestionada, una restauración que se deshizo puede dejar la instancia cerrada, si el titular no tiene cuenta en los datos actuales. [`backup pending`](cli_backup/pending.md#backup-pending) dice qué hacer.

Mientras el estado de la restauración no se pueda leer, no se elimina ninguna copia comprobada.

### 🖱️ Qué dice Configuración › Administración › Copia de seguridad {: #restore-settings-problems }

La ventana del reinicio da con palabras el motivo que `backup pending` da como código: la [tabla de las palabras](#settings-after-restart) dice cuál, y la fila de ese código en [La restauración no llega a completarse](#restart-problems) dice qué hacer.

En la tarjeta, **Reintentar** vuelve a leer el estado de la restauración; para enviar de nuevo un archivo, elígelo de nuevo. Los mensajes llegan en tres momentos: después de **Restaurar y reiniciar**, mientras [se envía un archivo](#settings-sending), y mientras [se confirma, cancela o reinicia](#settings-confirm).

Muchos mensajes terminan con *el registro del servidor tiene la causa*. La línea del registro da el error y el motivo del sistema, casi siempre el propietario o los permisos de `.restore/`, un disco de solo lectura o un error de disco: devuelve `.restore/` al usuario que ejecuta LibreFolio, o corrige lo que nombra la línea.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-rolled-back" alt="La ventana que cubre la página tras una restauración deshecha, con el motivo y el botón Volver a la copia de seguridad"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔄 Configuración: después de Restaurar y reiniciar {: #settings-after-restart }

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| La página de inicio de sesión, sin ningún mensaje | La restauración funcionó y cerró todas las sesiones (pero mira la fila siguiente) | Inicia sesión con un administrador de la copia, con la contraseña que tenía la cuenta entonces. Si nadie la recuerda: [Después de una restauración](#after-restore) |
| La página de inicio de sesión, pero una vez dentro los datos están como antes | LibreFolio se ejecuta sin `JWT_SECRET` ([Mantener a los usuarios con la sesión iniciada tras un reinicio](index.md#session-persistence)): cada inicio cierra la sesión de todos, aunque la restauración no se haya completado. La página no pudo leer el resultado | Las cuentas y contraseñas de antes siguen permitiendo iniciar sesión. Abre **Configuración › Administración › Copia de seguridad**: la tarjeta da el motivo; mira su fila más abajo |
| *LibreFolio aún no ha vuelto. Si nada lo reinicia por sí solo, inícialo tú: la restauración se aplica en ese inicio.* | Sin respuesta durante un minuto: un servidor iniciado directamente con uvicorn se detuvo, o el primer inicio falló, y nada volvió a iniciar LibreFolio ([Quién vuelve a iniciar LibreFolio](backup_restore/next_start.md#supervisors)); o su inicio es lento, como con una copia de seguridad previa grande | Si está detenido, inícialo: `docker compose up -d`, o [inicia el servidor](cli_tools/server.md#start-the-server) en una instalación en el host. La página continúa sola cuando LibreFolio responde |
| *LibreFolio no se ha detenido. Si no se reinicia por sí solo, reinícialo tú: la restauración se aplica en ese inicio.*, con **Volver a la copia de seguridad** | Un minuto después, la petición no ha detenido el servidor: la restauración sigue esperando al próximo inicio, y `backup pending` la muestra en espera | Reinicia LibreFolio: `docker compose restart librefolio`, o detén todo el servidor e [inícialo](cli_tools/server.md#start-the-server); la página continúa sola. O **Volver a la copia de seguridad**, que muestra la restauración en espera |
| **La restauración no se completó**, con *Los datos están como antes: …*, o *… repuestos desde la copia de seguridad hecha antes de la restauración* | La restauración se deshizo: `first_start_failed`, `swap_interrupted`, `swap_failed`, `stage_missing`, `stage_expired` o `allowed_backups_not_enough`, con palabras | Lo que dice la fila de ese código. **Volver a la copia de seguridad** muestra cuándo se deshizo la última restauración y por qué |
| **La restauración sigue en espera**, con *LibreFolio se reinició, pero la restauración no se aplicó.* y el motivo | Un inicio dejó la restauración en espera: `backup_running`, `other_data_directory`, `server_running` o `no_space`, con palabras | Lo que dice la fila de ese código. **Volver a la copia de seguridad** muestra la restauración en espera |

La página no pudo leer el resultado cuando se recargó, tras más de una hora de espera, o cuando LibreFolio se reinició desde la línea de comandos en lugar de desde la página. La tarjeta dice entonces *La última restauración se deshizo el …*, o muestra la restauración en espera, con el motivo.

Una restauración en espera muestra **Reiniciar ahora y restaurar** y **Cancelar la restauración** en la tarjeta. Las palabras de cada código:

| Código | En la ventana |
| --- | --- |
| `first_start_failed` | *el primer inicio posterior no se completó* |
| `swap_interrupted` | *el inicio que la aplicaba se interrumpió* |
| `swap_failed` | *no se pudo hacer la copia de seguridad previa, o sus carpetas no se pudieron colocar en su sitio* |
| `stage_missing` | *su copia comprobada ya no estaba* |
| `stage_expired` | *caducó 24 horas después de su confirmación, antes de que un inicio la aplicara, y los datos no se han tocado* |
| `allowed_backups_not_enough` | *las copias que aprobaste no bastaban para hacer sitio a la copia de seguridad previa…* |
| `allowed_backups_not_enough`, cuando una copia no se pudo eliminar | *una de las copias que aprobaste no se pudo eliminar, así que no había sitio para la copia de seguridad previa…* |
| `backup_running` | *En el último inicio había una copia de seguridad en curso…* |
| `other_data_directory` | *Se confirmó para otra carpeta de datos…* |
| `server_running` | *En el último inicio otro proceso de LibreFolio estaba sirviendo los datos…* |
| `no_space` | Qué necesita ahora la restauración, como [en la tarjeta](backup_restore/restore_app.md#restore-waiting-room): espacio que liberar, un reinicio o tu permiso |

### 📤 Configuración: envío de un archivo {: #settings-sending }

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| *El archivo es más grande de lo que acepta este LibreFolio (500 MB).* | `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` limita los archivos subidos para una restauración (`backup_too_large`) | Auméntala, o ponla a `0`, y reinicia ([Límites de tamaño de una restauración](backup_restore/restore_limits.md#restore-upload-limit)). O restaura desde la línea de comandos, que no tiene límite de subida |
| *Descomprimido, el archivo es más grande de lo que este LibreFolio acepta para una restauración.* | Los tamaños que declara el manifiesto, sumados, superan `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` (`unpacked_too_large`). No se descomprimió nada | Auméntala, ponla a `0` o quítala, y reinicia ([la misma página](backup_restore/restore_limits.md#restore-upload-limit)). O restaura desde la línea de comandos con `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` delante de `backup restore` |
| *LibreFolio no puede leer ahora su límite de restauración: inténtalo más tarde.* | `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` no es un número entero de megabytes (`backup_restore_unavailable`): no se inicia ninguna comprobación, y el archivo se queda en el servidor. El registro contiene un error desde el inicio | Escribe un número entero, `0` para ningún límite, o quita la variable, y reinicia; la pestaña **Seguridad** de Configuración › Administración la nombra (`backup.restore_limit`). Luego elige de nuevo el archivo |
| *Un proxy delante de LibreFolio rechazó un archivo tan grande: pide a quien lo gestiona que acepte subidas más grandes, o restaura desde la línea de comandos.* | El proxy respondió *demasiado grande* (HTTP 413). Nginx solo acepta 1 MB por defecto | Deja que el proxy acepte archivos tan grandes como los tuyos, con `client_max_body_size` en Nginx ([Límites de tamaño de una restauración](backup_restore/restore_limits.md#restore-upload-limit)), o restaura desde la línea de comandos |
| *El servidor no responde: comprueba la conexión e inténtalo de nuevo.* o *El servidor respondió con un error: el registro del servidor tiene la causa.*, y el registro de LibreFolio no dice nada | Un proxy delante de LibreFolio cortó la conexión o respondió de otra forma | Como la fila anterior |
| *No hay espacio libre suficiente en el servidor para este archivo.*, durante el envío | El disco de la [carpeta de trabajo](filesystem.md#work-folder), donde se recibe el archivo, o una cuota, está lleno (`backup_no_space`). No se conserva nada del archivo; un sistema de archivos en red o una cuota puede avisarlo solo al final del archivo | Libera espacio en ese disco, o apunta `LIBREFOLIO_WORK_DIR` a uno mayor, y elige de nuevo el archivo |
| *No hay espacio libre suficiente en el servidor para comprobar el archivo.* | El disco o una cuota está lleno cuando empieza la comprobación (el archivo se queda en el servidor), o mientras la comprobación hace su copia (`no_space`) | Libera tanto espacio como dice la fila `no_space` de [La comprobación rechaza el archivo](#check-refused) y elige de nuevo el archivo |
| *La copia no se pudo escribir: el registro del servidor tiene la causa.* | La comprobación no empezó, o no escribió su copia, por un motivo distinto del espacio (`stage_failed`), como los permisos de una carpeta de `.restore/`. Registro: `A check of a backup archive could not start` | Corrige la causa que da el registro y elige de nuevo el archivo |
| La tarjeta rechaza el archivo, por ejemplo *Este archivo no es una copia de seguridad de LibreFolio.*, *El archivo está dañado.* o *La copia segura está dañada o fue modificada: no se puede abrir.* | La comprobación lo rechazó, como hace `backup restore` | Mira su código en [La comprobación rechaza el archivo](#check-refused) |
| La tarjeta pide de nuevo la contraseña de una copia segura: *Contraseña incorrecta, o el archivo fue modificado: vuelve a escribir la contraseña.* | La contraseña no abre la copia (`wrong_password`) | Vuelve a escribirla: el archivo se queda en el servidor y no se envía de nuevo. Si la contraseña es correcta, el archivo fue modificado: **Cancelar** y elige una buena copia con **Elegir un archivo…** |

No hay límite de subida ni de tamaño descomprimido a menos que alguien haya establecido uno.

### ✅ Configuración: confirmar, cancelar, reiniciar {: #settings-confirm }

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| *No hay espacio libre suficiente en el servidor para este archivo.*, tras **Restaurar y reiniciar** | El disco o una cuota está lleno (`backup_no_space`): no se confirma nada y la copia comprobada se queda. Registro: `A restore could not be confirmed: not enough free space` | Libera espacio y pulsa **Reintentar**: vuelve el informe, y **Restaurar y reiniciar** confirma de nuevo |
| *La lista de copias cambió mientras la leías, así que no se confirmó nada.…*, tras **Restaurar y reiniciar** | Una de las copias de seguridad que permitiste eliminar ya no está o ya no se puede eliminar, o el disco se llenó mientras tanto y ya no bastan (`backups_not_removable`) | **Reintentar**: vuelve el informe con la lista actual |
| *La lista de copias cambió mientras la leías, así que LibreFolio no se ha reiniciado.…*, tras **Reiniciar ahora y restaurar** | Como arriba, para una restauración en espera (`backups_not_removable`): sigue esperando | Vuelve a leer la lista, marca la casilla y reinicia |
| *La restauración no se pudo confirmar: el registro del servidor tiene la causa. No ha cambiado nada.*, tras **Restaurar y reiniciar** | La confirmación no se escribió, por un motivo distinto del espacio (`restore_confirm_failed`). Registro: `A restore could not be confirmed`. La copia comprobada se queda | Corrige la causa y pulsa **Reintentar** y **Restaurar y reiniciar** |
| *La restauración no se pudo cancelar: el registro del servidor tiene la causa. Sigue esperando el próximo inicio.*, tras **Cancelar la restauración** | Su estado en `.restore/` no se pudo bloquear o eliminar (`restore_cancel_failed`). Registro: `A pending restore could not be cancelled` | Corrige la causa y pulsa **Cancelar la restauración** de nuevo, en la misma tarjeta, que sigue mostrando la restauración en espera: hasta entonces, el próximo inicio aplica la restauración |
| La restauración está cancelada, pero el registro tiene la advertencia `The copy of a cancelled restore could not be removed: it goes when its check expires` | La copia no se pudo eliminar. No es un fallo: la restauración está cancelada | Nada: el primer inicio, cuando su comprobación tenga 24 horas, la elimina |
| *LibreFolio no se pudo reiniciar: el registro del servidor tiene la causa. La restauración sigue esperando el próximo inicio.*, tras **Restaurar y reiniciar** o **Reiniciar ahora y restaurar** | No se escribió el ticket con el que la página lee el resultado (`restore_restart_failed`): un disco lleno, o el propietario o los permisos de `.restore/`. LibreFolio no se detuvo. Registro: `The ticket of the restore's outcome could not be written: no restart`. La restauración está confirmada | Corrige la causa y pulsa **Reiniciar ahora y restaurar**, o `docker compose restart librefolio`: su inicio aplica la restauración |
| *No se puede leer el estado de la restauración: el registro del servidor tiene la causa. Puede que una restauración siga esperando el próximo inicio.* | El estado en `.restore/` no se puede leer (`restore_state_unreadable`): propietario o permisos, como archivos escritos por `root`, o un error de disco | Devuelve `.restore/` y sus archivos al usuario que ejecuta LibreFolio, legibles por él, y pulsa **Reintentar** |

??? info "Un estado de restauración ilegible"

    No se sabe si hay una restauración en espera: confirmar otra restauración se rechaza, y un inicio que no lee el estado lo deja como está y no aplica nada. `backup pending` dice lo mismo, con el motivo del sistema.

    Con Docker, cada inicio del contenedor devuelve la carpeta de datos al usuario que ejecuta LibreFolio antes de leer el estado, así que una restauración en espera se aplica en ese inicio. Los permisos cambiados con `chmod` se quedan como están.

Al hacer una copia de seguridad, en la tarjeta **Hacer una copia de seguridad de la instancia**:

| Qué ves | Por qué | Qué hacer |
| --- | --- | --- |
| *No hay suficiente espacio libre en el servidor para la copia de seguridad.*, en la tarjeta **Hacer una copia de seguridad de la instancia** | El disco o una cuota está lleno (`backup_no_space`) al empezar la copia o mientras se ejecuta: se construye en la [carpeta de trabajo](filesystem.md#work-folder) y luego se mueve a `backups/` | Libera espacio en el disco que lo necesita y pulsa **Reintentar**. Cuánto espacio necesita una copia, y dónde: [El espacio que necesita una copia](backup_restore/space.md#backup-space) |
| *La copia ha fallado: la base de datos está dañada…*, en la tarjeta **Hacer una copia de seguridad de la instancia** | Una parte del archivo de la base de datos no se puede leer (`backup_database_damaged`): no se puede hacer ninguna copia | Antes de nada, sigue [Una base de datos dañada](backup_restore/damaged_database.md#damaged-database) |

### 🔑 Después de una restauración {: #after-restore }

| Qué ocurre | Qué hacer |
| --- | --- |
| Nadie recuerda la contraseña que tenía un administrador en la copia | Quien gestiona el servidor establece una nueva con `user reset`, o crea un enlace de restablecimiento con `user reset-link` ([Restablecer una contraseña o bloquear una cuenta](users/command_line/reset_lock.md#reset-a-password-or-lock-an-account)) |
| La página de inicio de sesión responde que una cuenta está desactivada: esperaba la verificación de su correo electrónico | Un administrador pulsa **Reactivar** en su fila ([Qué hace cada acción](users/accounts.md#actions)), o la elimina para que su propietario se registre de nuevo ([Eliminar una cuenta](users/delete.md#delete)) |
| Un enlace enviado antes de la restauración ya no funciona | Envía una nueva invitación o un nuevo enlace de restablecimiento de contraseña ([Usuarios e invitaciones](users/index.md)) |
| Un ajuste secreto de un plugin figura como establecido pero ilegible, como anunciaba el informe de la comprobación (*… no se puede leer con la clave de esta instancia: vuelve a introducirlos tras la restauración.*) | Si aún tienes la clave antigua, vuelve a ponerla en su sitio antes de que nadie introduzca un secreto de nuevo. Si no, cada usuario vuelve a introducir el ajuste en **Configuración › Plugins** ([Qué hay que tener en cuenta](backup_restore/index.md#what-follows)) |
| Tras un traslado, no se envía ningún correo | Establece las variables de correo en esta instalación y reinicia ([Correo electrónico](email/index.md)) |

Un ajuste secreto es ilegible cuando la copia no tenía una clave capaz de leerlo: una copia sin cifrar, o una segura cuya instancia tenía una clave establecida en su entorno, o no pudo usar la suya.

Si el registro de inicio dice que la clave de esta instalación no se puede usar, corrige eso primero («Comprobaciones de inicio» en [Variables de entorno](configuration_security/startup_checks.md#startup-checks)).

---

## 🔗 Relacionado

- 📄 **[Copia de seguridad, restauración y traslado de tu instancia](backup_restore/index.md)** — Qué contiene una copia de seguridad, Hacer una copia de seguridad, Copias de seguridad seguras, …
- 📄 **[Copias de seguridad: copias selladas](backup_sealed.md)** — Copias de seguridad selladas: una clave en lugar de una contraseña
