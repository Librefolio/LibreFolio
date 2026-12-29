# 👑 El administrador inicial {: #initial-admin }

LibreFolio puede crear por sí mismo el administrador de una instancia nueva, en su primer inicio, para la dirección que le
indiques: nadie puede registrarse antes y ocupar su lugar.

Está pensado para instalaciones hechas con un script o Docker
Compose. Sin estas variables nada cambia, y la primera cuenta registrada se convierte en el administrador
([Quién puede registrarse](../settings/registration.md)).

## 🔧 Las variables {: #variables }

### `LIBREFOLIO_ADMIN_EMAIL` {: #librefolio-admin-email }

La dirección de correo del administrador. Definirla activa el administrador inicial.

**Predeterminado**: no definida.

### `LIBREFOLIO_ADMIN_USERNAME` {: #librefolio-admin-username }

El nombre de usuario del administrador: de 3 a 50 caracteres, sin `@`, como en el registro. En una instancia gestionada es también el nombre de usuario de [una cuenta creada para el propietario](../cli_backup/pending.md#pending-new-owner) tras una restauración.

**Predeterminado**: `admin`.

### `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` {: #librefolio-admin-bootstrap-token }

Opcional: el token del enlace de configuración, para un script que entregue el enlace por sí mismo. Consulta
[Secretos](../configuration_secrets/secrets.md#secrets).

**Predeterminado**: no definida: LibreFolio genera el token.

De 32 a 200 caracteres, solo letras, dígitos y `-` `.` `_` `~`, como la salida de `openssl rand -hex 32`.
`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` lo lee de un archivo en su lugar.

Un valor vacío cuenta como no definido. Los espacios alrededor del correo y del nombre de usuario no importan; el token se usa
exactamente como está escrito, así que un espacio en él, incluso al final, lo vuelve inutilizable.

## ▶️ Configúralo {: #set-up }

**Dónde**: en el `.env` de LibreFolio, antes del primer inicio de la instancia.

1. Define la dirección del administrador; el nombre de usuario y el token solo si no quieres los generados:

    ```env
    LIBREFOLIO_ADMIN_EMAIL=admin@example.com
    # LIBREFOLIO_ADMIN_USERNAME=admin
    # LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN=
    ```

2. Inicia LibreFolio. En el primer inicio de una instancia **sin ninguna cuenta**, LibreFolio:

    1. crea el administrador, aún no activo, con una contraseña aleatoria que nadie conoce: nadie puede iniciar sesión
       con ella todavía;
    2. pone el [ajuste global](../settings/registration.md) **Registro** en **Por invitación**; `LIBREFOLIO_REGISTRATION`,
       cuando está definida, sigue decidiendo;
    3. emite un **enlace de configuración**, `/setup#token=…`, que funciona una vez, durante 72 horas.

3. Entrega el enlace al administrador. Quién lo entregue depende del token:

    ```mermaid
    flowchart LR
        T{¿Token definido<br>en .env?} -- sí --> S[Tu script<br>entrega el enlace]
        T -- no --> L[LibreFolio lo escribe<br>una vez en su registro]
        L --> M{¿Funciona el correo?}
        M -- sí --> E[...y lo envía por correo a<br>LIBREFOLIO_ADMIN_EMAIL]
    ```

    Un token que eliges tú sigue siendo tuyo: LibreFolio ni lo registra ni lo envía por correo, así que solo tu script conoce el enlace.

    - **Con `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`**: el enlace es la dirección de la instancia seguida
      de `/setup#token=` y el token.
    - **Sin él**, el registro tiene la advertencia
      `Setup link of the initial administrator, single use: open it to choose the password`, con el enlace en `link`
      (con Docker: `docker compose logs librefolio`).

        El enlace es la dirección completa cuando `LIBREFOLIO_PUBLIC_URL` está definida; de lo contrario es la ruta, y `note`
        te pide que le antepongas la dirección de tu servidor.

    - **El correo funciona** cuando hay un servidor SMTP configurado ([Correo](../email/index.md)) y `LIBREFOLIO_PUBLIC_URL` está definida. El correo
      está en el idioma predeterminado de la instancia y se envía una vez que el servidor está en marcha, así que un servidor de correo lento nunca
      retrasa el inicio.

        Si no se puede enviar, el registro tiene `Setup link of the initial administrator not emailed`, con el motivo,
        y el enlace del registro sigue funcionando.

4. El administrador abre el enlace: la página de configuración de la instancia, donde elige la contraseña e inicia sesión.
   A partir de entonces las variables no crean nada más: cada inicio registra
   `LIBREFOLIO_ADMIN_* ignored: this instance already has accounts`, como en una instancia que ya tiene cuentas
   y ningún administrador en espera.

**Mientras el administrador espera**: nadie puede registrarse como la primera cuenta, y el administrador ocupa una
plaza de `LIBREFOLIO_MAX_USERS`. Un reinicio no emite nada nuevo ni vuelve a escribir el enlace en el registro.

**Con `LIBREFOLIO_PASSWORD_LOGIN=off`**, el administrador vincula la cuenta al proveedor de acceso antes de que termine la
primera sesión ([por qué](password_login.md#with-initial-admin)).

**Cuando ya no funciona ningún enlace**, cada inicio registra una advertencia:

| Advertencia en el registro | Cuándo |
| --- | --- |
| `The initial administrator's setup link has expired: run ./dev.py user setup-link…` | El enlace ha caducado |
| `The initial administrator's setup link was withdrawn (cancelled, or its address changed): run ./dev.py user setup-link…` | El enlace se [canceló](../users/waiting.md#cancel-setup) o cambió la dirección del administrador |

Ese comando imprime un nuevo enlace ([Un nuevo enlace de configuración](../users/command_line/setup_link.md#setup-link)). Un nuevo valor de
`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` también da un nuevo enlace, en el siguiente inicio.

**Valor inutilizable**: **detiene el servidor al iniciar**, en cualquier instancia, incluida una que ya tiene cuentas:

- `LIBREFOLIO_ADMIN_USERNAME` o `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` definidos sin `LIBREFOLIO_ADMIN_EMAIL`;
- un correo que no es una dirección;
- un nombre de usuario de menos de 3 o más de 50 caracteres, o con una `@`: el inicio de sesión lee un nombre con
  `@` como una dirección de correo, y el administrador inicia sesión con la dirección de `LIBREFOLIO_ADMIN_EMAIL` de todos modos;
- un token de menos de 32 o más de 200 caracteres, o con un carácter distinto de letras, dígitos y `-` `.` `_`
  `~`, incluido un espacio;
- un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` que no puede dar el token
  ([Secretos en archivos](../configuration_secrets/secrets.md#secret-files)).

El error está en la salida de consola del servidor (`docker compose logs librefolio` con Docker): nombra la
variable, nunca el token. Corrige el valor y después inicia de nuevo.
