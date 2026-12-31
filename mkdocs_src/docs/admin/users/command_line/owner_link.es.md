# ✉️ Enviar de nuevo el enlace del propietario {: #owner-link }

```bash
pipenv run ./dev.py user owner-link
```

En una instancia `managed` el propietario recibe dos enlaces solo por email: el que confirma una nueva dirección tras un cambio de `LIBREFOLIO_ADMIN_EMAIL`, y el que sirve para elegir una contraseña tras una restauración que cerró la suya. Si ese email no salió, o el enlace caducó, este comando envía uno nuevo, sin reiniciar.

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
- **Una restauración que conserva [la contraseña de la copia de seguridad](../../backup_restore/restore_app.md#restore-owner) no envía ningún enlace**: `owner_link` es `null`, y este comando responde `no_pending_link`.

??? info "`sent` es `false`, pero el email salió"

    Un enlace creado antes de LibreFolio 1.5 no tiene constancia de su email: `sent` sigue en `false` hasta que el enlace se usa o se sustituye. Este comando lo sustituye.

### 📬 ¿Ha confirmado el propietario la dirección? {: #owner-email-confirmed }

En la misma respuesta, `owner_email_confirmed` dice si el propietario lee el buzón de `LIBREFOLIO_ADMIN_EMAIL`:

| Valor | Significado |
| --- | --- |
| `true` | Usó un enlace enviado por email a esa dirección: la confirmación de una dirección nueva, el enlace de contraseña de una restauración, o el pedido con **¿Olvidaste tu contraseña?** |
| `false` | La dirección se ha pedido, o ya es la suya, pero no ha usado ningún enlace de ese tipo |
| `null` | No se puede decir nada: la dirección nunca ha cambiado y no ha usado ningún enlace de ese tipo, no hay nadie registrado como propietario, o los datos restaurados todavía esperan a su propietario |

- **Solo cuenta un enlace que LibreFolio envía por email para esa dirección.** Un enlace impreso en la línea de comandos, o creado por un administrador, no cambia la respuesta.
- **Un enlace pedido con ¿Olvidaste tu contraseña? cuenta cuando se usa.** Pedirlo no basta: puede hacerlo cualquiera que conozca la dirección.
- **Un valor nuevo de `LIBREFOLIO_ADMIN_EMAIL` vuelve a empezar en `false`**, aunque el propietario ya hubiera confirmado esa dirección en el pasado.
- **Tras una restauración que devuelve la cuenta al propietario, vale `false`**, aunque hubiera confirmado la dirección antes de la copia de seguridad. Pasa a `true` cuando abre el enlace que recibió, o uno pedido con **¿Olvidaste tu contraseña?**.
- **Un propietario que conservó la contraseña de la copia de seguridad no recibió ningún enlace**: la respuesta sigue en `false` hasta que usa **¿Olvidaste tu contraseña?**.
- **Una restauración desde el panel de alojamiento que deja al propietario su contraseña deja también la respuesta que tenía la copia de seguridad.** No envía ningún enlace nuevo.

??? info "Una dirección confirmada antes de LibreFolio 1.5"

    Un enlace creado antes de LibreFolio 1.5 no tiene constancia de su email. Una dirección confirmada con uno de ellos da `null`.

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
