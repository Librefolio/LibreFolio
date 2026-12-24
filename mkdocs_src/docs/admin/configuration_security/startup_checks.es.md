# 🩺 Comprobaciones al arrancar {: #startup-checks }

Justo después de la línea `Starting LibreFolio`, el servidor comprueba su propia configuración sin cambiar nada.

**Dónde las lees:**

| Dónde | Cómo |
| --- | --- |
| El registro del servidor | Una línea por hallazgo, en su nivel, con el nombre de la comprobación en `check` (p. ej. `platform.jwt_secret`). |
| **Configuración › Administración › Seguridad** (solo administradores) | Las mismas comprobaciones, en el idioma de la aplicación; un número en la pestaña cuenta los errores y las advertencias. Cuando hayas corregido y reiniciado, haz clic en **Comprobar de nuevo** ([Seguridad](../settings/security_tab.md#security-tab)). |

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="La pestaña Seguridad: los hallazgos de las comprobaciones, los más graves primero, cada uno con su enlace a la Guía, y después la lista plegada de las comprobaciones superadas"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Dónde las corriges:** salvo que la tabla diga otra cosa, en el **archivo `.env`** de LibreFolio.
Luego reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

| Nivel | El registro dice (`check`) | Dónde | Qué hacer |
| --- | --- | --- | --- |
| ℹ️ `info` | `The session key is random: every restart signs everyone out. To stay signed in, set JWT_SECRET.` | `.env` | Nada, si te parece bien desconectar a todos en cada reinicio. En caso contrario, establece `JWT_SECRET`: [Mantener a los usuarios conectados](../index.md#session-persistence). |
| ⚠️ `warning` | `The session signing key from JWT_SECRET is … characters long: use at least 32 random characters` (o `from JWT_SECRET_FILE (<path>)`) | `.env`, o el archivo que nombra la línea | Genera una clave de al menos 32 caracteres aleatorios, como en [Mantener a los usuarios conectados](../index.md#session-persistence), y colócala donde indica la línea. |
| ⚠️ `warning` | `Set both directly and through a *_FILE variable: …` | `.env` | Para cada secreto listado, conserva solo una de las dos: la variable en sí prevalece, el archivo se ignora. |
| ❌ `error` | `The instance key cannot be used: …`, terminando con `cannot be reached (Permission denied)` o `cannot be read (…)` | Línea de comandos, en el servidor: la carpeta `secrets/` y `instance.key` | Pertenecen a otro usuario, o sus permisos dejan a LibreFolio fuera. Devuelve ambos al usuario que ejecuta LibreFolio (`chown`), luego `chmod 700` en la carpeta y `chmod 600` en el archivo. Nunca sustituyas la clave por una nueva. El servidor arranca de todos modos. |
| ❌ `error` | `The instance key cannot be used: …`, con otro motivo, como `is empty or blank` | El archivo `secrets/instance.key` | Está dañado: restáuralo desde una copia de seguridad, nunca lo sustituyas por una clave nueva. El servidor arranca de todos modos. |
| ⚠️ `warning` | `… is open to other users (…): the folder should be 0700 and the file 0600` | Línea de comandos, en el servidor | `chmod 700` en la carpeta `secrets/`, `chmod 600` en `instance.key`. |
| ⚠️ `warning` | `SESSION_COOKIE_SECURE=never: the session cookie is sent over plain HTTP too; prefer auto` | `.env` | Vuelve a `auto`, salvo que realmente necesites `never`: [`SESSION_COOKIE_SECURE`](../configuration/sessions.md#session-cookie-secure). |
| ⚠️ `warning` | `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. …` (`platform.client_address`; este llega más tarde, en la primera petición de ese tipo, con los nombres de las cabeceras) | `.env` | Incluye el proxy en `FORWARDED_ALLOW_IPS`, o indica su cabecera en `LIBREFOLIO_CLIENT_IP_HEADER`: [Cuando LibreFolio no confía en tu proxy](../connection_proxy/untrusted_proxy.md#untrusted-proxy). |
| ℹ️ `info` | `Forwarding headers from a public address were ignored: …` (`platform.client_address`; también en la primera petición de ese tipo) | `.env` | Nada, salvo que un proxy en una dirección pública reenvíe las peticiones: entonces inclúyelo en `FORWARDED_ALLOW_IPS` ([La dirección del visitante](../connection_proxy/visitor_address.md#client-address)). |
| ℹ️ `info` | `LIBREFOLIO_FRAME_PROTECTION is off: any site can show LibreFolio in a frame` (`platform.frame_protection`) | `.env` | Elimina la variable y, en su lugar, incluye en la lista las páginas que pueden mostrar LibreFolio en un marco: [Protección de marcos](frame_protection.md#frame-protection). |
| ⚠️ `warning` | `LIBREFOLIO_FRAME_PROTECTION is off: LIBREFOLIO_FRAME_ANCESTORS has no effect, and any site can show LibreFolio in a frame` (`platform.frame_protection`) | `.env` | Elimina `LIBREFOLIO_FRAME_PROTECTION=false`, para que solo las páginas de tu lista puedan mostrarlo en un marco: [Desactivar la protección](frame_protection.md#frame-protection-off). |
| ℹ️ `info` | `The log level is DEBUG: the log records operational detail; …` (o `TRACE`) | `.env` | Vuelve a `INFO` cuando termines de diagnosticar. |
| ❌ `error` | `LIBREFOLIO_TEST_MODE is on outside a test lane: test-only providers are served, the data are kept in the test data directory <path> and .env is not read; unset it on a production instance` (`platform.test_mode`) | El entorno del servidor, no `.env`: busca de dónde viene, por ejemplo una unidad de servicio | Elimina `LIBREFOLIO_TEST_MODE`, o establécela en `0`, y luego reinicia. El modo de prueba es para las propias pruebas de LibreFolio (`./dev.py test`, `./dev.py server --test`), que lo activan y desactivan por sí mismas. Hasta entonces el servidor trabaja en la carpeta que nombra la línea, no en tu [directorio de datos](../filesystem.md): lo que introduzcas mientras tanto se guarda allí. |
| ❌ `error` | `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: expected a whole number of megabytes, 0 for no limit; restore uploads answer 503 until it is fixed` (`backup.upload_limit`) | `.env` | Un número entero de megabytes, `0` para indicar que no hay límite, o elimina la variable ([El límite de subida de una restauración](../backup_restore/restore_limits.md#restore-upload-limit)). Hasta entonces Configuración › Administración › Copia de seguridad no puede subir un archivo para restaurarlo; la línea de comandos sigue restaurando uno. El servidor arranca de todos modos. |
| ❌ `error` | `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: expected a whole number of megabytes, 0 for no limit; restore checks answer 503 until it is fixed` (`backup.restore_limit`) | `.env` | Como arriba, en la variable que nombra la línea. Hasta entonces toda comprobación de una restauración se rechaza con `backup_restore_unavailable`, desde Configuración › Administración › Copia de seguridad y desde la línea de comandos, donde `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` delante de `backup restore` levanta el límite para ese comando. El servidor arranca de todos modos. |
| ❌ `error` | `LIBREFOLIO_BACKUP_RECIPIENTS: item 2 is not an age recipient: …; the hosting panel's backups answer 503 until it is fixed` (o `expected at most 2 recipients`, `repeats an earlier recipient`) (`backup.recipients`) | `.env` | Una o dos claves públicas `age1…`, separadas por comas, tal como las da `backup keygen` ([Copias de seguridad selladas](../backup_sealed.md#sealed)). El servidor arranca de todos modos. |
| ⚠️ `warning` | `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance` (`accounts.login_limit`) | `.env` | Nada, en una instancia dedicada a pruebas. En caso contrario, elimina la variable o establécela en `on`: [Inicios de sesión fallidos](../configuration_accounts/login_limit.md#login-limit). |
| ❌ `error` | `LIBREFOLIO_SMTP_… cannot be used (SMTP_…): email stays off until it is fixed` (`email.smtp`) | `.env`, la variable que nombra la línea | Solo el correo está desactivado, nada más. Qué significa cada código: [Problemas de configuración](../email_troubleshooting/configuration.md#configuration-problems). El servidor arranca de todos modos. |
| ⚠️ `warning` | `LIBREFOLIO_SMTP_TLS=none with …: emails, their links and the SMTP password travel unencrypted; use starttls or tls` | `.env` | `LIBREFOLIO_SMTP_TLS=starttls` o `tls`, o envía a través de un relay en tu propia red: [Notas de seguridad](../email_troubleshooting/security.md#security). |
| ℹ️ `info` | `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` (`email.links`) | `.env` | Nada, si ningún enlace tiene que salir por correo electrónico. En caso contrario, establece `LIBREFOLIO_PUBLIC_URL` en la dirección en la que tus usuarios abren LibreFolio ([Cuentas y registros](../configuration_accounts/sign_ups.md#accounts), [Correo electrónico](../email/index.md)). |
| ⚠️ `warning` | `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` (`email.links`) | `.env` | Escribe la dirección con `http://` o `https://` y un nombre de host, sin nombre de usuario, contraseña, `?` ni `#`, como `https://librefolio.example.com` ([Correo electrónico](../email/index.md)). |
| ❌ `error` | `Stored plugin secrets that the instance key cannot read: <N>. Enter them again in the plugin settings, or restore the instance key they were saved with` (`platform.plugin_secrets`; esta llega más tarde, una vez que la base de datos está lista) | `secrets/instance.key` o `LIBREFOLIO_INSTANCE_KEY`; solo como último recurso **Configuración › Plugins** | La clave de instancia cambió después de que se guardaran estos [secretos de plugins](../configuration_secrets/plugin_settings.md#plugin-secrets): procedimiento más abajo. El servidor arranca de todos modos. |

??? note "🔑 Secretos de plugins ilegibles: vuelve a poner la clave antigua"

    Causas: un `secrets/instance.key` perdido que LibreFolio sustituyó por uno nuevo, datos restaurados sin su
    `secrets/`, u otro `LIBREFOLIO_INSTANCE_KEY`.

    Si el registro también dice `The instance key cannot be used: …`, corrige eso primero (tabla de arriba).

    1. **¿Todavía tienes la clave antigua?** Tu copia de `secrets/instance.key`, respaldada junto con el directorio
       de datos como dice [La clave de instancia](../configuration_secrets/instance_key.md#instance-key), o el valor antiguo de la
       variable. Un archivo claro hecho con **Copia de seguridad de la instancia** deja fuera la clave; uno
       [seguro](../backup_restore/secure.md#secure) lleva la clave que generó LibreFolio, y su restauración vuelve a cifrar
       estos secretos.
    2. **Detén LibreFolio**, coloca la clave antigua en lugar de la nueva y vuelve a arrancar.
       Los secretos vuelven a ser legibles.

    !!! warning "⚠️ Antes de que nadie introduzca un secreto de nuevo"

        Un secreto introducido de nuevo se guarda bajo la clave nueva, y se vuelve ilegible una vez que vuelve la
        antigua.

    Solo si la clave antigua se ha perdido: introduce los secretos de nuevo en **Configuración › Plugins**. A partir de
    entonces, la clave que hay que respaldar es la nueva.

    Los secretos personales no se cuentan: cada usuario ve los suyos en su propia pestaña.

**Errores que impiden el arranque.** El servidor no arranca, y el error está en la salida de la consola (con Docker,
`docker compose logs librefolio`): nombra la variable y, cuando existe, el archivo, nunca el secreto. Corrígelo y
vuelve a arrancar.

| Causa | Dónde |
| --- | --- |
| Un `JWT_SECRET_FILE` o un `LIBREFOLIO_INSTANCE_KEY_FILE` que no puede dar su secreto | El archivo al que apunta la variable ([Secretos en archivos](../configuration_secrets/secrets.md#secret-files)) |
| Una clave de instancia propia de menos de 32 caracteres | `.env`, `LIBREFOLIO_INSTANCE_KEY` |
| Un `LIBREFOLIO_LOGIN_LIMIT` distinto de `on` o `off` | `.env` ([Inicios de sesión fallidos](../configuration_accounts/login_limit.md#login-limit)) |
| Una variable `LIBREFOLIO_OIDC_…` que no se puede usar, o `LIBREFOLIO_OIDC_ISSUER` sin `LIBREFOLIO_OIDC_CLIENT_ID` o sin un `LIBREFOLIO_PUBLIC_URL` utilizable | `.env` ([SSO: las variables](../configuration_accounts/sso.md#variables)) |
| Un `LIBREFOLIO_PASSWORD_LOGIN` distinto de `on`, `admins` u `off`; `admins` u `off` sin un proveedor de acceso; `off` en una instancia gestionada | `.env` ([`LIBREFOLIO_PASSWORD_LOGIN`](../configuration_accounts/password_login.md#librefolio-password-login)) |
| Una carpeta de trabajo o de caché que es un enlace, pertenece a otro usuario, es legible por otros, está dentro del directorio de datos o no es una ruta absoluta | `.env`, `LIBREFOLIO_WORK_DIR` o `LIBREFOLIO_CACHE_DIR` ([Servidor, datos y registros](../configuration/server.md#librefolio-work-dir)) |
