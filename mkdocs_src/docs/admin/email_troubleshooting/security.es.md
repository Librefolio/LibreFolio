# 🔒 Notas de seguridad {: #security }

- **`starttls` nunca recurre a texto plano.** Un servidor que no ofrece cifrado no recibe ni la contraseña ni el mensaje: el correo de prueba falla con `TLS_FAILED`.
- **El certificado siempre se comprueba**, con `starttls` y con `tls`: ninguna opción lo omite.
- **`none` envía todo en claro**: mensajes, enlaces y la contraseña SMTP. Úsalo solo para un servidor de retransmisión en tu propia máquina o red.

    Hacia cualquier otro servidor, Configuración › Administración › Correo electrónico muestra una advertencia: *Los correos electrónicos, sus enlaces y la contraseña SMTP viajan sin cifrar a un servidor fuera de la red local*; el registro de arranque también tiene una ([Qué dice el registro](logs.md#logs)).
- **Guarda la contraseña en un archivo secreto** (`LIBREFOLIO_SMTP_PASSWORD_FILE`) que solo el usuario que ejecuta LibreFolio pueda leer, fuera de `.env` y de la carpeta de datos. Usa una contraseña de aplicación, o una cuenta solo para LibreFolio, que puedas revocar por separado.
- **Los enlaces provienen solo de `LIBREFOLIO_PUBLIC_URL`**, nunca de una solicitud: nadie puede hacer que LibreFolio envíe a uno de tus usuarios un enlace a un sitio de terceros ([Correos con un enlace](../email_flows/public_url.md#public-url)).
- **Un enlace de verificación va solo a la dirección de la propia cuenta**, y nadie lo ve, incluido el administrador. **Enviar el enlace de nuevo** pide la contraseña de la cuenta, como el inicio de sesión, y un enlace nuevo desactiva los anteriores.
- **Los nombres se mantienen en una sola línea.** El nombre de usuario, el nombre de quien invita y el nombre de la instancia van en un correo en una sola línea: los caracteres de control y los saltos de línea se convierten en espacios, los controles bidireccionales se eliminan. Un nombre de usuario manipulado no puede añadir líneas a un correo ni disfrazar su texto.
- **Ninguna palabra de un desconocido en un correo.** El restablecimiento de contraseña, la verificación de correo y los dos correos de un cambio de dirección pueden enviarse, por alguien que no es administrador, a una dirección de su elección. Estos correos empiezan con un simple «Hola,», sin el nombre de usuario.

    El aviso no muestra ninguna parte de la nueva dirección y la confirmación a la nueva dirección ninguna de la anterior: LibreFolio no resuelve dominios, así que incluso el final de una dirección se elige libremente.

    Un enlace de restablecimiento que envías por correo se escribe de la misma manera; el nombre de usuario aparece una vez que se abre el enlace. Solo el correo de prueba y el enlace de configuración del administrador inicial saludan por su nombre: los envías tú, o quien ejecute el servidor.
- **Las contraseñas olvidadas no revelan a nadie qué cuentas existen**: la misma respuesta para todos, la búsqueda después de la respuesta, y límites por dirección, por nombre de usuario o dirección de correo, por buzón y por cuenta ([Contraseñas olvidadas](../email_flows/forgot_password.md#forgot-password)).
- **Cambiar la dirección de correo de una cuenta requiere su contraseña actual.** Sin ella, bastaría un momento dentro de la sesión de alguien (una cookie de sesión robada, un ordenador desbloqueado) para poner la propia dirección en la cuenta y luego restablecer su contraseña.

    El restablecimiento por correo existe solo junto con esta regla. Cuando el correo funciona, la dirección anterior también recibe un aviso, y la nueva una confirmación ([Cambios de dirección de correo](../email_flows/email_change.md#email-change-notice)).
- **El límite por hora** acota lo que la instancia puede enviar, pase lo que pase: auméntalo solo hasta donde lo necesites.

??? info "🏠 Qué cuenta como tu red local — cuándo aparece la advertencia"

    LibreFolio juzga `LIBREFOLIO_SMTP_HOST` tal como está escrito, sin resolver el nombre. Local significa:

    - `localhost`, o un nombre sin punto, como un servicio de Docker Compose (`smtp-relay`) o una
      máquina de tu LAN;
    - un nombre que termina en `.local`, `.lan`, `.home.arpa`, `.internal` o `.localhost`;
    - una dirección de loopback, privada o link-local, como `127.0.0.1`, `192.168.1.10` o
      `fd00::25`, o una dirección de Tailscale (`100.64.0.0/10`, `fd7a:115c:a1e0::/48`).

    Cualquier otro servidor recibe la advertencia, incluso uno en tu red conocido por un nombre completo como
    `relay.example.com`. Un nombre de Tailscale como `relay.tailnet.ts.net` también la recibe, mientras que su
    dirección `100.x` no.
