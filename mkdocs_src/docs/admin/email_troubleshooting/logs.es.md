# 📜 Qué dice el registro {: #logs }

**Dónde leerlo:**

| Instalación | Comando o archivo |
| --- | --- |
| Docker | `docker compose logs librefolio` |
| En el host | `logs/librefolio.log` en la carpeta de datos ([Estructura del sistema de archivos](../filesystem.md)); el servidor también lo imprime en la consola |

En cada arranque, justo después de `Starting LibreFolio`, el servidor comprueba la configuración, incluido el correo ([Comprobaciones de arranque](../configuration_security/startup_checks.md#startup-checks)). Ninguna de estas comprobaciones detiene el arranque:

- una configuración que no se puede usar: las dos primeras líneas de abajo;
- `none` hacia un servidor fuera de tu red local: una línea;
- `LIBREFOLIO_PUBLIC_URL` ausente o no válido: una línea.

Las mismas tres comprobaciones están en **Configuración › Administración › Seguridad** y se leen de nuevo cuando lo solicitas; un hallazgo enlaza a la [pestaña Correo electrónico](../email/email_tab.md#email-tab) (consulta «Seguridad» en [Configuración global](../settings/security_tab.md)).

**Arranque y envío**

| El registro dice | Nivel | Cuándo |
| --- | --- | --- |
| `Email configuration cannot be used: email stays off` | `error` | Una variable no se puede usar. Una vez por proceso del servidor, al arrancar, con `variable`, `problem` (el código) y `reason`: la regla que incumple, o por qué no se puede leer el archivo de contraseña. |
| `LIBREFOLIO_SMTP_… cannot be used (SMTP_…): email stays off until it is fixed` | `error` | Al arrancar, después de la línea anterior, con `check` establecido en `email.smtp`: las comprobaciones de arranque informan del mismo problema. |
| `LIBREFOLIO_SMTP_TLS=none with …: emails, their links and the SMTP password travel unencrypted; use starttls or tls` | `warning` | Al arrancar, con `check` establecido en `email.smtp_encryption`: `none` hacia un servidor fuera de tu red local, que la línea nombra ([Notas de seguridad](security.md#security)). |
| `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` | `info` | Al arrancar, con `check` establecido en `email.links`: el correo funciona, pero `LIBREFOLIO_PUBLIC_URL` no está definido ([Correos con un enlace](../email_flows/public_url.md#public-url)). |
| `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` | `warning` | Al arrancar, con `check` establecido en `email.links`: el correo funciona, pero la variable no puede iniciar un enlace ([Correos con un enlace](../email_flows/public_url.md#public-url)). |
| `Email sent` | `info` | El servidor aceptó un correo; `kind` indica cuál: `test`, `invite`, `password_reset`, `email_verification`, `admin_setup` (el enlace de configuración del administrador inicial), `email_changed`, `email_change_confirmation` (la nueva dirección del propietario), `email_change_request` (un cambio solicitado desde Perfil: la confirmación y el aviso), `instance_restored` (al propietario de una instancia gestionada que [conservó la contraseña de la copia de seguridad](../backup_restore/restore_app.md#restore-owner)) o, con un [proveedor de acceso](../configuration_accounts/sso.md#sso), `provider_sign_in` y `no_way_in` (las respuestas a una contraseña olvidada), `provider_linked` (se vinculó una cuenta) y `provider_email_changed` (la dirección cambió allí). |
| `Email not sent` | `warning` | El servidor rechazó el correo o no respondió: `code`, como en [Errores de envío](sending.md#sending-errors), y `detail`, la respuesta del propio servidor, la pista más precisa. |
| `Email not sent: the hourly limit of the instance is reached` | `warning` | El límite por hora detuvo un correo; `retry_after` está en segundos. |
| `Test email sent by an administrator` | `info` | Salió un correo de prueba, con `admin_id` y `language`. |
| `Link emailed by an administrator` | `info` | Un administrador envió un enlace por correo: `admin_id`, `purpose` (`invite` o `password_reset`), `token_id`, el `user_id` de la cuenta para un enlace de restablecimiento, y `language`. |

**Contraseñas olvidadas**

| El registro dice | Nivel | Cuándo |
| --- | --- | --- |
| `Forgotten password: reset link emailed` | `info` | Salió un enlace de restablecimiento: `user_id`, `token_id` y `language`. |
| `Forgotten password: no active account matches, nothing sent` | `info` | Ninguna cuenta activa tiene ese nombre de usuario o dirección de correo. Lo que se escribió nunca se registra. |
| `Forgotten password: the account had a reset link moments ago, nothing sent` | `info` | Los límites de la cuenta: un enlace de restablecimiento hace menos de 5 minutos, o 3 en la última hora; con `user_id`. |
| `Forgotten password: an administrator's reset link is still live, nothing sent` | `info` | Una solicitud nunca cancela un enlace dado por un administrador; con `user_id`. |
| `Forgotten password: the hourly limit of the instance is reached, nothing sent` | `warning` | Se alcanzó el límite por hora después de la respuesta; con `user_id`. |
| `Forgotten password: the mailbox had reset emails moments ago, nothing sent` | `info` | Ese buzón ya había tenido 3 correos de restablecimiento en la última hora, incluidos los que no salieron; con `user_id`. |
| `Forgotten password: another request won the race, nothing sent` | `info` | Dos solicitudes para la cuenta al mismo tiempo: la otra envía el correo; con `user_id`. |
| `Forgotten password: the client address had its emails moments ago, nothing sent` | `info` | La dirección del cliente ha agotado sus `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` correos (20 por defecto) en la última hora; el enlace recién creado se descarta; con `user_id`. |
| `Forgotten password: the account cannot use a password here, told to use the sign-in provider` | `info` | Sin enlace de restablecimiento: el correo dice que entre desde el [proveedor](../configuration_accounts/sso.md#sso); con `user_id` y `language`. |
| `Forgotten password: the account has no way in, told to ask an administrator` | `info` | La cuenta no tiene ni contraseña ni vínculo con el proveedor: el correo dice a quién preguntar; con `user_id` y `language`. |
| `Forgotten password: the account cannot use a password here, nothing sent` | `info` | La cuenta tiene una contraseña [cerrada](../configuration_accounts/password_login.md#password-login) y ningún vínculo con el proveedor; con `user_id`. |
| `Forgotten password: no email sent` | `warning` | El correo o `LIBREFOLIO_PUBLIC_URL` dejó de funcionar después de la respuesta, o se rechazó el correo: `reason` y `code` indican cuál. El enlace creado se revoca. |
| `Forgotten password: the request failed` | `error` | Un error inesperado, con su tipo en `error` y nada más: ningún detalle de la solicitud llega al registro. |

Cada enlace de restablecimiento también deja una línea `Password reset link created`, con `user_id`, `token_id` y, si lo creó un administrador, `created_by_user_id`.

**Verificación de correo electrónico**

| El registro dice | Nivel | Cuándo |
| --- | --- | --- |
| `Registration waits for email verification` | `info` | Una cuenta nueva espera su enlace; con `user_id`. La línea `User registered` de esa misma alta tiene `waits_for_email` establecido en true. |
| `Verification email held: address limit or instance budget reached` | `info` | La dirección ya había recibido sus `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` correos (20 por defecto) en la última hora, o el límite por hora de la instancia está agotado: la cuenta espera sin su correo, y la página de inicio de sesión se lo indica a su propietario; con `user_id`. |
| `Verification link emailed` | `info` | Salió un enlace de verificación: `user_id`, `token_id` y `language`. |
| `Verification email: not sent` | `warning` | El correo de un alta no salió: `reason` y `code` indican por qué. La página había dicho que el correo estaba en camino: solo esta línea dice que no salió. La cuenta sigue esperando; el propietario puede solicitar el enlace de nuevo. |
| `Email verified by the sign-in provider` | `info` | Una cuenta que esperaba su enlace entró desde el [proveedor](../configuration_accounts/sso.md#sso), que ya había verificado la dirección; con `user_id`. |
| `Verification email: the account no longer waits, nothing sent` | `info` | Un administrador activó, desactivó o eliminó la cuenta antes de que saliera el correo; con `user_id`. |
| `Verification email: the request failed` | `error` | Un error inesperado, con su tipo en `error` y el `user_id`, nada más. |
| `Login refused: email not verified` | `info` | Una cuenta en espera inició sesión con la contraseña correcta; con `user_id`. |
| `Verification resend refused: wrong credentials` | `warning` | Solicitud de un nuevo enlace de verificación con una contraseña incorrecta, o para una cuenta que no existe. Ni lo que se escribió ni la dirección se registran. |
| `Email verified` | `info` | El propietario confirmó en la página del enlace: la cuenta está activa; `user_id` y `token_id`. |
| `Email verification refused: the link's email did not go out` | `info` | Confirmación con un enlace cuyo correo LibreFolio contó como no enviado: la cuenta sigue esperando, y **Enviar el enlace de nuevo** funciona. |
| `Email verification refused: the link was sent to another address` | `info` | La dirección de la cuenta cambió después de enviarse el enlace: ese enlace deja de funcionar. |

**Cambio de dirección de correo electrónico**

| El registro dice | Nivel | Cuándo |
| --- | --- | --- |
| `The instance owner's link was not sent: repair the email and run user owner-link` | `warning` | En una instancia gestionada, el enlace para la nueva dirección del propietario, o para su contraseña tras una restauración, no salió: `reason` dice por qué ([Enviar de nuevo el enlace del propietario](../users/command_line/owner_link.md#owner-link)). El enlace no está en la línea. |
| `Notice of the restore emailed to the instance owner` | `info` | En una instancia gestionada, el propietario [conservó la contraseña de la copia de seguridad](../backup_restore/restore_app.md#restore-owner): el correo que lo dice salió. Con `user_id`. |
| `The notice of the restore was not sent to the instance owner` | `warning` | Ese correo no salió: `reason` y `code` dicen por qué. La restauración está hecha, y la contraseña funciona. |
| `Email change notice sent to the previous address` | `info` | El aviso fue a la dirección anterior. La línea tiene `user_id` y `language`, pero ninguna de las dos direcciones. |
| `Email change notice sent to the new address` | `info` | La confirmación fue a la nueva dirección. La línea tiene `user_id` y `language`, pero ninguna de las dos direcciones. |
| `Email change notice: email is off, nothing sent` | `info` | El correo está desactivado: no hay nada que enviar y nada va mal. |
| `Email change notice: past its limits, nothing sent` | `info` | La cuenta ya había tenido 3 cambios con correos en la última hora: el cambio se realizó, sus dos correos no. Con `user_id`. |
| `Email change notice: the previous mailbox is past its limit, not sent there` | `info` | El buzón anterior ya había tenido 3 de estos correos en la última hora: el aviso no salió, la confirmación a la nueva dirección todavía puede. Con `user_id`. |
| `Email change notice: the new mailbox is past its limit, not sent there` | `info` | Lo mismo, para el nuevo buzón y su confirmación. Con `user_id`. |
| `Email change notice: the account no longer exists, nothing sent` | `info` | La cuenta se eliminó antes de que saliera el correo. |
| `Email change notice: not sent` | `warning` | El correo está configurado pero no se puede usar ahora, se alcanzó el límite por hora, una dirección no es una sola dirección simple, o el envío falló: `reason` y `code` indican cuál, y `recipient` (`previous` o `new`) cuál de los dos correos, cuando es uno de ellos. |
| `Email change notice: the request failed` | `error` | Un error inesperado, con su tipo en `error` y el `user_id`, nada más. |

**Cuenta vinculada al proveedor de acceso**

El aviso que dice a una cuenta que se ha vinculado al [proveedor](../configuration_accounts/sso.md#sso). El vínculo permanece, pase lo que pase con su correo.

| El registro dice | Nivel | Cuándo |
| --- | --- | --- |
| `Link notice sent` | `info` | El aviso salió; con `user_id` y `language`. |
| `Link notice: email is off, nothing sent` | `info` | El correo electrónico está desactivado: nada que enviar, nada malo. |
| `Link notice: the account no longer exists, nothing sent` | `info` | La cuenta se eliminó antes de que saliera el correo. |
| `Link notice: the mailbox is past its limit, nothing sent` | `info` | El buzón ya recibió sus correos de la hora; con `user_id`. |
| `Link notice: not sent` | `warning` | El correo no se puede usar ahora, o el envío falló: `reason` y `code` dicen cuál. |
| `Link notice: the request failed` | `error` | Un error inesperado, con su tipo en `error` y el `user_id`, nada más. |

Ninguna de estas líneas contiene:

- la contraseña SMTP, el contenido de un correo, un enlace o su parte secreta;
- lo que alguien escribió para solicitar un enlace de restablecimiento o verificación;
- la dirección completa del destinatario: solo su dominio, en `recipient_domain`.

La respuesta del servidor también se enmascara, porque a menudo cita la dirección rechazada: `550 5.1.1 <***@example.com>: Recipient address rejected`.
Las líneas de un cambio de correo no nombran ni la dirección anterior ni la nueva.
