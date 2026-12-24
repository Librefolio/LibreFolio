# 🔄 El inicio tras una restauración {: #next-start }

Una restauración confirmada la aplica un inicio de LibreFolio, el que piden **Restaurar y reiniciar** o `backup restore`. Ese inicio primero hace una copia de seguridad previa de los datos tal como están, luego reemplaza los datos, y solo conserva la restauración si se completa: hasta entonces la copia de seguridad previa guarda los datos anteriores.

```mermaid
flowchart LR
    A[Restauración confirmada] --> S[Siguiente inicio: copia de seguridad previa]
    S --> B[Datos reemplazados]
    B --> C{¿El primer inicio se completa?}
    C -- sí --> D[Restauración conservada, copia de seguridad previa eliminada]
    C -- no --> E[El siguiente inicio la devuelve]
```

??? info "⏰ Una restauración confirmada que caducó o perdió su copia"

    En ambos casos los datos se quedan como están, y hay que comprobar y confirmar de nuevo el archivo:

    - **Caducada** (`stage_expired`): pasaron 24 horas desde la confirmación sin ningún inicio que la aplicara. Aplicada más tarde, la restauración reemplazaría lo que se ha introducido desde entonces.
    - **Copia desaparecida** (`stage_missing`): el contenedor se recreó antes del reinicio, por `docker compose down`, una imagen nueva o un `up -d` que lo cambia. La copia comprobada espera dentro del contenedor: reinícialo, nunca lo recrees.

---

## 🔀 Qué cambia {: #what-changes }

