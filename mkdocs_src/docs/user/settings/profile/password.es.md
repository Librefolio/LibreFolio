# 🔑 Cambiar contraseña

El botón **Cambiar contraseña** de la pestaña [Perfil](index.md) no necesita desbloquear nada. ¿Solo entras desde un proveedor? Entonces puede que no tengas una contraseña que cambiar: [Cuenta SSO](sso.md#email-and-password).

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal"
         alt="El diálogo Cambiar contraseña sobre la pestaña Perfil: los campos Contraseña actual, Nueva contraseña y Confirmar nueva contraseña, y los botones Cancelar y Guardar">
</div>

1. Escribe tu **contraseña actual**.
2. Escribe una **nueva contraseña** que cumpla todas las reglas de la lista de verificación que aparece bajo el campo: al menos 8 caracteres, una
   letra mayúscula, una letra minúscula, un número y un carácter especial. Debe ser distinta de la actual.
3. Escríbela de nuevo en **Confirmar nueva contraseña** y haz clic en **Guardar**.

Aquí mantienes la sesión iniciada. Se cerrará la sesión en cualquier otro dispositivo que tenga la sesión iniciada en tu cuenta, y cualquier enlace de restablecimiento de contraseña que
se te haya enviado antes del cambio dejará de funcionar.

---

## ✅ La lista de verificación {: #checklist }

La lista de verificación se actualiza según lo que escribes, y el servidor aplica exactamente las mismas reglas.

- Cuentan las letras de cualquier alfabeto: `É` es una letra mayúscula y `é`, una minúscula.
- Un carácter especial es cualquier cosa que no sea una letra, un número ni un espacio, como `!`, `_` o `€`.
- Si el servidor aun así rechaza la nueva contraseña, el diálogo indica *La contraseña no cumple los requisitos de seguridad*, y
  la lista de verificación muestra qué reglas no se cumplen.

---

## ⏳ Demasiadas contraseñas incorrectas {: #too-many }

Las contraseñas actuales incorrectas y los inicios de sesión fallidos con tu nombre de usuario desde la misma dirección se contabilizan conjuntamente, igual que en
[el correo electrónico](email-change.md#type-password). Tras 10 intentos en 15 minutos, tanto el cambio como el inicio de sesión con tu nombre de usuario
desde esa dirección se rechazan durante un máximo de 15 minutos, incluso con la contraseña correcta.

El diálogo muestra entonces *Demasiadas contraseñas incorrectas: espera unos minutos y vuelve a intentarlo.* Conserva lo que escribiste en sus
tres campos: inténtalo de nuevo cuando termine la espera.

---

## 🔗 Relacionado

- 📧 **[Cambiar tu correo electrónico](email-change.md)** — La dirección a la que llega un enlace de restablecimiento de contraseña
- 📧 **[Si olvidaste tu contraseña](../../getting-started/sign-in.md#forgot-password)** — Restablece la contraseña desde la página de inicio de sesión
