# 📤 Errores de envío {: #sending-errors }

El correo de prueba, en **Configuración › Administración › Correo electrónico**, indica por qué no salió.
La respuesta exacta del servidor está en el registro ([Qué dice el registro](logs.md#logs)).

Un correo pasa por estos pasos, y el primero que falla da el código:

```mermaid
flowchart LR
    C["Conexión<br>CONNECTION_FAILED"] --> T["Cifrado<br>TLS_FAILED"]
    T --> A["Inicio de sesión<br>AUTH_FAILED"]
    A --> S["Remitente<br>SENDER_REFUSED"]
    S --> R["Destinatario<br>RECIPIENT_REFUSED"]
    R --> M["Mensaje<br>SEND_FAILED"]
```

Así, el código también dice hasta dónde llegó LibreFolio: con `TLS_FAILED` se alcanzó el servidor. `TIMEOUT` puede aparecer en cualquier paso.

| Lo que ves (correo de prueba) | Código | Por qué | Qué hacer — dónde |
| --- | --- | --- | --- |
| LibreFolio no puede llegar al servidor SMTP… | `CONNECTION_FAILED` | Nombre del servidor, puerto o cortafuegos. El nombre se resuelve desde donde se ejecuta LibreFolio: en un contenedor, `localhost` es el propio contenedor | **`.env`**: `LIBREFOLIO_SMTP_HOST`, `LIBREFOLIO_SMTP_PORT`. **Red**: un cortafuegos que rechaza la conexión. |
| La conexión segura falló… | `TLS_FAILED` | El modo y el puerto no encajan; con `starttls` el servidor no ofrece cifrado; el certificado no es válido o no está emitido para el nombre en `LIBREFOLIO_SMTP_HOST` (autofirmado, o una IP en lugar del nombre, falla) | **`.env`**: `starttls` con 587, `tls` con 465; en `LIBREFOLIO_SMTP_HOST` el nombre del certificado. **Servidor SMTP**: un certificado válido. |
| El servidor SMTP rechazó el inicio de sesión… | `AUTH_FAILED` | Usuario o contraseña incorrectos. Un servidor que no admite inicio de sesión rechaza el intento | **`.env`**: usuario y contraseña; con un proveedor, una contraseña de aplicación. Servidor sin inicio de sesión: elimina ambos. |
| El servidor SMTP rechazó la dirección del remitente… | `SENDER_REFUSED` | El servidor solo acepta las direcciones con las que tu cuenta puede enviar. Sin usuario, puede que siga exigiendo un inicio de sesión | **`.env`**: en `LIBREFOLIO_SMTP_FROM` una de esas direcciones, o añade el inicio de sesión. |
| El servidor SMTP rechazó tu dirección. | `RECIPIENT_REFUSED` | El correo de tu cuenta. Sin inicio de sesión, un servidor puede rechazar la retransmisión a otros dominios: la respuesta en el registro lo indica | **Interfaz**: tu dirección en [Perfil](../../user/settings/profile/index.md). **Servidor SMTP**: la retransmisión. |
| El servidor SMTP no respondió a tiempo. | `TIMEOUT` | Superados los 20 segundos que LibreFolio espera en cada paso: un cortafuegos que deja caer la conexión sin rechazarla, o `starttls` en el puerto 465 | **`.env`**: el par modo/puerto. **Red**: el cortafuegos. |
| El servidor SMTP no aceptó el mensaje. | `SEND_FAILED` | El servidor rechazó el propio mensaje. Las letras no ASCII antes de `@`, como `zoë@example.com`, necesitan SMTPUTF8: sin ello, el correo nunca sale de LibreFolio y el registro informa de `SMTPNotSupportedError` | **Registro**: la respuesta del servidor indica por qué. **Servidor SMTP**: SMTPUTF8, o una dirección ASCII. |
| Se alcanzó el límite por hora de … correos… (estado), o se alcanzó el límite de correos por hora: vuelve a intentarlo en … min. (prueba) | `EMAIL_RATE_LIMITED` | Se alcanzó el máximo por hora | Espera los minutos indicados. Para más, **`.env`**: aumenta `LIBREFOLIO_SMTP_MAX_PER_HOUR` y reinicia. |
| El correo está desactivado o no funciona en esta instancia. | `EMAIL_UNAVAILABLE` | La configuración cambió desde que cargaste la pestaña, por ejemplo tras un reinicio | **Interfaz**: recarga la pestaña: muestra el estado y su problema. |
| La dirección de tu cuenta no es una dirección de correo válida. | `EMAIL_RECIPIENT_INVALID` | El correo de tu cuenta | **Interfaz**: corrígela en [Perfil](../../user/settings/profile/index.md). |
| No se pudo enviar el correo de prueba. | — | No hay una respuesta conocida, por ejemplo un error de red | Recarga la página y consulta el **registro**. |
| Correo de prueba enviado a tu dirección…, pero no llega nada | — | El servidor lo aceptó: a partir de ahí, la entrega es su trabajo. Un remitente de un dominio que no autoriza a ese servidor puede ser rechazado o acabar en spam por el camino | Carpeta de spam, luego los **registros del servidor o del proveedor**. |

**No se pudo leer el estado del correo.**: la pestaña no llegó al servidor. Recarga; si persiste, consulta el registro.

**Enviar por correo electrónico**, en los diálogos de invitación y restablecimiento, indica por qué no salió un enlace:

| Lo que ves (diálogo) | Código | Por qué | Qué hacer — dónde |
| --- | --- | --- | --- |
| El correo está desactivado o no funciona en esta instancia. | `EMAIL_UNAVAILABLE` | La configuración cambió desde que abriste el diálogo, por ejemplo tras un reinicio | **Interfaz**: [Configuración › Administración › Correo electrónico](../email/email_tab.md#email-tab). |
| Los correos no pueden llevar enlaces: LIBREFOLIO_PUBLIC_URL no está definido, o no puede iniciar un enlace. | `EMAIL_LINKS_UNAVAILABLE` | Falta el inicio de los enlaces | **`.env`**: define `LIBREFOLIO_PUBLIC_URL`, luego reinicia ([Correos con un enlace](../email_flows/public_url.md#public-url)). |
| Este enlace ya no funciona: crea uno nuevo. | `EMAIL_LINK_INVALID` | Enlace caducado, usado o revocado | **Interfaz**: crea un enlace nuevo y envía ese. |
| La cuenta no está activa: actívala antes de enviarle un enlace de restablecimiento. | `EMAIL_ACCOUNT_INACTIVE` | Cuenta desactivada | **Interfaz**: **Reactivar** en [Usuarios e invitaciones](../users/accounts.md#actions); o **línea de comandos**: `user activate` ([CLI](../cli_tools/index.md)). Luego envía el enlace de nuevo. |
| Introduce la dirección a la que enviar la invitación. | `EMAIL_RECIPIENT_REQUIRED` | La invitación no contiene ninguna dirección | **Interfaz**: escribe una en **Enviar a**. |
| Esta no es una dirección de correo válida. | `EMAIL_RECIPIENT_INVALID` | Dirección no válida. Para un restablecimiento, es la de la propia cuenta | **Interfaz**: corrige **Enviar a**. Para el restablecimiento, copia el enlace en su lugar. |
| Se alcanzó el límite de correos por hora: vuelve a intentarlo en … min. | `EMAIL_RATE_LIMITED` | Se alcanzó el máximo por hora | Espera los minutos indicados. Para más, **`.env`**: aumenta `LIBREFOLIO_SMTP_MAX_PER_HOUR` y reinicia. |
| El servidor SMTP rechazó la dirección del destinatario. | `RECIPIENT_REFUSED` | La dirección del enlace: **Enviar a** para una invitación, el correo de la cuenta para un restablecimiento. Sin inicio de sesión, un servidor puede rechazar la retransmisión a otros dominios | **Interfaz**: la dirección. **Registro**: la respuesta del servidor. **Servidor SMTP**: la retransmisión. |
| Los demás mensajes del correo de prueba | `CONNECTION_FAILED`, `TLS_FAILED`, `AUTH_FAILED`, … | Como en la tabla anterior | Como en la tabla anterior. |
| No se pudo enviar el correo. | — | No hay una respuesta conocida, por ejemplo un error de red | Recarga la página y consulta el **registro**. |

`EMAIL_RECIPIENT_NOT_ALLOWED` (otra dirección para un enlace de restablecimiento) solo proviene de la API: el diálogo nunca lo devuelve.
