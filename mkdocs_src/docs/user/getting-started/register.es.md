# 📝 1. Registra tu cuenta

Abre la dirección de LibreFolio (por ejemplo, `http://localhost:6040`): aparecerá la página de inicio de sesión. Haz clic en **Regístrate aquí** para crear una cuenta.

Si la página de inicio de sesión no muestra **Regístrate aquí**, tu administrador solo permite el acceso con un enlace de invitación o ha cerrado el registro: pídele una invitación o una cuenta. Si tienes una invitación, sigue [Si has recibido un enlace de invitación](#invitation-link).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="02-register-empty" alt="Formulario de registro" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Completa tus datos:

- 👤 **Nombre de usuario** — único, de 3 a 50 caracteres, sin `@`: con él inicias sesión. Los espacios, las letras acentuadas y los signos como `.`, `_`, `-` o `+` están permitidos. Al iniciar sesión, LibreFolio interpreta cualquier cosa con un `@` como una dirección de correo electrónico, por lo que el formulario rechaza uno: *El nombre de usuario no puede contener @: para iniciar sesión, siempre puedes usar tu dirección de correo electrónico.*
- 📧 **Correo electrónico** — una dirección válida; también sirve para iniciar sesión.
- 🔑 **Contraseña** y **Confirmar contraseña** — el indicador de seguridad te dice cuándo la contraseña es suficientemente segura.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="03-register-filled" alt="Registro con indicador de seguridad de la contraseña" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! info "Primer usuario = Administrador"

    La primera cuenta que se registra se convierte en el **administrador**: gestiona la **[Configuración global](../../admin/settings/index.md)** de toda la instancia y todas las funciones de administración.

---

## ✉️ Si has recibido un enlace de invitación {: #invitation-link }

Un administrador puede invitarte con un enlace propio, por mensaje o por correo electrónico: el correo es *Te han invitado a LibreFolio*, y su botón **Crea tu cuenta** abre el enlace.

1. Abre el enlace. LibreFolio lo comprueba y después muestra el formulario de registro con una nota de que te han invitado; una segunda nota te indica cuándo la invitación te convierte en administrador.
2. Si el administrador escribió tu dirección de correo electrónico en la invitación, ya está rellenada: puedes cambiarla.
3. Elige tu nombre de usuario y contraseña, y haz clic en **Registrarse**.
4. Volverás a la página de inicio de sesión, con una confirmación: inicia sesión con tu nueva cuenta.

- ⏱️ Un enlace de invitación funciona una sola vez, durante 7 días. Si la página indica que el enlace ha caducado, ya se ha usado, se ha retirado o no es válido, pide uno nuevo a tu administrador.
- 📬 Si la instancia te pide que confirmes tu dirección de correo electrónico, abre el enlace que te envía por correo antes de iniciar sesión: consulta [Si LibreFolio te pide que confirmes tu correo electrónico](#verify-email).
- 🔒 En cuanto se abre la página, la barra de direcciones pierde la parte secreta del enlace: conserva el mensaje que recibiste por si necesitas volver a abrir el enlace. Si la página indica que el enlace está incompleto, ábrelo de nuevo desde ese mensaje.
- 🚪 Si la página indica que el registro está deshabilitado, el administrador ha cerrado los registros por ahora: pregúntale.

---

## 📬 Si LibreFolio te pide que confirmes tu correo electrónico {: #verify-email }

Algunas instancias piden a cada cuenta nueva que confirme su dirección de correo electrónico antes del primer inicio de sesión. En ese caso, después de **Registrarse**:

1. La página de inicio de sesión dice: *Cuenta creada. Te estamos enviando un correo electrónico con un enlace para activarla: ábrelo en un plazo de 24 horas y luego inicia sesión. ¿No recibiste el correo tras unos minutos? Revisa la carpeta de spam y luego inicia sesión con tu nombre de usuario y contraseña: se te ofrecerá un nuevo enlace.* Todavía no puedes iniciar sesión.
2. Abre el correo *Confirma tu dirección de correo electrónico* y haz clic en **Confirma mi dirección de correo electrónico**. Si el botón no funciona, copia en tu navegador la dirección que aparece debajo.
3. El botón abre una página de LibreFolio que te pide confirmación. Haz clic allí en **Confirma mi dirección de correo electrónico**: LibreFolio confirmará tu dirección y te devolverá a la página de inicio de sesión, con una confirmación: inicia sesión con tu nombre de usuario y contraseña.

- 🖱️ ¿Por qué un clic más? Algunos servicios de correo abren los enlaces de un mensaje por su cuenta para comprobarlos: el clic garantiza que eres tú quien confirma.
- 🙋 Si no te registraste en esta instancia, simplemente cierra la página: no ocurrirá nada.
- ⏱️ El enlace funciona una sola vez, durante 24 horas.
- 📭 ¿No recibiste el correo? Revisa la carpeta de spam. Después, en la página de inicio de sesión, inicia sesión con tu nombre de usuario y contraseña: LibreFolio indicará que tu dirección aún no está verificada y ofrecerá **Enviar el enlace de nuevo** más abajo. Un nuevo enlace sustituye a los anteriores. Si lo solicitas con demasiada frecuencia, o tras demasiadas contraseñas incorrectas, la página te indicará cuántos minutos faltan para poder solicitarlo de nuevo.
- 🚦 Si la página de inicio de sesión indica, en cambio, que el correo de activación no ha podido salir ahora porque hubo demasiados registros desde tu red en la última hora (o la instancia ha enviado demasiados correos), no hay ningún correo en camino. Tu cuenta se ha creado igualmente: espera los minutos que indique la página, inicia sesión con tu nombre de usuario y contraseña, y se te ofrecerá **Enviar el enlace de nuevo**.
- ⌛ Si la página indica que el enlace ha caducado, inicia sesión de la misma manera: se te ofrecerá un nuevo enlace. Si mientras tanto la instancia se ha quedado sin plazas libres, pregunta a tu administrador.
- ✅ Si la página indica que el enlace ya se ha usado, es probable que tu cuenta ya esté activa: inicia sesión.
- 🔒 Al igual que con una invitación, la barra de direcciones pierde la parte secreta del enlace en cuanto se abre la página: conserva el correo hasta que tu cuenta esté activa.
