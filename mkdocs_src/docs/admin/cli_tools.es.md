# 🛠️ Herramientas de línea de comandos

`dev.py` ejecuta las tareas de administración: iniciar el servidor, gestionar usuarios e invitaciones, mantener la base de datos, hacer copias de seguridad de la instancia. Cada sección indica **dónde** ejecutar el comando y cuándo es necesario detener el servidor.

!!! tip "Dónde ejecutar los comandos"

    | Instalación | Dónde | Forma del comando |
    | --- | --- | --- |
    | **En el host** | Terminal en el servidor, en la carpeta de LibreFolio (la raíz del proyecto), entorno de Pipenv | `pipenv run ./dev.py <command>` — o `./dev.py <command>` tras `pipenv shell` |
    | **Docker, servidor en ejecución** | Terminal en el host, en la carpeta de `docker-compose.yml` | `docker compose exec librefolio python dev.py <command>` |
    | **Docker, servidor detenido** | La misma terminal | `docker compose stop librefolio`, después `docker compose run --rm librefolio python dev.py <command>` (contenedor puntual), después `docker compose start librefolio` |

    - En el contenedor no existe `pipenv run`: la imagen instala las dependencias de forma global.
    - `docker compose exec` ejecuta el comando como root. Desde una copia del código fuente, `./dev.py docker exec <command>` lo ejecuta como el usuario del servidor ([detalles](docker_advanced.md#docker-exec)).
    - Los comandos `user`, `db current`, `db check`, `db currencies`, `backup create`, `backup inspect`, `backup restore`, `backup decrypt` y `backup pending` funcionan en la imagen ([Copias de seguridad con Docker](cli_backup/docker.md#backup-docker)). `db upgrade` y `db downgrade` necesitan el servidor detenido, así que se usa la tercera forma ([Aplicar migraciones](#apply-migrations)). Los comandos de desarrollo como `test` no forman parte de la imagen.

!!! info "📚 Esta guía está repartida en varias páginas"

    Además de esta página: [Herramientas de administración de la CLI: Copias de seguridad](cli_backup/index.md).

---

## 🖥️ Iniciar el servidor {: #start-the-server }

**En el host**, en la terminal del servidor, en la carpeta de LibreFolio. En Docker, el servidor es el proceso principal del contenedor: `docker compose up -d` lo inicia.

```bash
# Standard start, one worker
pipenv run ./dev.py server

# Size the workers to the CPUs (`auto` and `0` do the same)
pipenv run ./dev.py server --workers auto

# Or set the number of workers
pipenv run ./dev.py server --workers 4

# Listen on another port (default: PORT from .env, else 6040)
pipenv run ./dev.py server --port 8080

# Kill whatever already holds the port, then start
pipenv run ./dev.py server --force
```

El servidor responde en el puerto elegido (`PORT` de `.env` o, en su defecto, 6040).

- 🧮 Más workers atienden más solicitudes a la vez: úsalos en cualquier máquina con más de una CPU. `auto` inicia $\max(1,\ 2\,(n-1))$ workers en $n$ CPU.
- ⏳ En el primer arranque, o cuando están desactualizados, el servidor compila la interfaz web y esta documentación: tarda unos minutos. Si la interfaz no se compila, el servidor no arranca.
- 🔑 Un reinicio cierra la sesión de todos, a menos que `JWT_SECRET` esté definido en `.env` ([Configuración](configuration.md)).
- ⏹️ Ctrl+C detiene el servidor de forma limpia: `dev.py` le concede el [presupuesto de apagado](configuration_security.md#shutdown) más 2 segundos (10 segundos por defecto) y después lo termina; un segundo Ctrl+C lo termina de inmediato. Un SIGTERM enviado solo a `dev.py`, por ejemplo por un supervisor de procesos, recibe la misma espera: `dev.py` lo transmite al servidor.

??? note "⚙️ Otras opciones del servidor — rara vez necesarias"

    | Opción | Qué hace |
    | --- | --- |
    | `--host HOST` | Dirección en la que escuchar (por defecto: `HOST` del entorno o de `.env`, o en su defecto `0.0.0.0`) |
    | `--data-dir PATH` | Otro directorio de datos para esta ejecución, en lugar de `LIBREFOLIO_DATA_DIR` |
    | `--no-scheduler` | Arrancar sin las sincronizaciones programadas de precios y tipos de cambio |
    | `--rebuild`, `-r` | Recompilar la interfaz web aunque parezca actualizada |
    | `--debug`, `-d` | Registros `DEBUG`, una compilación de depuración de la interfaz web y las páginas de documentación de la API (`/api/v1/docs`, `/api/v1/redoc`); si no, desactivado |

    Formas cortas: `-w` para `--workers`, `-p` para `--port`, `-f` para `--force`. `--test`, `--coverage` y `--no-reload` son opciones de desarrollo: `pipenv run ./dev.py server --help` las enumera todas.

---

## 👤 Gestionar usuarios

**En el host** o **en Docker con el servidor en ejecución** (primera o segunda forma de la tabla anterior): estos comandos escriben directamente en la base de datos, por lo que también funcionan con el servidor en marcha.

En la aplicación, los administradores gestionan las cuentas y las invitaciones en **Configuración › Administración › Usuarios** ([Usuarios e invitaciones](users.md)). La línea de comandos sirve para un servidor sin navegador, o para superar el [límite de usuarios](configuration_accounts.md#user-limit).

### ➕ Crear y listar usuarios

```bash
# Create an administrator account
pipenv run ./dev.py user create <username> <email> <password>

# Create a regular account
pipenv run ./dev.py user create <username> <email> <password> --role user

# List all users: ID, username, email, active, administrator
pipenv run ./dev.py user list
```

`user list` muestra, para cada cuenta: ID, nombre de usuario, email, activo, administrador.

- 👑 `user create` crea un **administrador**; con `--role user`, una cuenta normal. Las personas también pueden registrarse por su cuenta: **Registrarse aquí** en la página de inicio de sesión mientras el **Registro** esté **Abierto** (en una instancia nueva, también hasta que exista la primera cuenta), o con un [enlace de invitación](#invite) ([Quién puede registrarse](settings.md#registration)).
- 🔒 Contraseña: las mismas reglas que en la aplicación y en la API. Al menos 8 caracteres, con una letra mayúscula, una letra minúscula, un dígito y un símbolo. Cuentan las letras y los dígitos de cualquier alfabeto (`É`, `é`); un símbolo es cualquier carácter que no sea una letra, un número ni un espacio (`!`, `_`, `€`). Una contraseña no válida no cambia nada: el comando imprime `Password does not meet security requirements:` y una línea por cada regla incumplida, empezando por el código de la regla (`digit: the password must contain a digit`), y después sale con `1`.
- 🔤 Nombre de usuario: de 3 a 50 caracteres, sin `@` (al iniciar sesión, todo lo que contenga `@` se lee como una dirección de email). Se admiten espacios, letras acentuadas, `.`, `_`, `-`, `+`. Errores, cada uno con salida `1` y sin cambiar nada: `A username cannot contain @: the sign-in reads it as an email address`; `A username must be 3 to 50 characters long`; `Username already taken`; `Email already registered` si otra cuenta tiene esa dirección, o la dirección es el nombre de usuario de otra cuenta ([`user set-email`](#set-email)), con cualquier combinación de mayúsculas.
- 📏 Al alcanzar el [límite de usuarios](configuration_accounts.md#user-limit), `user create` advierte `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway` y después crea la cuenta: la línea de comandos es la forma de superar el límite.

### ✉️ Invitar a alguien {: #invite }

```bash
# An invitation link for a regular account
pipenv run ./dev.py user invite

# An invitation for an administrator, with a note of whom it is for
pipenv run ./dev.py user invite --admin --email anna@example.com
```

El comando imprime un enlace que funciona una sola vez, durante 7 días: envíalo a la persona, que lo abre y crea su propia cuenta con el nombre de usuario, el email y la contraseña que elija ([lo que ve](../user/getting-started.md#invitation-link)).

- 👑 `--admin`: la nueva cuenta es administradora; sin esta opción, es una cuenta normal.
- ✉️ `--email`: solo una nota sobre a quién va dirigida la invitación; la persona puede registrarse con otra dirección.
- 🌐 Con [`LIBREFOLIO_PUBLIC_URL`](configuration_accounts.md#accounts) definida, el enlace es completo (`https://librefolio.example.com/invite#token=…`). Sin ella, el comando imprime solo la ruta, `/invite#token=…`, y te recuerda que debes anteponerle la dirección del servidor (`http://192.168.1.10:6040`). Si la variable está definida pero no es una dirección `http://` o `https://`, el recordatorio dice `LIBREFOLIO_PUBLIC_URL is not valid (…)`, con el motivo. Esto vale para todos los enlaces de esta página.
- 🔒 La parte secreta va después de `#`: los navegadores nunca la envían al servidor, así que no acaba en los registros del servidor ni del proxy. Envía el enlace completo.
- 🚪 Las invitaciones funcionan con el **Registro** **Abierto** o **Por invitación**. Con **Cerrado**, el comando se detiene con `Registration is disabled: invitations cannot be created` y sale con `1`; los enlaces ya enviados tampoco funcionan.
- 📏 Una invitación ocupa una plaza del [límite de usuarios](configuration_accounts.md#user-limit) hasta que se usa, se revoca o caduca. Al alcanzar el límite, el comando advierte y después crea la invitación de todos modos.
- ⏳ Ningún comando cancela una invitación: un enlace que nadie usó caduca a los 7 días. Para revocarla antes, **Revocar** en la pestaña [Usuarios](users.md#account-links), o a través de la API: `GET /api/v1/users/account-links` enumera todos los enlaces de cuenta con su estado, `DELETE /api/v1/users/account-links/<id>` revoca uno abierto.

### 🔑 Restablecer una contraseña o bloquear una cuenta {: #reset-a-password-or-lock-an-account }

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
- 📏 Al alcanzar el [límite de usuarios](configuration_accounts.md#user-limit), `activate` sobre una cuenta desactivada advierte `… the command line reactivates the account anyway` y después la reactiva. No hay advertencia para una cuenta que ya ocupa su plaza: una que espera su email con un enlace vigente, o el administrador inicial que espera su enlace de configuración.
- 📬 Con la verificación por email activada, `activate` permite entrar de inmediato a una cuenta que espera su email y `deactivate` pone fin a la espera: en ambos casos sus enlaces de verificación dejan de funcionar (*Verificación por email* en [Email](email.md)).
- 🏁 En el [administrador inicial](configuration_accounts.md#initial-admin) que aún espera su enlace de configuración, `reset` y `activate` lo configuran sin el enlace y ponen fin a la espera para siempre: sus enlaces de configuración quedan invalidados, incluido el de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, y ni [`user setup-link`](#setup-link) ni un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` nuevo le dan otro. `activate` por sí solo deja una cuenta activa cuya contraseña nadie conoce, hasta que `reset` o un [enlace de restablecimiento](#reset-link) le dé una; `reset` por sí solo la deja inactiva, hasta que intervengas con `activate`.
- 🚫 En ese mismo administrador en espera, `deactivate` no configura nada: cancela el enlace de configuración, como hace **Cancelar enlace de configuración** en [Usuarios e invitaciones](users.md#cancel-setup). Imprime `✅ User '<username>' deactivated`; todos los enlaces de configuración de la cuenta quedan invalidados, incluido el de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, y la cuenta sigue esperando: [`user setup-link`](#setup-link) le da uno nuevo, y un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` **nuevo** también en el siguiente arranque. El mismo token, en un reinicio, no: la instancia ya lo ha visto.
- 💬 La pantalla **¿Olvidaste la contraseña?** de la aplicación muestra este comando para ambas instalaciones: para Docker la línea `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …` (la de [`docker exec`](docker_advanced.md#docker-exec), ejecutada como el usuario del servidor, no como root); para el host `./dev.py user reset …`, tras `pipenv shell` o con `pipenv run` delante. Cuando la instancia puede enviar por email un enlace de restablecimiento, la pantalla muestra solo el formulario de email, sin los comandos ([Contraseñas olvidadas](email_flows.md#forgot-password)).

### 🔗 Enviar un enlace de restablecimiento de contraseña {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

El comando imprime un enlace: la persona lo abre y elige ella misma la nueva contraseña, en lugar de recibir la que elegiste con `user reset` ([lo que ve](../user/getting-started.md#password-reset-link)).

- ⏱️ El enlace funciona una sola vez, durante 30 minutos. Un enlace nuevo para la misma cuenta cancela los anteriores; un cambio de la contraseña o del email de la cuenta —en el Perfil del usuario, o con `user reset` o `user set-email`— los cancela todos.
- 🚪 Una vez establecida la nueva contraseña, se cierra la sesión en todos los dispositivos conectados, como con `user reset`. Crear el enlace no desconecta a nadie.
- 🌐 Enlace completo con `LIBREFOLIO_PUBLIC_URL`, solo la ruta (`/reset-password#token=…`) sin ella ([como en las invitaciones](#invite)).

### 🔁 Un nuevo enlace de configuración para el administrador inicial {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

El comando imprime un nuevo enlace de configuración para el administrador creado a partir de `LIBREFOLIO_ADMIN_EMAIL` en el primer arranque ([El administrador inicial](configuration_accounts.md#initial-admin)), siempre que nadie haya usado el suyo: lo abre, elige la contraseña y queda con la sesión iniciada. Úsalo cuando el enlace haya caducado, se haya perdido o se haya cancelado.

- ⏱️ El enlace funciona una sola vez, durante 72 horas. Los enlaces de configuración anteriores quedan invalidados, incluido el de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- 🚫 Tras una cancelación —**Cancelar enlace de configuración** en [Usuarios e invitaciones](users.md#cancel-setup), o `user deactivate` sobre el administrador en espera—, el administrador sigue esperando: este comando le da un enlace nuevo.
- 📮 Tras una nueva dirección para el administrador en espera —`LIBREFOLIO_ADMIN_EMAIL` cambiada antes de un reinicio, o [`user set-email`](#set-email)—, sus enlaces, enviados a la dirección antigua, quedan invalidados: este comando le da un enlace para la nueva. La misma dirección con otras mayúsculas de las letras A-Z no es un cambio: el enlace sigue funcionando.
- 🔚 Configurado de otra forma —`user activate`, o una contraseña de `user reset` o de un [enlace de restablecimiento](#reset-link)—, el administrador ya no espera: sus enlaces quedan invalidados para siempre y el comando se detiene con el error de abajo.
- 🌐 Enlace completo con `LIBREFOLIO_PUBLIC_URL`, solo la ruta (`/setup#token=…`) sin ella ([como en las invitaciones](#invite)).
- 📧 El comando solo imprime el enlace: no envía ningún email.
- ❌ Sin un administrador en espera, el comando se detiene con `No administrator account is waiting for its setup link` y sale con `1`. Lo mismo si el administrador completa la configuración mientras se ejecuta el comando: el comando vuelve a comprobarlo justo antes de emitir el enlace y no da ninguno a una cuenta ya configurada.

### 📧 Cambiar la dirección de email de una cuenta {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

El mismo cambio que un email nuevo en el [Perfil](../user/settings/profile.md#email-change) del usuario, pero sin su contraseña: para alguien que no puede cambiar su dirección por sí mismo, o para separar dos cuentas que comparten una ([más abajo](#email-case-conflict)).

- 🔤 Una dirección pertenece a una sola cuenta, sean cuales sean sus mayúsculas: `Anna@example.com` y `anna@example.com` son la misma dirección. Solo se comparan así las letras A-Z, no las acentuadas: `Émile@example.com` y `émile@example.com` son dos direcciones distintas.
- 🚪 Una dirección nueva desconecta la cuenta de todos los dispositivos, cancela todos los enlaces de restablecimiento de contraseña y todos los enlaces de cambio de email pendientes, y se registra como no verificada; la cuenta puede seguir iniciando sesión. No toca la contraseña. La misma dirección con otras mayúsculas solo cambia cómo está escrita: no se desconecta a nadie y sigue verificada.
- 👑 En el administrador inicial que aún espera su enlace de configuración, la dirección nueva también invalida ese enlace: la cuenta sigue esperando, y [`user setup-link`](#setup-link) le da uno nuevo. Mientras `LIBREFOLIO_ADMIN_EMAIL` esté definida, cada arranque del servidor vuelve a dar a la cuenta en espera esa dirección: cambia también la variable, o el siguiente arranque devolverá la dirección antigua e invalidará también el enlace nuevo.
- ❌ Rechazado, con salida `1` y sin cambiar nada: una dirección que ya tiene otra cuenta, con cualquier combinación de mayúsculas (`Email already registered`); una dirección que es el nombre de usuario de otra cuenta, con cualquier combinación de mayúsculas (mismo error: una cuenta creada por una versión anterior puede tener una `@` en su nombre de usuario, [Nombres de usuario con una @](users.md#usernames-with-at), y si ese nombre pasó a ser la dirección de alguien, el inicio de sesión, que lee primero una dirección, ya no encontraría esa cuenta); una dirección no válida (`Not an email address`); un nombre de usuario desconocido (`User '<username>' not found`). El propio nombre de usuario de la cuenta no es un obstáculo: puede convertirse en su dirección.

### 🗝️ Devolver una instancia gestionada a su propietario {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Para una instancia `managed` cuya dirección de propietario se confirmó por error, o que fue tomada por otra persona: la cuenta `<username>` pasa a ser el propietario, con la dirección de `LIBREFOLIO_ADMIN_EMAIL`. Es el mismo tratamiento que una restauración da a la cuenta del propietario.

- 👑 La cuenta toma la dirección de `LIBREFOLIO_ADMIN_EMAIL`, pasa a ser administrador activo y el único propietario: se borra la marca de propietario de cualquier otra cuenta.
- 🔑 Su contraseña deja de funcionar y sus sesiones terminan; se cancelan todos los enlaces de la cuenta, incluidos los [enlaces de restablecimiento](#reset-link).
- 📧 Se envía por email un enlace de restablecimiento de contraseña a esa dirección: el propietario lo abre y elige una contraseña. El comando nunca imprime el enlace. Si el email no puede enviarse, el enlace solo está en la advertencia *Password-reset link for the instance owner* que el comando escribe en su terminal; pásaselo al propietario o imprime otro con [`user reset-link`](#reset-link).
- ❌ Rechazado, con salida `1` y sin cambiar nada: una instancia que no es `managed` (`This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`); `LIBREFOLIO_ADMIN_EMAIL` sin definir (`LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`); un nombre de usuario desconocido (`User '<username>' not found`); otra cuenta que ya tiene esa dirección, o la tiene como su nombre de usuario (`Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`): libera primero esa dirección con [`user set-email`](#set-email).

### 👑 Conceder o retirar derechos de administrador

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

Una degradación desconecta la cuenta de todos los dispositivos.

- 👑 `demote` rechaza al último administrador activo: `User '<username>' is the last active administrator: promote another user first`, salida `1`.
- 🏁 `demote` también rechaza al [administrador inicial](configuration_accounts.md#initial-admin) que aún espera su enlace de configuración, que conserva su rol hasta entonces: `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, salida `1`, sin cambiar nada. Para cancelar su enlace: `user deactivate` ([más arriba](#reset-a-password-or-lock-an-account)). Para eliminar la cuenta: elimínala en [Usuarios e invitaciones](users.md#delete), sin degradarla antes. La línea de comandos no elimina ninguna cuenta.

### 🧭 Reiniciar las guías de un usuario {: #reset-onboarding }

```bash
# Every guide, the Welcome setup included
pipenv run ./dev.py user reset-onboarding <username>

# One guide only
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

La próxima vez que el usuario abra LibreFolio, la configuración de bienvenida y las guías vuelven a empezar, como en su primera visita; los datos y las preferencias del usuario se mantienen. `--flow` reinicia una sola guía: `pipenv run ./dev.py user reset-onboarding --help` enumera los nombres (`welcome`, `intro_tour`, `import_guide`…).

---

## 🗄️ Mantener la base de datos

### ⬆️ Aplicar migraciones {: #apply-migrations }

Cada arranque del servidor aplica por sí mismo las migraciones pendientes: rara vez necesitarás hacerlo a mano.

**En el host**, en la terminal del servidor, en la carpeta de LibreFolio, **con el servidor detenido**: `db upgrade` se niega a ejecutarse mientras el servidor responda en el puerto configurado. `db current`, `db check` y `db currencies` no cambian nada y también se ejecutan con el servidor en marcha.

```bash
# Apply pending migrations
pipenv run ./dev.py db upgrade

# Show the migration the database is at
pipenv run ./dev.py db current

# Look for missing CHECK constraints: changes nothing, exits with 1 if any
pipenv run ./dev.py db check

# Check the file for damage, as a restore checks an archive (integrity, foreign keys,
# text that is not UTF-8, migration): read-only, exits with 1 if anything is found
pipenv run ./dev.py db check --integrity

# List the currency codes that are not ISO codes: changes nothing, exits with 1 if any
pipenv run ./dev.py db currencies

# Upgrade and check another database file, such as a copy
pipenv run ./dev.py db upgrade /path/to/copy/app.db
pipenv run ./dev.py db check /path/to/copy/app.db
```

`db upgrade` lleva la base de datos a la última migración; `db current` muestra en la que está.

- 📄 Sin una ruta, los comandos usan la base de datos configurada. Una ruta nombra otro archivo SQLite: una relativa parte de la raíz del proyecto, sea cual sea la carpeta desde la que ejecutes el comando. El archivo debe existir, salvo para `db upgrade`, que lo crea (incluida la carpeta) y lo pone al día.
- 🐳 **En Docker**, la ruta está dentro del contenedor: `LibreFolio-data/` es `/app/backend/data/prod-docker`, y la base de datos es `sqlite/app.db` dentro de ella. `db current`, `db check` y `db currencies`: con el servidor en ejecución, `docker compose exec librefolio python dev.py db current <path>`. `db upgrade` y `db downgrade`: con el servidor detenido (`docker compose stop librefolio`), luego un contenedor puntual, `docker compose run --rm librefolio python dev.py db upgrade <path>` ([detalles](docker_advanced.md#docker-exec)).

### 🔤 Dos cuentas con la misma dirección de email {: #email-case-conflict }

Una dirección de email pertenece a una sola cuenta, sean cuales sean sus mayúsculas. Si la base de datos de una versión anterior tiene dos cuentas con direcciones que solo difieren en mayúsculas (`Anna@example.com` y `anna@example.com`), la actualización se detiene en la migración que comprueba esto y el servidor no arranca. Las migraciones anteriores quedan aplicadas, no se cambia ninguna cuenta y el siguiente arranque continúa desde ahí. El registro (o la salida de `db upgrade`) nombra las cuentas por id y nombre de usuario, nunca por dirección; un `;` separa un grupo del siguiente:

```text
Email addresses must be unique regardless of case (release 1.3), and these accounts share one apart from upper and lower case: #3 'anna', #8 'anna_work'. Give all but one account of each group another address with …
```

LibreFolio nunca fusiona dos cuentas: da otra dirección a todas las cuentas de cada grupo menos a una y luego vuelve a iniciar LibreFolio.

=== "En el host"

    En la terminal del servidor, en la carpeta de LibreFolio:

    ```bash
    pipenv run ./dev.py user set-email <username> <new_email>
    ```

=== "Docker"

    En la carpeta de `docker-compose.yml`. El servidor es el proceso principal del contenedor, así que el contenedor no se mantiene en marcha y `docker compose exec` no sirve: usa un contenedor puntual.

    ```bash
    docker compose stop librefolio
    docker compose run --rm librefolio python dev.py user set-email <username> <new_email>
    docker compose start librefolio
    ```

### 🩹 Correcciones posteriores a las migraciones {: #post-migration-fixes }

Justo después de las migraciones, cada arranque ejecuta las **correcciones posteriores a las migraciones**: reparaciones que una migración no puede hacer. Normalmente no hay nada que hacer. En el registro (la salida del servidor, guardada también en `logs/`) puede que leas:

| Línea del registro | Significado |
| --- | --- |
| ✅ `Post-migration fixes applied and verified` | Se hizo una reparación. En una base de datos grande, ese arranque es más lento, una vez. |
| ⚠️ `Post-migration fix failed` | La base de datos quedó como estaba y el servidor arrancó con normalidad. La advertencia da el error y la copia de la base de datos que se guarda junto a la original hasta que la elimines (`app.db.pre-autoincrement-20261008T101500Z.bak`). La corrección se vuelve a intentar en el siguiente arranque. |
| 🩺 `Post-migration fixes skipped` | No se pudo hacer la copia, o la base de datos no pasa la comprobación de integridad de SQLite. No cambió nada. |
| 🔗 `Foreign key violations already in the database, left as they are` | La base de datos contiene referencias a filas que ya no existen, enumeradas en la advertencia. Las correcciones las dejan como están y aun así se ejecutan: una corrección solo falla por una referencia rota que ella misma añadiría. |

El archivo vacío `app.db.post-migration.lock`, junto a la base de datos, hace que las ejecuciones se turnen cuando varios workers arrancan a la vez: déjalo donde está.

Las correcciones:

- **`autoincrement`**: el id de cualquier usuario, bróker, activo, transacción, ruta de conversión FX o evento de activo que se elimine nunca se vuelve a asignar. Durante la conversión, elimina las carpetas de informes de los brókeres que ya no existen, para que un bróker nuevo no las herede.
- **`orphan_pair_halves`**, una vez: repara las transferencias que una eliminación de bróker dejó sin su otra mitad en los brókeres restantes.
    - 📈 Valores recibidos del bróker eliminado → posición de apertura al coste de la transferencia, desde la fecha de la transferencia. El capital de ese bróker los cuenta a ese coste, no a su valor de mercado al llegar, así que su ganancia incluye también lo que ganaron antes de la transferencia. Sin un coste registrado se quedan sin él y la aplicación informa de una adquisición sin valor de compra: introduce el coste en la transacción.
    - 💶 Transferencias de fondos con el bróker eliminado → depósitos o retiros: el capital y la ganancia no cambian.
    - 📤 Valores enviados **al** bróker eliminado: justo después de las correcciones, en el mismo arranque, cada transferencia se convierte en un ajuste que saca los valores del bróker emisor, sin valor: solo baja la cantidad, y el coste cuenta como una pérdida realizada en ese bróker. Una línea de registro por cada una (`Lone transfer leg converted to an ADJUSTMENT-out without a value`). Si la base de datos no pasa la comprobación rápida de SQLite, se quedan como estaban (`Lone transfer legs left as they are: the database failed its quick check`). Si falla todo el paso (`Lone transfer legs could not be converted; starting normally`), no se cambia nada y el servidor arranca de todos modos.
- **`event_types`**, una vez: repara los eventos de activo con un tipo que LibreFolio no conoce, como `dividend` o `dividendo` escritos a mano en un CSV. Hasta ahora, un evento así hacía que fallara la carga de toda la lista de eventos del activo, de modo que no se mostraba ninguno.
    - ✅ Un tipo que solo difiere en mayúsculas/minúsculas o en espacios (`dividend`, ` Split `) se corrige.
    - 🗑️ Un evento cuyo tipo sigue siendo desconocido se elimina. Una transacción vinculada se mantiene, sin su evento: vuelve a vincularla al evento correcto si lo necesitas.

??? tip "⌨️ Ejecutar las correcciones a mano — para previsualizarlas o reintentar una que falló"

    **En el host**, en la terminal del servidor, en la carpeta de LibreFolio, **con el servidor detenido** (el script no lo comprueba). En Docker: [Correcciones posteriores a las migraciones con el servidor detenido](docker_advanced.md#post-migration-fixes).

    ```bash
    # Preview: report what would be fixed, change nothing
    pipenv run python -m backend.app.db.post_migration --dry-run

    # Apply the fixes
    pipenv run python -m backend.app.db.post_migration
    ```

    El script imprime cada corrección como `clean` (nada que hacer), `would_apply` (simulación), `applied` o `failed`, con las carpetas de brókeres huérfanas, la copia guardada y cualquier error, y después una línea por cada transferencia de valores enviada a un bróker eliminado (`Lone transfer leg …`); sale con `1` cuando algo falla. `--db PATH` y `--data-dir PATH` lo apuntan a otra base de datos o a otro directorio de datos.

    Para ver qué hará `orphan_pair_halves` en tu base de datos, ejecuta `--dry-run` antes del primer arranque de la nueva versión: imprime `Fix orphan_pair_halves: would_apply` cuando hay algo que reparar, y una advertencia enumera las transacciones por id, agrupadas por conversión (`TRANSFER->ADJUSTMENT`), con las que se quedarán sin coste y con las transferencias de valores enviadas a un bróker eliminado; estas reciben una línea cada una después de las correcciones (`would become an ADJUSTMENT-out without a value`). El script imprime en la consola lo que el servidor escribiría en el registro: la advertencia y, en una ejecución real, una línea por cada transacción modificada (con `LOG_LEVEL` en `INFO`, el valor por defecto). No escribe ningún archivo de registro: guarda su salida si quieres un registro de la reparación.

🔗 Cómo funcionan las correcciones por dentro: [Esquema de la base de datos — Correcciones posteriores a las migraciones](../developer/architecture/database/post_migration.md#post-migration-fixes).

### 💱 Códigos de divisa que no son códigos ISO {: #currency-codes }

LibreFolio guarda una divisa solo como código alfabético ISO 4217 (`EUR`, `USD`). Una base de datos de una versión anterior también puede contener un nombre o un código numérico, guardado tal como se escribió: `Euro`, `978`. Ese valor todavía se lee, pero una edición que vuelva a guardar su fila se rechaza hasta que se corrija el código, y sus importes no se suman con los del código ISO: `978` y `EUR` forman dos saldos. Una copia de seguridad restaurada puede volver a introducir esos valores.

Poco después de cada arranque, el registro avisa cuando la base de datos contiene alguno; LibreFolio no los cambia por sí mismo:

```text
Stored currency codes that are not ISO 4217 codes: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them)
```

**En el host** o **en Docker con el servidor en ejecución** (`docker compose exec librefolio python dev.py db currencies`):

```bash
# Where each value is stored, how many rows hold it, and the ISO code it stands for
pipenv run ./dev.py db currencies

# Another database file, such as a copy
pipenv run ./dev.py db currencies /path/to/copy/app.db
```

El comando enumera los valores sin cambiar nada.

- 🔎 Cada línea indica el lugar (`transactions.currency`, `assets.currency`, los pasos de una ruta FX, la configuración de un proveedor, la divisa base de un usuario…), el valor, cuántas filas lo contienen y el código ISO que representa: `978` es `EUR`, `US DOLLAR` es `USD`.
- ➖ Un guion: ningún código único. Un nombre que comparten dos divisas (`Bolívar Soberano`: `VED` o `VES`), un valor que no es una divisa, o un código que cuenta céntimos en lugar de unidades (`GBX`, `ZAC`, `ILA`): ninguno debe renombrarse sin más.
- 🔤 Un código en minúsculas o con espacios (`eur`) también aparece en la lista: la divisa correcta, pero en una forma que las comparaciones exactas no detectan.
- 🧱 Un valor guardado como bytes sin procesar o como texto que no es UTF-8 válido, algo que solo contiene una base de datos dañada o hecha a mano, aparece en la notación de SQLite (`X'455552'`) con un guion: nunca es un código.
- 🚦 Salida `0` cuando todos los códigos son ISO, `1` cuando enumera alguno, `2` cuando no puede leer la base de datos.

### 🔧 Añadir la configuración global que falta

**En el host** o **en Docker con el servidor en ejecución**:

```bash
pipenv run ./dev.py user init-settings
```

Añade la [Configuración global](settings.md) que falte con sus valores por defecto, como hace cada arranque, pero sin iniciar el servidor; nunca cambia un valor ya establecido.

### 🧹 Restablecer la base de datos

**En el host**, en la terminal del servidor, en la carpeta de LibreFolio, **con el servidor detenido**:

```bash
pipenv run ./dev.py db create-clean
```

!!! warning "Se perderán todos los datos"

    `db create-clean` elimina la base de datos y crea una vacía. Como `db upgrade`, se niega a ejecutarse mientras el servidor está en marcha. Los archivos subidos y los informes del bróker permanecen en el disco: [Inicialización y restablecimiento de la base de datos](host_installation.md#database-reset).

---

## 📋 Árbol completo de comandos

```bash
# Every command, by category
pipenv run ./dev.py --help

# The options of one command
pipenv run ./dev.py server --help
```

??? info "👩‍💻 Comandos de desarrollo y documentación"

    - **Frontend**: `pipenv run ./dev.py front build`, `front dev`, `front check` — [Desarrollo del frontend](../developer/frontend/index.md)
    - **Pruebas**: `pipenv run ./dev.py test all` — [Recorrido por las pruebas](../developer/test-walkthrough/index.md)
    - **Cliente de la API**: `pipenv run ./dev.py api sync` — [Resumen de la API](../developer/api/overview.md)
    - **i18n**: `pipenv run ./dev.py i18n audit` — [Internacionalización](../developer/frontend/i18n/index.md)
    - **Documentación**: `pipenv run ./dev.py mkdocs deploy` publica esta documentación en GitHub Pages; `pipenv run ./dev.py mkdocs gallery` regenera las capturas de pantalla con Playwright en un servidor de pruebas (`--no-populate` conserva los datos de prueba actuales).

    El conjunto completo de herramientas para desarrolladores: [Guía del flujo de trabajo de desarrollo](../developer/dev_workflow.md).

---

## 🔗 Relacionado

- 📄 **[Herramientas de administración de la CLI: Copias de seguridad](cli_backup/index.md)** — Hacer copias de seguridad de la instancia
