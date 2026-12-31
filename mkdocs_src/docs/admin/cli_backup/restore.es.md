# ♻️ Restaurar una copia de seguridad {: #backup-restore }

**Dónde: donde se ejecuta el servidor** — terminal del servidor, carpeta de LibreFolio; con Docker, [dentro del contenedor](docker.md#backup-docker). La restauración se registra para la ruta del directorio de datos: un servidor que encuentra su directorio de datos bajo otra ruta no la aplica.

1. **Ejecuta el comando.**

    ```bash
    # Comprueba la copia de seguridad en una copia y luego reinicia LibreFolio para restaurarla
    pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
    ```

    Resultado: la misma comprobación en una copia y el mismo informe que [Probar una restauración sobre una copia](dry_run.md#backup-restore-dry-run); si la copia de seguridad se puede restaurar, la pregunta:

    ```text
       Type "restore" to restore this archive now (LibreFolio, if it runs, restarts for everybody):
    ```

2. **Escribe `restore`**, en minúsculas; los espacios alrededor no cuentan. Cualquier otra cosa, `Restore` o una línea vacía incluidas, termina con `Nothing restored: the copy was removed.` y el código de salida `1`. Cuando pueden eliminarse copias de seguridad conservadas en el servidor, el comando pide antes [la palabra `delete`](#restore-allow).

    Resultado: LibreFolio se reinicia y aplica la restauración, y el comando espera el desenlace, cinco minutos como máximo.

    ```text
    ✅ The restore is confirmed: LibreFolio restarts now to apply it, and every session ends.
       … waiting for the server to stop
       … the server is starting again
    ✅ The restore was applied
       Sign in with an administrator of the backup.
    ```

3. **Inicia sesión** con un administrador de la copia de seguridad.

!!! warning "Todos se quedan parados mientras dura el reinicio"

    Desde la confirmación hasta el final de la restauración nadie puede usar LibreFolio, y lo que se introdujo después de la copia de seguridad se reemplaza. Elige el momento antes de escribir `restore`, o antes de programar un script con `--yes`.

---

## 🏁 Cómo termina {: #restore-outcomes }

El último mensaje dice cómo terminó la restauración, y el código de salida se lo dice a un script:

| El comando dice | Código de salida | Qué hacer |
| --- | --- | --- |
| `✅ The restore was applied` | `0` | Inicia sesión con un administrador de la copia de seguridad |
| `⚠️ The restore was rolled back …`, con el motivo | `1` | Los datos están como antes: [los motivos](pending.md#backup-pending) |
| `⚠️ The restore cancelled itself …`, `(allowed_backups_not_enough)` | `1` | Las copias de seguridad que permitiste eliminar no bastaban, o una no se pudo eliminar: haz lo que dice el comando y restaura de nuevo |
| `❌ The start that applied the restore did not complete, and nothing started LibreFolio again` | `1` | Inicia LibreFolio: ese inicio devuelve los datos de antes |
| `⚠️ The restore was cancelled meanwhile` | `1` | Nada: un administrador la canceló, y los datos se quedan como están |
| `❌ Nothing restarted: the server does not see the checked copy (copy_missing)`, o `knows this data directory by another path (other_data_directory)` | `1` | Nada se ha reiniciado. Ejecuta el comando donde se ejecuta el servidor, en el mismo contenedor |
| `✅ The restore waits for the next start of the server, which is not running` | `0` | Inicia LibreFolio antes de 24 horas |
| `⚠️ The server stopped and nothing started it again` | `6` | Inicia LibreFolio antes de 24 horas |
| `⚠️ The server did not answer`, o `could not be asked to restart` | `6` | Reinicia todo el servidor antes de 24 horas |
| `⏳ A restore waits for the next start of the server`, con un motivo | `6` | El inicio no pudo aplicarla: [por qué espera](pending.md#backup-pending) |
| `⚠️ The hosting provider blocked this instance`, `(instance_blocked)` | `0` | Nada se ha reiniciado: la restauración espera hasta que se desbloquee la instancia |
| `⏳ Not applied yet` o `⏳ Still being applied`, pasados cinco minutos | `6` | Síguela con `backup pending` |

En un script, `6` significa confirmada pero aún no aplicada: no restaures de nuevo, consulta `backup pending --json`. Si LibreFolio está detenido o bloqueado cuando confirmas, el código es `0`.

Hasta que un inicio la aplique, una restauración no cambia nada: la copia comprobada espera en la [carpeta de trabajo](../filesystem.md#work-folder), `jobs/stage-<id>/`, y `backup pending --cancel` la descarta. Para reiniciar todo el servidor por tu cuenta: `docker compose restart librefolio`, o detenlo y [vuelve a iniciarlo](../cli_tools/server.md#start-the-server).

!!! warning "Un reinicio que vacía la carpeta de trabajo pierde la copia"

    Un contenedor recreado (`docker compose down`, un `up -d` tras una actualización) o un reinicio del equipo con la carpeta de trabajo en RAM elimina la copia comprobada: el inicio deja los datos como están y registra la reversión con `stage_missing`. Ejecuta `backup restore` de nuevo.

??? info "Administradores que entran solo con el proveedor"

    No tienen contraseña: después de la restauración entran desde el [proveedor](../configuration_accounts/sso.md#sso), si este LibreFolio usa el mismo que la copia. Si no, crea un enlace para uno de ellos en el servidor, con [`user reset-link`](../users/command_line/reset_link.md#reset-link).

??? info "El propietario de una instancia gestionada"

    La contraseña de entonces y los vínculos con el [proveedor](../configuration_accounts/sso.md#sso) de la cuenta del propietario dejan de ser válidos. El propietario elige una contraseña nueva desde el enlace enviado a la dirección de `LIBREFOLIO_ADMIN_EMAIL`. Si el correo no salió, envía un enlace nuevo con [`user owner-link`](../users/command_line/owner_link.md#owner-link).

    Para conservar la contraseña de entonces, el propietario restaura [desde la aplicación](../backup_restore/restore_app.md#restore-owner) y la escribe allí.

---

## ⚙️ Opciones {: #restore-options }

### `--dry-run` {: #restore-dry-run }

Solo la comprobación, y la instancia queda como está: [Probar una restauración en una copia](dry_run.md#backup-restore-dry-run).

**Valor predeterminado**: desactivado, la restauración en sí.

### `--yes`, `-y` {: #restore-yes }

Confirma sin preguntar, y LibreFolio se reinicia enseguida, también en un script. Sin un terminal, por ejemplo en un script, es obligatoria: de lo contrario `❌ No terminal to ask on: add --yes to confirm the restore. Nothing restored: the copy was removed.`, código de salida `1`.

No permite eliminar copias de seguridad: para eso hace falta la opción de abajo.

**Valor predeterminado**: desactivado: el comando pide escribir `restore`.

### `--allow-removing-backups` {: #restore-allow }

Permite que la restauración elimine copias de seguridad conservadas en el servidor, si su copia de seguridad previa necesita ese espacio. Solo importa cuando la comprobación ve que ese espacio puede hacer falta. Sin la opción, el comando las enumera y pregunta:

```text
⚠️  These 2 backups may be deleted (77.0 MB)
   Before it restores, LibreFolio makes a safety backup of the data of now: it may need their room.

   In /app/backend/data/prod-docker/backups:
     • 2026-10-15 09:41 UTC   46.0 MB   librefolio-backup-20261015-094100-ui-8c1f2a90
     • 2026-10-08 22:00 UTC   31.0 MB   librefolio-backup-20261008-220000-cli-41d7be03

👉 Do you need any of them? Copy them elsewhere before you answer.

   Type "delete" to allow it, or press Enter to stop here:
```

Cualquier cosa que no sea `delete` no restaura ni elimina nada, código de salida `1`.

`--yes` sin esta opción nunca elimina una copia. Cuando seguro que falta espacio, imprime la misma lista y no restaura nada, código de salida `1`. Cuando solo podría faltar, lo dice y la restauración sigue: queda en espera si el espacio no basta.

Solo se eliminan las necesarias, primero las que tienen la base de datos dañada y luego las más antiguas: [Cuando la copia de seguridad previa no tiene espacio](../backup_restore/next_start.md#safety-room).

**Valor predeterminado**: desactivado: el comando pide escribir `delete`.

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
    Checked --> Waiting: restore, LibreFolio se reinicia
    Waiting --> [*]: backup pending --cancel
    Waiting --> Replaced: inicio de todo el servidor, tras su copia de seguridad previa
    Replaced --> Completed: el primer inicio se completa
    Replaced --> RolledBack: el primer inicio falla
    RolledBack --> [*]: data as before
    Completed --> [*]
```

Hasta que el primer inicio sobre los datos restaurados se completa, los datos de antes esperan en una copia de seguridad previa, hecha por el inicio antes de eliminar nada: por eso un inicio fallido siempre puede volver atrás.

1. 🛑 **Solo un inicio de todo el servidor.** Cada proceso del servidor mantiene un bloqueo sobre el directorio de datos desde el principio de su inicio hasta que termina. Un inicio que lo encuentra bloqueado por otro proceso deja la restauración esperando (`server_running`): reinicia todo el servidor, nunca un solo worker.
    - El otro proceso es un worker que uvicorn vuelve a iniciar junto a sus hermanos, con `--workers`, o un segundo servidor en el mismo directorio.
    - Un inicio que encuentra la restauración aplicada por otro servidor que sigue en marcha, o por otro inicio, se detiene en lugar de servir datos cuya restauración no está completada.
2. 🛟 **La copia de seguridad previa.** Una copia de seguridad de los datos tal como están, en `backups/` (**Antes de una restauración** en la lista, `pre-restore` en el nombre de su carpeta), sin contraseña, releída y comprobada antes de eliminar nada.
    - Sin espacio para ella en el disco, pueden eliminarse copias antiguas, incluidas las que hayas permitido; de lo contrario, la restauración espera (`no_space`): [Cuando la copia de seguridad previa no tiene espacio](../backup_restore/next_start.md#safety-room).
    - Un directorio de datos que nunca tuvo datos no tiene nada que proteger, y no recibe ninguna.
3. 🔀 **Los datos reemplazados.** `sqlite/`, `custom-uploads/`, `broker_reports/` y `scenario_catalog/` de la instancia se eliminan una a una y se reemplazan por los de la copia: un renombrado cuando la copia está en el mismo disco; si no, una copia escrita y sincronizada con el disco primero, y luego renombrada.
4. 🔒 **Lo que se queda.** `secrets/`, `logs/`, `scheduler_state.json` y `backups/` no se tocan: la instancia conserva su [clave de instancia](../configuration_secrets/instance_key.md#instance-key), sus registros y sus copias de seguridad.
5. ✅ **El primer inicio debe completarse.** Continúa, sobre los datos restaurados, ya en la revisión de este LibreFolio. Una vez completado, antes de responder a nadie, termina todas las sesiones, revoca los enlaces de un solo uso de la copia de seguridad y elimina la copia de seguridad previa y la copia: la restauración está completada.
6. ↩️ **De lo contrario, todo como antes.** Si ese primer inicio falla (una migración, un archivo dañado) o se interrumpe, el siguiente inicio devuelve los datos desde la copia de seguridad previa por sí solo, la elimina y registra la reversión con el motivo ([Seguir o cancelar una restauración](pending.md#backup-pending)). Con Docker el contenedor se reinicia solo; si nada reinicia el servidor, inícialo tú.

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
- 🔗 Mantén las cuatro carpetas como carpetas reales del directorio de datos, ni enlaces ni montadas por separado, con solo archivos de LibreFolio. Una carpeta que sea un enlace, un enlace dentro de una, o un archivo en `sqlite/` que no sea de la propia base de datos no puede ir en la copia de seguridad previa: el inicio deja los datos como están y registra la reversión con `swap_failed`.
- ⌛ `Ctrl+C` mientras el comando espera no deshace nada, y el comando sale con `130`. Si LibreFolio ya se está reiniciando, la restauración sigue, y `backup pending` dice cómo terminó; si no, nada se reinicia, y la restauración espera al próximo inicio.
- 💽 El inicio necesita espacio para la copia de seguridad previa, como máximo el tamaño de la base de datos y los archivos; con la carpeta de trabajo en otro disco, también para los datos restaurados copiados. La comprobación bloquea una restauración que no cabría ([La reserva del disco](../backup_restore/space.md#disk-reserve)).
- 🗃️ Para conservar los datos de antes, haz una copia de seguridad antes de confirmar: la copia de seguridad previa se elimina cuando la restauración se resuelve.
- 🗝️ La restauración conserva la clave de instancia de esta instalación. La comprobación vuelve a cifrar con ella los secretos guardados de una copia de seguridad de otra instalación, cuando conoce su clave:
    - la copia de seguridad la contiene: un [archivo seguro](secure.md#backup-secure), con una clave generada por LibreFolio;
    - se la das con `--instance-key-file` ([La clave de instancia de otra instalación](instance_key.md#backup-restore-instance-key)).
- 🔢 De lo contrario, no se pueden leer aquí: el informe los cuenta, para volver a introducirlos después de la restauración, a menos que pongas antes la clave de esa instalación ([Secretos guardados y la clave de instancia](../configuration_secrets/plugin_settings.md#plugin-secrets)). Consulta «La clave de instancia solo está en un archivo seguro» en [Comprobar una copia de seguridad](inspect.md#check-an-archive).
