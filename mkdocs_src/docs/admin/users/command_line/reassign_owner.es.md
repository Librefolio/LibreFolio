# 🗝️ Devolver una instancia gestionada a su propietario {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Para una instancia `managed` cuya dirección de propietario se confirmó por error, o que fue tomada por otra persona: la cuenta `<username>` pasa a ser el propietario, con la dirección de `LIBREFOLIO_ADMIN_EMAIL`. Es el mismo tratamiento que una restauración da a la cuenta del propietario cuando cierra su contraseña.

- 👑 La cuenta toma la dirección de `LIBREFOLIO_ADMIN_EMAIL`, pasa a ser administrador activo y el único propietario: se borra la marca de propietario de cualquier otra cuenta.
- 🔑 Su contraseña deja de funcionar y sus sesiones terminan; se cancelan todos los enlaces de la cuenta, incluidos los [enlaces de restablecimiento](reset_link.md#reset-link).
- 🪪 Sus vínculos con el [proveedor de acceso](../../configuration_accounts/sso.md#sso) se eliminan: quien entraba por ahí se queda fuera. El propietario puede volver a vincular su propio usuario desde el Perfil.
- 📧 Se envía por email un enlace de restablecimiento de contraseña a esa dirección: el propietario lo abre y elige una contraseña. El comando nunca imprime el enlace.

  Si el email no puede enviarse, la advertencia en el terminal dice por qué, sin el enlace: repara el email y luego envía un enlace nuevo con [`user owner-link`](owner_link.md#owner-link).
- 🔓 Cuando una restauración no pudo dar una cuenta al propietario, el comando arregla también eso: LibreFolio vuelve a servir en cuanto lo reinicias.
- ❌ Rechazado, con salida `1` y sin cambiar nada:
    - una instancia que no es `managed`: `This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`;
    - `LIBREFOLIO_ADMIN_EMAIL` sin definir: `LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`;
    - un nombre de usuario desconocido: `User '<username>' not found`;
    - otra cuenta que ya tiene esa dirección, o la tiene como su nombre de usuario: `Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`. Libera primero esa dirección con [`user set-email`](set_email.md#set-email).
    - el propietario se está configurando en ese momento, por un arranque o por otro comando (`restore_in_use`): ejecuta el comando de nuevo.
    - otra restauración, confirmada sobre la que espera a su propietario, no ha terminado (`restore_already_pending`; `restore_in_use` cuando un arranque se interrumpió a medias): haz lo que dice el comando y ejecútalo de nuevo.
