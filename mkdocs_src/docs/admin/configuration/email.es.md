# 📧 Correo electrónico {: #email-variables }

- **Variables `LIBREFOLIO_SMTP_*`**: todas explicadas en [Correo electrónico](../email.md#variables).

## `LIBREFOLIO_SMTP_HOST` {: #librefolio-smtp-host }

Opcional. El servidor SMTP que envía los correos de LibreFolio, como `smtp.example.com`.

**Valor predeterminado**: _sin establecer_: correo desactivado.

## `LIBREFOLIO_SMTP_TLS` {: #librefolio-smtp-tls }

Cómo se cifra la conexión con el servidor SMTP: `starttls`, `tls` o `none`. Consulta [Modos de cifrado](../email.md#encryption-modes).

**Valor predeterminado**: `starttls`.

## `LIBREFOLIO_SMTP_PORT` {: #librefolio-smtp-port }

El puerto del servidor SMTP, solo cuando no es el habitual de su modo de cifrado.

**Valor predeterminado**: `587` con `starttls`, `465` con `tls`, `25` con `none`.

## `LIBREFOLIO_SMTP_USER` {: #librefolio-smtp-user }

El usuario para el inicio de sesión en el servidor SMTP, establecido junto con `LIBREFOLIO_SMTP_PASSWORD` ([Secretos](../configuration_secrets/secrets.md#secrets)).

**Valor predeterminado**: _sin establecer_: sin inicio de sesión.

## `LIBREFOLIO_SMTP_FROM` {: #librefolio-smtp-from }

El remitente de los correos, obligatorio en cuanto se establece un servidor.

**Valor predeterminado**: _sin establecer_.

## `LIBREFOLIO_SMTP_REPLY_TO` {: #librefolio-smtp-reply-to }

Adónde van las respuestas a los correos de LibreFolio.

**Valor predeterminado**: _sin establecer_: las respuestas van al remitente.

## `LIBREFOLIO_SMTP_MAX_PER_HOUR` {: #librefolio-smtp-max-per-hour }

Cuántos correos puede enviar la instancia en una hora, por proceso del servidor.

**Valor predeterminado**: `50`.

## `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` {: #librefolio-signup-emails-per-address }

Cuántos correos de registro puede activar una dirección de cliente en una hora, por proceso del servidor: un número entero, como mínimo 1. Consulta [Límites de los correos de activación y restablecimiento de contraseña](../email_flows/activation_limits.md#activation-limits).

**Valor predeterminado**: `20`.

Un único recuento para los registros, **Enviar el enlace de nuevo** y **¿Olvidaste tu contraseña?**. Superado el límite, se crea una cuenta nueva y queda en espera, y su correo se retiene.
