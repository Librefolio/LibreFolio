# ♻️ Restaurar una copia de seguridad {: #backup-restore }

**Dónde: donde se ejecuta el servidor** — terminal del servidor, carpeta de LibreFolio; con Docker, [dentro del contenedor](docker.md#backup-docker). La restauración se registra para la ruta del directorio de datos: un servidor que encuentra su directorio de datos bajo otra ruta no la aplica.

1. **Ejecuta el comando.**

    ```bash
    # Check the archive on a copy, then restore it at the next start of the server
    pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
    ```

    Resultado: la misma comprobación en una copia y el mismo informe que [Probar una restauración sobre una copia](dry_run.md#backup-restore-dry-run); si la copia de seguridad se puede restaurar, la pregunta:

    ```text
       Type "restore" to restore this archive at the next start of the server:
    ```

2. **Escribe `restore`**, en minúsculas; los espacios alrededor no cuentan. Cualquier otra cosa, `Restore` o una línea vacía incluidas, termina con `Nothing restored: the copy was removed.` y el código de salida `1`.

    Resultado, código de salida `0`:

    ```text
    ✅ The restore waits for the next start of the server: restart LibreFolio to apply it.
       That start replaces the database and the files, and ends every session: sign in with an administrator of the backup.
       ./dev.py backup pending shows it; ./dev.py backup pending --cancel drops it.
    ```

    Nada ha cambiado todavía: el servidor sigue funcionando con sus datos, y la copia comprobada espera en `.restore/stage/<id>/`, por mucho que tarde.

3. **Reinicia LibreFolio** cuando te venga bien: detén todo el servidor y luego [vuelve a iniciarlo](../cli_tools/server.md#start-the-server); con Docker, `docker compose restart librefolio` ([Hacer copias de seguridad con Docker](docker.md#backup-docker)). Si el servidor está detenido, su siguiente inicio aplica la restauración.

    Resultado: ese inicio aplica la restauración antes de leer ningún dato (más abajo).

---

## ⚙️ Opciones {: #restore-options }

### `--dry-run` {: #restore-dry-run }

Solo la comprobación, y la instancia queda como está: [Probar una restauración en una copia](dry_run.md#backup-restore-dry-run).

**Valor predeterminado**: desactivado, la restauración en sí.

### `--yes`, `-y` {: #restore-yes }

Confirma sin preguntar. Sin un terminal, por ejemplo en un script, es obligatoria: de lo contrario `❌ No terminal to ask on: add --yes to confirm the restore. Nothing restored: the copy was removed.`, código de salida `1`.

**Valor predeterminado**: desactivado: el comando pide escribir `restore`.

### `--password-file FILE`, `--password-stdin` {: #restore-password }

La contraseña de un [archivo seguro](secure.md#secure-password), obligatoria sin un terminal.

**Valor predeterminado**: se pide en el terminal.

### `--instance-key-file FILE` {: #restore-instance-key }

La clave de instancia de otra instalación: [La clave de otra instalación](instance_key.md#backup-restore-instance-key).

**Valor predeterminado**: ninguno.

### `--identity-file FILE` {: #restore-identity }

La clave privada de un [archivo sellado](sealed.md#backup-sealed).

**Valor predeterminado**: ninguno.

---

## 🔄 Qué hace ese inicio {: #restore-next-start }

```mermaid
stateDiagram-v2
    state "Revertida" as RolledBack
    [*] --> Checked: backup restore
    Checked --> [*]: not confirmed, copy removed
    Checked --> Waiting: restore
    Waiting --> [*]: backup pending --cancel
    Waiting --> Swapped: inicio de todo el servidor
    Swapped --> Completed: el primer inicio se completa
    Swapped --> RolledBack: el primer inicio falla
    RolledBack --> [*]: data as before
    Completed --> [*]
```

Hasta que el primer inicio sobre los datos restaurados se completa, los datos de antes esperan en `.restore/previous/`: por eso un inicio fallido siempre puede volver atrás.

1. 🛑 **Solo un inicio de todo el servidor.** Cada proceso del servidor mantiene un bloqueo sobre el directorio de datos desde el principio de su inicio hasta que termina. Un inicio que lo encuentra bloqueado por otro proceso deja la restauración esperando (`server_running`): reinicia todo el servidor, nunca un solo worker.
    - El otro proceso es un worker que uvicorn vuelve a iniciar junto a sus hermanos, con `--workers`, o un segundo servidor en el mismo directorio.
    - Un inicio que encuentra la restauración aplicada por otro servidor que sigue en marcha, o por otro inicio, se detiene en lugar de servir datos cuya restauración no está completada.
2. 🔀 **El intercambio.** `sqlite/`, `custom-uploads/`, `broker_reports/` y `scenario_catalog/` de la instancia intercambian su lugar con los de la copia: renombrados dentro del directorio de datos, instantáneos sea cual sea el tamaño. Las carpetas de la instancia van a `.restore/previous/`.
3. 🔒 **Lo que se queda.** `secrets/`, `logs/`, `scheduler_state.json` y `backups/` no se tocan: la instancia conserva su [clave de instancia](../configuration_secrets/instance_key.md#instance-key), sus registros y sus copias de seguridad.
4. ✅ **El primer inicio debe completarse.** Continúa, sobre los datos restaurados, ya en la revisión de este LibreFolio. Una vez completado, antes de responder a nadie, termina todas las sesiones, revoca los enlaces de un solo uso de la copia de seguridad y elimina los datos anteriores y la copia: la restauración está completada.
5. ↩️ **De lo contrario, todo como antes.** Si ese primer inicio falla (una migración, un archivo dañado), el siguiente inicio devuelve los datos a su estado anterior por sí solo y registra la reversión con el motivo ([Seguir o cancelar una restauración](pending.md#backup-pending)). Con Docker el contenedor se reinicia solo; si nada reinicia el servidor, inícialo tú.

---

## 🔑 Después de la restauración {: #restore-after }

- 🔑 Todos vuelven a iniciar sesión, en cada dispositivo, con una cuenta de la copia de seguridad y la contraseña de entonces. El informe de la comprobación nombra a los administradores de la copia de seguridad.
- 🔗 Ningún enlace enviado antes de la restauración funciona ya (invitaciones, restablecimientos de contraseña, verificaciones de correo), ni siquiera los que aún están en la copia de seguridad: envía nuevos.
- 📧 Una cuenta que la copia de seguridad tenía esperando la verificación de su correo pierde su enlace y deja de esperar: la página de inicio de sesión no le envía otro y responde que la cuenta está desactivada. Esa cuenta nunca inició sesión: no contiene datos.
- 👤 Un administrador la activa en [Usuarios e invitaciones](../users/accounts.md#actions), con la dirección sin verificar, o la elimina ([Eliminar una cuenta](../users/delete.md#delete)), para que su propietario se registre de nuevo y reciba un enlace nuevo.
- 🆘 Si nadie recuerda la contraseña de entonces de un administrador, quien ejecute el servidor crea un enlace de restablecimiento con [`user reset-link`](../users/command_line/reset_link.md#reset-link), o establece una contraseña nueva con `user reset`. Una vez dentro, un administrador envía enlaces de restablecimiento a los demás desde [Usuarios e invitaciones](../users/reset_links.md#reset-links).

---

## 💡 Conviene saber {: #restore-good-to-know }

- 🚦 Una restauración a la vez: mientras una espera o se está aplicando, `backup restore` se detiene antes de la comprobación con `❌ A restore already waits for the next start: ./dev.py backup pending --cancel drops it (restore_already_pending)`, código de salida `1`. `--dry-run` sigue funcionando.
- ❓ También se detiene ahí cuando no puede leer el estado de la restauración, porque no puede saber si hay una esperando: `❌ The state of the restore cannot be read: <reason> (restore_state_unreadable)`, código de salida `1`, sin comprobar nada.
- ❌ Si se rechaza la confirmación, el comando imprime una línea con un código, elimina la copia y sale con `1`: `restore_stage_outdated` (LibreFolio se actualizó entre la comprobación y la confirmación), `restore_stage_expired` (la pregunta esperó más de 24 horas), `restore_already_pending` (otra restauración confirmada mientras tanto). Vuelve a ejecutar el comando; después de `restore_stage_outdated`, comprueba la copia de seguridad de nuevo.
- 🔗 Mantén las cuatro carpetas como carpetas reales del directorio de datos: una que sea un enlace, o esté montada por separado, no se puede intercambiar. El inicio deja los datos como están y registra la reversión con `swap_failed`.
- 💽 El intercambio no necesita espacio propio: la copia de la comprobación se convierte en los datos de la instancia, y los datos anteriores se eliminan una vez completado el primer inicio.
- 🗝️ La restauración conserva la clave de instancia de esta instalación. La comprobación vuelve a cifrar con ella los secretos guardados de una copia de seguridad de otra instalación, cuando conoce su clave:
    - la copia de seguridad la contiene: un [archivo seguro](secure.md#backup-secure), con una clave generada por LibreFolio;
    - se la das con `--instance-key-file` ([La clave de instancia de otra instalación](instance_key.md#backup-restore-instance-key)).
- 🔢 De lo contrario, no se pueden leer aquí: el informe los cuenta, para volver a introducirlos después de la restauración, a menos que pongas antes la clave de esa instalación ([Secretos guardados y la clave de instancia](../configuration_secrets/plugin_settings.md#plugin-secrets)). Consulta «La clave de instancia solo está en un archivo seguro» en [Comprobar una copia de seguridad](inspect.md#check-an-archive).
