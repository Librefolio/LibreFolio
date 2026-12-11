# 🚦 Inicios de sesión fallidos {: #login-limit }

Cuando los inicios de sesión siguen fallando, LibreFolio deja de comprobar contraseñas durante un tiempo: nadie puede probar contraseña tras
contraseña hasta que una funcione. El límite está activo a menos que lo desactives.

| Límite | Al superarlo |
| --- | --- |
| 10 inicios de sesión fallidos cada 15 minutos con el mismo nombre de usuario o dirección de correo, tenga o no una cuenta ese dato | Se rechaza todo inicio de sesión con ese nombre de usuario o dirección de correo, incluida la contraseña correcta, hasta que el fallo más antiguo tenga 15 minutos. |
| 50 inicios de sesión fallidos cada 15 minutos desde la misma dirección, sea cual sea el nombre de usuario o la dirección de correo que usen; una dirección IPv6 cuenta por su /64, el bloque que suele tener un abonado. No cuentan los inicios de sesión que llegan a través de un proxy en el que LibreFolio no confía, en una dirección local: consulta *Detrás de un proxy inverso* más abajo | Se rechaza todo inicio de sesión desde esa dirección, para cualquier cuenta, hasta que el fallo más antiguo tenga 15 minutos. |

**Lo que ve el usuario**: la página de inicio de sesión dice *Demasiados intentos de inicio de sesión: espera unos minutos y vuelve a intentarlo.*
La espera es de 15 minutos como máximo. La respuesta es la misma exista o no una cuenta: el límite no
revela qué cuentas existen.

**Qué cuenta como fallo**:

- una contraseña incorrecta, o un nombre de usuario o una dirección de correo que ninguna cuenta tiene;
- **una contraseña actual incorrecta** en **Cambiar contraseña**, o cuando un usuario cambia su propia dirección de correo en la
  pestaña Perfil ([Perfil](../../user/settings/profile/index.md)): cuenta como un inicio de sesión fallido con el nombre de usuario de la cuenta,
  desde la misma dirección. Así, 10 contraseñas actuales incorrectas también bloquean el inicio de sesión con ese nombre de usuario,
  y los inicios de sesión fallidos con el nombre de usuario bloquean esas dos comprobaciones: **Cambiar contraseña** y la pestaña Perfil entonces
  dicen *Demasiadas contraseñas incorrectas: espera unos minutos y vuelve a intentarlo.* Eliminar la propia cuenta no pide
  contraseña: no hay nada que limitar ahí;
- **una contraseña incorrecta en Enviar el enlace de nuevo**: en la página de inicio de sesión, una cuenta a la espera de la verificación de su correo
  tiene **Enviar el enlace de nuevo**, que comprueba el nombre de usuario o la dirección de correo y la contraseña como lo hace un
  inicio de sesión ([Verificación por correo](../email_flows/verification.md#verification)). Cuenta como un inicio de sesión fallido con lo que
  se escribió, desde la misma dirección; superado el límite, se rechaza antes de comprobar la contraseña, y
  la página indica en cuántos minutos volver a intentarlo. La contraseña correcta borra los fallos de lo que se escribió, como lo hace un
  inicio de sesión correcto. Sus propios límites siguen aplicándose
  ([Límites de los correos de verificación](../email_flows/verification_limits.md#verification-limits)).

**Qué no cuenta**:

- la contraseña correcta de una cuenta desactivada, o de una que aún espera la verificación de su correo: ni un
  fallo ni un éxito;
- un inicio de sesión que el límite rechaza: no se cuenta y su contraseña ni siquiera se comprueba, así que volver a intentarlo
  no alarga la espera;
- los enlaces de invitación y de restablecimiento de contraseña: sus tokens son valores aleatorios largos que nadie puede adivinar, y un límite
  por dirección podría rechazarlos a todos los usuarios detrás del mismo router.
  **¿Olvidaste tu contraseña?** no pide contraseña y tiene sus propios límites: consulta
  [Contraseñas olvidadas](../email_flows/forgot_password.md#forgot-password).

**Cómo se cuentan**:

- **un inicio de sesión correcto** borra los fallos del nombre de usuario o de la dirección de correo que usó, no los de la
  dirección desde la que llegó;
- **el nombre de usuario y la dirección de correo cuentan por separado**, incluso para una misma cuenta: quien adivina su contraseña
  tiene 10 intentos con el nombre de usuario y 10 con la dirección de correo cada 15 minutos, siempre dentro de los 50 de
  su propia dirección. Las mayúsculas y minúsculas no importan: `Alice` y `alice` comparten un mismo recuento;
- **se guardan en memoria**, por cada proceso del servidor: un reinicio olvida todos los recuentos, lo que también permite a un usuario que
  no puede esperar volver a entrar de inmediato. Con varios procesos del servidor (`./dev.py server --workers N`), cada uno mantiene sus
  propios recuentos, así que los límites son N veces estos; la imagen de Docker ejecuta uno.

**Detrás de un proxy inverso**, la dirección que cuenta es la del visitante, tal como la lee LibreFolio. Indica a LibreFolio
cuál es tu proxy, incluyéndolo en `FORWARDED_ALLOW_IPS` o nombrando la cabecera que establece en
`LIBREFOLIO_CLIENT_IP_HEADER`: dónde y cómo, en [La dirección del visitante](../connection_proxy/visitor_address.md#client-address).
Hasta entonces, LibreFolio ve a todos los visitantes con la dirección del proxy, y lo que ocurre depende de dónde esté el
proxy:

| Proxy en el que LibreFolio no confía | Qué ocurre |
| --- | --- |
| En una **dirección local** (una red de Docker, tu propia red o tu VPN), como un contenedor de proxy delante de la imagen de Docker, la configuración habitual | LibreFolio deja los inicios de sesión a través de él fuera del límite por dirección, para que 50 inicios de sesión fallidos de cualquiera no puedan rechazar todos los inicios de sesión. El límite por nombre de usuario o dirección de correo sigue contándolos. El registro tiene una advertencia por proceso del servidor, la primera vez que una petición a través de tal proxy se encuentra con un límite por dirección: `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER` |
| En una **dirección pública**, como una CDN | Todos los visitantes comparten la dirección del proxy y su recuento: 50 inicios de sesión fallidos de cualquiera rechazan todos los inicios de sesión a través del proxy, incluidas las contraseñas correctas, hasta 15 minutos |

**Desactivarlo**, solo para una instancia de pruebas, cuyas pruebas automatizadas inician sesión mal a propósito:
entonces cualquiera puede probar contraseñas sin pausa.

**Dónde**: en el `.env` de LibreFolio.

1. Añade la línea (no importan las mayúsculas y minúsculas):

    ```env
    LIBREFOLIO_LOGIN_LIMIT=off
    ```

2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

    Ya no se cuenta nada y no se rechaza nada. Cada inicio registra una
    [advertencia](../configuration_security/startup_checks.md#startup-checks), con `accounts.login_limit` en `check`:
    `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance`.
    La misma comprobación, bajo demanda, está en la pestaña **Seguridad** de **Configuración › Administración**: una advertencia,
    contada en el número de la pestaña, hasta que el límite vuelva a estar activo («Seguridad» en
    [Configuración global](../settings/security_tab.md)).

3. Para volver a activar el límite, elimina la variable o ponla en `on`, y después reinicia: se aplica desde el siguiente inicio.
   Cualquier otro valor detiene el servidor al iniciar ([Cuentas y altas de usuario](sign_ups.md#accounts)).
