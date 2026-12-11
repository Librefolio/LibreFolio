# ⏳ Cuentas en espera

## ⏳ Cuentas esperando su correo electrónico {: #waiting }

Con **Requerir verificación de correo electrónico** activado ([Configuración global](../settings/index.md)), una cuenta nueva espera hasta que su propietario confirme la dirección con el enlace que LibreFolio le envía por correo. Hasta entonces:

- 🏷️ la fila muestra **Esperando verificación** en lugar de **Desactivada**, incluso después de que el enlace haya caducado. Pasa el cursor sobre el icono de información junto a la insignia, o haz clic en él, para ver la pista: *Su propietario aún no ha abierto el enlace de verificación: al iniciar sesión se ofrece enviar uno nuevo. Reactivar deja entrar a la cuenta de inmediato, sin el correo*;
- 📏 ocupa una plaza mientras su enlace está vigente: 24 horas después de que se envió el último enlace;
- ✅ **Reactivar** la deja entrar de inmediato: puede iniciar sesión y los enlaces ya enviados dejan de funcionar. Con el enlace aún vigente, no hace falta una plaza libre (la suya ya está contada): funciona incluso en una instancia llena, como hace `user activate` en la [línea de comandos](command_line/index.md), sin aviso de límite. Con el enlace caducado, hace falta una plaza libre, como para cualquier cuenta desactivada;
- 🗑️ **Eliminar** la borra, como cualquier cuenta;
- ⛔ la pestaña no ofrece **Desactivar** para una cuenta que no está activa. En el servidor, `user deactivate`, o la API de administración (`PATCH /api/v1/users/{id}` con `is_active: false`), la conserva pero termina la espera: sus enlaces dejan de funcionar, su plaza queda libre, la fila vuelve a mostrar **Desactivada** y solo puede iniciar sesión una vez reactivada.

