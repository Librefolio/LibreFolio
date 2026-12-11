# 👤 Gestionar usuarios {: #manage-users }

**En el host** o **en Docker con el servidor en ejecución** (primera o segunda forma de la tabla anterior): estos comandos escriben directamente en la base de datos, por lo que también funcionan con el servidor en marcha.

En la aplicación, los administradores gestionan las cuentas y las invitaciones en **Configuración › Administración › Usuarios** ([Usuarios e invitaciones](index.md)). La línea de comandos sirve para un servidor sin navegador, o para superar el [límite de usuarios](../configuration_accounts/user_limit.md#user-limit).

---

## ➕ Crear y listar usuarios {: #create-and-list-users }

```bash
# Create an administrator account
pipenv run ./dev.py user create <username> <email> <password>

# Create a regular account
pipenv run ./dev.py user create <username> <email> <password> --role user

# List all users: ID, username, email, active, administrator
pipenv run ./dev.py user list
```

`user list` muestra, para cada cuenta: ID, nombre de usuario, email, activo, administrador.

- 👑 `user create` crea un **administrador**; con `--role user`, una cuenta normal. Las personas también pueden registrarse por su cuenta: **Registrarse aquí** en la página de inicio de sesión mientras el **Registro** esté **Abierto** (en una instancia nueva, también hasta que exista la primera cuenta), o con un [enlace de invitación](#invite) ([Quién puede registrarse](../settings/registration.md#registration)).
- 🔒 Contraseña: las mismas reglas que en la aplicación y en la API. Al menos 8 caracteres, con una letra mayúscula, una letra minúscula, un dígito y un símbolo. Cuentan las letras y los dígitos de cualquier alfabeto (`É`, `é`); un símbolo es cualquier carácter que no sea una letra, un número ni un espacio (`!`, `_`, `€`). Una contraseña no válida no cambia nada: el comando imprime `Password does not meet security requirements:` y una línea por cada regla incumplida, empezando por el código de la regla (`digit: the password must contain a digit`), y después sale con `1`.
- 🔤 Nombre de usuario: de 3 a 50 caracteres, sin `@` (al iniciar sesión, todo lo que contenga `@` se lee como una dirección de email). Se admiten espacios, letras acentuadas, `.`, `_`, `-`, `+`. Errores, cada uno con salida `1` y sin cambiar nada: `A username cannot contain @: the sign-in reads it as an email address`; `A username must be 3 to 50 characters long`; `Username already taken`; `Email already registered` si otra cuenta tiene esa dirección, o la dirección es el nombre de usuario de otra cuenta ([`user set-email`](#set-email)), con cualquier combinación de mayúsculas.
- 📏 Al alcanzar el [límite de usuarios](../configuration_accounts/user_limit.md#user-limit), `user create` advierte `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway` y después crea la cuenta: la línea de comandos es la forma de superar el límite.

---

## ✉️ Invitar a alguien {: #invite }

```bash
# An invitation link for a regular account
pipenv run ./dev.py user invite

# An invitation for an administrator, with a note of whom it is for
pipenv run ./dev.py user invite --admin --email anna@example.com
```

El comando imprime un enlace que funciona una sola vez, durante 7 días: envíalo a la persona, que lo abre y crea su propia cuenta con el nombre de usuario, el email y la contraseña que elija ([lo que ve](../../user/getting-started/register.md#invitation-link)).

- 👑 `--admin`: la nueva cuenta es administradora; sin esta opción, es una cuenta normal.
- ✉️ `--email`: solo una nota sobre a quién va dirigida la invitación; la persona puede registrarse con otra dirección.
- 🌐 Con [`LIBREFOLIO_PUBLIC_URL`](../configuration_accounts/sign_ups.md#accounts) definida, el enlace es completo (`https://librefolio.example.com/invite#token=…`). Sin ella, el comando imprime solo la ruta, `/invite#token=…`, y te recuerda que debes anteponerle la dirección del servidor (`http://192.168.1.10:6040`). Si la variable está definida pero no es una dirección `http://` o `https://`, el recordatorio dice `LIBREFOLIO_PUBLIC_URL is not valid (…)`, con el motivo. Esto vale para todos los enlaces de esta página.
- 🔒 La parte secreta va después de `#`: los navegadores nunca la envían al servidor, así que no acaba en los registros del servidor ni del proxy. Envía el enlace completo.
- 🚪 Las invitaciones funcionan con el **Registro** **Abierto** o **Por invitación**. Con **Cerrado**, el comando se detiene con `Registration is disabled: invitations cannot be created` y sale con `1`; los enlaces ya enviados tampoco funcionan.
- 📏 Una invitación ocupa una plaza del [límite de usuarios](../configuration_accounts/user_limit.md#user-limit) hasta que se usa, se revoca o caduca. Al alcanzar el límite, el comando advierte y después crea la invitación de todos modos.
- ⏳ Ningún comando cancela una invitación: un enlace que nadie usó caduca a los 7 días. Para revocarla antes, **Revocar** en la pestaña [Usuarios](account_links.md#account-links), o a través de la API: `GET /api/v1/users/account-links` enumera todos los enlaces de cuenta con su estado, `DELETE /api/v1/users/account-links/<id>` revoca uno abierto.

---

## 🔑 Restablecer una contraseña o bloquear una cuenta {: #reset-a-password-or-lock-an-account }

```bash
# Set a new password (same rules as above)
pipenv run ./dev.py user reset <username> <new_password>

# Lock an account out, then let it back in
pipenv run ./dev.py user deactivate <username>
pipenv run ./dev.py user activate <username>
```

`reset` cambia la contraseña de inmediato; `deactivate` rechaza la cuenta desde su siguiente solicitud.

- ⏱️ `reset` termina las sesiones abiertas: cada dispositivo queda desconectado en su siguiente solicitud. Para bloquear a alguien de forma definitiva, `deactivate`: volver a activar la cuenta no recupera sus sesiones antiguas.
- 🔗 `reset` también cancela cualquier [enlace de restablecimiento](#reset-link) que siga abierto para la cuenta, lo haya creado quien lo haya creado.
- 👑 `deactivate` rechaza al último administrador activo: `User '<username>' is the last active administrator: promote or activate another administrator first`, salida `1`.
- 📏 Al alcanzar el [límite de usuarios](../configuration_accounts/user_limit.md#user-limit), `activate` sobre una cuenta desactivada advierte `… the command line reactivates the account anyway` y después la reactiva. No hay advertencia para una cuenta que ya ocupa su plaza: una que espera su email con un enlace vigente, o el administrador inicial que espera su enlace de configuración.
- 📬 Con la verificación por email activada, `activate` permite entrar de inmediato a una cuenta que espera su email y `deactivate` pone fin a la espera: en ambos casos sus enlaces de verificación dejan de funcionar (*Verificación por email* en [Email](../email/index.md)).
- 🏁 En el [administrador inicial](../configuration_accounts/initial_admin.md#initial-admin) que aún espera su enlace de configuración, `reset` y `activate` lo configuran sin el enlace y ponen fin a la espera para siempre: sus enlaces de configuración quedan invalidados, incluido el de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, y ni [`user setup-link`](#setup-link) ni un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` nuevo le dan otro. `activate` por sí solo deja una cuenta activa cuya contraseña nadie conoce, hasta que `reset` o un [enlace de restablecimiento](#reset-link) le dé una; `reset` por sí solo la deja inactiva, hasta que intervengas con `activate`.
- 🚫 En ese mismo administrador en espera, `deactivate` no configura nada: cancela el enlace de configuración, como hace **Cancelar enlace de configuración** en [Usuarios e invitaciones](waiting.md#cancel-setup). Imprime `✅ User '<username>' deactivated`; todos los enlaces de configuración de la cuenta quedan invalidados, incluido el de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, y la cuenta sigue esperando: [`user setup-link`](#setup-link) le da uno nuevo, y un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` **nuevo** también en el siguiente arranque. El mismo token, en un reinicio, no: la instancia ya lo ha visto.
- 💬 La pantalla **¿Olvidaste la contraseña?** de la aplicación muestra este comando para ambas instalaciones: para Docker la línea `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …` (la de [`docker exec`](../docker_advanced/commands.md#docker-exec), ejecutada como el usuario del servidor, no como root); para el host `./dev.py user reset …`, tras `pipenv shell` o con `pipenv run` delante. Cuando la instancia puede enviar por email un enlace de restablecimiento, la pantalla muestra solo el formulario de email, sin los comandos ([Contraseñas olvidadas](../email_flows/forgot_password.md#forgot-password)).

---

## 🔗 Enviar un enlace de restablecimiento de contraseña {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

El comando imprime un enlace: la persona lo abre y elige ella misma la nueva contraseña, en lugar de recibir la que elegiste con `user reset` ([lo que ve](../../user/getting-started/sign-in.md#password-reset-link)).

- ⏱️ El enlace funciona una sola vez, durante 30 minutos. Un enlace nuevo para la misma cuenta cancela los anteriores; un cambio de la contraseña o del email de la cuenta —en el Perfil del usuario, o con `user reset` o `user set-email`— los cancela todos.
- 🚪 Una vez establecida la nueva contraseña, se cierra la sesión en todos los dispositivos conectados, como con `user reset`. Crear el enlace no desconecta a nadie.
- 🌐 Enlace completo con `LIBREFOLIO_PUBLIC_URL`, solo la ruta (`/reset-password#token=…`) sin ella ([como en las invitaciones](#invite)).

---

## 🔁 Un nuevo enlace de configuración para el administrador inicial {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

El comando imprime un nuevo enlace de configuración para el administrador creado a partir de `LIBREFOLIO_ADMIN_EMAIL` en el primer arranque ([El administrador inicial](../configuration_accounts/initial_admin.md#initial-admin)), siempre que nadie haya usado el suyo: lo abre, elige la contraseña y queda con la sesión iniciada. Úsalo cuando el enlace haya caducado, se haya perdido o se haya cancelado.

- ⏱️ El enlace funciona una sola vez, durante 72 horas. Los enlaces de configuración anteriores quedan invalidados, incluido el de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- 🚫 Tras una cancelación —**Cancelar enlace de configuración** en [Usuarios e invitaciones](waiting.md#cancel-setup), o `user deactivate` sobre el administrador en espera—, el administrador sigue esperando: este comando le da un enlace nuevo.
- 📮 Tras una nueva dirección para el administrador en espera —`LIBREFOLIO_ADMIN_EMAIL` cambiada antes de un reinicio, o [`user set-email`](#set-email)—, sus enlaces, enviados a la dirección antigua, quedan invalidados: este comando le da un enlace para la nueva. La misma dirección con otras mayúsculas de las letras A-Z no es un cambio: el enlace sigue funcionando.
- 🔚 Configurado de otra forma —`user activate`, o una contraseña de `user reset` o de un [enlace de restablecimiento](#reset-link)—, el administrador ya no espera: sus enlaces quedan invalidados para siempre y el comando se detiene con el error de abajo.
- 🌐 Enlace completo con `LIBREFOLIO_PUBLIC_URL`, solo la ruta (`/setup#token=…`) sin ella ([como en las invitaciones](#invite)).
- 📧 El comando solo imprime el enlace: no envía ningún email.
- ❌ Sin un administrador en espera, el comando se detiene con `No administrator account is waiting for its setup link` y sale con `1`. Lo mismo si el administrador completa la configuración mientras se ejecuta el comando: el comando vuelve a comprobarlo justo antes de emitir el enlace y no da ninguno a una cuenta ya configurada.

---

## 📧 Cambiar la dirección de email de una cuenta {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

El mismo cambio que un email nuevo en el [Perfil](../../user/settings/profile/email-change.md#email-change) del usuario, pero sin su contraseña: para alguien que no puede cambiar su dirección por sí mismo, o para separar dos cuentas que comparten una ([Dos cuentas con la misma dirección de email](../cli_tools/email_case_conflict.md#email-case-conflict)).

- 🔤 Una dirección pertenece a una sola cuenta, sean cuales sean sus mayúsculas: `Anna@example.com` y `anna@example.com` son la misma dirección. Solo se comparan así las letras A-Z, no las acentuadas: `Émile@example.com` y `émile@example.com` son dos direcciones distintas.
- 🚪 Una dirección nueva desconecta la cuenta de todos los dispositivos, cancela todos los enlaces de restablecimiento de contraseña y todos los enlaces de cambio de email pendientes, y se registra como no verificada; la cuenta puede seguir iniciando sesión. No toca la contraseña. La misma dirección con otras mayúsculas solo cambia cómo está escrita: no se desconecta a nadie y sigue verificada.
- 👑 En el administrador inicial que aún espera su enlace de configuración, la dirección nueva también invalida ese enlace: la cuenta sigue esperando, y [`user setup-link`](#setup-link) le da uno nuevo. Mientras `LIBREFOLIO_ADMIN_EMAIL` esté definida, cada arranque del servidor vuelve a dar a la cuenta en espera esa dirección: cambia también la variable, o el siguiente arranque devolverá la dirección antigua e invalidará también el enlace nuevo.
- ❌ Rechazado, con salida `1` y sin cambiar nada: una dirección que ya tiene otra cuenta, con cualquier combinación de mayúsculas (`Email already registered`); una dirección que es el nombre de usuario de otra cuenta, con cualquier combinación de mayúsculas (mismo error: una cuenta creada por una versión anterior puede tener una `@` en su nombre de usuario, [Nombres de usuario con una @](accounts.md#usernames-with-at), y si ese nombre pasó a ser la dirección de alguien, el inicio de sesión, que lee primero una dirección, ya no encontraría esa cuenta); una dirección no válida (`Not an email address`); un nombre de usuario desconocido (`User '<username>' not found`). El propio nombre de usuario de la cuenta no es un obstáculo: puede convertirse en su dirección.

---

## 🗝️ Devolver una instancia gestionada a su propietario {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Para una instancia `managed` cuya dirección de propietario se confirmó por error, o que fue tomada por otra persona: la cuenta `<username>` pasa a ser el propietario, con la dirección de `LIBREFOLIO_ADMIN_EMAIL`. Es el mismo tratamiento que una restauración da a la cuenta del propietario.

- 👑 La cuenta toma la dirección de `LIBREFOLIO_ADMIN_EMAIL`, pasa a ser administrador activo y el único propietario: se borra la marca de propietario de cualquier otra cuenta.
- 🔑 Su contraseña deja de funcionar y sus sesiones terminan; se cancelan todos los enlaces de la cuenta, incluidos los [enlaces de restablecimiento](#reset-link).
- 📧 Se envía por email un enlace de restablecimiento de contraseña a esa dirección: el propietario lo abre y elige una contraseña. El comando nunca imprime el enlace. Si el email no puede enviarse, el enlace solo está en la advertencia *Password-reset link for the instance owner* que el comando escribe en su terminal; pásaselo al propietario o imprime otro con [`user reset-link`](#reset-link).
- ❌ Rechazado, con salida `1` y sin cambiar nada: una instancia que no es `managed` (`This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`); `LIBREFOLIO_ADMIN_EMAIL` sin definir (`LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`); un nombre de usuario desconocido (`User '<username>' not found`); otra cuenta que ya tiene esa dirección, o la tiene como su nombre de usuario (`Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`): libera primero esa dirección con [`user set-email`](#set-email).

---

## 👑 Conceder o retirar derechos de administrador {: #grant-or-remove-administrator-rights }

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

Una degradación desconecta la cuenta de todos los dispositivos.

- 👑 `demote` rechaza al último administrador activo: `User '<username>' is the last active administrator: promote another user first`, salida `1`.
- 🏁 `demote` también rechaza al [administrador inicial](../configuration_accounts/initial_admin.md#initial-admin) que aún espera su enlace de configuración, que conserva su rol hasta entonces: `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, salida `1`, sin cambiar nada. Para cancelar su enlace: `user deactivate` ([más arriba](#reset-a-password-or-lock-an-account)). Para eliminar la cuenta: elimínala en [Usuarios e invitaciones](delete.md#delete), sin degradarla antes. La línea de comandos no elimina ninguna cuenta.

---

## 🧭 Reiniciar las guías de un usuario {: #reset-onboarding }

```bash
# Every guide, the Welcome setup included
pipenv run ./dev.py user reset-onboarding <username>

# One guide only
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

La próxima vez que el usuario abra LibreFolio, la configuración de bienvenida y las guías vuelven a empezar, como en su primera visita; los datos y las preferencias del usuario se mantienen. `--flow` reinicia una sola guía: `pipenv run ./dev.py user reset-onboarding --help` enumera los nombres (`welcome`, `intro_tour`, `import_guide`…).
