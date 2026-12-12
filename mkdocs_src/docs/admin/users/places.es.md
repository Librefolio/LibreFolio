# 📏 Plazas y registro {: #places }

En la parte superior de la pestaña **Usuarios**, un contador indica cuántas plazas están ocupadas y un selector indica quién puede registrarse.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="La pestaña Usuarios: plazas, cuentas y enlaces de cuenta"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔢 Las plazas ocupadas {: #places-count }

El encabezado cuenta las plazas ocupadas: **3 / 10 cuentas** con límite de usuarios, **3 cuentas** sin él.

| Ocupa una plaza | |
|---|---|
| Cuenta activa | ✅ |
| Invitación abierta | ✅ |
| Cuenta [esperando su correo electrónico](waiting.md#waiting) | ✅ mientras su enlace esté vigente |
| Administrador inicial [esperando su enlace de configuración](waiting.md#pending-setup) | ✅ |
| Cuenta desactivada | ❌ |

**Dónde se establece el límite:** en el archivo `.env` de LibreFolio, con `LIBREFOLIO_MAX_USERS`: [Cuando la instancia está llena](../configuration_accounts/user_limit.md#user-limit).

---

## 🚫 Cuando Invitar está desactivado {: #invite-off }

| Motivo | Lo que dice la pestaña | Qué puedes hacer |
|---|---|---|
| 🚫 La instancia está llena | Un aviso: *La instancia está llena: no se pueden crear nuevas invitaciones hasta que desactives o elimines una cuenta, o revoques una invitación.* Ni siquiera se puede reactivar una cuenta desactivada, a menos que esté [esperando su correo electrónico](waiting.md#waiting) con un enlace vigente | Desactivar o eliminar una cuenta, o revocar una invitación |
| 🔒 La configuración global **Registro** está en **Cerrado** | Te indica que la cambies en [Configuración global](../settings/index.md), «Quién puede registrarse» | Cámbiala allí o en [Quién puede registrarse](#registration) más abajo |
| 🔒 El servidor cierra el registro con `LIBREFOLIO_REGISTRATION` | Indica el nombre de la variable | Solo la configuración del servidor puede volver a abrirlo |

---

## 🚪 Quién puede registrarse {: #registration }

**Dónde:** el selector **Quién puede registrarse**, junto a **Invitar**. Es la configuración global **Registro**, la misma que en [Configuración global](../settings/index.md) («Quién puede registrarse»).

1. Elige **Abierto**, **Por invitación** o **Cerrado**.

    La elección se guarda al instante, sin botón **Guardar**, y la pestaña vuelve a leer la configuración.

- ⚠️ Solo **Abierto** te pide confirmación primero: deja entrar a cualquiera que llegue a la página de inicio de sesión. Si cancelas, el modo se queda como estaba.
- 🔒 Si el servidor establece el modo con `LIBREFOLIO_REGISTRATION`, el selector está desactivado y la pestaña indica el nombre de la variable.
