# 📬 Correo electrónico: enlaces y mensajes

Los mensajes que LibreFolio envía una vez que el correo electrónico funciona, flujo a flujo:

- los **enlaces** para invitaciones y restablecimientos de contraseña;
- las **contraseñas olvidadas**;
- los **límites** de esos correos;
- la **verificación** de las direcciones nuevas;
- la **confirmación** de una dirección nueva solicitada desde Perfil;
- el aviso de un **cambio de dirección**.

El correo electrónico debe funcionar primero: las variables SMTP, la pestaña **Correo electrónico** y el correo de prueba están en [Correo electrónico](email.md).
Cuando un mensaje no sale: [Correo electrónico: cuando no funciona](email_troubleshooting.md).

---

## 🌐 Correos electrónicos con un enlace {: #public-url }

Un enlace de invitación o de restablecimiento de contraseña enviado por correo electrónico se construye **solo** a partir de `LIBREFOLIO_PUBLIC_URL`.
Nunca a partir de la dirección que usó el navegador ni de ningún otro dato de una solicitud.

```mermaid
flowchart TD
    REQ["Correo con un enlace para enviar"] --> CHK{"¿LIBREFOLIO_PUBLIC_URL<br>configurada y válida?"}
    CHK -->|"no"| REF["Rechazado:<br>EMAIL_LINKS_UNAVAILABLE"]
    CHK -->|"sí"| BUILD["Enlace = LIBREFOLIO_PUBLIC_URL<br>+ página + parte secreta"]
    BROWSER["Dirección del navegador,<br>datos de la solicitud"] -. "nunca se usa" .-> BUILD
    BUILD --> MAIL["Correo enviado,<br>el enlace funciona una vez"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class REF no
    class MAIL ok
```

El correo indica el nombre de la instancia, mediante el host de `LIBREFOLIO_PUBLIC_URL`, y dice cuánto tiempo es válido el enlace.

```text
https://librefolio.example.com/reset-password#token=…
```

!!! info "🛡️ Por qué"

    Cualquiera puede enviar a LibreFolio una solicitud que indique otra dirección.
    Si el enlace se construyera a partir de la solicitud, un desconocido podría hacer que LibreFolio envíe a uno de tus usuarios un enlace real
    a un sitio suyo y capturar su parte secreta cuando el usuario lo abra.

**Dónde configurarlo: el archivo `.env` de LibreFolio.** La dirección en la que tus usuarios abren LibreFolio:

```bash
LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
```

| Regla | Valor |
| --- | --- |
| Esquema | `http://` o `https://`, luego un nombre de host |
| Prohibido | nombre de usuario o contraseña, `?` o `#`, espacios |

