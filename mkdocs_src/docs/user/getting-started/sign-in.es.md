# 🔐 2. Inicia sesión

Después de registrarte, vuelves a la página de inicio de sesión.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="01-login"
         alt="La tarjeta de inicio de sesión: el campo Nombre de Usuario o Email, el campo Contraseña, ¿Olvidaste tu contraseña?, el botón Iniciar Sesión y el enlace Regístrate aquí">
</div>

1. Escribe tu nombre de usuario exactamente como lo elegiste, incluidas las mayúsculas, o tu dirección de correo electrónico.
2. Escribe tu contraseña y haz clic en **Iniciar Sesión**.

Si LibreFolio te pidió que confirmaras tu dirección de correo electrónico, abre primero el enlace que te envió por correo:
consulta [Si LibreFolio te pide que confirmes tu correo electrónico](register.md#verify-email). Debajo de la tarjeta, como en todas
las páginas de inicio de sesión, una línea contiene el [aviso legal](../settings/about/index.md#legal-notice) de tu instancia.

!!! note "Demasiados intentos de inicio de sesión"

    Tras 10 contraseñas incorrectas en 15 minutos para el mismo nombre de usuario o dirección de correo electrónico desde una dirección IP, o 50 desde esa dirección IP, la página dice *Demasiados intentos de inicio de sesión: espera unos minutos e inténtalo de nuevo.* Entonces se rechaza incluso la contraseña correcta durante un máximo de 15 minutos.

    Tu administrador también puede dejarte entrar de inmediato, reiniciando LibreFolio.

??? info "Datos de una versión anterior"

    Una cuenta puede tener un nombre de usuario con una `@`, como `anna@example.com`. Inicia sesión con tu dirección de correo electrónico en su lugar.

---

## 🪪 Si hay un botón «Entrar con …» {: #provider }

Tu administrador ha conectado LibreFolio a un proveedor de acceso: con ese botón entras con la cuenta que tienes allí, sin una contraseña de LibreFolio. Si es lo único que hay en la página, es la única forma de entrar.

- ⏳ Permaneces dentro 24 horas como máximo; después pulsas de nuevo el botón.
- 🔗 **¿Ya tienes una cuenta aquí?** Entra una vez con tu contraseña y vincúlala desde tu Perfil: [Cuenta SSO](../settings/profile/sso.md#link).
- 🆘 **¿No te deja entrar?** La página dice por qué y a quién preguntar. Si ya no tienes un usuario allí, o tienes uno nuevo, un administrador de LibreFolio te da un [enlace para volver a entrar](#password-reset-link): tus datos siguen aquí.

---

## 📧 Si has olvidado tu contraseña {: #forgot-password }

En la página de inicio de sesión, haz clic en **¿Olvidaste tu contraseña?**. Cuando tu instancia puede enviar correos electrónicos, la página tiene un formulario en la parte superior:

1. Escribe tu nombre de usuario o tu dirección de correo electrónico y haz clic en **Envíame un enlace de restablecimiento**.
2. La página responde *Correo enviado: revisa también la carpeta de spam.*, de la misma manera tanto si hay una cuenta coincidente como si no: revisa tu bandeja de entrada y la carpeta de spam.
3. Abre el correo *Restablece tu contraseña de LibreFolio* y haz clic en **Elige una nueva contraseña**. La página que se abre es la de un enlace enviado por un administrador: sigue [Si un administrador te ha enviado un enlace para restablecer la contraseña](#password-reset-link) a partir del paso 2.

- ⏱️ El enlace funciona una sola vez, durante 30 minutos.
- 📭 ¿No recibiste el correo tras unos minutos? Puede que la cuenta esté desactivada o registrada con otra dirección, o que las solicitudes se hayan hecho demasiado seguidas: inténtalo más tarde o pregunta a tu administrador.
- ⏳ Tras una solicitud, el botón muestra una cuenta atrás de 5 minutos antes de que puedas pedirlo de nuevo: el servidor envía como máximo un correo cada 5 minutos para la misma cuenta. Recargar la página mantiene la cuenta atrás.
- 💻 Cuando tu instancia no puede enviar correos, la página muestra en su lugar el comando que tu administrador ejecuta en el servidor para restablecer una contraseña: pregúntale.

---

## 🔑 Si un administrador te ha enviado un enlace para restablecer la contraseña {: #password-reset-link }

Tu administrador también puede enviarte un enlace para que elijas una nueva contraseña, por mensaje o por correo electrónico.

1. Abre el enlace: la página muestra la cuenta a la que pertenece.
2. Escribe la nueva contraseña dos veces: debe cumplir las reglas que se muestran debajo del campo.
3. Haz clic en **Establecer la nueva contraseña**. Volverás a la página de inicio de sesión, con una confirmación: inicia sesión con la nueva contraseña.

- ⏱️ El enlace funciona una sola vez, durante 30 minutos. Si la página indica que ha caducado, que ya se ha usado o que se ha retirado, pide uno nuevo: cada enlace nuevo retira los enviados antes.
- 🚪 Al establecer la nueva contraseña, se cierra la sesión de tu cuenta en todos los dispositivos: vuelve a iniciar sesión con la nueva contraseña en cada uno.
- 🪪 Si la página se llama **Volver a entrar en LibreFolio**, también puedes vincular tu usuario del proveedor con su botón, o solo eso: entonces no hace falta una contraseña.

---

## 🔗 Relacionado

- 🔑 **[Cambiar contraseña](../settings/profile/password.md)** — Cámbiala desde tu Perfil una vez iniciada la sesión

<nav class="lf-step-nav" markdown>
[← 1. Registra tu cuenta](register.md){ .lf-step-nav__prev }
[3. Configuración de bienvenida y recorrido rápido →](welcome.md){ .lf-step-nav__next }
</nav>
