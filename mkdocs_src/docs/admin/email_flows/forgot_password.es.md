# 🗝️ Contraseñas olvidadas {: #forgot-password }

Quien haya olvidado su contraseña puede solicitar por correo electrónico un enlace de restablecimiento, con su nombre de usuario o su dirección de correo, sin iniciar sesión.

**Antes de la respuesta:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    REQ["¿Olvidaste tu contraseña?<br>nombre de usuario o dirección de correo electrónico"] --> READY{"¿Correo listo y<br>LIBREFOLIO_PUBLIC_URL utilizable?"}
    READY -->|"no"| NOPE["Rechazado: mensaje breve,<br>el mismo para todos"]
    READY -->|"sí"| ADDR{"¿Contador por dirección<br>lleno?"}
    ADDR -->|"no"| NAME{"¿3 por hora para este<br>nombre o dirección?"}
    NAME -->|"no"| INST{"¿Límite por hora de<br>la instancia agotado?"}
    ADDR -->|"sí"| WAIT["Rechazado: la respuesta<br>dice cuánto hay que esperar"]
    NAME -->|"superado"| WAIT
    INST -->|"sí"| WAIT
    INST -->|"no"| RESP["La misma respuesta<br>para todos"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class NOPE,WAIT no
```

**Después de la respuesta, en silencio:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    RESP["Respuesta ya dada"] --> FIND{"¿Coincide una cuenta<br>activa?"}
    FIND -->|"no"| STOP1["Nada"]
    FIND -->|"sí"| ADMIN{"¿Un enlace de administrador<br>sigue válido?"}
    ADMIN -->|"sí"| STOP1
    ADMIN -->|"no"| ACC{"Por cuenta: ¿1 cada 5 minutos<br>y 3 por hora superados?"}
    ACC -->|"sí"| STOP2["Nada"]
    ACC -->|"no"| BOX{"Por bandeja de entrada:<br>¿3 por hora superados?"}
    BOX -->|"sí"| STOP2
    BOX -->|"no"| SEND["Correo con el enlace:<br>30 minutos, una vez"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND ok
```

El correo con el enlace está en el idioma de la cuenta.

**La misma respuesta para todos**, coincida o no una cuenta:

> Si coincide una cuenta activa, su propietario recibe un correo con un enlace para elegir una contraseña nueva

La búsqueda de la cuenta y el envío se producen después de la respuesta: nadie puede usarla para averiguar qué cuentas existen.

- **La cuenta** se encuentra igual que la encuentra el inicio de sesión: nombre de usuario o dirección de correo electrónico. El correo va a su dirección.
- **El enlace** sustituye a los enlaces de restablecimiento que solicitudes anteriores enviaron a la cuenta. Un enlace creado por un administrador, en cambio, nunca lo cancela una solicitud.
- **Una cuenta que aquí no puede usar una contraseña** no recibe un enlace: si está vinculada al [proveedor de acceso](../configuration_accounts/sso.md#sso), el correo dice que entre desde allí; sin contraseña y sin vínculo, que pregunte a un administrador. Una cuenta con la contraseña [cerrada](../configuration_accounts/password_login.md#password-login) y sin vincular no recibe nada.

Es seguro porque cambiar la dirección de correo de una cuenta pide la contraseña actual ([Perfil](../../user/settings/profile/email-change.md)): consulta [Notas de seguridad](../email_troubleshooting/security.md#security).

**La página de inicio de sesión:**

| Estado de la instancia | Qué muestra la página |
| --- | --- |
| La contraseña [reservada o desactivada](../configuration_accounts/password_login.md#password-login) | **¿No consigues entrar?** en lugar de **¿Olvidaste tu contraseña?**: a quién preguntar, sin formulario. |
| Correo electrónico **Listo** y una `LIBREFOLIO_PUBLIC_URL` utilizable | **¿Olvidaste tu contraseña?** abre el formulario para ello, sin los comandos del servidor (se quedan en [Herramientas de línea de comandos](../users/command_line/reset_lock.md#reset-a-password-or-lock-an-account)). Lo que dice el formulario: debajo de la tabla. |
| En caso contrario, en tu propia instalación | Ese comando, abierto, bajo la advertencia: *La recuperación por correo electrónico no está disponible en esta instancia. Restablece tu contraseña desde la terminal del servidor o pide a tu administrador un enlace de restablecimiento de contraseña.* |
| En caso contrario, en una instancia gestionada, o cuando la página no puede leer la configuración de la instancia desde el servidor | Solo el consejo: *Pide a tu administrador un enlace de restablecimiento de contraseña: puede crear uno para tu cuenta.* |

Cuando el formulario está ahí:

- tras una solicitud dice *Correo enviado: revisa también la carpeta de spam.*, lo mismo para todos;
- su botón hace una cuenta atrás de 5 minutos, el intervalo por cuenta, antes de la siguiente solicitud; recargar la página mantiene
  la cuenta atrás;
- en una instancia gestionada, el consejo de la última fila aparece también bajo el formulario.

Un administrador crea ese enlace en **Configuración › Administración › Usuarios**, incluso sin correo electrónico ([Enlaces de restablecimiento de contraseña](../users/reset_links.md#reset-links)).

**Los límites:**

| Límite | Superado |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` solicitudes por hora (20 de forma predeterminada) desde la misma dirección. Un recuento compartido con los registros y con **Enviar el enlace de nuevo** ([Límites en los correos de activación y restablecimiento de contraseña](activation_limits.md#activation-limits)). Una dirección IPv6 cuenta por su /64, el bloque que suele tener un abonado. | Se rechazan hasta que se libere un lugar en ese recuento, o en el límite por hora de la instancia si este espera más. La respuesta indica cuánto tiempo. |
| 3 solicitudes por hora para el mismo nombre de usuario o dirección de correo electrónico, coincida o no una cuenta | Se rechazan hasta que la más antigua de ellas tenga una hora. |
| El límite por hora de la instancia, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Se rechaza la solicitud hasta que vuelva a caber un correo. |
| 3 correos por hora a la misma bandeja de entrada, sean para la cuenta que sean y se escriba como se escriba su dirección | No se envía nada; la respuesta sigue igual. |
| 1 correo cada 5 minutos, y 3 por hora, para la misma cuenta, incluidos los enlaces creados por un administrador | No se envía nada; la respuesta sigue igual. Dos solicitudes en el mismo momento no pueden enviarse ambas. |

Dónde viven los recuentos:

- el límite por cuenta cuenta los enlaces de restablecimiento de la cuenta en la base de datos;
- los demás están en [un pequeño archivo propio](../filesystem.md#attempt-limits): un solo recuento para toda la instancia, que un reinicio no borra;
- un correo de restablecimiento que no salió sigue contando, para la cuenta y para la bandeja de entrada.

**Una bandeja de entrada, se escriba como se escriba su dirección.** El límite por bandeja de entrada cuenta los alias de una dirección como una sola bandeja:

| Grafía | Bandeja contabilizada |
| --- | --- |
| Mayúsculas | No cuentan. |
| `name+news@example.com` | `name@example.com`: un `+tag` no cuenta, en ningún dominio. |
| `first.last@googlemail.com` | `firstlast@gmail.com`: los puntos de una dirección de Gmail no cuentan, y `googlemail.com` es `gmail.com`. |

- Los límites de los [correos de verificación](verification_limits.md#verification-limits) y de los [avisos de un cambio de correo electrónico](email_change.md#email-change-notice) cuentan de la misma manera.
- Cada correo sigue yendo a la dirección exactamente como la tiene la cuenta.
- Una bandeja de entrada que recibe correo bajo cualquier nombre, como un dominio catch-all o `anything@user.fastmail.com` de Fastmail, cuenta cada nombre por separado: solo el límite por hora de la instancia los frena.

**Detrás de un proxy inverso**, la dirección que cuenta es la del visitante, tal como la lee LibreFolio ([La dirección del visitante](../connection_proxy/visitor_address.md#client-address)):

```mermaid
---
config:
  layout: elk
---
flowchart TD
    Q1{"¿LIBREFOLIO_CLIENT_IP_HEADER<br>configurada?"} -->|"sí"| HDR["Dirección en la cabecera del proxy<br>(Fly-Client-IP, X-Real-IP)"]
    Q1 -->|"no"| Q2{"¿Proxy incluido en<br>FORWARDED_ALLOW_IPS?"}
    Q2 -->|"sí"| XFF["uvicorn lee<br>X-Forwarded-For"]
    Q2 -->|"no: proxy no confiable"| Q3{"Dirección<br>del proxy"}
    Q3 -->|"local: Docker, LAN, VPN"| LOC["Se omiten los límites por dirección;<br>los demás cuentan"]
    Q3 -->|"pública: una CDN"| PUB["Todos comparten<br>el recuento del proxy"]
```

- **Con `LIBREFOLIO_CLIENT_IP_HEADER`**, **en el archivo `.env`**, LibreFolio lee la dirección de la cabecera que tu proxy establece con la dirección del visitante (`Fly-Client-IP` en Fly.io, `X-Real-IP` de Nginx):

    ```bash
    LIBREFOLIO_CLIENT_IP_HEADER=X-Real-IP
    ```

    Configúralo solo si todas las solicitudes cruzan ese proxy: un visitante que llegue directamente a LibreFolio podría escribir la cabecera.

- **De lo contrario**, es la dirección que ve el servidor (uvicorn). uvicorn toma la dirección del visitante de la cabecera `X-Forwarded-For` del proxy solo cuando la dirección del proxy está incluida en `FORWARDED_ALLOW_IPS` (`127.0.0.1` cuando no se establece). Incluye allí las direcciones o redes de tu proxy, **en el archivo `.env`**:

    ```bash
    FORWARDED_ALLOW_IPS=172.18.0.0/16
    ```

    Nunca `*`: uvicorn tomaría la primera dirección de la cabecera, que el visitante puede escribir.

- **Un proxy no confiable en una dirección local**, como un contenedor de proxy delante de la imagen de Docker, la configuración habitual: un visitante no puede agotar el recuento de **¿Olvidaste tu contraseña?**, **Enviar el enlace de nuevo** y los registros para todos.

    Los límites por nombre de usuario o dirección de correo electrónico, por cuenta y por bandeja de entrada, y el límite por hora de la instancia, siguen contando.

    El registro advierte una vez por proceso del servidor, y las comprobaciones de seguridad lo notifican como una advertencia de `platform.client_address` ([La dirección del visitante](../connection_proxy/visitor_address.md#client-address)).
- **Un proxy no confiable en una dirección pública**, como una CDN: las primeras `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` solicitudes de cualquiera agotan el recuento a través del proxy para todos, durante hasta una hora. Informa a LibreFolio sobre el proxy.
