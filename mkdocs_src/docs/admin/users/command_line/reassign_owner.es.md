# 🗝️ Devolver una instancia gestionada a su propietario {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Para una instancia `managed` cuya dirección de propietario se confirmó por error, o que fue tomada por otra persona: la cuenta `<username>` pasa a ser el propietario, con la dirección de `LIBREFOLIO_ADMIN_EMAIL`. Es el mismo tratamiento que una restauración da a la cuenta del propietario.

- 👑 La cuenta toma la dirección de `LIBREFOLIO_ADMIN_EMAIL`, pasa a ser administrador activo y el único propietario: se borra la marca de propietario de cualquier otra cuenta.
- 🔑 Su contraseña deja de funcionar y sus sesiones terminan; se cancelan todos los enlaces de la cuenta, incluidos los [enlaces de restablecimiento](reset_link.md#reset-link).
- 📧 Se envía por email un enlace de restablecimiento de contraseña a esa dirección: el propietario lo abre y elige una contraseña. El comando nunca imprime el enlace.

  Si el email no puede enviarse, el enlace solo está en la advertencia *Password-reset link for the instance owner* que el comando escribe en su terminal; pásaselo al propietario o imprime otro con [`user reset-link`](reset_link.md#reset-link).
- ❌ Rechazado, con salida `1` y sin cambiar nada:
    - una instancia que no es `managed`: `This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`;
    - `LIBREFOLIO_ADMIN_EMAIL` sin definir: `LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`;
    - un nombre de usuario desconocido: `User '<username>' not found`;
    - otra cuenta que ya tiene esa dirección, o la tiene como su nombre de usuario: `Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`. Libera primero esa dirección con [`user set-email`](set_email.md#set-email).
