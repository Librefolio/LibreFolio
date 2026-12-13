# 🔑 Enlaces para restablecer contraseña {: #reset-links }

Cuando alguien haya olvidado su contraseña, envíale un enlace para que elija una nueva por sí mismo. Con correo electrónico, también puede pedir uno desde la página de inicio de sesión: [Contraseñas olvidadas](../email_flows/forgot_password.md#forgot-password).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-reset-link" alt="La ventana del enlace de restablecimiento de la contraseña, con el enlace listo para copiar"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Crear un enlace de restablecimiento {: #create-reset-link }

**Dónde:** en la fila de la cuenta, botón **Enlace para restablecer contraseña**. En el servidor: `pipenv run ./dev.py user reset-link <username>` ([línea de comandos](command_line/index.md)).

1. Abre la fila y haz clic en **Enlace para restablecer contraseña**.

    El diálogo explica: *Un enlace de un solo uso para establecer una nueva contraseña, válido durante 30 minutos. Los enlaces creados antes para esta cuenta dejan de funcionar.*

2. Haz clic en **Crear el enlace**.

3. Comprueba la [dirección del servidor](share_link.md#server-address), haz clic en **Copiar** y envía el enlace, o haz clic en **Enviar por correo electrónico** ([Enviar por correo electrónico](share_link.md#send-by-email)). Luego **Listo**.

    La persona abre el enlace y elige la contraseña: [Primeros pasos](../../user/getting-started/index.md).

---

## 📌 Conviene saber {: #reset-link-rules }

- ⏱️ El enlace funciona una vez, durante 30 minutos; solo el enlace más reciente de una cuenta es válido.
- 🔒 También deja de funcionar en cuanto la persona cambia su contraseña o su dirección de correo electrónico, o cuando ejecutas `user reset` o `user set-email` en la [línea de comandos](command_line/index.md).
- 🚪 Crear el enlace no cierra la sesión de nadie. Cuando la persona establece la nueva contraseña, se cierra la sesión de la cuenta en todos los dispositivos.
- 🔗 El enlace se muestra solo una vez: si se pierde, crea uno nuevo.
