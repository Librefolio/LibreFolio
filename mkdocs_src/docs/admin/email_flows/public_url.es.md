# 🌐 Correos electrónicos con un enlace {: #public-url }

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

Es la misma variable que la línea de comandos pone delante de los enlaces que imprime: [Cuentas y registros](../configuration_accounts/sign_ups.md#accounts).

**La rama «no»** del diagrama (variable ausente o una dirección que incumple estas reglas), además del rechazo `EMAIL_LINKS_UNAVAILABLE`:

- el correo de prueba sigue funcionando;
- **Requerir verificación de correo electrónico** no se puede activar ([Verificación de correo electrónico](verification.md#verification));
- los enlaces que copias, por ejemplo desde la [línea de comandos](../cli_tools/index.md), se quedan como están.

**Cuánto tiempo son válidos los enlaces**, escrito en el correo:

| Enlace | Válido durante |
| --- | --- |
| Nueva invitación | 7 días |
| Restablecimiento de contraseña | 30 minutos |
| Verificación | 24 horas |
| Configuración del administrador inicial | 72 horas |

**La parte secreta** del enlace va después de `#`: los navegadores nunca la envían al servidor, así que queda fuera de los registros del servidor y del proxy.

**Para comprobarlo:**

- Con el correo electrónico **Listo**, Configuración › Administración › Correo electrónico muestra un aviso cuando `LIBREFOLIO_PUBLIC_URL` no está configurada o no se puede usar, y el registro de inicio tiene una línea ([Qué dice el registro](../email_troubleshooting/logs.md#logs)).
- Una vez que se puede usar, la pestaña muestra la dirección y comprueba, desde tu navegador, que esta instancia responde allí: [La dirección en los enlaces enviados por correo](../email/email_tab.md#links-check).
- Desde cualquier lugar, `/api/v1/system/instance` muestra `"links": true` cuando tanto el correo electrónico como la dirección están bien.
