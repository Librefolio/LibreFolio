# 🔗 Enviar un enlace de restablecimiento de contraseña {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

El comando imprime un enlace: la persona lo abre y elige ella misma la nueva contraseña, en lugar de recibir la que elegiste con `user reset` ([lo que ve](../../../user/getting-started/sign-in.md#password-reset-link)).

- ⏱️ El enlace funciona una sola vez, durante 30 minutos. Un enlace nuevo para la misma cuenta cancela los anteriores; un cambio de la contraseña o del email de la cuenta —en el Perfil del usuario, o con `user reset` o `user set-email`— los cancela todos.
- 🚪 Una vez establecida la nueva contraseña, se cierra la sesión en todos los dispositivos conectados, como con `user reset`. Crear el enlace no desconecta a nadie.
- 🌐 Enlace completo con `LIBREFOLIO_PUBLIC_URL`, solo la ruta (`/reset-password#token=…`) sin ella ([como en las invitaciones](invite.md#invite)).