Es la misma variable que la línea de comandos pone delante de los enlaces que imprime: [Cuentas y registros](configuration_accounts.md#accounts).

**La rama «no»** del diagrama (variable ausente o una dirección que incumple estas reglas), además del rechazo `EMAIL_LINKS_UNAVAILABLE`:

- el correo de prueba sigue funcionando;
- **Requerir verificación de correo electrónico** no se puede activar ([Verificación de correo electrónico](#verification));
- los enlaces que copias, por ejemplo desde la [línea de comandos](cli_tools.md), se quedan como están.

**Cuánto tiempo son válidos los enlaces**, escrito en el correo:

| Enlace | Válido durante |
| --- | --- |
| Nueva invitación | 7 días |
| Restablecimiento de contraseña | 30 minutos |
| Verificación | 24 horas |
| Configuración del administrador inicial | 72 horas |

**La parte secreta** del enlace va después de `#`: los navegadores nunca la envían al servidor, así que queda fuera de los registros del servidor y del proxy.

**Para comprobarlo:**

- Con el correo electrónico **Listo**, Configuración › Administración › Correo electrónico muestra un aviso cuando `LIBREFOLIO_PUBLIC_URL` no está configurada o no se puede usar, y el registro de inicio tiene una línea ([Qué dice el registro](email_troubleshooting.md#logs)).
- Una vez que se puede usar, la pestaña muestra la dirección y comprueba, desde tu navegador, que esta instancia responde allí: [La dirección en los enlaces enviados por correo](email.md#links-check).
- Desde cualquier lugar, `/api/v1/system/instance` muestra `"links": true` cuando tanto el correo electrónico como la dirección están bien.

---

## 📨 Enlaces enviados por un administrador {: #admin-links }

Un enlace de invitación o de restablecimiento de contraseña creado por un administrador se puede enviar por correo electrónico, en lugar de copiarlo a mano.

Condición: correo electrónico **Listo** y una `LIBREFOLIO_PUBLIC_URL` utilizable ([Correos electrónicos con un enlace](#public-url)).
Entonces los diálogos de invitación y de restablecimiento de contraseña de [Usuarios e invitaciones](users/share_link.md#send-by-email) muestran **Enviar por correo electrónico** bajo el enlace.

```mermaid
---
config:
  sequence:
    actorMargin: 20
    width: 120
    messageMargin: 20
---
sequenceDiagram
    participant A as Administrador
    participant F as Diálogo
    participant L as LibreFolio
    A->>F: Invitar, o<br>enlace de restablecimiento de contraseña
    F-->>A: Enlace + Enviar por correo electrónico
    A->>F: Enviar por correo electrónico
    F->>L: Solo la parte secreta
    Note over L: Correo: enlace desde<br>LIBREFOLIO_PUBLIC_URL
    L-->>F: Resultado
    F-->>A: Resultado
```

**El resultado**, que se muestra en el diálogo:

```mermaid
flowchart TD
    S["Enviar por correo electrónico"] --> V{"¿Enlace válido?"}
    V -->|"caducado, usado<br>o revocado"| NO["Rechazado:<br>crea uno nuevo"]
    V -->|"sí"| P{"¿Salió el correo?"}
    P -->|"no"| ERR["El motivo<br>(Errores de envío)"]
    P -->|"sí"| OK["Enviado a …<br>dirección e idioma"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NO,ERR no
    class OK ok
```

| | Invitación | Enlace de restablecimiento de contraseña |
| --- | --- | --- |
| **Enviar a** | Empieza con la dirección escrita en la invitación; puedes cambiarla. | Sin campo: va a la dirección de su cuenta. |
| **Idioma del correo** | Se elige en el diálogo (tabla de abajo); sin elección, el **Idioma predeterminado** de la instancia. | El idioma de su cuenta. |
| Contenido | Te nombra como la persona que invita y dice, cuando corresponde, que la nueva cuenta será de administrador. | — |
| Condición | — | Solo mientras la cuenta está activa. |

| Elección de idioma | Efecto |
| --- | --- |
| **El idioma de la instancia** | El correo está en el **Idioma predeterminado** de la instancia ([Configuración global](settings.md)). |
| Inglés, Italiano, Francés, Español | Para alguien que lee otro idioma. |

El idioma del correo es solo el del correo: no pasa a ser el idioma de la cuenta creada por la invitación.

Para establecer el **Idioma predeterminado** antes de que un administrador lo haya guardado, **en el archivo `.env`** (`en`, `it`, `fr` o `es`):

```bash
LIBREFOLIO_DEFAULT_LANGUAGE=it
```

Consulta [Variables de entorno](configuration_accounts.md#accounts).

- **El enlace del correo empieza por `LIBREFOLIO_PUBLIC_URL`**, sea cual sea la **Dirección del servidor** que muestre el diálogo: solo la parte secreta del enlace viaja desde el diálogo. El diálogo lo dice encima del botón.
- Por qué no salió un correo: [Errores de envío](email_troubleshooting.md#sending-errors).
- Cada correo cuenta para el límite por hora.

---

## 🗝️ Contraseñas olvidadas {: #forgot-password }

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

Es seguro porque cambiar la dirección de correo de una cuenta pide la contraseña actual ([Perfil](../user/settings/profile.md)): consulta [Notas de seguridad](email_troubleshooting.md#security).

**La página de inicio de sesión:**

| Estado de la instancia | Qué muestra la página |
| --- | --- |
| Correo electrónico **Listo** y una `LIBREFOLIO_PUBLIC_URL` utilizable | **¿Olvidaste tu contraseña?** abre el formulario para ello, sin los comandos del servidor (se quedan en [Herramientas de línea de comandos](users/command_line.md#reset-a-password-or-lock-an-account)). Tras una solicitud, el formulario dice *Correo enviado: revisa también la carpeta de spam.*, lo mismo para todos, y su botón hace una cuenta atrás de 5 minutos, el intervalo por cuenta, antes de la siguiente solicitud; recargar la página mantiene la cuenta atrás. En una instancia gestionada, el consejo de la última fila aparece también bajo el formulario. |
| En caso contrario, en tu propia instalación | Ese comando, abierto, bajo la advertencia: *La recuperación por correo electrónico no está disponible en esta instancia. Restablece tu contraseña desde la terminal del servidor o pide a tu administrador un enlace de restablecimiento de contraseña.* |
| En caso contrario, en una instancia gestionada, o cuando la página no puede leer la configuración de la instancia desde el servidor | Solo el consejo: *Pide a tu administrador un enlace de restablecimiento de contraseña: puede crear uno para tu cuenta.* |

Un administrador crea ese enlace en **Configuración › Administración › Usuarios**, incluso sin correo electrónico ([Enlaces de restablecimiento de contraseña](users/reset_links.md#reset-links)).

**Los límites:**

| Límite | Superado |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` solicitudes por hora (20 de forma predeterminada) desde la misma dirección. Un recuento compartido con los registros y con **Enviar el enlace de nuevo** ([Límites en los correos de activación y restablecimiento de contraseña](#activation-limits)). Una dirección IPv6 cuenta por su /64, el bloque que suele tener un abonado. | Se rechazan hasta que se libere un lugar en ese recuento, o en el límite por hora de la instancia si este espera más. La respuesta indica cuánto tiempo. |
| 3 solicitudes por hora para el mismo nombre de usuario o dirección de correo electrónico, coincida o no una cuenta | Se rechazan hasta que la más antigua de ellas tenga una hora. |
| El límite por hora de la instancia, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Se rechaza la solicitud hasta que vuelva a caber un correo. |
| 3 correos por hora a la misma bandeja de entrada, sean para la cuenta que sean y se escriba como se escriba su dirección | No se envía nada; la respuesta sigue igual. |
| 1 correo cada 5 minutos, y 3 por hora, para la misma cuenta, incluidos los enlaces creados por un administrador | No se envía nada; la respuesta sigue igual. Dos solicitudes en el mismo momento no pueden enviarse ambas. |

Dónde viven los recuentos:

- el límite por cuenta cuenta los enlaces de restablecimiento de la cuenta en la base de datos;
- los demás se guardan en la memoria de cada proceso del servidor: con varios procesos, cada uno tiene su propio recuento, y un reinicio los olvida;
- un correo de restablecimiento que no salió sigue contando, para la cuenta y para la bandeja de entrada.

**Una bandeja de entrada, se escriba como se escriba su dirección.** El límite por bandeja de entrada cuenta los alias de una dirección como una sola bandeja:

| Grafía | Bandeja contabilizada |
| --- | --- |
| Mayúsculas | No cuentan. |
| `name+news@example.com` | `name@example.com`: un `+tag` no cuenta, en ningún dominio. |
| `first.last@googlemail.com` | `firstlast@gmail.com`: los puntos de una dirección de Gmail no cuentan, y `googlemail.com` es `gmail.com`. |

- Los límites de los [correos de verificación](#verification-limits) y de los [avisos de un cambio de correo electrónico](#email-change-notice) cuentan de la misma manera.
- Cada correo sigue yendo a la dirección exactamente como la tiene la cuenta.
- Una bandeja de entrada que recibe correo bajo cualquier nombre, como un dominio catch-all o `anything@user.fastmail.com` de Fastmail, cuenta cada nombre por separado: solo el límite por hora de la instancia los frena.

**Detrás de un proxy inverso**, la dirección que cuenta es la del visitante, tal como la lee LibreFolio ([La dirección del visitante](connection_proxy.md#client-address)):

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

- **Un proxy no confiable en una dirección local**, como un contenedor de proxy delante de la imagen de Docker, la configuración habitual: un visitante no puede agotar el recuento de **¿Olvidaste tu contraseña?**, **Enviar el enlace de nuevo** y los registros para todos. Los límites por nombre de usuario o dirección de correo electrónico, por cuenta y por bandeja de entrada, y el límite por hora de la instancia, siguen contando. El registro advierte una vez por proceso del servidor, y las comprobaciones de seguridad lo notifican como una advertencia de `platform.client_address` ([La dirección del visitante](connection_proxy.md#client-address)).
- **Un proxy no confiable en una dirección pública**, como una CDN: las primeras `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` solicitudes de cualquiera agotan el recuento a través del proxy para todos, durante hasta una hora. Informa a LibreFolio sobre el proxy.

---

## 🚦 Límites en los correos de activación y restablecimiento de contraseña {: #activation-limits }

Los correos que activan una cuenta y los que restablecen una contraseña están frenados por **dos contadores**, los mismos para cada forma de solicitarlos.
Cada uno cuenta lo enviado en los últimos 60 minutos, en la memoria de cada proceso del servidor.

| Contador | Variable | Predeterminado | Qué cuenta |
| --- | --- | --- | --- |
| **Por dirección** | `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | 20 por hora | Los correos que salen para una dirección de cliente (una dirección IPv6 por su /64), en un solo recuento: los registros, cada **Enviar el enlace de nuevo** con la contraseña correcta y cada **¿Olvidaste tu contraseña?** para una cuenta que existe. Los intentos no cuentan (diagrama de abajo). |
| **Por instancia** | `LIBREFOLIO_SMTP_MAX_PER_HOUR` | 50 por hora | Cada correo que envía la instancia: activaciones, restablecimientos, invitaciones, avisos. |

**El contador por dirección cuenta los correos que salen, no los intentos:**

```mermaid
flowchart TD
    REQ["Registro, Enviar el enlace de nuevo,<br>¿Olvidaste tu contraseña?"] --> FULL{"¿Contador por<br>dirección lleno?"}
    FULL -->|"sí, registro"| HELD["Cuenta creada,<br>correo retenido"]
    FULL -->|"sí, las otras dos"| REJ["Rechazado de inmediato,<br>antes de la contraseña"]
    FULL -->|"no"| NEXT["Las demás comprobaciones<br>(diagrama de abajo)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REJ no
```

**Cuando el contador no está lleno**, el lugar solo se gasta si pasan las demás comprobaciones:

```mermaid
flowchart TD
    OTHER{"Las demás comprobaciones: contraseña,<br>nombre existente, cuenta, bandeja de entrada, instancia"} -->|"rechazado"| FREE["No se gasta ningún lugar"]
    OTHER -->|"pasa"| SEND["Gasta un lugar, ahora"]
    SEND --> SMTP{"¿El servidor SMTP<br>lo acepta?"}
    SMTP -->|"no"| CNT["Sigue contado:<br>se intentó"]
    SMTP -->|"sí"| OK["Enviado"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class OK ok
```

Estas solicitudes no le cuestan nada al contador:

- una contraseña incorrecta: tiene su propio límite;
- una solicitud para un nombre que ninguna cuenta tiene (para **¿Olvidaste tu contraseña?**, la respuesta es la misma coincida o no una cuenta);
- una solicitud rechazada por otro límite, como un **Enviar el enlace de nuevo** rechazado por el límite por cuenta o por bandeja de entrada.

Otros tres límites se quedan como están. No son contadores de correos de activación, y rara vez importan para una cuenta cuyo correo quedó retenido: todavía no ha llegado nada a su bandeja de entrada.

| Límite | Se aplica a |
| --- | --- |
| El límite de inicio de sesión sobre **contraseñas incorrectas** ([Inicios de sesión fallidos](configuration_accounts.md#login-limit)) | **Enviar el enlace de nuevo**, que lo comparte con la página de inicio de sesión. |
| **3 correos por hora a la misma bandeja de entrada** | No se puede usar LibreFolio para inundar la dirección de otra persona. |
| **1 correo cada 5 minutos, y 3 por hora, para la misma cuenta** | **Enviar el enlace de nuevo**. |

**Cuánto esperar.** La respuesta indica cuántos segundos esperar, y ese tiempo es exacto: el **mayor** de las esperas de los contadores que frenaron la solicitud.
La misma solicitud hecha en ese momento pasa, a menos que otros de la misma red hayan usado el lugar mientras tanto: entonces la respuesta indica el nuevo tiempo.

**Un ejemplo.** Una oficina con una dirección de internet y un límite de 20.

| Hora | Qué ocurre |
| --- | --- |
| 9:00 – 9:40 | Veinte compañeros se registran: salen sus veinte correos. |
| 9:45 | El vigésimo primero, Mario, se registra. Su cuenta se crea, pero su correo queda retenido: la página le dice que lo intente de nuevo en unos 15 minutos, el tiempo hasta que el correo de las 9:00 salga del recuento a las 10:00. |
| 9:46 | Mario inicia sesión y pide el enlace de nuevo: el mismo contador lo rechaza, durante 14 minutos. |
| 10:00 | Vuelve a pedirlo con nombre de usuario y contraseña: el enlace sale. |

El contador por dirección se comparte a propósito, con una consecuencia que conviene saber: cuando una red ha agotado su recuento con registros, **¿Olvidaste tu contraseña?** desde esa red también espera, hasta que se libere un lugar.

Para una red donde muchas personas se registran a la vez, como una escuela o una oficina, aumenta `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` **en el archivo `.env`**.
Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

---

## ✅ Verificación de correo electrónico {: #verification }

Con **Requerir verificación de correo electrónico** activado, una cuenta nueva no puede iniciar sesión hasta que su propietario confirme la dirección con un enlace que LibreFolio envía por correo a la cuenta.

**Dónde:** el interruptor está en **Configuración › Administración › Configuración global**, categoría **Seguridad** ([Configuración global](settings.md)). Está desactivado de forma predeterminada.

**El registro:**

```mermaid
flowchart TD
    REG["Registro,<br>también con invitación"] --> SW{"¿Requerir verificación<br>de correo electrónico activado?"}
    SW -->|"no"| ACTIVE["Cuenta activa"]
    SW -->|"sí"| CAN{"¿Puede salir un correo<br>con un enlace?"}
    CAN -->|"no"| NOREG["No se crea ninguna cuenta:<br>El registro no es posible ahora mismo…"]
    CAN -->|"sí"| CREATE["Cuenta creada,<br>en espera"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NOREG no
    class ACTIVE ok
```

**Después, el correo de verificación:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CREATE["Cuenta creada, en espera"] --> LIM{"¿Contador por dirección o<br>límite por hora de la instancia llenos?"}
    LIM -->|"sí"| HELD["Página: Inténtalo de nuevo en<br>unos N minutos"]
    LIM -->|"no"| TEXT["Página: Cuenta creada.<br>Te estamos enviando…"]
    TEXT --> BOX{"Después de la respuesta:<br>¿3 por hora por bandeja de entrada, error SMTP,<br>correo roto?"}
    BOX -->|"retenido"| LOG["Solo en el registro:<br>no enviado"]
    BOX -->|"reinicio"| NOLINE["Sin correo,<br>sin línea"]
    BOX -->|"sale"| MAIL["Correo con el enlace:<br>24 horas, una vez"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class MAIL ok
```

**Por último, el clic en el enlace:**

```mermaid
flowchart TD
    MAIL["Enlace en el correo"] --> OPEN["Página con el botón<br>Confirmar mi dirección de correo electrónico"]
    OPEN -->|"solo abierto, sin clic"| NOTHING["Nada:<br>el enlace sigue válido"]
    OPEN -->|"clic"| DONE["Cuenta activa: página<br>de inicio de sesión, con una confirmación"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class DONE ok
```

**Quién espera:** todas las cuentas creadas desde la página de registro mientras el interruptor está activado, incluidas las abiertas con una invitación.

Nunca esperan:

- la primera cuenta de una instancia nueva, su administrador;
- el administrador que LibreFolio crea a partir de `LIBREFOLIO_ADMIN_EMAIL`, activado por su enlace de configuración;
- las cuentas creadas con `user create` en la [línea de comandos](cli_tools.md);
- las cuentas que ya existen.

**Los textos de la página de inicio de sesión** justo después del registro:

| Caso | Texto |
| --- | --- |
| El correo puede salir | *Cuenta creada. Te estamos enviando un correo con un enlace para activarla: ábrelo en un plazo de 24 horas y luego inicia sesión. ¿No hay correo tras unos minutos? Revisa la carpeta de spam y luego inicia sesión con tu nombre de usuario y contraseña: se te ofrecerá un enlace nuevo.* |
| La dirección del cliente ya había usado los correos correspondientes a `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` registros (20 de forma predeterminada) en la última hora, o el límite por hora de la instancia está agotado | *Cuenta creada. Correo de activación bloqueado por demasiados intentos: vuelve a intentarlo en unos N minutos introduciendo tu usuario y contraseña en la página de inicio de sesión para recibir uno nuevo.* |

- N es exacto: el tiempo hasta que ambos contadores admitan un correo nuevo ([Límites en los correos de activación y restablecimiento de contraseña](#activation-limits)).
- Detrás de un proxy inverso en el que LibreFolio no confía, en una dirección local (la configuración habitual de Docker), no se cuenta nada por dirección, así que el segundo texto nunca aparece ([Contraseñas olvidadas](#forgot-password)).
- *Te estamos enviando un correo* significa que el correo está en cola, no que se haya entregado: sale después de la respuesta, y aun así puede no salir ([Límites de los correos de verificación](#verification-limits)).

**El correo**, *Confirma tu dirección de correo electrónico*, está en el **Idioma predeterminado** de la instancia: una cuenta nueva todavía no tiene un idioma propio.
Su enlace empieza por `LIBREFOLIO_PUBLIC_URL` ([Correos electrónicos con un enlace](#public-url)).

!!! info "🔍 Por qué hace falta un clic"

    Los filtros de correo que analizan enlaces, como Microsoft Defender Safe Links, abren los enlaces de un mensaje en un
    navegador que ejecuta scripts: si bastara con abrirlo, el filtro activaría la cuenta en lugar de su propietario.
    Esa apertura no gasta nada; el enlace sigue siendo válido para su propietario.
    Quien abre un enlace sin haberse registrado solo tiene que cerrar la página.

**Hasta que se confirme la dirección**, la cuenta no puede iniciar sesión, pero puede pedir un enlace nuevo:

```mermaid
flowchart TD
    LOGIN["Inicio de sesión con nombre de usuario<br>y contraseña"] --> PW{"¿Contraseña?"}
    PW -->|"incorrecta"| REF["El rechazo habitual del inicio de sesión:<br>nadie obtiene más información"]
    PW -->|"correcta"| MSG["Dirección aún no verificada:<br>se ofrece Enviar el enlace de nuevo"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REF no
```

**Enviar el enlace de nuevo**, las primeras comprobaciones:

```mermaid
---
config:
  layout: elk
---
flowchart TD
    RS["Enviar el enlace de nuevo:<br>nombre de usuario y contraseña"] --> L1{"¿Contador por<br>dirección lleno?"}
    L1 -->|"sí"| W["Rechazado: la página dice<br>en cuántos minutos reintentar"]
    L1 -->|"no"| L2{"¿Límite de contraseñas<br>incorrectas alcanzado?"}
    L2 -->|"sí"| W
    L2 -->|"no"| PW2{"¿Contraseña correcta?"}
    PW2 -->|"no"| REF["El rechazo habitual<br>del inicio de sesión"]
    PW2 -->|"sí"| GO["Comprobaciones sobre la cuenta<br>(diagrama de abajo)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class W,REF no
```

**Con la contraseña correcta**, las comprobaciones sobre la cuenta:

```mermaid
---
config:
  layout: elk
---
flowchart TD
    GO["Contraseña correcta"] --> L3{"Por cuenta: ¿1 cada 5 minutos<br>y 3 por hora superados?"}
    L3 -->|"no"| L4{"Bandeja de entrada: ¿3 por hora<br>superados?"}
    L4 -->|"no"| L5{"¿Límite por hora de<br>la instancia agotado?"}
    L3 -->|"sí"| W["Rechazado: la página dice<br>en cuántos minutos reintentar"]
    L4 -->|"sí"| W
    L5 -->|"sí"| W
    L5 -->|"no"| L6{"¿Enlace caducado y<br>sin lugar libre?"}
    L6 -->|"sí"| ASK["Se le dice al propietario<br>que te lo pida"]
    L6 -->|"no"| NEW["Enlace nuevo: los anteriores<br>dejan de funcionar"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class W,ASK no
    class NEW ok
```

Lo que ve la persona, paso a paso: *Si LibreFolio te pide que confirmes tu correo electrónico* en [Primeros pasos](../user/getting-started.md).

### 🔀 Activarlo y desactivarlo {: #verification-switch }

```mermaid
---
config:
  layout: elk
---
flowchart TD
    OFF["Desactivado"] -->|"activar: solo si puede salir<br>un correo con un enlace"| ON["Activado"]
    ON -->|"desactivar: siempre funciona"| OFF
    ON -->|"el correo deja de funcionar"| BROKEN["Activado, no sale ningún correo:<br>nadie puede registrarse"]
    BROKEN -->|"arreglar el correo"| ON
    BROKEN -->|"desactivar"| OFF
```

«Un correo con un enlace puede salir» = correo electrónico **Listo** ([Configuración › Administración › Correo electrónico](email.md#email-tab)) y una `LIBREFOLIO_PUBLIC_URL` utilizable ([Correos electrónicos con un enlace](#public-url)).

| Paso | Qué dice LibreFolio |
| --- | --- |
| Activarlo, pero no puede salir ningún correo con un enlace | El interruptor está atenuado, con la indicación: *Necesita que salga un correo con un enlace: configura primero SMTP y LIBREFOLIO_PUBLIC_URL (Configuración › Administración › Correo electrónico).* |
| Eso cambia entre abrir la pestaña y guardar | Se rechaza el guardado y no se almacena nada de él: *La verificación de correo electrónico necesita que salga un correo con un enlace, y ahora no puede salir ninguno: revisa Configuración › Administración › Correo electrónico.* |
| Activado: guardar el resto de la configuración | Siempre funciona, incluso cuando el correo electrónico ha dejado de funcionar desde entonces. |
| Desactivarlo | Las cuentas que ya están esperando siguen esperando: sus enlaces siguen funcionando, y **Enviar el enlace de nuevo** también. Para dejar entrar a una de inmediato, actívala ([Cuentas en espera](#verification-waiting)). |
| El correo electrónico deja de funcionar mientras está activado (el servidor o una variable falla) | Ya nadie puede registrarse, ni siquiera con una invitación, que sigue siendo válida; no se crea ninguna cuenta. La página de registro dice: *El registro no es posible ahora mismo: esta instancia no puede enviar el correo de verificación. Inténtalo más tarde o pide a su administrador.* Solo se deja pasar la primera cuenta de una instancia nueva. **Enviar el enlace de nuevo** falla de la misma manera. Arregla el correo electrónico ([Cuando no funciona](email_troubleshooting.md#troubleshooting)) o desactiva el interruptor. |

### ⏳ Cuentas en espera {: #verification-waiting }

**Hacia Activa:**

```mermaid
flowchart TD
    W["En espera, enlace válido<br>(lugar ocupado)"] -->|"clic en Confirmar"| A["Activa"]
    W -->|"Reactivar, o user activate"| A
    W -->|"24 horas: el enlace caduca"| E["En espera, enlace caducado<br>(lugar libre)"]
    E -->|"Enviar el enlace de nuevo"| W
    E -->|"Reactivar, o user activate"| A
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

**Para rechazarla:**

```mermaid
flowchart TD
    W["En espera, enlace válido<br>(lugar ocupado)"] -->|"Eliminar"| D["Eliminada"]
    E["En espera, enlace caducado<br>(lugar libre)"] -->|"Eliminar"| D
    W -->|"desactivación por el usuario, o<br>PATCH is_active false"| X["Desactivada:<br>enlaces desactivados, lugar libre"]
    E -->|"desactivación por el usuario, o<br>PATCH is_active false"| X
```

**Dónde:** en **Configuración › Administración › Usuarios**, una cuenta en espera muestra la insignia **Esperando verificación**, no **Desactivada**, incluso después de que su enlace haya caducado.
Pasa el cursor sobre la insignia, o abre la fila, para ver la indicación: el propietario aún no ha abierto el enlace, iniciar sesión ofrece uno nuevo, y **Reactivar** deja entrar a la cuenta de inmediato.

| Paso | Hechos que el diagrama no dice |
| --- | --- |
| El lugar del límite de usuarios (`LIBREFOLIO_MAX_USERS`) | Se ocupa como si fuera una invitación abierta. El lugar vuelve a estar libre cuando caduca el último enlace enviado, 24 horas después; en una instancia llena, **Enviar el enlace de nuevo** le dice al propietario que te lo pida. |
| **Reactivar** ([Cuentas en espera de su correo](users/waiting.md#waiting)), o `user activate` en la [línea de comandos](cli_tools.md) | Deja entrar a la cuenta sin el correo: puede iniciar sesión de inmediato, y los enlaces ya enviados dejan de funcionar. Mientras el enlace es válido, el lugar ya está contado, así que **Reactivar** funciona incluso en una instancia llena y `user activate` no imprime ninguna advertencia de límite. Una vez caducado el enlace, se necesita un lugar libre, como para cualquier cuenta desactivada. |
| **Eliminar** ([Eliminar una cuenta](users/delete.md#delete)) | Para rechazarla. La propia pestaña Usuarios no ofrece **Desactivar** para una cuenta que no está activa: allí, **Eliminar** es la forma. |
| `user deactivate` en la línea de comandos, o la API de administrador con `is_active: false` | Para rechazarla. Desactivada, deja de esperar: sus enlaces dejan de funcionar, su lugar queda libre, su fila muestra **Desactivada** desde entonces, e iniciar sesión le dice al propietario que la cuenta está deshabilitada. |

El endpoint de la API de administrador:

```text
PATCH /api/v1/users/{id}
```

### 📏 Límites de los correos de verificación {: #verification-limits }

Las comprobaciones de **Enviar el enlace de nuevo** están en el diagrama de [Verificación de correo electrónico](#verification); aquí están los números y lo que ve quien se las encuentra.

| Límite | Superado |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` correos por hora (20 de forma predeterminada) desde la misma dirección, contando los correos que salen: los registros, **Enviar el enlace de nuevo** con la contraseña correcta y **¿Olvidaste tu contraseña?** para una cuenta que existe. Una dirección IPv6 cuenta por su /64. | Las siguientes cuentas nuevas se siguen creando y esperan, pero sus correos no salen: la página de inicio de sesión lo dice justo después del registro, con cuánto hay que esperar; los propietarios piden el enlace de nuevo desde la página de inicio de sesión una vez transcurrido ese tiempo. **Enviar el enlace de nuevo** se rechaza durante el mismo tiempo. |
| El límite propio del inicio de sesión sobre contraseñas incorrectas, compartido con la página de inicio de sesión: 10 cada 15 minutos para el mismo nombre de usuario o dirección de correo electrónico, 50 desde la misma dirección ([Inicios de sesión fallidos](configuration_accounts.md#login-limit)) | Se rechaza antes de comprobar la contraseña: la página dice en cuántos minutos volver a intentarlo. La contraseña correcta borra los fallos de lo que se escribió. |
| 1 correo cada 5 minutos, y 3 por hora, para la misma cuenta, incluido el correo del registro | Se rechaza: la página dice en cuántos minutos volver a intentarlo. |
| 3 correos por hora a la misma bandeja de entrada, sean para la cuenta que sean y se escriba como se escriba su dirección ([Contraseñas olvidadas](#forgot-password)): tanto el correo de un registro como los enlaces enviados de nuevo, y solo los correos que salieron | **Enviar el enlace de nuevo** se rechaza: la página dice en cuántos minutos volver a intentarlo. Tras un registro, la cuenta se crea y espera, pero no sale ningún correo, y nada se lo dice al propietario: la página muestra su texto habitual, que ya dice qué hacer (revisar la carpeta de spam y luego iniciar sesión para obtener un enlace nuevo). |
| El límite por hora de la instancia, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Se rechaza hasta que vuelva a caber un correo. Un registro hecho mientras está agotado queda retenido como uno que supera el límite de su dirección. |
| Un lugar libre, una vez caducado el enlace de la cuenta | Se rechaza: se le dice al propietario que te lo pida. |

**Lo que queda invisible** tras un registro. Nada de esto llega a la página:

- el límite de la bandeja de entrada de 3 correos de verificación por hora;
- el límite por hora de la instancia, cuando se agota solo después de la respuesta (agotado antes, la página lo dice: el correo queda retenido);
- un error de SMTP;
- el correo electrónico o `LIBREFOLIO_PUBLIC_URL` que haya dejado de funcionar mientras tanto;
- un reinicio.

Solo lo dice el registro ([Qué dice el registro](email_troubleshooting.md#logs)):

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
- los límites por dirección y por bandeja de entrada se guardan en la memoria de cada proceso del servidor (cada uno tiene su propio recuento; un reinicio los olvida), y detrás de un proxy inverso la dirección que cuenta sigue las reglas de [Contraseñas olvidadas](#forgot-password).

---

## 📬 Cambios de correo electrónico verificados {: #email-change-verified }

Con el correo electrónico funcionando **y** una `LIBREFOLIO_PUBLIC_URL` utilizable ([Correos electrónicos con un enlace](#public-url)) —la misma condición que **Correo electrónico** muestra como «enlaces listos»—, una dirección nueva escrita en [Perfil](../user/settings/profile.md#email-change-verified) no cambia la cuenta. El cambio espera a un enlace enviado a la dirección nueva, y la cuenta conserva su dirección y sus sesiones hasta que se hace clic.

```mermaid
flowchart TD
    A["Nueva dirección guardada en Perfil,<br>con la contraseña actual"] --> B{"¿Correo electrónico y LIBREFOLIO_PUBLIC_URL<br>ambos utilizables?"}
    B -->|"no"| C["La dirección cambia de inmediato<br>(Cambios de dirección de correo electrónico, abajo)"]
    B -->|"sí"| D["Enlace de 24 horas a la dirección NUEVA,<br>aviso a la antigua"]
    D --> E{"El enlace se abre: la página lo comprueba,<br>antes de cualquier clic y sin gastarlo"}
    E -->|"ya no es válido"| X["Dice por qué de inmediato,<br>sin botón Confirmar"]
    E -->|"sin sesión iniciada"| F["Pide iniciar sesión<br>con la cuenta que lo solicitó"]
    E -->|"otra cuenta con sesión iniciada"| H["Dice que el enlace no es de esa cuenta;<br>su botón la cierra sesión y luego el inicio de sesión"]
    F -->|"sesión iniciada, de vuelta en la página"| E
    H -->|"sesión iniciada, de vuelta en la página"| E
    E -->|"sesión iniciada en esa cuenta"| R["El botón Confirmar"]
    R -->|"clic"| G["La dirección cambia, verificada;<br>este navegador sigue con la sesión iniciada,<br>las demás sesiones terminan"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class G ok
```

| | El cambio que espera |
| --- | --- |
| **Los dos correos** | Una **confirmación** con el enlace a la dirección nueva, y un **aviso** «se solicitó un cambio» a la dirección que la cuenta tiene ahora, enviado después de la respuesta. Ambos abren con un simple «Hola:» y no dicen nada de la otra dirección; el aviso no tiene enlace. La confirmación también escribe el enlace completo bajo su botón, para los programas de correo que eliminan enlaces de los botones. |
| **El enlace** | 24 horas, una vez. Se sustituye, nunca se acumula: una solicitud nueva, un «Enviar de nuevo» o una cancelación dejan válido solo el más reciente; un cambio o restablecimiento de contraseña, una desactivación o una revocación de un administrador ([Enlaces de cuenta](users/account_links.md#account-links)) lo terminan. |
| **Quién puede confirmar** | Solo la cuenta que lo solicitó, con la sesión iniciada. En cuanto se abre el enlace, la página lo comprueba sin gastarlo: sin esa sesión pide iniciar sesión; con la de otra cuenta dice que el enlace no es de esa cuenta, nunca de quién es; un enlace que ya no es válido dice por qué a cualquiera. Solo el clic en **Confirmar** cambia algo, así que un programa de correo que abre enlaces por sí mismo no confirma nada. |
| **Una dirección ocupada** | No se reserva mientras espera. Si otra cuenta la toma primero, el enlace deja de funcionar, y se rechaza un «Enviar de nuevo». La página se lo dice a esta cuenta al hacer clic en **Confirmar**: la comprobación al abrir no mira la dirección. |
| **Límites** | Por cuenta: 5 correos de confirmación por hora, y «Enviar de nuevo» no antes de 60 segundos desde el último. Por bandeja de entrada nueva: 3 por hora, se escriba como se escriba la dirección ([Contraseñas olvidadas](#forgot-password)). Por bandeja de entrada antigua: 3 avisos «se solicitó un cambio» por hora, aparte de los avisos de un cambio completado. Y el [límite por hora](email.md) de la instancia. Superado un límite, se rechaza la solicitud (`429`, con la espera) y no se escribe nada. |
| **Cuando el correo no sale** | El rechazo o el silencio del servidor termina la solicitud: el enlace se revoca y nada espera (`502`); un límite agotado es un `429`. **Nunca** un fallback al cambio inmediato: eso se saltaría la comprobación. Los correos que no salieron no cuentan para ningún límite. |
| **El propietario de una instancia gestionada** | Sin cambios: no puede cambiar su dirección desde Perfil, y el cambio del host se confirma con un enlace que recibe en la dirección nueva, sin necesidad de sesión ([Cambios de dirección de correo electrónico](#email-change-notice)). |

El administrador ve la cuenta marcada como **Cambio de correo pendiente** en la pestaña [Usuarios](users/index.md), y puede revocar el enlace. Los correos de un cambio **completado** se envían cuando se confirma con el clic: consulta más abajo.

---

## 🔔 Cambios de dirección de correo electrónico {: #email-change-notice }

Cuando la dirección de correo electrónico de una cuenta ha cambiado, en [Perfil](../user/settings/profile.md), LibreFolio escribe dos correos breves, en el idioma de la cuenta: un **aviso** a la dirección que la cuenta tenía **antes**, y una **confirmación** a la **nueva** dirección, que ahora es la de la cuenta. Cuando el cambio esperó una [confirmación](#email-change-verified), estos dos salen una vez que se hace clic.

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CH["Cambio de dirección de correo electrónico<br>en Perfil"] --> OK["El cambio se realiza:<br>la respuesta nunca espera al correo"]
    OK --> CASE{"¿Solo cambiaron las mayúsculas<br>de las letras A a Z?"}
    CASE -->|"sí: no es un cambio"| SKIP["Sin aviso"]
    CASE -->|"no"| LIM{"¿3 cambios por hora<br>para la cuenta superados?"}
    LIM -->|"sí"| SKIP
    LIM -->|"no"| EN{"¿Correo electrónico activado?"}
    EN -->|"no"| LOG["Nada: una línea informativa<br>en el registro, no una advertencia"]
    EN -->|"sí"| SEND["Aviso a la dirección antigua,<br>en el idioma de la cuenta"]
    SEND --> NEW["Confirmación a la dirección nueva,<br>en el idioma de la cuenta"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND,NEW ok
```

| | El aviso y la confirmación |
| --- | --- |
| **Destinatarios** | El aviso a la dirección antigua, luego la confirmación a la nueva. Cada uno va por su cuenta: si uno no puede salir, el otro sí sale, y ninguno deshace el cambio. |
| **Lo que no dicen** | El aviso no muestra nada de la dirección nueva, ni siquiera el dominio; la confirmación, nada de la antigua. Ninguno tiene el nombre de usuario: ambos abren con un simple «Hola:» ([Notas de seguridad](email_troubleshooting.md#security)). |
| **Lo que dice el aviso** | Que la dirección cambió. Si el propietario no hizo el cambio, puede que alguien esté usando su cuenta: debe cambiar la contraseña de inmediato si aún puede, y avisarte. Sin enlace. |
| **Lo que dice la confirmación** | Que esta dirección es ahora la de la cuenta: inicia sesión con ella y recibe allí sus correos. A quien no tiene cuenta en la instancia se le dice que alguien escribió la dirección por error, y que te avise. Sin enlace. |
| **Nombre de la instancia** | El host de `LIBREFOLIO_PUBLIC_URL`, con su puerto si lo tiene, o «LibreFolio» cuando la variable no está configurada o no se puede usar: sin enlace, el aviso no lo necesita. |
| **Límite por hora** | Cuenta como cualquier correo. |
| **3 por hora por cuenta y por bandeja de entrada** | 3 cambios con correos por hora por cuenta, y 3 correos por hora por bandeja de entrada, se escriba como se escriba su dirección ([Contraseñas olvidadas](#forgot-password)). Una bandeja de entrada que supera su límite no recibe nada, la otra dirección sigue recibiendo su correo. Sin estos límites, una cuenta podría apuntar su correo a cualquier dirección y cambiarla de nuevo, para hacer que tu instancia escriba allí. |
| **Mayúsculas** | `Anna@example.com` por `anna@example.com` no es un cambio de dirección: no sale ningún correo. Las letras acentuadas cuentan como diferentes: `Émile@example.com` por `émile@example.com` es un cambio, con su aviso. |

---

## 🔗 Relacionado

- 📄 **[Correo electrónico](email.md)** — Dónde vive la configuración, las variables, ejemplos, …
- 📄 **[Correo electrónico: cuando no funciona](email_troubleshooting.md)** — Cuando no funciona, notas de seguridad
