# 📏 Límites de los correos de verificación {: #verification-limits }

Las comprobaciones de **Enviar el enlace de nuevo** están en el diagrama de [Verificación de correo electrónico](verification.md#verification); aquí están los números y lo que ve quien se las encuentra.

| Límite | Superado |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` correos por hora (20 de forma predeterminada) desde la misma dirección, contando los correos que salen: los registros, **Enviar el enlace de nuevo** con la contraseña correcta y **¿Olvidaste tu contraseña?** para una cuenta que existe. Una dirección IPv6 cuenta por su /64. | Las siguientes cuentas nuevas se siguen creando y esperan, pero sus correos no salen: la página de inicio de sesión lo dice justo después del registro, con cuánto hay que esperar; los propietarios piden el enlace de nuevo desde la página de inicio de sesión una vez transcurrido ese tiempo. **Enviar el enlace de nuevo** se rechaza durante el mismo tiempo. |
| El límite propio del inicio de sesión sobre contraseñas incorrectas, compartido con la página de inicio de sesión: 10 cada 15 minutos para el mismo nombre de usuario o dirección de correo electrónico, 50 desde la misma dirección ([Inicios de sesión fallidos](../configuration_accounts/login_limit.md#login-limit)) | Se rechaza antes de comprobar la contraseña: la página dice en cuántos minutos volver a intentarlo. La contraseña correcta borra los fallos de lo que se escribió. |
| 1 correo cada 5 minutos, y 3 por hora, para la misma cuenta, incluido el correo del registro | Se rechaza: la página dice en cuántos minutos volver a intentarlo. |
| 3 correos por hora a la misma bandeja de entrada, sean para la cuenta que sean y se escriba como se escriba su dirección ([Contraseñas olvidadas](forgot_password.md#forgot-password)): tanto el correo de un registro como los enlaces enviados de nuevo, y solo los correos que salieron | **Enviar el enlace de nuevo** se rechaza: la página dice en cuántos minutos volver a intentarlo. Tras un registro, la cuenta se crea y espera, pero no sale ningún correo, y nada se lo dice al propietario: la página muestra su texto habitual, que ya dice qué hacer (revisar la carpeta de spam y luego iniciar sesión para obtener un enlace nuevo). |
| El límite por hora de la instancia, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Se rechaza hasta que vuelva a caber un correo. Un registro hecho mientras está agotado queda retenido como uno que supera el límite de su dirección. |
| Un lugar libre, una vez caducado el enlace de la cuenta | Se rechaza: se le dice al propietario que te lo pida. |

**Lo que queda invisible** tras un registro. Nada de esto llega a la página:

- el límite de la bandeja de entrada de 3 correos de verificación por hora;
- el límite por hora de la instancia, cuando se agota solo después de la respuesta (agotado antes, la página lo dice: el correo queda retenido);
- un error de SMTP;
- el correo electrónico o `LIBREFOLIO_PUBLIC_URL` que haya dejado de funcionar mientras tanto;
- un reinicio.

Solo lo dice el registro ([Qué dice el registro](../email_troubleshooting/logs.md#logs)):

```text
Verification email: not sent
Verification email: the request failed
```

Un reinicio antes de que salga el correo no deja ninguna línea.
La cuenta sigue esperando con su correo retenido, y **Enviar el enlace de nuevo** lo recupera: por eso el texto de la página le dice a la persona qué hacer cuando no llega nada.

!!! info "🔍 Por qué el límite de la bandeja de entrada no se comprueba antes de la respuesta"

    Es deliberado. Un registro que respondiera de forma diferente cuando la bandeja de entrada acabara de recibir correos
    le diría a cualquiera que se registre con la dirección de otra persona si esa bandeja los está recibiendo.

Además:

- un enlace cuyo correo no salió no cuenta ni para la cuenta ni para la bandeja de entrada;
- si la cuenta deja de esperar mientras tanto (dirección confirmada, o un administrador la activó o desactivó), no se envía ningún enlace nuevo;
- los límites por dirección y por bandeja de entrada se guardan en la memoria de cada proceso del servidor (cada uno tiene su propio recuento; un reinicio los olvida), y detrás de un proxy inverso la dirección que cuenta sigue las reglas de [Contraseñas olvidadas](forgot_password.md#forgot-password).
