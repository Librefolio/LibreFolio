# 📝 1. Registra tu cuenta

Tu cuenta es tu nombre de usuario, tu correo electrónico y tu contraseña: los eliges en el formulario de registro.

<div class="lf-screenshot-carousel" data-carousel="register-form" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="auth" data-name="02-register-empty" data-title="Formulario vacío"
         alt="El formulario de registro, vacío: Correo electrónico, Nombre de usuario, Contraseña y Confirmar contraseña, el botón Registrarse y el enlace Iniciar sesión">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="auth" data-name="03-register-filled" data-title="Fortaleza de la contraseña"
         alt="El formulario de registro rellenado, con la barra de fortaleza en Muy segura y todos los requisitos de la contraseña marcados como cumplidos">
</div>

1. Abre la dirección de tu LibreFolio (por ejemplo, `http://localhost:6040`): aparece la página de inicio de sesión.
2. Haz clic en **Regístrate aquí**.
3. Rellena tus datos y haz clic en **Registrarse**.

| Campo | Regla |
|---|---|
| 👤 **Nombre de usuario** | Único, de 3 a 50 caracteres, sin `@`: inicias sesión con él. Los espacios, las letras acentuadas y los símbolos como `.`, `_`, `-` o `+` están permitidos |
| 📧 **Correo electrónico** | Una dirección válida; también sirve para iniciar sesión |
| 🔑 **Contraseña** y **Confirmar contraseña** | Todos los requisitos de la lista que aparece bajo el campo; la barra de fortaleza indica cuándo es suficientemente segura |

Se rechaza un nombre de usuario con `@`: al iniciar sesión, LibreFolio interpreta cualquier cosa con un `@` como una dirección de correo electrónico. El
formulario dice *El nombre de usuario no puede contener @: para iniciar sesión, siempre puedes usar tu dirección de correo electrónico.*

!!! info "Primer usuario = Administrador"

    La primera cuenta que se registre se convierte en el **administrador**: gestiona la
    **[Configuración global](../../admin/settings/index.md)** de toda la instancia y todas las funciones de administración.

??? note "No **Regístrate aquí** en la página de inicio de sesión"

    Tu administrador solo deja entrar a la gente con un enlace de invitación, o ha cerrado los registros: pide a tu administrador una
    invitación o una cuenta. Si tienes una invitación, consulta [más abajo](#invitation-link).

---

## ✉️ Si has recibido un enlace de invitación {: #invitation-link }

Un administrador puede invitarte con un enlace propio, por mensaje o por correo electrónico (*Una invitación a LibreFolio*,
con un botón **Crear tu cuenta**).

1. Abre el enlace. El formulario de registro muestra una nota que indica que te han invitado, y una segunda nota cuando la
   invitación te convierte en administrador.
2. Tu dirección de correo electrónico ya está rellenada si el administrador la escribió en la invitación: puedes cambiarla.
3. Elige tu nombre de usuario y tu contraseña, y haz clic en **Registrarse**.
4. De vuelta en la página de inicio de sesión, con una confirmación: inicia sesión con tu nueva cuenta.

- ⏱️ Un enlace de invitación funciona una sola vez, durante 7 días. Si la página dice que ha caducado, que ya se ha utilizado o retirado, o que
  no es válido, pide uno nuevo a tu administrador.
- 🔒 En cuanto se abre la página, la barra de direcciones pierde la parte secreta del enlace. Conserva el mensaje: si la página dice
  que el enlace está incompleto, vuelve a abrirlo desde allí.
- 🚪 Si la página dice que el registro está deshabilitado, el administrador ha cerrado los registros por ahora: pide ayuda a tu administrador.
- 🪪 Si la página tiene un botón con el nombre de un proveedor de acceso, púlsalo para usar la cuenta que tienes allí: no eliges
  contraseña, y tu dirección de correo es la del proveedor.
- 📬 Si la instancia te pide que confirmes tu correo electrónico, hazlo antes de iniciar sesión ([más abajo](#verify-email)).

---

## 📬 Si LibreFolio te pide que confirmes tu correo electrónico {: #verify-email }

Algunas instancias piden a cada cuenta nueva que confirme su correo electrónico antes del primer inicio de sesión. En ese caso, después de **Registrarse**:

1. La página de inicio de sesión dice que tu cuenta está creada y que un correo electrónico con un enlace, válido durante 24 horas, está en camino.
   Todavía no puedes iniciar sesión.
2. Abre el correo electrónico *Confirma tu dirección de correo* y haz clic en **Confirmar mi dirección de correo**. Si el botón no funciona,
   copia en tu navegador la dirección que aparece debajo.
3. La página de LibreFolio que se abre te pide que confirmes: haz clic en **Confirmar mi dirección de correo** también allí. Vuelves a
   la página de inicio de sesión, con una confirmación: inicia sesión.

El segundo clic existe porque algunos servicios de correo electrónico abren los enlaces de un mensaje por sí mismos para comprobarlos: de este modo se garantiza que seas tú quien confirma. Si no te registraste en esta instancia, cierra la página: no ocurre nada.

### 📭 Sin correo electrónico, o con un enlace que no funciona {: #no-email }

Mira primero en la carpeta de spam. Después inicia sesión con tu nombre de usuario y contraseña: LibreFolio dice que tu dirección aún no está
verificada y ofrece **Enviar el enlace de nuevo**.

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="login-verify-email"
         alt="La página de inicio de sesión después de iniciar sesión con una dirección aún no verificada: un aviso azul para abrir el enlace del correo de activación o solicitar uno nuevo, con el botón Enviar el enlace de nuevo, encima de los campos de nombre de usuario y contraseña">
</div>

| La página dice | Qué hacer |
|---|---|
| El correo de activación no se ha podido enviar en este momento (demasiados registros desde tu red en la última hora, o demasiados correos de la instancia) | Tu cuenta existe, pero no hay ningún correo en camino. Espera los minutos que indique la página y luego inicia sesión: se te ofrece **Enviar el enlace de nuevo** |
| El enlace ha caducado | Inicia sesión de la misma manera: se te ofrece un enlace nuevo. Si mientras tanto la instancia se ha quedado sin plazas libres, pide ayuda a tu administrador |
| El enlace ya se ha utilizado | Probablemente tu cuenta ya esté activa: inicia sesión |
| Has hecho demasiadas solicitudes, o has introducido demasiadas veces una contraseña incorrecta | Indica en cuántos minutos puedes volver a solicitarlo |

El enlace funciona una sola vez; uno nuevo sustituye a los anteriores. Al igual que con una invitación, la barra de direcciones pierde la parte secreta
del enlace en cuanto se abre la página: conserva el correo electrónico hasta que tu cuenta esté activa.

---

## 🔗 Relacionado

- ✉️ **[Invitaciones](../../admin/users/invitations.md)** — Cómo te invita un administrador

<nav class="lf-step-nav" markdown>
[← Primeros pasos](index.md){ .lf-step-nav__prev }
[2. Iniciar sesión →](sign-in.md){ .lf-step-nav__next }
</nav>
