# ⏳ Seguir o cancelar una restauración {: #backup-pending }

**Dónde: terminal del servidor, carpeta de LibreFolio** (Docker: [dentro del contenedor](docker.md#backup-docker)); `--recover previous` solo con LibreFolio detenido.

```bash
# The restore waiting for the next start, or the last one
pipenv run ./dev.py backup pending

# Drop the restore waiting, and its checked copy (the same as --recover cancel)
pipenv run ./dev.py backup pending --cancel

# Let the restore waiting delete the kept backups it needs, and restart LibreFolio
pipenv run ./dev.py backup pending --allow-removing-backups

# When the state of the restore cannot be read: set it aside (LibreFolio stopped)
pipenv run ./dev.py backup pending --recover previous

# On a managed instance, when nobody can be taken for the owner: create their account
pipenv run ./dev.py backup pending --recover new_owner

# For a script: the state as one JSON line, and the same actions with fixed exit codes
pipenv run ./dev.py backup pending --json
pipenv run ./dev.py backup pending --recover cancel --json
```

Resultado: sin opciones, `backup pending` no cambia nada y sale con `0`, excepto cuando no puede leer el estado de la restauración ([Un estado de restauración ilegible](#backup-pending-unreadable)). Muestra una de estas líneas:

| Imprime | Qué significa |
| --- | --- |
| `ℹ️ No restore waits for the next start` | Ninguna restauración confirmada, o la última descartada |
| `⏳ A restore waits for the next start of the server`, luego `backup made by LibreFolio <version> on <date> UTC; confirmed by <who> on <date> UTC` | Confirmada, aún no aplicada. `<who>` es `cli` para este comando; de lo contrario, el nombre de usuario del administrador que la confirmó |
| `⏳ A restore is being applied by the server` | Un inicio la aplicó y aún no ha terminado. Si ese proceso terminó de forma anómala, el siguiente devuelve los datos a su estado anterior |
| `⛔ A restore made by an earlier version stopped half way, and this version does not start on it` | Inicia una vez la versión que usabas antes y luego actualiza de nuevo ([estado de salida 78](../configuration_security/shutdown.md#exit-78)) |
| `✅ The last restore was applied on <date> UTC: backup made by LibreFolio <version> on <date> UTC` | Completada |
| `⚠️ The last restore was rolled back on <date> UTC, the data is as it was before: <reason> (<code>)` | Deshecha, por el motivo de la tabla de abajo |
| `   The data of before was put back from the safety backup the start made before the restore` | Bajo la línea anterior, cuando los datos volvieron desde la copia de seguridad previa |
| `✅ The restore before it was applied on <date> UTC: backup made by LibreFolio <version> on <date> UTC` | En una instancia gestionada, bajo una restauración deshecha: la anterior vuelve a ser la última, porque el titular aún no tenía cuenta. Sigue la línea sobre la cuenta del titular |
| `⚠️ LibreFolio serves no data meanwhile: the owner has no account in the data of now` | En una instancia gestionada, bajo una restauración confirmada mientras el titular no tenía cuenta: entretanto la instancia sigue cerrada. Las líneas de debajo dicen qué hacer |
| `⚠️ The last restore cancelled itself: the data is as it was, and no backup was deleted (allowed_backups_not_enough)` | Las copias de seguridad que permitiste eliminar no bastaban: las líneas de abajo dicen cuánto espacio liberar antes de restaurar de nuevo |
| `⚠️ The last restore cancelled itself: the data is as it was (allowed_backups_not_enough)`, con una lista | Las copias de la lista no se pudieron eliminar, por ejemplo por sus permisos: elimínalas tú, o libera el espacio que indican las líneas, y restaura de nuevo |

Cuando un inicio encontró una restauración en espera sin aplicarla, una línea más dice por qué, y la restauración sigue esperando, como máximo 24 horas desde su confirmación:

- `⚠️ At the last start a backup was running: the next start applies it (backup_running)`: una copia de seguridad estaba en curso al iniciar, por ejemplo un `backup create` desde la línea de comandos.
- `⚠️ It was confirmed for another data directory (<path>): this one does not apply it (other_data_directory)`: el servidor encontró su directorio de datos bajo una ruta distinta de la de la confirmación, por ejemplo una copia del directorio de datos. Descártala con `--cancel` y luego ejecuta `backup restore` donde se ejecuta el servidor.
- `⚠️ At the last start another server process was serving the data directory: restart the whole server to apply it (server_running)`: un worker se reinició mientras los demás servían (`--workers`), o hay otro servidor en el mismo directorio de datos. Reinicia todo el servidor.
- Una línea que termina con `(no_space)`: el disco no tenía espacio para la [copia de seguridad previa](restore.md#restore-next-start). El comando lo mide de nuevo y dice qué hacer ahora: [Sin espacio para la copia de seguridad previa](#pending-no-space).
- `⚠️ The hosting provider blocked this instance: the restore waits until it is unblocked (instance_blocked)`: el proveedor de alojamiento ha bloqueado la instancia. La línea también aparece cuando el propio comando detecta el bloqueo, no solo en el último inicio.
- En una instancia gestionada, tras una restauración, la cuenta del titular tiene su propia línea:
    - `✉️ The owner's account is set: a link to choose its password went to the owner's address`.
    - `🔑 The owner's account is set: it kept the password of the backup, checked when the restore was confirmed`: el titular [la escribió en la aplicación](../backup_restore/restore_app.md#restore-owner).
    - `🔑 The owner's account kept its password and its open sessions (restore from the hosting panel)`.
    - `⏳ The owner's account is set at the next start of the server`: los datos están restaurados, la cuenta aún no está configurada, por ejemplo tras `--recover owner` con el servidor en marcha. Reinicia el servidor.
    - Cuando el email del enlace no pudo salir, `⚠️ The owner's account is set, but no email could be sent`: repara el email y luego ejecuta [`user owner-link`](../users/command_line/owner_link.md#owner-link).
    - Cuando falló, `❌ The owner's account could not be set (<cause>)`: `backup pending --recover owner` lo intenta de nuevo, con la cuenta que tiene la dirección del titular si la elegida ya no existe; [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) da en cambio la instancia a otra cuenta.
    - Cuando no se puede tomar ninguna cuenta para el titular, `backup pending` lo dice y nombra dos comandos: [Una cuenta para el titular](#pending-new-owner).
    - Cuando tampoco se puede crear una, por ejemplo porque `LIBREFOLIO_ADMIN_EMAIL` no está definida, `⚠️ No owner was assigned at the restore` indica que se nombre una con `./dev.py user reassign-owner <username>`.

| Código | `<reason>` | Qué hacer |
| --- | --- | --- |
| `first_start_failed` | `the first start after it did not complete` | El registro de ese inicio da la causa |
| `swap_interrupted` | `the start that applied it was interrupted` | Nada: un inicio se detuvo mientras reemplazaba los datos, y el siguiente los devolvió desde la copia de seguridad previa |
| `swap_failed` | `its safety backup could not be made, or its folders could not be put in place` | No se pudo hacer la copia de seguridad previa, o una carpeta no se colocó en su sitio. Haz que las cuatro carpetas sean carpetas reales del directorio de datos, ni enlaces ni montajes separados, con solo archivos de LibreFolio; el registro de ese inicio tiene la causa |
| `stage_missing` | `its checked copy was gone` | La copia en la [carpeta de trabajo](../filesystem.md#work-folder) se eliminó o cambió, por ejemplo por un contenedor recreado: vuelve a comprobar la copia de seguridad |
| `stage_expired` | `it expired 24 hours after its confirmation, before any start applied it, and the data was not touched` | Ejecuta `backup restore` de nuevo |

`allowed_backups_not_enough` tiene líneas propias, en la tabla de arriba.

Una reversión también elimina los datos restaurados, la copia y la copia de seguridad previa: para volver a intentarlo, ejecuta `backup restore` de nuevo. Si incluso volver a los datos anteriores falla (disco, permisos, una copia de seguridad previa modificada en el disco), LibreFolio no arranca: el registro contiene `The data could not be put back from the safety backup, and LibreFolio does not start on it`, y cada inicio lo intenta de nuevo.

---

## 💽 Sin espacio para la copia de seguridad previa {: #pending-no-space }

| Imprime | Qué hacer |
| --- | --- |
| `⚠️ No room for the safety backup, unless these 4 backups are deleted (no_space)`, con su lista | Copia en otro lugar las que necesites y ejecuta `backup pending --allow-removing-backups`. O libera de otra forma el espacio que indica, y reinicia LibreFolio |
| `⚠️ No room for the safety backup: 210.4 MB are missing (no_space)` | Ni siquiera eliminando las copias de seguridad bastaría: libera esa cantidad en el disco de los datos y reinicia LibreFolio |
| `⚠️ The next start may delete these 4 backups, as allowed (no_space)`, con su lista | Reinicia LibreFolio |
| `⚠️ The backups you allowed are no longer enough: 210.4 MB are missing (no_space)` | Libera esa cantidad antes de reiniciar: de lo contrario, la restauración se cancela sola |
| `ℹ️ There is room for the safety backup now; at the last start there was not (no_space)` | Reinicia LibreFolio |

---

## ⚙️ Opciones {: #pending-options }

### `--allow-removing-backups` {: #pending-allow }

Permite que la restauración en espera elimine las copias de seguridad que enumera `backup pending`, si su copia de seguridad previa necesita ese espacio, y luego reinicia LibreFolio enseguida, para todos. No pregunta nada: lee antes la lista.

- El comando sigue la restauración hasta el final, con los [códigos de salida de `backup restore`](restore.md#restore-outcomes).
- Cuando no puede permitir nada, dice por qué y sale con `1`; nada se reinicia. Es el caso de una restauración confirmada por un panel de alojamiento (`backups_not_removable`), o de copias de seguridad que no bastarían (`no_space`).
- Cuando la restauración no necesita ninguna, no se permite nada: código de salida `0`, y reinicias tú LibreFolio.

**Valor predeterminado**: desactivado.

### `--cancel` {: #pending-cancel }

Descarta la restauración en espera, con su copia: [más abajo](#backup-pending-unreadable).

**Valor predeterminado**: desactivado: el comando solo muestra el estado.

### `--json` {: #pending-json }

El estado como una línea JSON, para scripts: [Para scripts](pending_scripts.md#backup-pending-json).

**Valor predeterminado**: desactivado: líneas para una persona.

### `--recover CHOICE` {: #pending-recover }

`previous`, `cancel`, `owner` o `new_owner`, con códigos de salida fijos: [Para scripts](pending_scripts.md#backup-pending-json).

**Valor predeterminado**: ninguno.

### `--yes` {: #pending-yes }

Solo con `--recover new_owner`: crea la cuenta sin preguntar. Hace falta con `--json`, y donde no hay un terminal en el que preguntar.

**Valor predeterminado**: desactivada: el comando muestra la cuenta y pregunta.

---

## 👤 Una cuenta para el titular {: #pending-new-owner }

En una instancia gestionada, una copia restaurada puede no tener a nadie que tomar para el titular: la cuenta elegida en la restauración ya no existe, y ninguna otra tiene la dirección de `LIBREFOLIO_ADMIN_EMAIL`. `backup pending` nombra entonces dos comandos:

- [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner), cuando una de las cuentas es del titular con otra dirección: conserva sus carteras;
- `backup pending --recover new_owner`, si no: crea una cuenta sin carteras.

1. Ejecuta `pipenv run ./dev.py backup pending --recover new_owner`. Muestra el nombre de usuario y la dirección de la cuenta, y todavía no cambia nada.
2. Comprueba la dirección: quien lea ese buzón se convierte en administrador y puede acceder a todas las carteras de esta instancia.
3. Escribe `create`. Cualquier otra respuesta no cambia nada.
4. Si LibreFolio estaba cerrado, reinícialo enseguida: solo entonces se abre el enlace.
5. El titular abre el enlace del correo y elige una contraseña. El enlace funciona durante 30 minutos.

El nombre de usuario es el de `LIBREFOLIO_ADMIN_USERNAME`, con un número al final cuando ya está ocupado. Las demás cuentas, sus sesiones y sus carteras quedan como están. `LIBREFOLIO_MAX_USERS` cuenta la cuenta nueva, pero no la impide: por encima del límite, el titular [elige quién mantiene el acceso](../configuration_accounts/user_limit.md#user-limit-over).

!!! warning "No se puede deshacer"

    A partir de aquí la restauración no se puede cancelar: la cuenta nueva solo desaparece con otra restauración.

??? info "El enlace caducó, o nunca llegó"

    El titular usa **¿Olvidaste tu contraseña?** en la página de inicio de sesión. O bien [`user owner-link`](../users/command_line/owner_link.md#owner-link) envía un enlace que funciona durante 7 días.

---

## 🧩 Un estado de restauración ilegible {: #backup-pending-unreadable }

```mermaid
flowchart LR
    U["Estado ilegible"] --> Q{"motivo"}
    Q -- io --> P["Devolver .restore/<br/>al usuario de LibreFolio"]
    P --> A["backup pending<br/>de nuevo"]
    Q -- not_a_file<br/>invalid --> S["Detener LibreFolio"]
    S --> R["--recover previous"]
    R --> N["Iniciar LibreFolio,<br/>o restaurar de nuevo"]
```

Un problema de permisos se arregla en el sitio: la restauración puede seguir estando bien. Cualquier otra cosa significa que LibreFolio no puede fiarse del estado, así que lo apartas.

El estado de la restauración, `.restore/restore.json`, puede volverse ilegible: propietario o permisos cambiados, un error de disco, un enlace o una carpeta en su lugar, contenido que LibreFolio no escribió. Puede que una restauración se haya detenido a mitad, y LibreFolio no sabe qué datos contiene. `backup pending` lo dice, con qué hacer, y sale con `1`.

**`io`: el sistema de archivos lo rechaza.** El comando nombra el archivo, su propietario y el propietario que debe tener, e imprime el comando que devuelve `.restore/`:

```text
❌ The state of the restore cannot be read (restore_state_unreadable: io)
   Why: Permission denied.
   A restore may have stopped half way: LibreFolio serves no data until you choose.

   This file belongs to root; it must belong to librefolio:
      /app/backend/data/prod-docker/.restore/restore.json

👉 Give .restore/ back to the user that runs LibreFolio, as root:
      chown -R librefolio /app/backend/data/prod-docker/.restore && chmod -R u+rwX /app/backend/data/prod-docker/.restore
   Then look again:
      ./dev.py backup pending
   If nothing changes, the disk may be failing: read the system's log
```

Luego inicia LibreFolio de nuevo: una restauración que esperaba se aplica.

**`not_a_file`, `invalid`: el estado está dañado.** Apártalo:

```text
❌ The state of the restore cannot be read (restore_state_unreadable: invalid)
   Why: it holds no state this LibreFolio reads.
   A restore may have stopped half way: LibreFolio serves no data until you choose.

   Nothing is removed while the state cannot be read:
     • checked copies: 1

👉 Stop LibreFolio, then set the state aside (no data moves):
      ./dev.py backup pending --recover previous
   Then start LibreFolio as it was, or restore another backup
```

Mientras el estado no se pueda leer, no se elimina ninguna copia comprobada, ni por la limpieza del servidor ni desde Configuración › Administración › Copia de seguridad, y no se puede confirmar ninguna restauración.

**`--recover previous`**, con LibreFolio detenido, solo aparta el estado: no se mueve ningún dato. LibreFolio vuelve entonces a servir los datos, y se puede confirmar otra restauración.

!!! warning "Una restauración que se detuvo mientras reemplazaba los datos"

    Las carpetas pueden ser entonces en parte de la copia de seguridad y en parte de antes. Los datos de antes están en la copia de seguridad previa, **Antes de una restauración** en las [copias de seguridad del servidor](../backup_restore/kept.md#kept-backups) (`pre-restore` en el nombre de su carpeta), y `backup pending` nombra su carpeta. Después de `--recover previous`, restáurala con `backup restore` antes de iniciar LibreFolio. No se elimina mientras tanto.

- 🔍 El estado ilegible se conserva como `.restore/restore.json.unreadable-<date>` para echarle un vistazo, y nunca se vuelve a leer.
- ▶️ Luego inicia LibreFolio con los datos tal como están, o restaura una copia de seguridad de nuevo con `backup restore`.
- ⛔ Con LibreFolio en marcha se detiene con `(restore_in_use)`, código de salida `5`; sin estado de restauración, con `(restore_nothing_to_recover)`, código de salida `3`; con un estado legible, con `(choice_not_valid)`, código de salida `4` ([Para scripts](pending_scripts.md#backup-pending-json)).
- 🕰️ Con datos que una versión anterior dejó en `.restore/previous/`, no toca nada y se detiene con `(restore_apply_failed)`, código de salida `5`: ejecútalo con [la versión que usabas antes](../configuration_security/shutdown.md#exit-78).
- 🔁 Ejecutado dos veces, la segunda ejecución no cambia nada.

**`--cancel`**, lo mismo que `--recover cancel` pero con los códigos de salida de abajo, descarta la restauración en espera con su copia comprobada, quienquiera que la haya confirmado:

| Resultado | Imprime | Salida |
| --- | --- | --- |
| Descartada | `✅ The restore waiting for the next start was dropped, with its copy: the data stays as it is` | `0` |
| Descartada, copia no eliminada (permisos, disco) | `✅ The restore waiting for the next start was dropped: the data stays as it is` y `⚠️ Its checked copy could not be removed: it goes when its check expires` | `0` |
| No se puede descartar, por un error del sistema de archivos anterior (el bloqueo, o eliminar el estado) | `❌ The restore could not be cancelled: <reason>. It still waits for the next start (restore_cancel_failed)` | `1` |
| Estado ilegible | La línea `restore_state_unreadable` de `backup pending` | `1` |
| Ninguna restauración en espera, o una ya en aplicación | `❌ No restore waits for the next start: nothing to cancel (restore_not_pending)` | `1` |

Cuando la copia no se elimina, LibreFolio lo intenta de nuevo en su primer inicio cuando la comprobación tiene 24 horas. Con un error, el registro de arriba contiene `The copy of a cancelled restore could not be removed: it goes when its check expires`; una copia dejada sin error, como una con una carpeta de solo lectura, no tiene ninguno.
