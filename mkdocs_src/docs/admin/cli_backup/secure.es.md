# 🔐 Un archivo seguro {: #backup-secure }

**Dónde: terminal del servidor, carpeta de LibreFolio** (Docker, desde cron: `-T` y un secreto, [Hacer copias de seguridad con Docker](docker.md#backup-docker)).

```bash
# The password is asked twice at the terminal
pipenv run ./dev.py backup create --encrypt

# The password read from a file that holds it alone (with Docker, a secret: /run/secrets/…)
pipenv run ./dev.py backup create --password-file ~/.librefolio-backup-password

# The password read from the standard input, such as from a password manager
pass show librefolio/backup | pipenv run ./dev.py backup create --password-stdin
```

Resultado: `librefolio-backup-20261015-121500.lfbk`, el zip que `backup create` escribe sin contraseña, cifrado con la tuya.

```mermaid
flowchart LR
    Z["El zip de<br/>backup create"] --> E["Cifrado con<br/>tu contraseña"]
    E --> L[".lfbk"]
    L -- backup decrypt --> Z2["El zip de nuevo"]
    L -- backup restore --> R["Restaurado tal cual"]
```

La contraseña es el único camino de un `.lfbk` a su zip: una contraseña perdida no se puede recuperar.

Solo esa contraseña lo abre, y LibreFolio no recupera una contraseña perdida: el comando termina como una copia normal, con el recordatorio `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.` Qué protege y qué no: [Copias de seguridad seguras](../backup_restore/secure.md#secure).

---

## 🔑 De dónde viene la contraseña {: #secure-password }

Nunca de la línea de comandos, que la lee cualquier usuario del servidor (`ps`) y el shell la guarda en su historial. No existe `--password`, y las opciones de contraseña no tienen forma abreviada.

### `--encrypt` {: #secure-encrypt }

La contraseña se escribe en el terminal, dos veces.

**Valor predeterminado**: desactivado: sin una de estas tres opciones, `backup create` escribe un zip.

### `--password-file FILE` {: #secure-password-file }

El texto del archivo, sin la marca de orden de bytes al principio ni los saltos de línea al final, como para [Secretos en archivos](../configuration_secrets/secrets.md#secret-files): un archivo con la contraseña sola, como un secreto de Docker.

**Valor predeterminado**: desactivado. Una ruta relativa empieza en la raíz del proyecto.

### `--password-stdin` {: #secure-password-stdin }

Una línea de la entrada estándar, sin su salto de línea, como desde una tubería.

**Valor predeterminado**: desactivado. En el terminal se pide como sin la opción, oculta, dos veces para `create`: escrita allí como una línea se vería.

`--password-file` y `--password-stdin` se excluyen mutuamente, y cualquiera de ellas hace que la copia de seguridad sea segura sin `--encrypt`.

---

## 💡 Conviene saber {: #secure-good-to-know }

- 📄 **Un archivo en el que el comando pueda confiar.** El archivo de `--password-file`, como el de `--instance-key-file` ([La clave de instancia de otra instalación](instance_key.md#backup-restore-instance-key)), debe ser un archivo normal.
    - Un FIFO, una carpeta o un dispositivo se rechazan de inmediato, sin leerlos: `❌ password file: <path> is not a regular file (password_unreadable)`.
    - Como root, por ejemplo con `docker compose exec`, también se rechaza una ruta que pase por un enlace dentro del directorio de datos (el usuario de LibreFolio podría apuntarlo a un archivo que solo root lee): `❌ password file: <path> goes through a link inside the data directory: give the file itself, from outside it (password_unreadable)`.
    - Un enlace en otro lugar se sigue, como ocurre con los secretos de Kubernetes; los secretos de Docker y Compose son archivos normales.
    - Para `--instance-key-file`, las mismas líneas empiezan por `instance key file:` y terminan con `(instance_key_unreadable)`.
- 📏 **Las reglas**: como para la contraseña de una cuenta, al menos 12 caracteres con una letra mayúscula, una minúscula, un dígito y un símbolo (clases contadas en Unicode como para las cuentas), y como máximo 1024. Se comprueban antes de que empiece la copia: una contraseña que incumpla una regla no escribe nada.
- 🗝️ **La clave de instancia**: `secrets/instance.key` está en la copia de seguridad cuando LibreFolio generó la clave y puede usarla; nunca una clave de `LIBREFOLIO_INSTANCE_KEY` o `LIBREFOLIO_INSTANCE_KEY_FILE`.
- ⚠️ Una clave generada que no se puede usar (dañada, fuera de alcance, de más de 4096 bytes, más de lo que una restauración vuelve a leer) se deja fuera con `⚠️ The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore`; la copia de seguridad se escribe de todos modos.
- 💽 **Espacio**: el cifrado (`… encrypting`, después de las fases habituales) escribe el `.lfbk` junto al zip en la [carpeta de trabajo](../filesystem.md#work-folder): allí se necesita de nuevo el tamaño del zip, más 64 MB; de lo contrario, `❌ Backup failed (backup_no_space): not enough free space`.
- 🧹 El zip se elimina una vez cifrado, o si la copia falla. Tras una interrupción abrupta (corte de corriente, `kill -9`), el siguiente inicio de LibreFolio da esa copia por interrumpida y vacía su carpeta de trabajo, incluidos el zip y la copia de la base de datos.

??? note "❌ Errores de contraseña — qué significan los mensajes"

    No se escribe nada, código de salida `1`.

    - `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`: `--encrypt` sin un terminal donde preguntar, por ejemplo en cron. Contraseña vacía escrita en el terminal: `❌ No password was typed (password_required)`; línea vacía por una tubería con `--password-stdin`: `❌ The standard input carried no password (password_required)`.
    - `❌ The two passwords differ (password_mismatch)`.
    - `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: <rules>)`: los códigos de las reglas incumplidas, en este orden: `min_length`, `uppercase`, `lowercase`, `digit`, `special`.
    - `❌ The password is longer than 1024 characters (password_too_long)`.
    - `❌ password file: <path> does not exist (password_unreadable)`, o `cannot be read (…)`, `is empty or blank`, `is not UTF-8 text`, `is larger than 65536 bytes, too large for a secret`, `is not a regular file`, `goes through a link inside the data directory: give the file itself, from outside it` («Un archivo en el que el comando pueda confiar» arriba).

    Ambas opciones de contraseña juntas, o una opción que no existe como `--password`, detienen el comando antes de que empiece, con la línea de uso y el código de salida `2`.

## 🔓 Descifrar un archivo seguro {: #backup-decrypt }

**Dónde: cualquier instalación**, con el servidor en marcha o detenido; no necesita directorio de datos. Docker: [dentro del contenedor](docker.md#backup-docker), con `-o` donde el usuario del servidor pueda escribir.

```bash
# The zip inside a secure archive, to use it by hand
pipenv run ./dev.py backup decrypt /mnt/nas/librefolio/librefolio-backup-20261015-121500.lfbk -o /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
```

Resultado: el zip contenido en el [archivo seguro](#backup-secure), el que `backup create` escribe sin contraseña, con `secrets/instance.key` si el archivo seguro contiene la clave.

- ✅ Termina con `✅ Decrypted: <path> (<size>)` y `🔒 It holds every user's data in clear: keep it private, and remove it once used.`; con la clave de instancia, una última línea: `🔑 It also holds the instance key: with it, every saved provider key can be read.`
- ♻️ `inspect` y `restore` toman ese zip como cualquier otro, y su clave sigue volviendo a cifrar los secretos guardados. Para restaurar un archivo seguro no es necesario: `backup restore` toma el `.lfbk` tal cual.
- 🔒 El zip contiene los datos de todos los usuarios en claro, y solo lo lee su propietario (`0600`): el usuario que ejecutó el comando, o el usuario del servidor cuando el comando cambió a él.
- 👤 Donde hay un directorio de datos y lo ejecutas como root, por ejemplo con `docker compose exec`, lee primero `--password-file` como root (un secreto de Docker de root funciona), luego cambia al propietario del directorio de datos, como hacen los demás comandos.
- 📂 Así el zip pertenece al usuario del servidor, y `-o` debe ser escribible por ese usuario ([Hacer copias de seguridad con Docker](docker.md#backup-docker)). Si no puede cambiar, se detiene antes de leer la copia de seguridad o pedir la contraseña: `❌ cannot switch to the owner of <path> (<uid>:<gid>): <reason>. Run the command as that user.`
- ❌ Sale con `1` cuando:
    - no puede leer el archivo, como uno que solo root lee tras cambiar al usuario del servidor: `❌ Cannot read <path>: <reason> (archive_unreadable)`, antes de la contraseña;
    - el archivo no es una copia de seguridad segura: `❌ <path> is not a secure backup: a plain .zip needs no decrypting (not_an_envelope)`;
    - la contraseña no lo abre (`wrong_password`), está dañado (`envelope_damaged`: no queda nada en `-o`) o es de un LibreFolio más reciente (`envelope_unsupported`);
    - no puede escribir en `-o`: `❌ Cannot write <path>: <reason>`, una vez dada la contraseña; no queda nada allí.

### `-o`, `--output FILE` {: #decrypt-output }

El archivo zip, que aún no debe existir. Uno existente se rechaza antes de la contraseña, `❌ <path> already exists: choose another name`, sin escribir nada.

**Valor predeterminado**: ninguno, la opción es obligatoria. Una ruta relativa empieza en la raíz del proyecto, como con `create`.

### `--password-file FILE`, `--password-stdin` {: #decrypt-password }

La contraseña, desde un archivo o desde la entrada estándar ([De dónde viene la contraseña](#secure-password)).

**Valor predeterminado**: se pide una vez en el terminal.

### `--identity-file FILE` {: #decrypt-identity }

La clave privada de un [archivo sellado](sealed.md#backup-sealed).

**Valor predeterminado**: ninguno.