- 🛟 **Primero, una copia de seguridad previa.** Antes de eliminar nada, el inicio hace una copia de seguridad ordinaria de los datos tal como están, sin contraseña, y la comprueba. Aparece entre las [copias de seguridad del servidor](kept.md#kept-backups) como **Antes de una restauración**. Un directorio de datos que nunca tuvo datos, o una instancia que espera su primera restauración sin cuentas, no tiene nada que proteger: no hay copia de seguridad previa.
- 🔀 **Los datos reemplazados.** La base de datos y las tres carpetas de archivos se reemplazan por la copia comprobada, una tras otra. `secrets/`, `logs/`, `scheduler_state.json` y `backups/` se quedan como están: la instalación conserva su propia clave de instancia, y las claves de los proveedores de datos ya se volvieron a cifrar con ella en la copia.
- 🚪 **Todas las sesiones terminan.** Todos vuelven a iniciar sesión, en cada dispositivo, con una cuenta de la copia de seguridad y la contraseña que tenía entonces.
- 🪪 **El proveedor de acceso es el de este servidor**, no el de la copia de seguridad. Las cuentas vinculadas a otro, y sin contraseña, quedan fuera hasta que les das un [enlace para volver a entrar](../configuration_accounts/sso_people.md#change-provider). Un **Acceso con contraseña** guardado en **Nadie** sigue así: [Volver a entrar](../configuration_accounts/password_login.md#way-out).
- 🔗 **Los enlaces de un solo uso se revocan.** Ningún enlace de invitación, restablecimiento de contraseña o verificación de correo electrónico enviado antes funciona ya, ni siquiera los de la copia de seguridad: envía nuevos.
- ✅ **El primer inicio debe completarse.** Si falla (migración fallida, archivo dañado) o se interrumpe, el siguiente inicio devuelve los datos anteriores desde la copia de seguridad previa por sí mismo. `backup pending`, como la tarjeta en Configuración › Administración › Copia de seguridad, indica que se hizo la reversión, con el motivo.
- 🗑️ **La copia de seguridad previa se elimina** cuando la restauración se resuelve: cuando se conserva, y tras una reversión una vez devueltos los datos. Para conservar los datos de antes, [haz una copia de seguridad](create_app.md#settings-backup) antes de confirmar.

!!! example "El espacio que necesita una restauración"

    Los datos ocupan 400 MB y, una vez comprobado el archivo, el disco tiene 600 MB libres. El inicio necesita espacio para la copia de seguridad previa, como máximo 400 MB, más los 64 MB que LibreFolio mantiene siempre libres: 464 MB, que caben. Con 400 MB libres no cabría, y la comprobación bloquea la restauración ([La reserva del disco](space.md#disk-reserve)).

??? info "👤 Una cuenta que espera la verificación de su correo electrónico"

    Deja de esperar: cuando su propietario pide un nuevo enlace a la página de inicio de sesión, la página responde que la cuenta está desactivada. Un administrador la reactiva con **Reactivar** ([Qué hace cada acción](../users/accounts.md#actions)) o la elimina ([Eliminar una cuenta](../users/delete.md#delete)) para que su propietario se registre de nuevo.

---

## 🧹 Cuando la copia de seguridad previa no tiene espacio {: #safety-room }

En un disco casi lleno, las [copias de seguridad conservadas en el servidor](kept.md#kept-backups) pueden ceder su espacio a la copia de seguridad previa. El inicio elimina solo las necesarias, primero las que tienen la base de datos dañada y luego las más antiguas, y ninguna si con eso no bastara:

1. **Las copias de seguridad que la [limpieza automática](kept.md#backup-cleanup) eliminaría de todos modos** se eliminan sin preguntar.
2. **Cualquier otra solo se elimina con tu permiso**, incluida la más reciente. Lo das antes de la restauración, sobre una lista desde la que puedes descargarlas: en [la ventana de confirmación](restore_app.md#allow-removing), o escribiendo `delete` para [`backup restore`](../cli_backup/restore.md#restore-allow).

Nunca se eliminan: la copia de seguridad que estás restaurando, ni una hecha después de que dieras el permiso.

| En el inicio | Qué ocurre |
| --- | --- |
| Sin permiso, y hace falta más espacio | No se elimina nada y la restauración espera (`no_space`): libera espacio y reinicia LibreFolio, o da el permiso ahora, [en la tarjeta de restauración](restore_app.md#restore-waiting-room) o [en la línea de comandos](../cli_backup/pending.md#pending-allow) |
| Con el permiso, las copias de seguridad de la lista bastan | Se eliminan las más antiguas, tantas como hagan falta, y la restauración continúa |
| Con el permiso, ni siquiera todas bastan, o una no se puede eliminar | La restauración se cancela sola (`allowed_backups_not_enough`): los datos se quedan como están |

!!! warning "Puedes quedarte sin copias de seguridad"

    Después de una restauración que las eliminó, **Configuración › Administración › Copia de seguridad** te avisa de que no queda ninguna copia de seguridad en el servidor, o ninguna sana: haz una nueva enseguida.

!!! example "Dos copias antiguas para una restauración"

    La copia de seguridad previa pesa 400 MB y el disco tiene 200 MB libres; 64 MB deben quedar libres. Tres copias de seguridad conservadas pesan 150 MB cada una, y permitiste eliminarlas. El inicio elimina las dos más antiguas: quedan 500 MB libres, suficientes para 464. La tercera se conserva.

---

## 🔌 Quién vuelve a iniciar LibreFolio {: #supervisors }

**Restaurar y reiniciar**, en Configuración › Administración › Copia de seguridad, y [`backup restore`](../cli_backup/restore.md#backup-restore) en la línea de comandos vuelven a iniciar LibreFolio por sí mismos, en la imagen de Docker y con `dev.py server`: el mismo proceso arranca de nuevo, y el contenedor no se reinicia.

Un primer inicio que falla termina LibreFolio: lo que lo supervise lo vuelve a iniciar, y ese inicio devuelve los datos anteriores.

| Supervisor | Vuelve a iniciar LibreFolio tras un inicio fallido |
| --- | --- |
| Docker Compose | Sí, con `restart: unless-stopped`, en ambos archivos compose que incluye LibreFolio |
| systemd | Con `Restart=always` |
| Ninguno | No: inicia LibreFolio tú mismo, y la vuelta atrás ocurre en ese inicio |

!!! warning "🔁 Un servidor iniciado directamente con uvicorn"

    Un servidor que inicias tú mismo con `uvicorn`, sin pasar por la imagen, solo se detiene con **Restaurar y reiniciar** o `backup restore`. Su supervisor debe iniciarlo también tras una parada limpia: `on-failure` no lo hace.

---

<nav class="lf-step-nav" markdown>
[← 2. Comprobar una copia de seguridad](check.md){ .lf-step-nav__prev }
[Qué hay que tener en cuenta →](index.md#what-follows){ .lf-step-nav__next }
</nav>
