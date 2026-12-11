# 👥 Cuentas y altas de usuario {: #accounts }

**Dónde**: en el `.env` de LibreFolio, sección **Accounts** de `.env.example`: descomenta una línea para definirla. Todas
son opcionales; un valor vacío cuenta como no definido. Sin ellas, decide la [Configuración global](../settings/index.md); tres
variables más, para instalaciones hechas con un script y Docker Compose, crean el
[administrador inicial](initial_admin.md#initial-admin) de una nueva instancia.

| Variable | Predeterminado | Qué hace |
| --- | --- | --- |
| `LIBREFOLIO_REGISTRATION` | _no definida_ | Quién puede crear una cuenta: `open` (cualquiera), `invite` (solo con un enlace de invitación) o `disabled` (nadie). No definida: decide el ajuste **Registro**. |
| `LIBREFOLIO_MAX_USERS` | _no definida_ (sin límite) | El máximo de cuentas que puede alojar la instancia: un número entero, como mínimo `1`; cualquier otro valor (`0`, `abc`, `-3`, `1.5`) detiene el servidor al iniciar. Consulta [Cuando la instancia está llena](user_limit.md#user-limit). |
| `LIBREFOLIO_DEFAULT_LANGUAGE` | _no definida_ | El idioma de las cuentas que no han elegido uno, y de los correos a personas que aún no tienen cuenta: `en`, `it`, `fr` o `es`. No definida: decide el ajuste **Idioma predeterminado**; en una instancia nueva, inglés. |
| `LIBREFOLIO_DEFAULT_CURRENCY` | _no definida_ | La moneda con la que empiezan las cuentas nuevas: un código ISO 4217 que LibreFolio conozca, como `EUR`, `USD` o `CHF`. No definida: decide el ajuste **Moneda predeterminada**; en una instancia nueva, `EUR`. |
| `LIBREFOLIO_DEFAULT_TIMEZONE` | _no definida_ | La zona horaria de la aplicación, en la que se leen las horas del [planificador de datos de mercado](../settings/scheduler.md#market-data-scheduler): un nombre IANA como `Europe/Rome` o `America/New_York`. No definida: decide el ajuste **Zona horaria**; en una instancia nueva, `UTC`. |
| `LIBREFOLIO_PUBLIC_URL` | _no definida_ | La dirección en la que tus usuarios abren LibreFolio, con `http://` o `https://`, como `https://librefolio.example.com`: el inicio de los enlaces de invitación y de restablecimiento de contraseña, y de los enlaces en los correos. |
| `LIBREFOLIO_LOGIN_LIMIT` | `on` | El límite de inicios de sesión fallidos: `on` u `off`, sin distinguir mayúsculas y minúsculas, incluidos los espacios alrededor del valor. `off` solo para una instancia de pruebas. Cualquier otro valor, incluidos `true`, `1` y `yes`, detiene el servidor al iniciar. Consulta [Inicios de sesión fallidos](login_limit.md#login-limit). |

- **`LIBREFOLIO_REGISTRATION`** — en la aplicación: **Registro**, en la Configuración global. No definida: en una instancia
  nueva es **Por invitación**, salvo que un administrador lo haya cambiado. Definida: este valor prevalece, y el ajuste global no se puede cambiar desde la aplicación.
  Las mayúsculas y minúsculas y los espacios alrededor del valor no importan. Sea cual sea el valor, la primera cuenta de una instancia nueva se puede
  crear desde la página de inicio de sesión, con **Regístrate aquí**, y se convierte en el administrador
  ([Quién puede registrarse](../settings/registration.md)); con `LIBREFOLIO_ADMIN_EMAIL`, LibreFolio crea ese administrador
  directamente en su lugar ([El administrador inicial](initial_admin.md#initial-admin)). `open` también muestra a los administradores que abren
  la aplicación desde una dirección fuera de la red local una advertencia que nombra esta variable
  ([La advertencia de registro abierto](../settings/registration.md#open-registration-warning)).
- **`LIBREFOLIO_MAX_USERS`** — cuentan las cuentas activas, y también cada invitación hasta que se usa, se revoca o
  caduca, cada cuenta a la espera de la verificación de su correo mientras su enlace está vigente, y el
  [administrador inicial](initial_admin.md#initial-admin) mientras espera su configuración; las cuentas desactivadas no cuentan.
- **`LIBREFOLIO_DEFAULT_LANGUAGE`, `LIBREFOLIO_DEFAULT_CURRENCY`, `LIBREFOLIO_DEFAULT_TIMEZONE`** — en la aplicación:
  **Idioma predeterminado** y **Moneda predeterminada** de la [Configuración global](../settings/index.md), **Zona horaria** de la
  configuración del planificador. La variable se mantiene hasta que un administrador guarda ese ajuste por primera vez;
  desde ese primer guardado prevalece el valor del administrador, incluso cuando vuelve al predeterminado (inglés, `EUR`,
  `UTC`). Idioma y moneda en cualquier caso. El propio servidor siempre funciona en UTC.
- **`LIBREFOLIO_PUBLIC_URL`** — quién la usa:
    - la pestaña [Usuarios](../users/index.md) de Configuración › Administración: los diálogos de invitación y de restablecimiento de contraseña rellenan
      su campo **Dirección del servidor** con ella; sin ella, con la dirección que está usando el navegador del administrador. El administrador puede cambiarla, y el navegador entonces comprueba que este LibreFolio responde allí;
    - la [línea de comandos](../users/command_line/index.md): la antepone a los enlaces de invitación y de restablecimiento de contraseña que
      imprime; sin ella, imprime solo la ruta (`/invite#token=…`) y tú añades la dirección;
    - los correos con un enlace, sin fallback a la dirección del navegador: sin ella, ningún correo de invitación,
      ningún correo con el enlace de restablecimiento de contraseña y ningún correo de contraseña olvidada
      ([Correo](../email/index.md)).

    Se rechaza una dirección que contenga un nombre de usuario o una contraseña: LibreFolio funciona como si no estuviera definida.

**Valor incorrecto**, dos comportamientos:

- **`LIBREFOLIO_REGISTRATION` y `LIBREFOLIO_PUBLIC_URL` no detienen el servidor**, a diferencia de las
  [opciones principales](../configuration/index.md): LibreFolio se mantiene del lado seguro y escribe un error en el registro la primera
  vez que cada proceso del servidor necesita el valor: `Invalid account configuration`, con la variable y su valor
  en `problem` (una dirección que contiene una `@` no se muestra: podría llevar un nombre de usuario o una contraseña) y en
  `consequence` lo que cuesta hasta que lo corrijas:

    | Valor incorrecto | Qué hace LibreFolio | `consequence` en el registro |
    | --- | --- | --- |
    | `LIBREFOLIO_REGISTRATION` distinto de los tres modos | El registro está cerrado y el ajuste global permanece bloqueado | `registration stays closed until it is fixed` |
    | `LIBREFOLIO_PUBLIC_URL` sin `http://` o `https://`, o con un nombre de usuario o una contraseña | Ignorada, como si no estuviera definida: la [línea de comandos](../users/command_line/index.md) imprime solo la ruta y explica por qué bajo cada enlace; los diálogos de la pestaña [Usuarios](../users/index.md) parten de la dirección del navegador; ningún correo con un enlace y, mientras el correo funciona, el registro de inicio tiene también una [advertencia](../configuration_security/startup_checks.md#startup-checks) ([Correo](../email/index.md)) | `links show the bare path until it is fixed` |

- **Las otras cinco detienen el servidor al iniciar** con un valor distinto de los permitidos en la tabla de arriba
  (igual que lo hace un valor inutilizable del [administrador inicial](initial_admin.md#initial-admin)). El error está en la salida de consola del servidor
  (`docker compose logs librefolio` con Docker) y nombra la variable y el valor:
  `LIBREFOLIO_LOGIN_LIMIT='yes': expected on or off`,
  `LIBREFOLIO_MAX_USERS='abc': expected a whole number of at least 1`.

Corrige el valor y después reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
