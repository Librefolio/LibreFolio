# ✉️ Enviar de nuevo el enlace del propietario {: #owner-link }

```bash
pipenv run ./dev.py user owner-link
```

En una instancia `managed` el propietario recibe dos enlaces solo por email: el que confirma una nueva dirección tras un cambio de `LIBREFOLIO_ADMIN_EMAIL`, y el que sirve para elegir una contraseña tras una restauración. Si ese email no salió, o el enlace caducó, este comando envía uno nuevo, sin reiniciar.

1. Lee en el registro por qué no salió el email: `The instance owner's link was not sent`, con un `reason`.
2. Repara el email ([Configuración del email](../../configuration/email.md)).
3. Ejecuta el comando.

- ⏱️ El enlace nuevo funciona una sola vez, durante 7 días. El anterior deja de funcionar.
- 📬 Va a la dirección de `LIBREFOLIO_ADMIN_EMAIL`. Si los dos enlaces están pendientes, se envía el de la nueva dirección.
- 🔒 El enlace nunca se imprime ni se escribe en el registro: quien lo abra puede quedarse con la cuenta del propietario.
- 🙋 Un enlace pedido con **¿Olvidaste tu contraseña?** no cuenta: el propietario pide otro desde la página de inicio de sesión.

## 📊 Lo que ve el panel de alojamiento {: #owner-link-panel }

`GET /api/v1/panel/status` da el estado del enlace en `owner_link`, o `null` cuando no hay ningún enlace pendiente.

- **`null` tras una restauración no significa que el propietario haya recuperado el acceso.** Una solicitud de **¿Olvidaste tu contraseña?**, de cualquiera que conozca la dirección del propietario, cancela el enlace de la restauración, caducado o no. `owner_link` nunca muestra el enlace de esa solicitud.
- **Si el email de esa solicitud no sale, su enlace también se cancela.** El propietario no tiene ni enlace ni contraseña, y este comando responde `no_pending_link`. Cuando el email funcione, el propietario usa de nuevo **¿Olvidaste tu contraseña?**.

??? info "`sent` es `false`, pero el email salió"

    Un enlace creado antes de LibreFolio 1.5 no tiene constancia de su email: `sent` sigue en `false` hasta que el enlace se usa o se sustituye. Este comando lo sustituye.

## 🤖 La respuesta para un script {: #owner-link-json }

El comando escribe una línea JSON en stdout. Todo lo demás, líneas de registro incluidas, va a stderr.

```json
{"owner_link":"sent"}
{"owner_link":"not_sent","reason":"email_off"}
```

El código de salida dice qué fue del enlace anterior:

| Salida | El enlace anterior | `reason` |
| --- | --- | --- |
| `0` | Sustituido: el nuevo se envió por email | ninguno |
| `1` | No se sabe: un error inesperado, con su tipo en stderr | `internal_error` |
| `2` | Intacto: un error de uso | no se escribe ninguna línea |
| `3` | Intacto: nada que enviar, o el email no puede salir | `not_managed`, `no_owner`, `no_pending_link`, `instance_blocked`, `email_off`, `no_public_url`, `rate_limited` |
| `5` | Cancelado, y el nuevo no salió: corrige la causa y ejecuta de nuevo el comando | `smtp_refused`, `recipient_refused`, `rate_limited` |

| `reason` | Qué hacer |
| --- | --- |
| `not_managed` | Nada: el comando es solo para instancias `managed` (`LIBREFOLIO_PROFILE`) |
| `no_owner` | Ninguna cuenta está registrada como propietaria: nombra una con [`user reassign-owner`](reassign_owner.md#reassign-owner) |
| `no_pending_link` | Nada espera al propietario. Lo mismo cuando otra cuenta ya tiene la nueva dirección: libérala y luego reinicia |
| `instance_blocked` | El proveedor de alojamiento bloquea la instancia: ejecuta de nuevo el comando cuando esté desbloqueada |
| `email_off` | El email está desactivado, o su configuración no se puede usar |
| `no_public_url` | `LIBREFOLIO_PUBLIC_URL` falta o no se puede usar |
| `rate_limited` | Se alcanzó el límite de emails por hora: inténtalo más tarde |
| `smtp_refused` | No se puede contactar con el servidor SMTP, o este rechazó el email: la línea de registro `Email not sent` dice por qué |
| `recipient_refused` | El servidor SMTP rechazó la dirección del propietario: revisa `LIBREFOLIO_ADMIN_EMAIL` |
