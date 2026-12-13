# 🔑 Restablecer una contraseña o bloquear una cuenta {: #reset-a-password-or-lock-an-account }

```bash
# Fija una contraseña nueva (mismas reglas que user create)
pipenv run ./dev.py user reset <username> <new_password>

# Bloquea una cuenta y luego déjala volver a entrar
pipenv run ./dev.py user deactivate <username>
pipenv run ./dev.py user activate <username>
```

`reset` cambia la contraseña de inmediato; `deactivate` rechaza la cuenta desde su siguiente solicitud.

- ⏱️ `reset` termina las sesiones abiertas: cada dispositivo queda desconectado en su siguiente solicitud. Para bloquear a alguien de forma definitiva, `deactivate`: volver a activar la cuenta no recupera sus sesiones antiguas.
- 🔗 `reset` también cancela cualquier [enlace de restablecimiento](reset_link.md#reset-link) que siga abierto para la cuenta, lo haya creado quien lo haya creado.
- 👑 `deactivate` rechaza al último administrador activo: `User '<username>' is the last active administrator: promote or activate another administrator first`, salida `1`.
- 📏 Al alcanzar el [límite de usuarios](../../configuration_accounts/user_limit.md#user-limit), `activate` sobre una cuenta desactivada advierte `… the command line reactivates the account anyway` y después la reactiva. No hay advertencia para una cuenta que ya ocupa su plaza: una que espera su email con un enlace vigente, o el administrador inicial que espera su enlace de configuración.
- 📬 Con la verificación por email activada, `activate` permite entrar de inmediato a una cuenta que espera su email y `deactivate` pone fin a la espera: en ambos casos sus enlaces de verificación dejan de funcionar (*Verificación por email* en [Email](../../email/index.md)).
- 🏁 En el [administrador inicial](../../configuration_accounts/initial_admin.md#initial-admin) que aún espera su enlace de configuración, `reset` y `activate` lo configuran sin el enlace y ponen fin a la espera para siempre. Sus enlaces de configuración quedan invalidados, incluido el de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, y ni [`user setup-link`](setup_link.md#setup-link) ni un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` nuevo le dan otro.
    - `activate` por sí solo deja una cuenta activa cuya contraseña nadie conoce, hasta que `reset` o un [enlace de restablecimiento](reset_link.md#reset-link) le dé una;
    - `reset` por sí solo la deja inactiva, hasta que intervengas con `activate`.
- 🚫 En ese mismo administrador en espera, `deactivate` no configura nada: cancela el enlace de configuración, como hace [**Cancelar enlace de configuración**](../waiting.md#cancel-setup) en la aplicación. Imprime `✅ User '<username>' deactivated`; todos los enlaces de configuración de la cuenta quedan invalidados, incluido el de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
    - La cuenta sigue esperando: [`user setup-link`](setup_link.md#setup-link) le da uno nuevo, y un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` **nuevo** también en el siguiente arranque.
    - El mismo token, en un reinicio, no: la instancia ya lo ha visto.
- 💬 La pantalla **¿Olvidaste la contraseña?** de la aplicación muestra este comando para ambas instalaciones, salvo que la instancia pueda enviar por email un enlace de restablecimiento: entonces muestra solo el formulario de email ([Contraseñas olvidadas](../../email_flows/forgot_password.md#forgot-password)).
    - Docker: `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …`, la línea de [`docker exec`](../../docker_advanced/commands.md#docker-exec), ejecutada como el usuario del servidor, no como root;
    - host: `./dev.py user reset …`, tras `pipenv shell` o con `pipenv run` delante.
