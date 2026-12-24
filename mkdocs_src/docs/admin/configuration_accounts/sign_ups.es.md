# 👥 Cuentas y altas de usuario {: #accounts }

**Dónde**: en el `.env` de LibreFolio, sección **Accounts** de `.env.example`: descomenta una línea para definirla. Todas
son opcionales; un valor vacío cuenta como no definido, y decide la [Configuración global](../settings/index.md).

Tres variables más crean el [administrador inicial](initial_admin.md#initial-admin) de una nueva instancia, para instalaciones
hechas con un script y Docker Compose.

## `LIBREFOLIO_REGISTRATION` {: #librefolio-registration }

Quién puede crear una cuenta: `open` (cualquiera), `invite` (solo con un enlace de invitación) o `disabled` (nadie). En la
aplicación: **Registro**, en la Configuración global. Consulta [Quién puede registrarse](../settings/registration.md#registration).

**Predeterminado**: no definida: decide el ajuste **Registro**.

- No definida: en una instancia nueva es **Por invitación**, salvo que un administrador lo haya cambiado. Definida: este valor prevalece,
  y el ajuste global no se puede cambiar desde la aplicación. Las mayúsculas y minúsculas y los espacios alrededor del valor no importan.
- Sea cual sea el valor, la primera cuenta de una instancia nueva se puede crear desde la página de inicio de sesión, con
  **Regístrate aquí**, y se convierte en el administrador ([Quién puede registrarse](../settings/registration.md)); con
  `LIBREFOLIO_ADMIN_EMAIL`, LibreFolio crea ese administrador directamente en su lugar
  ([El administrador inicial](initial_admin.md#initial-admin)).
- `open` también muestra a los administradores que abren la aplicación desde una dirección fuera de la red local una advertencia
  que nombra esta variable ([La advertencia de registro abierto](../settings/registration.md#open-registration-warning)).
- Con un [proveedor de acceso](sso.md#sso), el mismo modo decide quién obtiene una cuenta desde allí
  ([El primer acceso de una persona](sso_people.md#first-sign-in)).

## `LIBREFOLIO_MAX_USERS` {: #librefolio-max-users }

El máximo de cuentas que puede alojar la instancia. Consulta [Cuando la instancia está llena](user_limit.md#user-limit).

**Predeterminado**: no definida: sin límite.

Un número entero, como mínimo `1`; cualquier otro valor (`0`, `abc`, `-3`, `1.5`) detiene el servidor al iniciar.

Cuentan las cuentas activas, y también cada invitación hasta que se usa, se revoca o caduca, cada cuenta a la espera de
la verificación de su correo mientras su enlace está vigente, y el [administrador inicial](initial_admin.md#initial-admin) mientras
espera su configuración; las cuentas desactivadas no cuentan.

## `LIBREFOLIO_DEFAULT_LANGUAGE` {: #librefolio-default-language }

El idioma de las cuentas que no han elegido uno, y de los correos a personas que aún no tienen cuenta: `en`,
`it`, `fr` o `es`, sin distinguir mayúsculas y minúsculas. En la aplicación: **Idioma predeterminado**, en la
[Configuración global](../settings/what_each_setting.md#setting-default-language).

**Predeterminado**: no definida: decide el ajuste **Idioma predeterminado**; en una instancia nueva, inglés.

La variable se mantiene hasta que un administrador guarda ese ajuste por primera vez; desde ese primer guardado prevalece el valor
del administrador, incluso cuando vuelve al predeterminado.

## `LIBREFOLIO_DEFAULT_CURRENCY` {: #librefolio-default-currency }

La moneda con la que empiezan las cuentas nuevas: un código ISO 4217 que LibreFolio conozca, como `EUR`, `USD` o `CHF`, sin distinguir
mayúsculas y minúsculas. En la aplicación: **Moneda predeterminada**, en la [Configuración global](../settings/what_each_setting.md#setting-default-currency).

**Predeterminado**: no definida: decide el ajuste **Moneda predeterminada**; en una instancia nueva, `EUR`.

Misma regla que `LIBREFOLIO_DEFAULT_LANGUAGE`: se mantiene hasta que el ajuste se guarda por primera vez.

## `LIBREFOLIO_DEFAULT_TIMEZONE` {: #librefolio-default-timezone }

La zona horaria de la aplicación, en la que se leen las horas del [planificador de datos de mercado](../settings/scheduler.md#market-data-scheduler):
un nombre IANA como `Europe/Rome` o `America/New_York`. En la aplicación: **Zona horaria**, en la
configuración del planificador.

**Predeterminado**: no definida: decide el ajuste **Zona horaria**; en una instancia nueva, `UTC`.

Misma regla que `LIBREFOLIO_DEFAULT_LANGUAGE`: se mantiene hasta que el ajuste se guarda por primera vez. El propio servidor
siempre funciona en UTC.

## `LIBREFOLIO_PUBLIC_URL` {: #librefolio-public-url }

La dirección en la que tus usuarios abren LibreFolio, con `http://` o `https://`, como `https://librefolio.example.com`:
el inicio de los enlaces de invitación y de restablecimiento de contraseña, y de los enlaces en los correos. Consulta
[Correos con un enlace](../email_flows/public_url.md#public-url).

**Predeterminado**: no definida.

Quién la usa:

- la pestaña [Usuarios](../users/index.md) de Configuración › Administración: los diálogos de invitación y de restablecimiento de contraseña rellenan
  su campo **Dirección del servidor** con ella; sin ella, con la dirección que está usando el navegador del administrador.
  El administrador puede cambiarla, y el navegador entonces comprueba que este LibreFolio responde allí;
- la [línea de comandos](../users/command_line/index.md): la antepone a los enlaces de invitación y de restablecimiento de contraseña que
  imprime; sin ella, imprime solo la ruta (`/invite#token=…`) y tú añades la dirección;
- el [proveedor de acceso](sso.md#sso): la dirección a la que devuelve a las personas;
- los correos con un enlace, sin fallback a la dirección del navegador: sin ella, ningún correo de invitación,
  ningún correo con el enlace de restablecimiento de contraseña y ningún correo de contraseña olvidada
  ([Correo](../email/index.md)).

Se rechaza una dirección que contenga un nombre de usuario o una contraseña: LibreFolio funciona como si no estuviera definida.

## `LIBREFOLIO_LOGIN_LIMIT` {: #librefolio-login-limit }

El límite de inicios de sesión fallidos. `off` solo para una instancia de pruebas. Consulta [Inicios de sesión fallidos](login_limit.md#login-limit).

**Predeterminado**: `on`.

`on` u `off`, sin distinguir mayúsculas y minúsculas, incluidos los espacios alrededor del valor. Cualquier otro valor, incluidos `true`, `1` y `yes`, detiene
el servidor al iniciar.

## ❌ Un valor incorrecto {: #wrong-value }

Dos comportamientos:

- **`LIBREFOLIO_REGISTRATION` y `LIBREFOLIO_PUBLIC_URL` no detienen el servidor**, a diferencia de las
  [opciones principales](../configuration/index.md). LibreFolio se mantiene del lado seguro y escribe en el registro el error
  `Invalid account configuration` la primera vez que cada proceso del servidor necesita el valor.

    **Con un [proveedor de acceso](sso.md#variables) definido**, una `LIBREFOLIO_PUBLIC_URL` ausente o incorrecta sí detiene el servidor.

    En `problem`, la variable y su valor; una dirección que contiene una `@` no se muestra, porque podría llevar un nombre de usuario
    o una contraseña. En `consequence`, lo que cuesta hasta que lo corrijas:

    | Valor incorrecto | Qué hace LibreFolio | `consequence` en el registro |
    | --- | --- | --- |
    | `LIBREFOLIO_REGISTRATION` distinto de los tres modos | El registro está cerrado y el ajuste global permanece bloqueado | `registration stays closed until it is fixed` |
    | `LIBREFOLIO_PUBLIC_URL` sin `http://` o `https://`, o con un nombre de usuario o una contraseña | Ignorada, como si no estuviera definida (consulta [quién la usa](#librefolio-public-url)). La [línea de comandos](../users/command_line/index.md) explica por qué bajo cada enlace; mientras el correo funciona, el registro de inicio tiene también una [advertencia](../configuration_security/startup_checks.md#startup-checks) | `links show the bare path until it is fixed` |

- **Las otras cinco detienen el servidor al iniciar** con un valor que su sección no permite, igual que lo hace un valor inutilizable
  del [administrador inicial](initial_admin.md#initial-admin).

    El error está en la salida de consola del servidor (`docker compose logs librefolio` con Docker) y nombra la variable
    y el valor: `LIBREFOLIO_LOGIN_LIMIT='yes': expected on or off`,
    `LIBREFOLIO_MAX_USERS='abc': expected a whole number of at least 1`.

Corrige el valor y después reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
