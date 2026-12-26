# 📨 Enlaces enviados por un administrador {: #admin-links }

Un enlace de invitación o de restablecimiento de contraseña creado por un administrador se puede enviar por correo electrónico, en lugar de copiarlo a mano.

Condición: correo electrónico **Listo** y una `LIBREFOLIO_PUBLIC_URL` utilizable ([Correos electrónicos con un enlace](public_url.md#public-url)).
Entonces los diálogos de invitación y de restablecimiento de contraseña de [Usuarios e invitaciones](../users/share_link.md#send-by-email) muestran **Enviar por correo electrónico** bajo el enlace.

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
| **El idioma de la instancia** | El correo está en el **Idioma predeterminado** de la instancia ([Configuración global](../settings/index.md)). |
| Inglés, Italiano, Francés, Español | Para alguien que lee otro idioma. |

El idioma del correo es solo el del correo: no pasa a ser el idioma de la cuenta creada por la invitación.

Para establecer el **Idioma predeterminado** antes de que un administrador lo haya guardado, **en el archivo `.env`** (`en`, `it`, `fr` o `es`):

```bash
LIBREFOLIO_DEFAULT_LANGUAGE=it
```

Consulta [Variables de entorno](../configuration_accounts/sign_ups.md#accounts).

- **El enlace del correo empieza por `LIBREFOLIO_PUBLIC_URL`**, sea cual sea la **Dirección del servidor** que muestre el diálogo: solo la parte secreta del enlace viaja desde el diálogo. El diálogo lo dice encima del botón.
- Con un proveedor de acceso, la página del enlace de restablecimiento de contraseña también puede vincular el usuario que la persona tiene allí ([Un enlace para volver a entrar](../users/reset_links.md#way-back)).
- Por qué no salió un correo: [Errores de envío](../email_troubleshooting/sending.md#sending-errors).
- Cada correo cuenta para el límite por hora.
