# 🖥️ Configuración › Administración › Correo {: #email-tab }

**En LibreFolio**: **Configuración** (icono de engranaje en la barra lateral) › **Administración** › la
pestaña **Correo**, después de **Copia de seguridad** (en un teléfono: el icono de escudo y luego el icono de sobre). Solo los administradores
la ven. El icono de libro de la parte superior abre la guía [Correo electrónico](index.md).

Si el correo funciona, cuántos correos quedan en esta hora y un correo de prueba para ti.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="email" alt="La pestaña Correo con el correo funcionando: el estado Listo, quedan 47 correos de 50 en esta hora y el botón Enviar un correo de prueba"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚦 El estado {: #state }

| Estado | Qué significa | Qué muestra la pestaña |
| --- | --- | --- |
| **Desactivado** | `LIBREFOLIO_SMTP_HOST` no está establecida: no se envía nada. Este es el valor predeterminado. | Una explicación breve y una referencia a esta guía. |
| **Listo** | Todas las variables se pueden usar. | Los correos restantes de esta hora, los avisos que correspondan, la dirección con la que empiezan los enlaces enviados por correo y [su comprobación](#links-check), y **Enviar un correo de prueba**. |
| **No funciona** | Una variable no se puede usar: el correo electrónico permanece desactivado hasta que se corrija. | El problema, con el nombre de la variable responsable, y un recordatorio de reiniciar después de la corrección. |

!!! note "✅ Listo no significa que ya se haya entregado un correo"

    **Listo** significa que todas las variables se pueden usar. LibreFolio no contacta con el servidor hasta que envía
    un correo: solo un correo de prueba demuestra que el servidor acepta tu correo.

- **No funciona** indica un problema a la vez, el primero que encuentra: corrígelo en `.env`, reinicia y vuelve a
  comprobar. [Problemas de configuración](../email_troubleshooting/configuration.md#configuration-problems) indica qué
  comprobar para cada uno.
- Con **Listo**, la pestaña cuenta los correos restantes, por ejemplo **Quedan 48 correos de 50 en esta hora**: los últimos
  60 minutos, no la hora del reloj. Cuando no queda ninguno, indica en cuántos minutos puede salir el siguiente.
  Con varios procesos del servidor, cada uno cuenta los suyos: la pestaña muestra el recuento del proceso
  que respondió.
- La advertencia de cifrado aparece cuando `LIBREFOLIO_SMTP_TLS=none` apunta a un servidor fuera de tu red
  local: [Notas de seguridad](../email_troubleshooting/security.md#security).
- Aparece un aviso sobre `LIBREFOLIO_PUBLIC_URL` cuando no está establecida (información: los correos funcionan, pero ningún
  correo con un enlace puede salir) o no se puede usar como inicio de un enlace (advertencia):
  [Correos con un enlace](../email_flows/public_url.md#public-url).

---

## 🧭 La dirección de los enlaces enviados por correo {: #links-check }

Con el estado **Listo** y un `LIBREFOLIO_PUBLIC_URL` utilizable, la pestaña muestra *Los enlaces de los correos empiezan
por …*, seguido de esa dirección, y comprueba desde este navegador que **esta** instancia responde allí. Es la misma
comprobación firmada que la de los diálogos de invitación y restablecimiento ([La dirección del servidor de un enlace](../users/share_link.md#server-address)).

| Mensaje | Qué significa |
| --- | --- |
| *Comprobando desde este dispositivo que esta instancia responde en esa dirección…* | La comprobación está en curso. |
| *Esta instancia responde en esa dirección, desde este dispositivo.* | Bien: los enlaces llegan a esta instancia de LibreFolio, al menos desde aquí. |
| *Desde este dispositivo, en esa dirección responde otro servidor, no esta instancia.* … | Algo responde allí, pero no esta instancia de LibreFolio. |
| *Este dispositivo no consigue llegar a esta instancia en esa dirección.* … | Ninguna respuesta que este navegador pudiera leer: una dirección incorrecta o cerrada, un nombre que este dispositivo no resuelve, ninguna respuesta en 8 segundos, un navegador que impide que una página pública acceda a una dirección local o que primero te pide permiso, o una versión anterior de LibreFolio que no puede responder a la comprobación. |
| *Esta página usa https://, mientras que LIBREFOLIO_PUBLIC_URL empieza por http://* … | Este navegador no puede comprobar una dirección `http://` desde una página `https://`, y los enlaces de los correos viajarían sin cifrar: establece la variable con la dirección `https://`. |
| *Este navegador no consigue leer LIBREFOLIO_PUBLIC_URL como una dirección* … | El navegador lee las direcciones con algo más de rigor que el servidor: puede que los enlaces no se abran. Comprueba el valor. |

!!! warning "📱 Solo este dispositivo"

    La comprobación se ejecuta desde el navegador que estás usando, así que indica lo que ve este dispositivo. Una VPN,
    una dirección IP directa, su DNS o su red pueden ser distintos de los de tus usuarios: después de una
    advertencia, comprueba desde otro dispositivo antes de cambiar la variable. **Comprobar de nuevo** repite la
    comprobación, por ejemplo después de cambiar de red.

- La comprobación se ejecuta una vez al abrir la pestaña, no después de cada correo de prueba. **Comprobar de nuevo** aparece
  con una advertencia.
- No se comprueba nada con el estado **Desactivado** o **No funciona**, ni cuando `LIBREFOLIO_PUBLIC_URL`
  no está establecida o no se puede usar, algo que indica el aviso anterior.

---

## ✉️ El correo de prueba {: #test-email }

**En LibreFolio**, **Configuración › Administración › Correo**, con el estado **Listo**: **Enviar un correo de prueba**
te envía un correo a ti mismo.

- **A tu dirección**: el correo de tu cuenta, como en [Perfil](../../user/settings/profile/index.md). No hay ningún campo
  para escribir otra.
- **En tu idioma**: el de tus [Preferencias](../../user/settings/preferences.md) o, en su defecto, el **Idioma Predeterminado** de la
  instancia ([Configuración Global](../settings/index.md)) o, en último caso, el inglés.
- **Qué dice**: el asunto es **LibreFolio test email** en inglés. El mensaje nombra tu instancia por la
  dirección con la que el navegador llegó a ella, no por `LIBREFOLIO_PUBLIC_URL`, y dice que, si puedes
  leerlo, LibreFolio puede enviar correos. Llega como texto sin formato con una versión HTML.
- **Se cuenta dentro del límite por hora**, incluso cuando el servidor lo rechaza.

El resultado aparece debajo del botón. **Correo de prueba enviado a tu dirección**: el servidor SMTP aceptó el
mensaje; revisa tu bandeja de entrada y la carpeta de spam. En caso contrario, la pestaña indica qué salió mal:
[Errores de envío](../email_troubleshooting/sending.md#sending-errors).

Mientras LibreFolio habla con el servidor, el botón
indica **Enviando…**: LibreFolio espera hasta 20 segundos por cada paso, así que un servidor que no
responde tarda un poco en fallar.
