# 📧 Correo electrónico {: #email-variables }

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
