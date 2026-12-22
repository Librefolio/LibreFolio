# 🔏 Un archivo sellado {: #backup-sealed }

Un archivo sellado es un `.tar` cuya contraseña genera LibreFolio y se cifra para una o dos claves públicas de age: solo la clave privada correspondiente lo abre, el servidor que lo hizo no puede.

Está pensado para copias de seguridad que se ejecutan solas, por ejemplo cada noche desde cron. Qué contiene, cómo guardar y cambiar la clave: [Copias de seguridad selladas](../backup_sealed.md#sealed).

1. **En un equipo tuyo, no en el servidor**: la clave privada no debe quedarse en el servidor.

    ```bash
    # A key pair: the private key into a file of its own (0600, never over a file), the public key printed
    pipenv run ./dev.py backup keygen --identity-file ~/librefolio-backup-key.txt
    ```

    Resultado: la clave privada en el formato de `age-keygen` (`# created:`, `# public key: age1…`, luego `AGE-SECRET-KEY-1…`), legible solo por su propietario, nunca sobre un archivo existente (`❌ <path> already exists: a key file is never written over`); luego `🔑 Public key, for --recipient or LIBREFOLIO_BACKUP_RECIPIENTS:` y la línea `age1…`.

2. **Terminal del servidor, carpeta de LibreFolio** (Docker: `docker compose exec -T librefolio python dev.py backup create --sealed`).

    ```bash
    # A sealed archive for that public key (twice --recipient while a key is being changed)
    pipenv run ./dev.py backup create --recipient age1…

    # The same, for the keys of LIBREFOLIO_BACKUP_RECIPIENTS
    pipenv run ./dev.py backup create --sealed
    ```

    Resultado: `librefolio-backup-20261015-121500.tar`, con las reglas habituales de `-o` y de nombres; tras las fases de un archivo seguro, `… sealing`, luego `🔏 Sealed for 1 key: only the matching private key opens its password, and this server cannot.`

3. **Donde está la clave privada**: compruébalo, restáuralo o descífralo con `--identity-file`.

    ```bash
    # Check, restore or decrypt it where the private key is
    pipenv run ./dev.py backup inspect librefolio-backup-<date>-<time>.tar --identity-file ~/librefolio-backup-key.txt
    pipenv run ./dev.py backup restore librefolio-backup-<date>-<time>.tar --identity-file ~/librefolio-backup-key.txt --dry-run
    pipenv run ./dev.py backup decrypt librefolio-backup-<date>-<time>.tar --identity-file ~/librefolio-backup-key.txt -o backup.zip
    ```

    Resultado: `🔏 Sealed backup <path>: its password opened with <key file>`, luego el comando continúa como para un archivo seguro con su contraseña.

---

## ⚙️ Opciones {: #sealed-options }

### `--recipient age1…` {: #sealed-recipient }

Sella para esa clave; dos veces para dos claves, mientras se cambia una clave.

**Valor predeterminado**: ninguno.

### `--sealed` {: #sealed-sealed }

Sella para las claves de [`LIBREFOLIO_BACKUP_RECIPIENTS`](../configuration/backup_space.md#librefolio-backup-recipients); sin `--recipient`.

**Valor predeterminado**: desactivado.

### `--identity-file FILE` {: #sealed-identity }

Abre un `.tar` para `inspect`, `restore` y `decrypt`: un archivo de clave tal como lo escribe `age-keygen`, leído antes de cualquier cambio de usuario, como `--password-file`: un secreto de Docker funciona.

**Valor predeterminado**: ninguno: un `.tar` sin él se detiene con `sealed_backup_needs_key`.

---

## 💡 Conviene saber {: #sealed-good-to-know }

- 🔑 **No hay contraseña que dar**: `--sealed` y `--recipient` van sin `--encrypt`, `--password-file` y `--password-stdin`; de lo contrario, el comando se detiene antes de escribir nada. No necesita terminal: se ejecuta desde cron tal cual.
- 🗝️ **Nunca la clave de instancia**, ni siquiera una generada por LibreFolio: a diferencia de un [archivo seguro](secure.md#backup-secure), un archivo sellado deja fuera `secrets/instance.key`.
- 💽 **Espacio**: el sellado escribe el `.tar` junto al `.lfbk`, así que la [carpeta de trabajo](../filesystem.md#work-folder) necesita de nuevo el tamaño del `.lfbk`, más 64 MB; de lo contrario, `backup_no_space`.
- 🔓 **Cómo se abre**: el comando comprueba el `.tar` y su manifiesto, abre la contraseña con la clave, la comprueba contra `backup.lfbk` y luego copia `backup.lfbk` en una carpeta privada de la carpeta temporal del sistema, que se elimina al final.
- ❌ Un `.tar` sin `--identity-file` se detiene con `sealed_backup_needs_key`; `--identity-file` con cualquier otro archivo, con `❌ --identity-file opens a sealed backup (.tar) only: <path> is not one`.
- 🧾 **Los rechazos**, al final del mensaje. Cada mensaje, con qué hacer: [Crear o abrir una copia de seguridad sellada](../backup_moving.md#sealed-problems).

    | Código | Por qué |
    | --- | --- |
    | `sealed_identity_invalid` | El archivo no contiene ninguna clave de age, o no se puede leer |
    | `sealed_no_identity` | Ninguna clave del archivo abre la contraseña |
    | `sealed_tar_invalid` | No contiene los tres archivos de un archivo sellado, en orden, como archivos ustar simples |
    | `sealed_manifest_invalid` | Su `manifest.json` no lo describe |
    | `sealed_password_invalid` | Lo que abrió la clave no es una contraseña escrita por LibreFolio |
    | `wrong_password` | Como en un archivo seguro: la contraseña no abre `backup.lfbk` |
    | `envelope_damaged` | Como en un archivo seguro: `backup.lfbk` está dañado |
