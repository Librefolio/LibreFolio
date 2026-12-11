# 👥 Usuarios e invitaciones

Un administrador gestiona las cuentas de la instancia —quién puede iniciar sesión, quién es administrador, quién está invitado— en una sola pestaña.

**Dónde:** **Configuración › Administración › Usuarios**. Lo mismo en todas las instalaciones.

---

## 🧭 Abrir la pestaña {: #open-the-tab }

1. Abre **Configuración** (icono de engranaje en la barra lateral), luego **Administración** y después la pestaña **Usuarios**, junto a **Configuración global**.

    Solo los administradores ven esta pestaña.

La pestaña tiene tres partes: las **plazas** ocupadas, arriba; las **Cuentas**; los **Enlaces de cuenta**. Después de cada cambio recarga sus listas: siempre muestra lo que el servidor tiene.

!!! tip "💻 En un servidor sin navegador"

    La [línea de comandos](../cli_tools/index.md) hace la mayoría de estas cosas, en el servidor, en la carpeta de LibreFolio:

    ```bash
    pipenv run ./dev.py user invite
    pipenv run ./dev.py user reset-link <username>
    pipenv run ./dev.py user deactivate <username>
    pipenv run ./dev.py user activate <username>
    pipenv run ./dev.py user promote <username>
    pipenv run ./dev.py user demote <username>
    pipenv run ./dev.py user reset-onboarding <username>
    ```

    Con Docker, el comando se ejecuta en el contenedor: «Dónde ejecutar los comandos» en [Herramientas de línea de comandos](../cli_tools/index.md).
    La línea de comandos también omite el límite de usuarios. No puede eliminar una cuenta ni revocar una invitación.

---

## 🔗 Relacionado {: #related }

- 📝 **[Variables de entorno](../configuration_accounts/sign_ups.md#accounts)** — «Cuentas y registros»: `LIBREFOLIO_MAX_USERS`, `LIBREFOLIO_REGISTRATION` y `LIBREFOLIO_PUBLIC_URL`
- ⚙️ **[Configuración global](../settings/index.md)** — «Quién puede registrarse»: la configuración **Registro**
- 🛠️ **[Herramientas de línea de comandos](../cli_tools/index.md)** — «Gestionar usuarios»: la mayoría de estas tareas, sin navegador
- 👤 **[Perfil](../../user/settings/profile/index.md)** — Tu propia cuenta y cómo eliminarla
- 🧑‍💻 Para desarrolladores: **[API de administración](../../developer/architecture/access_control/admin_api.md#admin-user-api)** y **[Componentes de configuración](../../developer/frontend/components/features/settings/users.md#userstab)**
