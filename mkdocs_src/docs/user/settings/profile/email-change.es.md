# 📧 Cambiar tu correo electrónico {: #email-change }

Tu correo electrónico es la vía para recuperar tu cuenta, por lo que una nueva dirección exige tu contraseña actual. Cuando tu instancia
puede enviar correos con enlaces, también espera a que la confirmes desde la nueva dirección.

??? info "Solo entras desde un proveedor"

    Sin una contraseña de LibreFolio, tu correo viene del proveedor: lo cambias allí ([Cuenta SSO](sso.md#email-and-password)).

---

## 🔑 Introduce la nueva dirección y tu contraseña {: #type-password }

1. Desbloquea la pestaña [Perfil](index.md) y escribe la nueva dirección en **Correo electrónico**.
2. Aparece debajo un campo **Contraseña actual**: *Para cambiar el correo electrónico, introduce tu contraseña actual. Se cerrará la sesión en tus otros
   dispositivos.* Escribe tu contraseña; hasta entonces, el botón de guardado del correo y **guardar todo** permanecen
   deshabilitados.
3. Guarda.

| La pestaña dice | Qué hacer |
|---|---|
| *La contraseña actual es incorrecta* | Tu nuevo correo permanece en su campo y la contraseña se vacía: vuelve a escribirla y guarda |
| *Demasiadas contraseñas incorrectas: espera unos minutos e inténtalo de nuevo.* | Las contraseñas incorrectas introducidas aquí y los inicios de sesión fallidos con tu nombre de usuario desde la misma dirección cuentan para el mismo límite: tras 10 intentos en 15 minutos, ambos se rechazan durante un máximo de 15 minutos. Ambos campos conservan lo que escribiste: vuelve a guardar cuando termine la espera |
| Otro motivo, como una dirección que ya usa otra cuenta (como su correo electrónico o su nombre de usuario, sin importar las mayúsculas) | Tu correo actual vuelve a aparecer |

??? info "Solo han cambiado las mayúsculas"

    `Anna@example.com` en lugar de `anna@example.com` sigue siendo tu dirección: no se pide contraseña, el cambio se guarda al instante, no se
    cierra la sesión en ningún dispositivo y la dirección sigue verificada. Solo las letras de la A a la Z coinciden de esta forma: `Émile@example.com`
    y `émile@example.com` son dos direcciones diferentes.

---

## ✅ Confirmar la nueva dirección {: #email-change-verified }

Cuando tu instancia puede enviar correos con enlaces, una nueva dirección **no se usa hasta que la confirmes**: debe poder recibir correo y debes ser tú quien la abra.

1. Guarda la nueva dirección con tu contraseña actual. Tu cuenta conserva su correo actual y la sesión sigue iniciada
   en todas partes. Un cuadro azul bajo **Correo electrónico** muestra la dirección pendiente, **escrita por completo** para que se vea cualquier error tipográfico, cuándo caduca su
   enlace, **Enviar de nuevo** y **Cancelar la solicitud**.
2. LibreFolio envía un enlace por correo electrónico, válido durante **24 horas**, a la **nueva** dirección. La dirección que tienes ahora recibe un aviso de que
   se solicitó un cambio, sin ningún dato de la nueva dirección, y la recomendación de cambiar tu contraseña si no fuiste tú.
3. Abre el enlace y pulsa **Confirmar la nueva dirección**. LibreFolio abre tu Perfil con la nueva dirección, ya
   verificada. La sesión permanece iniciada en ese navegador; se cierra la sesión en todos los demás dispositivos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile-email-pending"
         alt="La pestaña Perfil con un cambio de dirección pendiente: bajo Correo electrónico, la dirección actual, y un cuadro azul Pendiente de confirmación con la nueva dirección completa, la hora a la que caduca su enlace y los botones Enviar de nuevo y Cancelar la solicitud">
</div>

### 🔗 Qué muestra la página del enlace {: #link-page }

La confirmación mediante el enlace solo funciona desde dentro de tu cuenta. En cuanto se abre, antes de cualquier clic, la página comprueba el enlace
sin usarlo:

| En ese navegador | La página muestra |
|---|---|
| La cuenta que solicitó el cambio tiene la sesión iniciada | **Confirmar la nueva dirección**: basta con un clic |
| Nadie tiene la sesión iniciada (una ventana privada, otro navegador) | Un botón para iniciar sesión con esa cuenta; vuelves a la página, donde un clic confirma |
| Otra cuenta tiene la sesión iniciada | Que el enlace pertenece a otra cuenta, pero nunca indica cuál. Su botón cierra la sesión de esa cuenta y abre el inicio de sesión |
| El enlace ya no funciona: cancelado, reemplazado, usado, caducado o incompleto | Que no funciona, con la opción de volver al inicio de sesión. Nada ha cambiado: solicítalo de nuevo desde tu Perfil |

Así, quien reciba el enlace por error no puede hacer nada con él, y el enlace sigue siendo válido para ti. Un programa de correo que
abre enlaces por sí solo tampoco confirma nada: solo lo hace el clic en **Confirmar la nueva dirección**.

### ⏳ Mientras la dirección espera {: #while-waiting }

- **Enviar de nuevo**: un nuevo enlace, con una nueva caducidad; el anterior deja de funcionar en cuanto se envía el nuevo correo. Deben pasar al menos
  60 segundos entre envíos; como máximo, 5 correos de confirmación por hora.
- **Cancelar la solicitud**: el enlace deja de funcionar y tu dirección se mantiene.
- La solicitud también se cancela cuando cambias o restableces tu contraseña, desactivas la cuenta o solicitas otra
  dirección, y cuando un administrador revoca el enlace desde la pestaña Usuarios.
- **Si el correo no se envía**: la pestaña indica por qué (*No se pudo enviar el correo*, el servicio de correo no está disponible en este momento, se solicitaron demasiados correos).
  Tu dirección no cambia y no queda nada pendiente: LibreFolio nunca la cambia sin la confirmación.
- **Si la dirección se ocupa mientras tanto**: aparece *Este enlace ya no funciona* cuando pulsas **Confirmar la nueva dirección**.

---

## 📬 Una vez cambiada la dirección {: #changed }

Sin enlaces por correo, la dirección cambia en cuanto guardas; con ellos, cuando confirmas. Después:

- la sesión permanece iniciada en el dispositivo donde lo hiciste; se cierra la sesión en todos los demás dispositivos;
- cualquier enlace de restablecimiento de contraseña enviado antes del cambio deja de funcionar, incluso uno que siga esperando en tu buzón antiguo;
- cuando tu instancia puede enviar correos, la dirección antigua recibe un aviso del cambio, sin ningún dato de la nueva, y
  qué hacer si no fuiste tú; la nueva dirección recibe una confirmación de que ya pertenece a tu cuenta, sin ningún dato de la antigua. Si no llega alguno de los dos,
  revisa también la carpeta de spam.

!!! info "Por qué tu contraseña"

    Un enlace de restablecimiento de contraseña enviado a tu dirección permite a quien lo lea elegir una nueva contraseña. Sin esta comprobación,
    alguien que tenga acceso momentáneo a tu sesión abierta (un ordenador desbloqueado, una cookie de sesión robada) podría poner su
    propia dirección en tu cuenta y conservarla para siempre.

---

## 🔗 Relacionados

- 🔑 **[Cambiar contraseña](password.md)** — El mismo límite para contraseñas incorrectas
- 📬 **[Si LibreFolio te pide que confirmes tu correo electrónico](../../getting-started/register.md#verify-email)** — Confirmar una dirección al registrarte
