# 👥 Configuración: Cuentas y búsqueda de activos

Quién puede **darse de alta** en tu LibreFolio, cuántas cuentas puede alojar, el límite de inicios de sesión fallidos,
el **administrador inicial** y el acceso con **tu propio proveedor**; después, las opciones de la búsqueda de activos: qué proveedores están activos, su orden en
los resultados y la búsqueda web opcional.

- **Dónde escribirlo**: en el archivo `.env` de LibreFolio ([Configuración](../configuration/index.md), la primera página de la guía,
  explica el archivo y sus otras opciones). Después, reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
- **Desde dentro de la aplicación**: las opciones correspondientes están en la [Configuración global](../settings/index.md)
  (**Configuración › Administración**). Una variable establecida prevalece: cada página indica cómo.

| Página | Qué establece |
| --- | --- |
| 👥 [Cuentas y altas](sign_ups.md) | Quién puede darse de alta, el límite de cuentas, los valores predeterminados de una nueva cuenta, la dirección de los enlaces |
| 📏 [Cuando la instancia está llena](user_limit.md) | Qué ocurre al alcanzar el límite de cuentas y cuando las cuentas activas lo superan |
| 🚦 [Inicios de sesión fallidos](login_limit.md) | El límite que frena los intentos de adivinar contraseñas, su funcionamiento detrás de un proxy y cómo desactivarlo |
| 👑 [El administrador inicial](initial_admin.md) | Un administrador creado en el primer arranque, con un enlace de configuración |
| 🪪 [Acceso con tu propio proveedor (SSO)](sso.md) | El botón que deja entrar con tu servidor de acceso, sus variables, qué comprobar cuando no funciona |
| 🧩 [SSO: ejemplos por proveedor](sso_examples.md) | Authelia, Authentik, Keycloak, Rauthy y Pocket ID, paso a paso |
| 👥 [SSO: quién entra desde el proveedor](sso_people.md) | Cuentas nuevas, direcciones de correo, personas que se van, otro proveedor |
| 🔑 [Reservar o desactivar la contraseña](password_login.md) | Quién puede seguir usando una contraseña junto al proveedor, y cómo volver a entrar |
| 🔌 [Orden de búsqueda y proveedores activos](providers.md) | Qué proveedores mantiene una instancia y cuáles aparecen primero en la búsqueda |
| 🔎 [Búsqueda web de nuevos activos](web_search.md) | La búsqueda web que encuentra la página de un activo cuando ningún proveedor la encuentra |

---

## 🔗 Relacionado {: #related }

- 📄 **[Configuración](../configuration/index.md)** — Crear el archivo `.env`, opciones principales, parámetros establecidos por las herramientas, …
- 📄 **[Configuración: Secretos y configuración de plugins](../configuration_secrets/index.md)** — Secretos, configuración de plugins
- 📄 **[Configuración: Comprobaciones y protecciones](../configuration_security/index.md)** — Comprobaciones de inicio, protecciones del navegador, detención del servidor
