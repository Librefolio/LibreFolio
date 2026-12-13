# 📧 Correo electrónico

LibreFolio envía correo electrónico a través de un servidor SMTP que indicas en unas pocas variables de entorno.
El correo electrónico es **opcional**: sin él nada cambia, no se envía nada y los enlaces de invitación y
de restablecimiento de contraseña se copian a mano.

Qué envía LibreFolio:

- **Un correo de prueba**, que un administrador envía a su propia dirección desde
  **Configuración › Administración › Correo**.
- **Los enlaces de invitación y de restablecimiento de contraseña creados por un administrador**, con **Enviar por correo** en
  sus diálogos: [Enlaces enviados por un administrador](../email_flows/admin_links.md#admin-links).
- **Un enlace de restablecimiento para una contraseña olvidada**, a quien lo pida desde la página de
  inicio de sesión: [Contraseñas olvidadas](../email_flows/forgot_password.md#forgot-password).
- **El enlace de configuración del administrador inicial**, una sola vez, cuando LibreFolio crea ese administrador
  a partir de `LIBREFOLIO_ADMIN_EMAIL` y genera el enlace por sí mismo: [El administrador inicial](../configuration_accounts/initial_admin.md#initial-admin).
- **Un enlace para confirmar la dirección de correo de una cuenta nueva**, cuando **Verificación Email Requerida** está
  activada: [Verificación de correo electrónico](../email_flows/verification.md#verification).
- **Un aviso a la dirección anterior y una confirmación a la nueva** cuando alguien cambia la dirección de correo de su cuenta:
  [Cambios de dirección de correo](../email_flows/email_change.md#email-change-notice).

Los correos con un enlace también necesitan `LIBREFOLIO_PUBLIC_URL`: [Correos con un enlace](../email_flows/public_url.md#public-url).

Para configurar el correo electrónico:

1. **En el `.env` de LibreFolio**, sección `# Email`: escribe las variables `LIBREFOLIO_SMTP_*`, al menos el servidor y el
   remitente, más el usuario cuando el servidor pida uno. Copia el [ejemplo](examples.md#examples) de tu caso.
2. **En el mismo `.env`**, para los correos con un enlace: `LIBREFOLIO_PUBLIC_URL` ([Correos con un enlace](../email_flows/public_url.md#public-url)).
3. **Desde un terminal**: reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
4. **En LibreFolio**, **Configuración › Administración › Correo**: el estado indica **Listo**. Envíate
   un [correo de prueba](email_tab.md#test-email).

!!! info "📚 Esta guía se divide en varias páginas"

    Esta página explica cómo configurar el correo electrónico: dónde está la configuración. El resto de la guía:

    - [Ejemplos por servidor](examples.md): un secreto de Docker, un proveedor de correo, Gmail, un relay local.
    - [La pestaña Correo](email_tab.md): el estado, la dirección de los enlaces enviados por correo y el correo de prueba.
    - [Correo electrónico: enlaces y mensajes](../email_flows/index.md): los correos con un enlace, las contraseñas olvidadas, sus límites, la verificación de correo electrónico y el aviso de cambio de dirección.
    - [Correo electrónico: cuando no funciona](../email_troubleshooting/index.md): los errores, lo que dice el registro y las notas de seguridad de la configuración SMTP.

---

## 🔐 Dónde se encuentra la configuración {: #where-it-lives }

**Solo en variables de entorno**, escritas en `.env` como las demás [opciones](../configuration/index.md): `./dev.py` y
Docker Compose (`env_file: .env`) se las pasan al servidor. La contraseña también puede ir en un archivo de secretos.

- **Nunca se almacena.** No está en la base de datos, y una copia de seguridad de LibreFolio no la contiene: conserva tu propia copia de
  `.env` y del archivo de contraseña.
- **Nunca se muestra.** Ninguna página de la interfaz muestra el servidor, el puerto, el usuario, el remitente ni la contraseña.
  [Configuración › Administración › Correo](email_tab.md#email-tab) indica si el correo electrónico funciona y, si no, qué variable
  hay que corregir; de los valores `LIBREFOLIO_SMTP_*`, solo muestra el límite por hora.
- **Público: solo si el correo electrónico está listo.** `/api/v1/system/instance`, que puede leer cualquiera que acceda al servidor,
  indica `"available": true` cuando el estado es **Listo** y `"links": true` cuando, además, los correos pueden
  llevar un enlace ([Correos con un enlace](../email_flows/public_url.md#public-url)). Nada más.
- **Reinicia después de un cambio.** Con Docker Compose, ejecuta `docker compose up -d`.

Para desactivar el correo electrónico: **en `.env`** elimina `LIBREFOLIO_SMTP_HOST` o déjala vacía y, después, reinicia. Las demás
variables pueden quedarse: sin un servidor, LibreFolio las ignora.

Cada variable, su valor por defecto y los valores que acepta: [Configuración › Correo electrónico](../configuration/email.md#email-variables).

---

## 🔗 Relacionado {: #related }

- 📄 **[Correo electrónico: enlaces y mensajes](../email_flows/index.md)** — Correos con un enlace, enlaces enviados por un administrador, contraseñas olvidadas, …
- 📄 **[Correo electrónico: cuando no funciona](../email_troubleshooting/index.md)** — Cuando no funciona, notas de seguridad
- 📝 **[Configuración](../configuration/index.md)** — El archivo `.env` y sus opciones principales, y
  `LIBREFOLIO_PUBLIC_URL`
- 🔐 **[Configuración: secretos y configuración de plugins](../configuration_secrets/index.md)** — Secretos en archivos,
  como la contraseña SMTP
- 🩺 **[Configuración: comprobaciones y protecciones](../configuration_security/index.md)** — Las comprobaciones de arranque
- ⚙️ **[Configuración Global](../settings/index.md)** — El interruptor **Verificación Email Requerida**
- 👥 **[Usuarios e invitaciones](../users/index.md)** — Cuentas en espera y cómo dejar entrar a una
- 🛠️ **[Herramientas de línea de comandos](../cli_tools/index.md)** — Enlaces de invitación y de restablecimiento de contraseña desde la línea
  de comandos
- 🐳 **[Docker avanzado](../docker_advanced/index.md)** — El archivo Compose y el usuario que ejecuta LibreFolio
  en el contenedor
- 📂 **[Estructura del sistema de archivos](../filesystem.md)** — Dónde se guarda el registro
- 👤 **[Perfil](../../user/settings/profile/index.md)** — La dirección de correo de tu cuenta
- 🧑‍💻 Para desarrolladores: **[Servicio de correo electrónico (SMTP)](../../developer/backend/email/index.md)** — Cómo funciona el servicio
  por dentro
