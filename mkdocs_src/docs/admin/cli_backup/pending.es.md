# ⏳ Seguir o cancelar una restauración {: #backup-pending }

**Dónde: terminal del servidor, carpeta de LibreFolio** (Docker: [dentro del contenedor](docker.md#backup-docker)); `--recover previous` solo con LibreFolio detenido.

```bash
# The restore waiting for the next start, or the last one
pipenv run ./dev.py backup pending

# Drop the restore waiting, and its checked copy (the same as --recover cancel)
pipenv run ./dev.py backup pending --cancel

# When the state of the restore cannot be read: put the data of before back (LibreFolio stopped)
pipenv run ./dev.py backup pending --recover previous

# For a script: the state as one JSON line, and the same actions with fixed exit codes
pipenv run ./dev.py backup pending --json
pipenv run ./dev.py backup pending --recover cancel --json
```

Resultado: `backup pending` no cambia nada y sale con `0`, excepto cuando no puede leer el estado de la restauración ([Un estado de restauración ilegible](#backup-pending-unreadable)). Muestra una de estas líneas:

| Imprime | Qué significa |
| --- | --- |
| `ℹ️ No restore waits for the next start` | Ninguna restauración confirmada, o la última descartada |
| `⏳ A restore waits for the next start of the server`, luego `backup made by LibreFolio <version> on <date> UTC; confirmed by <who> on <date> UTC` | Confirmada, aún no aplicada. `<who>` es `cli` para este comando; de lo contrario, el nombre de usuario del administrador que la confirmó |
| `⏳ A restore is being applied by the server` | Un inicio la aplicó y aún no ha terminado. Si ese proceso terminó de forma anómala, el siguiente devuelve los datos a su estado anterior |
| `✅ The last restore was applied on <date> UTC: backup made by LibreFolio <version> on <date> UTC` | Completada |
| `⚠️ The last restore was rolled back on <date> UTC, the data is as it was before: <reason> (<code>)` | Deshecha, por el motivo de la tabla de abajo |
| `   The data of before was put back from the safety backup the start made before the restore` | Bajo la línea anterior, cuando los datos volvieron desde la copia de seguridad previa |

Cuando un inicio encontró una restauración en espera sin aplicarla, una línea más dice por qué, y la restauración sigue esperando:

- `⚠️ At the last start a backup was running: the next start applies it (backup_running)`: una copia de seguridad estaba en curso al iniciar, por ejemplo un `backup create` desde la línea de comandos.
- `⚠️ It was confirmed for another data directory (<path>): this one does not apply it (other_data_directory)`: el servidor encontró su directorio de datos bajo una ruta distinta de la de la confirmación, por ejemplo una copia del directorio de datos. Descártala con `--cancel` y luego ejecuta `backup restore` donde se ejecuta el servidor.
- `⚠️ At the last start another server process was serving the data directory: restart the whole server to apply it (server_running)`: un worker se reinició mientras los demás servían (`--workers`), o hay otro servidor en el mismo directorio de datos. Reinicia todo el servidor.
- No hay espacio en el disco para la [copia de seguridad previa](restore.md#restore-next-start) termina su línea con `(no_space)`, y `--json` da `"waiting":"no_space"`. Libera espacio en el disco de los datos y reinicia LibreFolio.
- `⚠️ The hosting provider blocked this instance: the restore waits until it is unblocked (instance_blocked)`: el proveedor de alojamiento ha bloqueado la instancia. La línea también aparece cuando el propio comando detecta el bloqueo, no solo en el último inicio.
- En una instancia gestionada, la cuenta del propietario de la restauración tiene su propia línea: `✉️ The owner's account is set: a link to choose its password went to the owner's address`, o `🔑 The owner's account kept its password and its open sessions (restore from the hosting panel)`.
    - Cuando el email no pudo salir, `⚠️ The owner's account is set, but no email could be sent`: repara el email y luego ejecuta [`user owner-link`](../users/command_line/owner_link.md#owner-link).
    - Cuando falló, `❌ The owner's account could not be set (<cause>)`: `backup pending --recover owner` lo intenta de nuevo.
    - Si no hay ninguna cuenta que tomar, `⚠️ No owner was assigned at the restore` indica que se nombre una con `./dev.py user reassign-owner <username>`.

| Código | `<reason>` | Qué hacer |
| --- | --- | --- |
| `first_start_failed` | `the first start after it did not complete` | El registro de ese inicio da la causa |
| `swap_interrupted` | `the start that applied it was interrupted` | Nada: un inicio se detuvo mientras reemplazaba los datos, y el siguiente los devolvió desde la copia de seguridad previa |
| `swap_failed` | `its safety backup could not be made, or its folders could not be put in place` | No se pudo hacer la copia de seguridad previa, o una carpeta no se colocó en su sitio. Haz que las cuatro carpetas sean carpetas reales del directorio de datos, ni enlaces ni montajes separados, con solo archivos de LibreFolio; el registro de ese inicio tiene la causa |
| `stage_missing` | `its checked copy was gone` | La copia en la [carpeta de trabajo](../filesystem.md#work-folder) se eliminó o cambió, por ejemplo por un contenedor recreado: vuelve a comprobar la copia de seguridad |

Una reversión también elimina los datos restaurados, la copia y la copia de seguridad previa: para volver a intentarlo, ejecuta `backup restore` de nuevo. Si incluso volver a los datos anteriores falla (disco, permisos, una copia de seguridad previa modificada en el disco), LibreFolio no arranca: el registro contiene `The data could not be put back from the safety backup, and LibreFolio does not start on it`, y cada inicio lo intenta de nuevo.

---

## ⚙️ Opciones {: #pending-options }

### `--cancel` {: #pending-cancel }

Descarta la restauración en espera, con su copia: [más abajo](#backup-pending-unreadable).

**Valor predeterminado**: desactivado: el comando solo muestra el estado.

### `--json` {: #pending-json }

El estado como una línea JSON, para scripts: [Para scripts](pending_scripts.md#backup-pending-json).

**Valor predeterminado**: desactivado: líneas para una persona.

### `--recover CHOICE` {: #pending-recover }

`previous`, `cancel` u `owner`, con códigos de salida fijos: [Para scripts](pending_scripts.md#backup-pending-json).

**Valor predeterminado**: ninguno.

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

Un problema de permisos a menudo se arregla en el sitio; cualquier otra cosa significa que LibreFolio no puede fiarse de lo que escribió, así que vuelve a los datos que guardó.

El estado de la restauración, `.restore/restore.json`, puede volverse ilegible: propietario o permisos cambiados, un error de disco, un enlace o una carpeta en su lugar, contenido que LibreFolio no escribió. Puede que una restauración se haya detenido a mitad, y LibreFolio no sabe qué datos contiene. `backup pending` lo dice y sale con `1`:

```text
❌ The state of the restore cannot be read: <why>: a restore may have stopped half way. LibreFolio serves no data until you choose (restore_state_unreadable: <reason>)
   The data of before is kept in .restore/previous/: sqlite, custom-uploads, broker_reports, scenario_catalog
   Checked copies kept: 1 (none is removed while the state cannot be read)
👉 Stop LibreFolio, then run ./dev.py backup pending --recover previous: it puts the data of before back.
```

`<reason>` es `io` (el sistema de archivos lo rechaza: devuelve `.restore/` y sus archivos al usuario que ejecuta LibreFolio, luego ejecuta `backup pending` de nuevo, lo que puede bastar), `not_a_file` o `invalid`.

Mientras el estado no se pueda leer, no se elimina ninguna copia comprobada, ni por la limpieza del servidor ni desde Configuración › Administración › Copia de seguridad, y no se puede confirmar ninguna restauración.

**`--recover previous`**, con LibreFolio detenido, devuelve los datos de antes desde las carpetas: cada carpeta guardada en `.restore/previous/` vuelve a su sitio, y la que reemplaza va a `.restore/failed/`. Una restauración completada no guardó datos anteriores: sus datos se quedan.

!!! warning "Una restauración aplicada tras una copia de seguridad previa no deja nada en `.restore/previous/`"

    Sus datos de antes están en la copia de seguridad previa, **Antes de una restauración** en las [copias de seguridad del servidor](../backup_restore/kept.md#kept-backups) (`pre-restore` en el nombre de su carpeta). `backup pending` nombra su carpeta. `--recover previous` no mueve ninguna carpeta: solo aparta el estado, ya que se rechaza una restauración nueva mientras el estado no se pueda leer. Luego restaura la copia de seguridad previa con `backup restore` antes de iniciar LibreFolio. La copia de seguridad previa no se elimina mientras tanto.

- 🔍 El estado ilegible se conserva como `.restore/restore.json.unreadable-<date>` para echarle un vistazo, y nunca se vuelve a leer.
- ▶️ Luego inicia LibreFolio con los datos de antes, o restaura una copia de seguridad de nuevo con `backup restore`.
- ⛔ Con LibreFolio en marcha se detiene con `(restore_in_use)`, código de salida `5`; sin estado de restauración, con `(restore_nothing_to_recover)`, código de salida `3`; con un estado legible, con `(choice_not_valid)`, código de salida `4` ([Para scripts](pending_scripts.md#backup-pending-json)).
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