Cómo funciona la verificación y sus límites: [Verificación de correo electrónico](../email_flows/verification.md#verification).

---

## 👑 Esperando su enlace de configuración {: #pending-setup }

Cuando LibreFolio crea el administrador de `LIBREFOLIO_ADMIN_EMAIL` en el primer arranque, la cuenta espera, inactiva, hasta que alguien abre su enlace de configuración y elige la contraseña, o la configura de otra forma (más abajo): [El administrador inicial](../configuration_accounts/initial_admin.md#initial-admin). Hasta entonces:

- 🏷️ la fila muestra **Esperando configuración** en lugar de **Desactivada**, incluso después de que el enlace haya caducado o se haya [cancelado](#cancel-setup);
- 📏 ocupa una plaza, como una cuenta activa;
- ⛔ el panel no tiene **Reactivar**: nadie conoce su contraseña, y activarla también haría que el enlace de configuración dejara de funcionar. En su lugar está **Cancelar enlace de configuración** ([más abajo](#cancel-setup)), con su motivo, como en [Cuando una acción está desactivada](accounts.md#action-off);
- 🔒 **Quitar administrador** está desactivado, con su motivo ([Cuando una acción está desactivada](accounts.md#action-off)). Para detener el enlace ya entregado, cancélalo; para detener la cuenta por completo, elimínala;
- 🗑️ **Eliminar** no necesita **Quitar administrador** primero, a diferencia de cualquier otro administrador;
- las demás acciones son las de cualquier cuenta desactivada.

El servidor se niega a activarla o a degradarla: `PATCH /api/v1/users/{id}` con `is_active: true`, o con `is_superuser: false`, responde `409`, código `PENDING_SETUP`, y no cambia nada. Si aun así una modificación de ese tipo llega al servidor, por ejemplo desde una lista cargada antes, la pestaña dice *Este administrador espera su configuración: aquí no se puede ni reactivar ni degradar.* `GET /api/v1/users` la marca con `pending_setup: true`.

**Un nuevo enlace de configuración.** Esta versión no tiene ningún botón para crearlo.

**Dónde:** en el servidor, en la carpeta de LibreFolio:

```bash
pipenv run ./dev.py user setup-link
```

El comando imprime el enlace: «Un nuevo enlace de configuración para el administrador inicial» en [Herramientas de línea de comandos](command_line/index.md). Una vez usado, la cuenta queda activa como cualquier otra.

**Configurarla de otra forma, sin su enlace.** La cuenta también deja de esperar así:

| Dónde | Cómo | Resultado |
|---|---|---|
| En el servidor | `user activate` | La línea de comandos no lo rechaza, a diferencia de la pestaña, y no muestra ningún aviso de límite: la cuenta ya tiene su plaza. Su contraseña sigue siendo la que nadie conoce, hasta que `user reset` o un enlace de restablecimiento le asigne una |
| En el servidor | `user reset` | Se asigna una contraseña. La cuenta sigue inactiva hasta que se active |
| En su panel o en el servidor | Se usa un [enlace para restablecer contraseña](reset_links.md#reset-links): desde **Enlace para restablecer contraseña**, o impreso por `user reset-link` | Como antes: inactiva hasta que se active |

A partir de entonces, todos los enlaces de configuración dejan de funcionar: la página de configuración dice *Este enlace se ha retirado.*, y `user setup-link` no encuentra ningún administrador en espera. La pestaña la muestra como cualquier otra cuenta: **Desactivada** hasta que esté activa, con **Reactivar**, y `GET /api/v1/users` la marca con `pending_setup: false`. Ya no ocupa plaza, así que **Reactivar** necesita una libre. Un enlace de restablecimiento que nadie usa la deja esperando, como hace [cancelar su enlace de configuración](#cancel-setup).

---

## 🚫 Cancelar su enlace de configuración {: #cancel-setup }

Cuando el enlace llegó a la persona equivocada, o puede que otra persona lo haya visto (un correo reenviado, el registro del servidor).

**Dónde:** en la fila de la cuenta **Esperando configuración**, botón **Cancelar enlace de configuración**. En el servidor, `user deactivate` sobre esta cuenta cancela el enlace de la misma forma.

1. Abre la fila y haz clic en **Cancelar enlace de configuración**.

    El diálogo pregunta *¿Cancelar el enlace de configuración de {username}?* y explica: *El enlace ya entregado deja de funcionar. La cuenta sigue esperando su configuración: un enlace nuevo se obtiene con «dev.py user setup-link» en el servidor, o de tu proveedor de alojamiento.*

2. Haz clic en **Cancelar el enlace**.

    Un mensaje confirma: *El enlace de configuración de {username} ya no funciona.*

Qué ocurre:

- 🔗 todos los enlaces de configuración de la cuenta dejan de funcionar, incluido el que ya se entregó: quien lo abra lee *Este enlace se ha retirado.* y no puede configurar la cuenta;
- ⏳ la cuenta sigue esperando: la fila aún muestra **Esperando configuración**, conserva su plaza y aquí no se puede reactivar;
- 🔁 para dejar entrar al administrador, proporciona un enlace nuevo con `user setup-link` en el servidor (más arriba). Reiniciar el servidor con el mismo `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` no genera un enlace nuevo: la instancia ya ha visto ese token. Cada arranque registra un aviso de que el enlace de configuración se retiró y pide ejecutar `dev.py user setup-link` o establecer un token nuevo.

Casos especiales:

| Caso | Qué ocurre |
|---|---|
| El administrador completó la configuración después de que se cargara tu lista | No hay nada que cancelar: LibreFolio no cambia nada y dice *Este administrador completó su configuración mientras tanto: no se cambió nada.* La pestaña se recarga: la fila muestra un administrador activo, con **Desactivar** en lugar de **Cancelar enlace de configuración**; su propietario ha iniciado sesión |
| Quieres eliminar la cuenta | **Eliminar** ([Eliminar una cuenta](delete.md#delete)), sin **Quitar administrador** primero. La cuenta se elimina con sus enlaces de configuración, se libera la plaza y ya nadie espera una configuración: `user setup-link` no encuentra a nadie, y las variables `LIBREFOLIO_ADMIN_*` no crean nada en los siguientes arranques, ya que la instancia tiene cuentas |
| Quieres eliminarla, pero la configuración se completó mientras tanto | No se elimina nada: el diálogo dice *Hay que degradar a un administrador antes de poder eliminarlo.*, ya que ahora es un administrador activo |
