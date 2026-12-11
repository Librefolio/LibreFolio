# 🔄 El inicio tras una restauración {: #next-start }

Una restauración confirmada espera al siguiente inicio de LibreFolio, tanto desde la app como desde la línea de comandos. Ese inicio intercambia los datos y solo conserva el intercambio si se completa: hasta entonces los datos anteriores siguen ahí.

```mermaid
flowchart LR
    A[Restauración confirmada] --> B[Siguiente inicio: intercambio]
    B --> C{¿El primer inicio se completa?}
    C -- sí --> D[Restauración conservada, datos anteriores eliminados]
    C -- no --> E[El siguiente inicio devuelve los datos anteriores]
```

---

## 🔀 Qué cambia {: #what-changes }

- 🔀 **El intercambio.** La base de datos y las tres carpetas de archivos se intercambian con la copia comprobada, en un instante sea cual sea el tamaño. `secrets/`, `logs/`, `scheduler_state.json` y `backups/` se quedan como están: la instalación conserva su propia clave de instancia, y las claves de los proveedores de datos ya se volvieron a cifrar con ella en la copia.
- 🚪 **Todas las sesiones terminan.** Todos vuelven a iniciar sesión, en cada dispositivo, con una cuenta de la copia de seguridad y la contraseña que tenía entonces.
- 🔗 **Los enlaces de un solo uso se revocan.** Ningún enlace de invitación, restablecimiento de contraseña o verificación de correo electrónico enviado antes funciona ya, ni siquiera los de la copia de seguridad: envía nuevos.
- ✅ **El primer inicio debe completarse.** Si falla (migración fallida, archivo dañado), el siguiente inicio devuelve los datos anteriores por sí mismo, y `backup pending`, como la tarjeta en Configuración › Administración › Copia de seguridad, indica que se hizo la reversión, con el motivo.

??? info "👤 Una cuenta que espera la verificación de su correo electrónico"

    Deja de esperar: cuando su propietario pide un nuevo enlace a la página de inicio de sesión, la página responde que la cuenta está desactivada. Un administrador la reactiva con **Reactivar** ([Qué hace cada acción](../users/accounts.md#actions)) o la elimina ([Eliminar una cuenta](../users/delete.md#delete)) para que su propietario se registre de nuevo.

---

## 🔌 Quién vuelve a iniciar LibreFolio {: #supervisors }

Tú inicias la restauración: con el reinicio de la línea de comandos, o con **Restaurar y reiniciar** en Configuración › Administración › Copia de seguridad, que detiene LibreFolio. Nada dentro de LibreFolio reinicia el servidor: lo hace lo que lo supervise, después de esa parada y después de un primer inicio que falle.

| Supervisor | Reinicia LibreFolio por sí mismo |
| --- | --- |
| Docker Compose | Con `restart: unless-stopped`, en ambos archivos compose que incluye LibreFolio |
| systemd | Con `Restart=always` |
| Ninguno | No: inicia LibreFolio tú mismo, y la restauración, o la vuelta atrás, ocurre en ese inicio |

!!! warning "🔁 Una política que solo reinicia tras un fallo"

    **Restaurar y reiniciar** detiene LibreFolio de forma limpia: una política como `on-failure` no lo inicia después de esa parada.

---

<nav class="lf-step-nav" markdown>
[← 2. Comprobar una copia de seguridad](check.md){ .lf-step-nav__prev }
[Qué hay que tener en cuenta →](index.md#what-follows){ .lf-step-nav__next }
</nav>
