# 🔐 2. Inicia sesión

Después de registrarte, volverás a la página de inicio de sesión. Inicia sesión con tu nombre de usuario (o correo electrónico) y tu contraseña. Escribe tu nombre de usuario exactamente como lo elegiste, incluidas las mayúsculas. Si tu nombre de usuario contiene una `@`, inicia sesión con tu dirección de correo electrónico en su lugar. Si LibreFolio te pidió que confirmaras tu dirección de correo electrónico, abre primero el enlace que te envió por correo: consulta [Si LibreFolio te pide que confirmes tu correo electrónico](register.md#verify-email).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="01-login" alt="Página de inicio de sesión" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Debajo de la tarjeta, como en todas las páginas de inicio de sesión, una línea contiene el [aviso legal](../settings/about/index.md#legal-notice) de tu instancia.

!!! note "Demasiados intentos de inicio de sesión"

    Tras 10 contraseñas incorrectas en 15 minutos para el mismo nombre de usuario o dirección de correo electrónico desde una dirección IP, o 50 desde esa dirección IP, la página de inicio de sesión desde ella dice *Demasiados intentos de inicio de sesión: espera unos minutos e inténtalo de nuevo.* Hasta que termine la espera, se rechaza incluso la contraseña correcta: espera hasta 15 minutos y luego inicia sesión. Tu administrador también puede permitirte entrar de inmediato reiniciando LibreFolio.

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
