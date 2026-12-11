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

    Esta página explica cómo configurar el correo electrónico: dónde está la configuración y sus variables. El resto de la guía:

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

---

## 📋 Las variables {: #variables }

**En `.env`**, sección `# Email`. `.env.example` las enumera, comentadas: copia las líneas que necesites.

| Variable | Valor predeterminado | Valores aceptados |
| --- | --- | --- |
| `LIBREFOLIO_SMTP_HOST` | _sin establecer_: correo desactivado | El servidor SMTP: un nombre de host, como `smtp.example.com`, o una dirección IP, y nada más: ni `smtp://`, ni `user@`, ni `:587`, ni una ruta. Una dirección IPv6 sin corchetes, como `fd00::25`. |
| `LIBREFOLIO_SMTP_TLS` | `starttls` | `starttls`, `tls` o `none`, en mayúsculas o no: [Modos de cifrado](#encryption-modes). |
| `LIBREFOLIO_SMTP_PORT` | `587` con `starttls`, `465` con `tls`, `25` con `none` | Un número entero de 1 a 65535. Establécelo solo si el servidor usa un puerto distinto del de su modo. |
| `LIBREFOLIO_SMTP_USER` | _sin establecer_: sin inicio de sesión | El usuario de tu cuenta en el servidor SMTP. |
| `LIBREFOLIO_SMTP_PASSWORD` | _sin establecer_ | La contraseña de ese usuario, usada exactamente tal como se escribe, incluidos los espacios. O `LIBREFOLIO_SMTP_PASSWORD_FILE`: la ruta de un archivo que la contiene. |
| `LIBREFOLIO_SMTP_FROM` | _obligatorio_ con un servidor | El remitente: una dirección, con un nombre o sin él, como `LibreFolio <noreply@example.com>` o `noreply@example.com`. |
| `LIBREFOLIO_SMTP_REPLY_TO` | _sin establecer_: las respuestas van al remitente | La dirección a la que van las respuestas. |
| `LIBREFOLIO_SMTP_MAX_PER_HOUR` | `50` | Cuántos correos puede enviar LibreFolio en una hora, por proceso del servidor: un número entero, como mínimo 1. |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | `20` | Cuántos correos de registro puede activar una dirección de cliente en una hora, por proceso del servidor: un número entero, como mínimo 1. Superado el límite, las cuentas nuevas se crean y esperan, pero sus correos quedan retenidos: [Límites de los correos de verificación](../email_flows/verification_limits.md#verification-limits). No es una variable SMTP (su nombre no empieza por `LIBREFOLIO_SMTP_`), pero se comprueba junto con ellas y solo se lee cuando hay un servidor establecido. |

- **Vacío es lo mismo que sin establecer**: un valor vacío, o que solo contiene espacios, cuenta como no establecido.
- **El inicio de sesión va en pareja**: `LIBREFOLIO_SMTP_USER` junto con una contraseña, o ninguno de los dos para un servidor que
  acepta correo sin inicio de sesión.
- **La contraseña en un archivo**: `LIBREFOLIO_SMTP_PASSWORD_FILE` sigue las reglas de [Secretos en archivos](../configuration_secrets/secrets.md#secret-files).
  La contraseña es el texto del archivo tal cual, sean cuales sean los caracteres que contenga, sin los saltos de línea del
  final. Establece solo una de las dos: si ambas están establecidas, gana `LIBREFOLIO_SMTP_PASSWORD`, el archivo se
  ignora y el registro de inicio contiene una advertencia. A diferencia de `JWT_SECRET_FILE`, un archivo de contraseña que
  no se puede leer no detiene el servidor: el correo electrónico permanece desactivado hasta que se corrija.
- **Los límites por hora se cuentan por proceso del servidor**, durante los últimos 60 minutos, en memoria:
  tanto `LIBREFOLIO_SMTP_MAX_PER_HOUR` como `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS`. Un reinicio
  vuelve a empezar desde cero. `./dev.py server --workers 4` ejecuta cuatro procesos, cada uno con su propio recuento:
  la instancia puede enviar hasta cuatro veces el límite ([Iniciar el servidor](../cli_tools/server.md#start-the-server)).
  La imagen de Docker ejecuta un único proceso.

### 🔑 Modos de cifrado {: #encryption-modes }

| `LIBREFOLIO_SMTP_TLS` | Qué hace | Puerto habitual |
| --- | --- | --- |
| `starttls` (predeterminado) | Se conecta y luego cambia a cifrado antes de enviar nada. Se rechaza un servidor que no lo ofrezca: nada sale en claro. | 587 |
| `tls` | Cifrado desde el primer byte, también llamado SSL/TLS o SMTPS. | 465 |
| `none` | Sin cifrado: los mensajes, los enlaces y la contraseña viajan en claro. Solo para un relé en la misma máquina o en tu red local. | 25 |

- Con `starttls` y `tls`, LibreFolio comprueba el certificado del servidor: debe ser válido y estar emitido para el
  nombre de `LIBREFOLIO_SMTP_HOST`. Escribe el nombre para el que se emitió el certificado, normalmente no la dirección IP.
- El puerto sigue al modo, no al contrario: `LIBREFOLIO_SMTP_PORT=465` por sí solo mantiene `starttls`, que un
  servidor en el puerto 465 no espera. Para el puerto 465, establece `LIBREFOLIO_SMTP_TLS=tls`.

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
