# 🔑 Cambiar contraseña

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal" alt="Cambiar contraseña">
</div>

El botón **Cambiar contraseña** (siempre disponible, no requiere desbloquear) abre un modal que requiere:

1. Tu **contraseña actual** (para verificar)
2. Una **nueva contraseña** que cumpla todas las reglas de la lista de comprobación bajo el campo: al menos 8 caracteres, una letra mayúscula, una letra minúscula, un número y un carácter especial, y que debe ser distinta de la actual
3. La **confirmación** de la nueva contraseña

La lista de comprobación se actualiza según lo que escribes, y el servidor aplica exactamente las mismas reglas. Cuentan las letras y los dígitos de cualquier alfabeto: `É` es una letra mayúscula y `é` una minúscula. Un carácter especial es cualquier cosa que no sea una letra, un número ni un espacio, como `!`, `_` o `€`. Si el servidor aun así rechaza la nueva contraseña, el modal indica *La contraseña no cumple los requisitos de seguridad*, y la lista de comprobación muestra qué reglas faltan.

Las contraseñas actuales incorrectas y los inicios de sesión fallidos con tu nombre de usuario desde la misma dirección se cuentan juntos, como en [el correo electrónico](email-change.md#email-change): cuando se acumulan 10 intentos fallidos en 15 minutos, el cambio se rechaza incluso con la contraseña actual correcta, y tampoco se permite iniciar sesión con tu nombre de usuario desde esa dirección, durante un máximo de 15 minutos. El modal indica entonces *Demasiadas contraseñas incorrectas: espera unos minutos e inténtalo de nuevo.*, y conserva lo que escribiste en sus tres campos: inténtalo de nuevo cuando termine la espera.

Tras la confirmación, tu sesión sigue activa: no necesitas volver a iniciar sesión. Se cierra la sesión en todos los demás dispositivos conectados a tu cuenta. Cualquier enlace de restablecimiento de contraseña enviado antes del cambio deja de funcionar.
