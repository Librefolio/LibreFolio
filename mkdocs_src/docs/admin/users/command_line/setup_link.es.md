# 🔁 Un nuevo enlace de configuración para el administrador inicial {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

El comando imprime un nuevo enlace de configuración para el administrador creado a partir de `LIBREFOLIO_ADMIN_EMAIL` en el primer arranque ([El administrador inicial](../../configuration_accounts/initial_admin.md#initial-admin)), siempre que nadie haya usado el suyo: lo abre, elige la contraseña y queda con la sesión iniciada. Úsalo cuando el enlace haya caducado, se haya perdido o se haya cancelado.

- ⏱️ El enlace funciona una sola vez, durante 72 horas. Los enlaces de configuración anteriores quedan invalidados, incluido el de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- 🚫 Tras una cancelación —**Cancelar enlace de configuración** en [Usuarios e invitaciones](../waiting.md#cancel-setup), o `user deactivate` sobre el administrador en espera—, el administrador sigue esperando: este comando le da un enlace nuevo.
- 📮 Tras una nueva dirección para el administrador en espera —`LIBREFOLIO_ADMIN_EMAIL` cambiada antes de un reinicio, o [`user set-email`](set_email.md#set-email)—, sus enlaces, enviados a la dirección antigua, quedan invalidados: este comando le da un enlace para la nueva. La misma dirección con otras mayúsculas de las letras A-Z no es un cambio: el enlace sigue funcionando.
- 🔚 Configurado de otra forma —`user activate`, o una contraseña de `user reset` o de un [enlace de restablecimiento](reset_link.md#reset-link)—, el administrador ya no espera: sus enlaces quedan invalidados para siempre y el comando se detiene con el error de abajo.
- 🌐 Enlace completo con `LIBREFOLIO_PUBLIC_URL`, solo la ruta (`/setup#token=…`) sin ella ([como en las invitaciones](invite.md#invite)).
- 📧 El comando solo imprime el enlace: no envía ningún email.
- ❌ Sin un administrador en espera, el comando se detiene con `No administrator account is waiting for its setup link` y sale con `1`. Lo mismo si el administrador completa la configuración mientras se ejecuta el comando: el comando vuelve a comprobarlo justo antes de emitir el enlace y no da ninguno a una cuenta ya configurada.
