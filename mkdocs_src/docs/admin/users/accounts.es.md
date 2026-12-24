# 👤 Cuentas {: #accounts }

Una fila por cuenta, de la más antigua a la más reciente. Haz clic en una fila para abrir sus acciones y de nuevo para cerrarlas; las insignias junto al nombre de usuario indican en qué estado está la cuenta.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="La fila de una cuenta abierta, con sus acciones"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

El avatar es la imagen que el usuario eligió en su [Perfil](../../user/settings/profile/index.md); sin avatar, la primera letra del nombre de usuario. Tu propia fila no tiene acciones: enlaza a **Perfil**, donde cambias tus datos o [eliminas tu cuenta](../../user/settings/profile/index.md).

---

## 🏷️ Las insignias {: #badges }

| Insignia | Significado |
|---|---|
| **Tú** | Tu propia cuenta |
| **Administrador** | Un administrador: gestiona la instancia, su configuración, sus usuarios y sus invitaciones |
| **Desactivada** | La cuenta no puede iniciar sesión y no ocupa plaza |
| **Protegida** | El propietario que paga por una instancia gestionada: nadie puede desactivarla, degradarla ni eliminarla, restablecer su contraseña o cerrar su sesión. Se muestra junto a las demás insignias |
| **Esperando configuración** | El [administrador inicial](../configuration_accounts/initial_admin.md#initial-admin), aún no activo: nadie ha usado su enlace de configuración ni lo ha configurado de otra forma. En lugar de **Desactivada**: consulta [Esperando su enlace de configuración](waiting.md#pending-setup) |
| **Esperando verificación** | Una cuenta que todavía no ha abierto el enlace de verificación enviado a su dirección, incluso después de que el enlace haya caducado. No puede iniciar sesión y ocupa una plaza mientras el enlace esté vigente. En lugar de **Desactivada**: consulta [Cuentas esperando su correo electrónico](waiting.md#waiting) |
| **Cambio de correo pendiente** | La cuenta solicitó una nueva dirección desde su [Perfil](../../user/settings/profile/email-change.md#email-change-verified) y espera el enlace enviado a ella: el correo que se muestra en la fila sigue siendo el antiguo. Se añade junto a las demás insignias, sea cual sea el estado de la cuenta. Su enlace está en [Enlaces de cuenta](account_links.md#account-links), donde puedes revocarlo; no puedes confirmar en lugar del usuario |
| **Sin acceso** | Con un [proveedor de acceso](../configuration_accounts/sso.md#sso): la cuenta no puede **entrar**: no tiene ni una contraseña que pueda usar ni un vínculo con el proveedor. Puede seguir dentro, con una sesión abierta antes. Crea un [enlace para volver a entrar](reset_links.md#way-back), o usa **Cerrar sesión en todas partes** |

---

## 🚪 Cómo entra una cuenta {: #ways-in }

Con un [proveedor de acceso](../configuration_accounts/sso.md#sso) definido, la fila abierta dice cómo entra la persona: con la contraseña, desde el proveedor, con ambos o de ninguna manera. **Último acceso SSO** es la última vez desde el proveedor.

Para dejar fuera a alguien, **Desactiva** la cuenta: quitarla solo del proveedor no basta ([Cuando una persona se va](../configuration_accounts/sso_people.md#person-leaves)).

---

## ⚙️ Qué hace cada acción {: #actions }

| Acción | Qué hace | Pide confirmación |
|---|---|---|
| **Desactivar** | La cuenta ya no puede iniciar sesión y se cierra la sesión en todos los dispositivos. Los brókers y las transacciones se conservan; se libera su plaza. Solo para una cuenta activa | ✅ |
| **Reactivar** | La cuenta vuelve a iniciar sesión, con sus datos; las sesiones antiguas no vuelven. Ocupa una plaza de nuevo, así que necesita una libre, a menos que esté [esperando su correo electrónico](waiting.md#waiting) con un enlace vigente (la plaza ya está contada). Para una cuenta desactivada, incluida una que espera su correo electrónico, pero no para el administrador inicial [esperando su enlace de configuración](waiting.md#pending-setup) | — |
| **Cancelar enlace de configuración** | El enlace de configuración del administrador inicial [esperando su configuración](waiting.md#pending-setup) deja de funcionar, incluido el que ya se había entregado; la cuenta sigue esperando un enlace nuevo. Solo para esa cuenta, en lugar de **Reactivar**: consulta [Cancelar su enlace de configuración](waiting.md#cancel-setup) | ✅ |
| **Hacer administrador** | La cuenta también gestiona la instancia: configuración, usuarios e invitaciones | ✅ |
| **Quitar administrador** | La cuenta se conserva como usuario normal y se cierra la sesión en todos los dispositivos | ✅ |
| **Enlace para restablecer contraseña** | Un enlace para elegir una nueva contraseña: consulta [Enlaces para restablecer contraseña](reset_links.md#reset-links) | Su propio diálogo |
| **Cerrar sesión en todos los dispositivos** | Se cierra la sesión de la cuenta en todos los dispositivos y vuelve a iniciar sesión en cada uno. Sigue activa | ✅ |
| **Reiniciar las guías** | La próxima vez que se abra LibreFolio, la [Configuración de bienvenida](../../user/getting-started/welcome.md#welcome-setup) y todas las guías vuelven a empezar, como en una cuenta nueva. Los datos y las preferencias se conservan | ✅ |
| **Eliminar** | Elimina la cuenta definitivamente: consulta [Eliminar una cuenta](delete.md#delete) | Su propio diálogo |

---

## 🔒 Cuando una acción está desactivada {: #action-off }

LibreFolio desactiva las acciones que el servidor rechazaría y explica por qué debajo de los botones:

| El panel dice | Desactivada | Qué puedes hacer |
|---|---|---|
| *Es el único administrador activo: no se puede desactivar ni degradar.* | **Desactivar**, **Quitar administrador** | Haz primero administradora a otra cuenta |
| *La instancia está llena: libera una plaza para reactivarla.* | **Reactivar** | Desactiva o elimina otra cuenta, o revoca una invitación; `user activate` de la línea de comandos omite el límite |
| *Hay que degradar a un administrador antes de poder eliminarlo.* | **Eliminar** | **Quitar administrador** primero y luego **Eliminar** |
| *Espera su configuración: conserva su rol hasta entonces.* | **Quitar administrador**, para el administrador inicial [esperando su enlace de configuración](waiting.md#pending-setup) | [Cancela su enlace de configuración](waiting.md#cancel-setup) o **Elimina** la cuenta, sin **Quitar administrador** primero |
| *Esta cuenta de administrador se activa mediante su enlace de configuración. Si el enlace se pierde, ejecuta «dev.py user setup-link» en el servidor, o pregunta a tu proveedor de alojamiento.* | Sin **Reactivar**: **Cancelar enlace de configuración** en su lugar | Haz que se use su enlace de configuración o proporciona uno nuevo: consulta [Esperando su enlace de configuración](waiting.md#pending-setup) |
| *Esta cuenta está protegida: nadie puede desactivarla, degradarla ni eliminarla.* | **Desactivar**, **Cancelar enlace de configuración**, **Quitar administrador**, **Eliminar**, **Enlace para restablecer contraseña**, **Cerrar sesión en todos los dispositivos** | Nada: el servidor los rechaza para la cuenta **Protegida** |

- 👑 La instancia siempre conserva un administrador activo. Tu propia fila no tiene acciones: para renunciar, haz administradora a otra cuenta y luego pídele que te quite los derechos.

---

## 🔤 Nombres de usuario con @ {: #usernames-with-at }

Un nombre de usuario nuevo no puede contener `@`: al iniciar sesión, LibreFolio interpreta cualquier cosa con un `@` como una dirección de correo electrónico. El registro, un cambio de nombre de usuario en el Perfil y `user create` en la [línea de comandos](command_line/index.md) lo rechazan; un `LIBREFOLIO_ADMIN_USERNAME` con un `@` detiene el servidor al arrancar ([El administrador inicial](../configuration_accounts/initial_admin.md#initial-admin)).

Los espacios, las letras acentuadas y los signos como `.`, `_`, `-` o `+` están permitidos.

??? info "Datos de una versión anterior"

    Una cuenta creada por una versión anterior puede tener un nombre de usuario con `@`, por ejemplo `anna@example.com`:

    - 🏷️ el nombre de usuario se queda como está: nada lo renombra. El usuario puede cambiarlo en su propio [Perfil](../../user/settings/profile/index.md), por un nombre sin `@`;
    - 🔑 la cuenta inicia sesión con su propia dirección de correo electrónico. El nombre de usuario funciona al iniciar sesión solo mientras ninguna cuenta lo tenga como dirección de correo electrónico: una dirección escrita identifica a la cuenta que la posee;
    - 📧 ninguna otra cuenta puede tomar ese nombre de usuario como su dirección de correo electrónico, con cualquier combinación de mayúsculas y minúsculas: el registro, el Perfil, `user create` y `user set-email` lo rechazan con *El correo electrónico ya está registrado*. La propia cuenta sí puede tomarlo como su dirección.
