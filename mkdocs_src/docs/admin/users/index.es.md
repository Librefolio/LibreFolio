# 👥 Usuarios e invitaciones {: #users-and-invitations }

Un administrador gestiona las cuentas de la instancia —quién puede iniciar sesión, quién es administrador, quién está invitado— en una sola pestaña: **Configuración › Administración › Usuarios**. Lo mismo en todas las instalaciones.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="La pestaña Usuarios: plazas, cuentas y enlaces de cuenta"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧭 Abrir la pestaña {: #open-the-tab }

1. Abre **Configuración** (el icono de engranaje en la barra lateral), luego **Administración** y después la pestaña **Usuarios**, junto a
   **Configuración global**.

    Solo los administradores ven esta pestaña.

La pestaña se lee de arriba abajo: las plazas ocupadas y quién puede registrarse, las cuentas, los enlaces de un solo uso. Tras
cada cambio recarga sus listas: siempre muestra lo que tiene el servidor.

---

## 📚 Qué puedes hacer aquí

| Página | Qué cubre |
|---|---|
| 📏 **[Plazas y registros](places.md)** | El recuento de la parte superior, el límite de usuarios y quién puede registrarse |
| 👤 **[Cuentas](accounts.md)** | Las insignias de una fila, qué hace cada acción y por qué una acción está desactivada |
| ⏳ **[Cuentas en espera](waiting.md)** | Una cuenta que espera su correo electrónico, o el administrador inicial que espera su enlace de configuración |
| ✉️ **[Invitaciones](invitations.md)** | Un enlace que permite a alguien crear una cuenta |
| 🔑 **[Enlaces de restablecimiento de contraseña](reset_links.md)** | Un enlace para elegir una nueva contraseña |
| 🌐 **[Compartir un enlace](share_link.md)** | La dirección del servidor de un enlace y su envío por correo electrónico |
| 📋 **[Enlaces de cuenta](account_links.md)** | Todos los enlaces de un solo uso y su estado; revocar uno |
| 🗑️ **[Eliminar una cuenta](delete.md)** | Qué se lleva consigo una eliminación |
| 💻 **[Desde la línea de comandos](command_line/index.md)** | Las mismas tareas en un servidor sin navegador, y algunas más |

!!! tip "💻 En un servidor sin navegador"

    La línea de comandos hace la mayoría de estas cosas y además permite superar el límite de usuarios. No puede eliminar una cuenta ni
    revocar una invitación: [Desde la línea de comandos](command_line/index.md).

---

## 🔗 Relacionado {: #related }

- 📝 **[Variables de entorno](../configuration_accounts/sign_ups.md#accounts)** — «Cuentas y registros»: `LIBREFOLIO_MAX_USERS`, `LIBREFOLIO_REGISTRATION` y `LIBREFOLIO_PUBLIC_URL`
- ⚙️ **[Configuración global](../settings/index.md)** — «Quién puede registrarse»: el ajuste **Registro**
- 👤 **[Perfil](../../user/settings/profile/index.md)** — Tu propia cuenta y cómo eliminarla
- 🧑‍💻 Para desarrolladores: **[API de administración](../../developer/architecture/access_control/admin_api.md#admin-user-api)** y **[Componentes de configuración](../../developer/frontend/components/features/settings/users.md#userstab)**
