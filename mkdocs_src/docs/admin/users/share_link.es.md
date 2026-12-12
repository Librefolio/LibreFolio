# 🌐 Compartir un enlace

Un enlace de invitación o de restablecimiento de contraseña, una vez creado, aparece en el mismo panel: compruebas desde dónde empieza y luego lo copias o dejas que LibreFolio lo envíe por correo electrónico.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-invite-link" alt="La dirección del servidor, el enlace y sus acciones"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🌐 La dirección del servidor de un enlace {: #server-address }

Los enlaces de invitación y de restablecimiento de contraseña se muestran en el mismo panel:

- **Dirección del servidor**: dónde empieza el enlace. Se rellena con `LIBREFOLIO_PUBLIC_URL` cuando el servidor define esa variable; de lo contrario, con la dirección que usa tu navegador ahora. *Cámbiala si tus usuarios llegan a LibreFolio por otra dirección*: por ejemplo, tú estás en `http://192.168.1.10:6040` en casa y tus usuarios pasan por `https://librefolio.example.com`.
- **Enlace**: la dirección del servidor seguida de la ruta del enlace. **Copiar** lo pone en el portapapeles; si el navegador lo rechaza, se selecciona el enlace para que puedas copiarlo a mano. *Válido hasta…* indica su caducidad.

Cuando cambias la dirección, medio segundo después de que dejes de escribir, el navegador comprueba que **esta** instancia responde allí, y no un servidor cualquiera: carga `<address>/api/v1/auth/address-probe.png?nonce=…`. La dirección escrita en sí no se comprueba.

| Mensaje | Qué significa |
|---|---|
| *Comprobando que este LibreFolio responde en esta dirección…* | La comprobación está en curso |
| *Esta instancia responde en esta dirección.* | El enlace llega a este LibreFolio |
| *Algo responde en esta dirección, pero no es esta instancia: compruébalo antes de compartir.* | Allí responde otro LibreFolio: probablemente no sea la dirección que querías |
| *No se pudo comprobar esta dirección desde este navegador: aun así puedes compartir el enlace.* | El navegador no cargó la imagen ([por qué](#probe-unverifiable)) |
| *Introduce una dirección que empiece por http:// o https://, sin ? ni #.* | No es una dirección: **Copiar** permanece desactivado hasta que la corrijas |

Sea cual sea el resultado, excepto si la dirección no es válida, puedes copiar el enlace: la comprobación solo es un consejo. Al volver a la dirección escrita, el mensaje desaparece. Cómo funciona: [Sonda de dirección](../../developer/architecture/security/address-probe.md#address-probe), para desarrolladores.

### ❓ Por qué no se puede comprobar una dirección {: #probe-unverifiable }

- Nada responde allí: una dirección errónea o cerrada, o ninguna respuesta en 8 segundos.
- Una página `https://` comprueba una dirección `http://`, algo que el navegador bloquea.
- Una página en una dirección pública comprueba una dirección local, algo que algunos navegadores bloquean o solo permiten tras pedir tu permiso.
- Una instancia bloqueada no sirve la imagen, y un LibreFolio más antiguo no se puede comprobar.

!!! tip "🌐 Configura la dirección una vez"

    **Dónde:** en el archivo `.env` de LibreFolio, la dirección que abren tus usuarios:

    ```bash
    LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
    ```

    El panel parte de ahí: [Cuentas y registros](../configuration_accounts/sign_ups.md#accounts). La [línea de comandos](command_line/index.md) también la pone delante de los enlaces que imprime.

---

## 📧 Enviar por correo electrónico {: #send-by-email }

Condición: correo electrónico **Listo** y `LIBREFOLIO_PUBLIC_URL` establecida en una dirección que LibreFolio pueda usar ([Correos con un enlace](../email_flows/public_url.md#public-url)). Entonces ambos diálogos de enlace tienen **Enviar por correo electrónico** debajo del enlace. Sin correo electrónico, el botón no aparece: copia el enlace.

| | Invitación | Enlace para restablecer contraseña |
|---|---|---|
| **Destinatario** | **Enviar a** parte de la dirección escrita en la invitación; puedes cambiarla. Si se deja vacío, el correo va a la dirección de la invitación; si no hay ninguna, el diálogo pide una dirección | Ningún campo: va a la dirección de la cuenta, y solo mientras la cuenta está activa |
| **Idioma** | **Idioma del correo electrónico**: el **Idioma predeterminado** de la instancia, a menos que elijas otro | El idioma de la cuenta |

- 🌐 **El enlace del correo electrónico empieza por `LIBREFOLIO_PUBLIC_URL`**, sea cual sea la **Dirección del servidor** que se muestre arriba: el diálogo lo indica.
- 📨 **El resultado** aparece en el diálogo: *Enviado a…* con la dirección y el idioma del correo electrónico, y un recordatorio de que el destinatario también debería revisar la carpeta de spam si no llega; o el motivo por el que el correo no se envió ([Errores de envío](../email_troubleshooting/sending.md#sending-errors)).

Reglas y límites: [Enlaces enviados por un administrador](../email_flows/admin_links.md#admin-links).
