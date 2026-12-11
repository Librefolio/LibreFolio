# 👥 Configuración: Cuentas y búsqueda de activos

Quién puede **registrarse** en tu LibreFolio, cuántas cuentas puede alojar, el límite de inicios de sesión fallidos y
el **administrador inicial**; después, dos opciones de la búsqueda de activos: el orden de los proveedores de precios en
los resultados y la búsqueda web opcional.

- **Dónde escribirlo**: en el archivo `.env` de LibreFolio ([Configuración](configuration/index.md), la primera página de la guía,
  explica el archivo y sus otras opciones). Después, reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
- **Desde dentro de la aplicación**: las opciones correspondientes están en la [Configuración global](settings/index.md)
  (**Configuración › Administración**). Una variable definida prevalece: cada línea de abajo indica cómo.

---

## 👥 Cuentas y altas de usuario {: #accounts }

**Dónde**: en el `.env` de LibreFolio, sección **Accounts** de `.env.example`: descomenta una línea para definirla. Todas
son opcionales; un valor vacío cuenta como no definido. Sin ellas, decide la [Configuración global](settings/index.md); tres
variables más, para instalaciones hechas con un script y Docker Compose, crean el
[administrador inicial](#initial-admin) de una nueva instancia.

| Variable | Predeterminado | Qué hace |
| --- | --- | --- |
| `LIBREFOLIO_REGISTRATION` | _no definida_ | Quién puede crear una cuenta: `open` (cualquiera), `invite` (solo con un enlace de invitación) o `disabled` (nadie). No definida: decide el ajuste **Registro**. |
| `LIBREFOLIO_MAX_USERS` | _no definida_ (sin límite) | El máximo de cuentas que puede alojar la instancia: un número entero, como mínimo `1`; cualquier otro valor (`0`, `abc`, `-3`, `1.5`) detiene el servidor al iniciar. Consulta [Cuando la instancia está llena](#user-limit). |
| `LIBREFOLIO_DEFAULT_LANGUAGE` | _no definida_ | El idioma de las cuentas que no han elegido uno, y de los correos a personas que aún no tienen cuenta: `en`, `it`, `fr` o `es`. No definida: decide el ajuste **Idioma predeterminado**; en una instancia nueva, inglés. |
| `LIBREFOLIO_DEFAULT_CURRENCY` | _no definida_ | La moneda con la que empiezan las cuentas nuevas: un código ISO 4217 que LibreFolio conozca, como `EUR`, `USD` o `CHF`. No definida: decide el ajuste **Moneda predeterminada**; en una instancia nueva, `EUR`. |
| `LIBREFOLIO_DEFAULT_TIMEZONE` | _no definida_ | La zona horaria de la aplicación, en la que se leen las horas del [planificador de datos de mercado](settings/scheduler.md#market-data-scheduler): un nombre IANA como `Europe/Rome` o `America/New_York`. No definida: decide el ajuste **Zona horaria**; en una instancia nueva, `UTC`. |
| `LIBREFOLIO_PUBLIC_URL` | _no definida_ | La dirección en la que tus usuarios abren LibreFolio, con `http://` o `https://`, como `https://librefolio.example.com`: el inicio de los enlaces de invitación y de restablecimiento de contraseña, y de los enlaces en los correos. |
| `LIBREFOLIO_LOGIN_LIMIT` | `on` | El límite de inicios de sesión fallidos: `on` u `off`, sin distinguir mayúsculas y minúsculas, incluidos los espacios alrededor del valor. `off` solo para una instancia de pruebas. Cualquier otro valor, incluidos `true`, `1` y `yes`, detiene el servidor al iniciar. Consulta [Inicios de sesión fallidos](#login-limit). |

- **`LIBREFOLIO_REGISTRATION`** — en la aplicación: **Registro**, en la Configuración global. No definida: en una instancia
  nueva es **Por invitación**, salvo que un administrador lo haya cambiado. Definida: este valor prevalece, y el ajuste global no se puede cambiar desde la aplicación.
  Las mayúsculas y minúsculas y los espacios alrededor del valor no importan. Sea cual sea el valor, la primera cuenta de una instancia nueva se puede
  crear desde la página de inicio de sesión, con **Regístrate aquí**, y se convierte en el administrador
  ([Quién puede registrarse](settings/index.md)); con `LIBREFOLIO_ADMIN_EMAIL`, LibreFolio crea ese administrador
  directamente en su lugar ([El administrador inicial](#initial-admin)). `open` también muestra a los administradores que abren
  la aplicación desde una dirección fuera de la red local una advertencia que nombra esta variable
  ([La advertencia de registro abierto](settings/index.md)).
- **`LIBREFOLIO_MAX_USERS`** — cuentan las cuentas activas, y también cada invitación hasta que se usa, se revoca o
  caduca, cada cuenta a la espera de la verificación de su correo mientras su enlace está vigente, y el
  [administrador inicial](#initial-admin) mientras espera su configuración; las cuentas desactivadas no cuentan.
- **`LIBREFOLIO_DEFAULT_LANGUAGE`, `LIBREFOLIO_DEFAULT_CURRENCY`, `LIBREFOLIO_DEFAULT_TIMEZONE`** — en la aplicación:
  **Idioma predeterminado** y **Moneda predeterminada** de la [Configuración global](settings/index.md), **Zona horaria** de la
  configuración del planificador. La variable se mantiene hasta que un administrador guarda ese ajuste por primera vez;
  desde ese primer guardado prevalece el valor del administrador, incluso cuando vuelve al predeterminado (inglés, `EUR`,
  `UTC`). Idioma y moneda en cualquier caso. El propio servidor siempre funciona en UTC.
- **`LIBREFOLIO_PUBLIC_URL`** — quién la usa:
    - la pestaña [Usuarios](users/index.md) de Configuración › Administración: los diálogos de invitación y de restablecimiento de contraseña rellenan
      su campo **Dirección del servidor** con ella; sin ella, con la dirección que está usando el navegador del administrador. El administrador puede cambiarla, y el navegador entonces comprueba que este LibreFolio responde allí;
    - la [línea de comandos](users/command_line.md): la antepone a los enlaces de invitación y de restablecimiento de contraseña que
      imprime; sin ella, imprime solo la ruta (`/invite#token=…`) y tú añades la dirección;
    - los correos con un enlace, sin fallback a la dirección del navegador: sin ella, ningún correo de invitación,
      ningún correo con el enlace de restablecimiento de contraseña y ningún correo de contraseña olvidada
      ([Correo](email.md)).

    Se rechaza una dirección que contenga un nombre de usuario o una contraseña: LibreFolio funciona como si no estuviera definida.

**Valor incorrecto**, dos comportamientos:

- **`LIBREFOLIO_REGISTRATION` y `LIBREFOLIO_PUBLIC_URL` no detienen el servidor**, a diferencia de las
  [opciones principales](configuration/index.md): LibreFolio se mantiene del lado seguro y escribe un error en el registro la primera
  vez que cada proceso del servidor necesita el valor: `Invalid account configuration`, con la variable y su valor
  en `problem` (una dirección que contiene una `@` no se muestra: podría llevar un nombre de usuario o una contraseña) y en
  `consequence` lo que cuesta hasta que lo corrijas:

    | Valor incorrecto | Qué hace LibreFolio | `consequence` en el registro |
    | --- | --- | --- |
    | `LIBREFOLIO_REGISTRATION` distinto de los tres modos | El registro está cerrado y el ajuste global permanece bloqueado | `registration stays closed until it is fixed` |
    | `LIBREFOLIO_PUBLIC_URL` sin `http://` o `https://`, o con un nombre de usuario o una contraseña | Ignorada, como si no estuviera definida: la [línea de comandos](users/command_line.md) imprime solo la ruta y explica por qué bajo cada enlace; los diálogos de la pestaña [Usuarios](users/index.md) parten de la dirección del navegador; ningún correo con un enlace y, mientras el correo funciona, el registro de inicio tiene también una [advertencia](configuration_security/startup_checks.md#startup-checks) ([Correo](email.md)) | `links show the bare path until it is fixed` |

- **Las otras cinco detienen el servidor al iniciar** con un valor distinto de los permitidos en la tabla de arriba
  (igual que lo hace un valor inutilizable del [administrador inicial](#initial-admin)). El error está en la salida de consola del servidor
  (`docker compose logs librefolio` con Docker) y nombra la variable y el valor:
  `LIBREFOLIO_LOGIN_LIMIT='yes': expected on or off`,
  `LIBREFOLIO_MAX_USERS='abc': expected a whole number of at least 1`.

Corrige el valor y después reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

### 📏 Cuando la instancia está llena {: #user-limit }

Cuando las cuentas activas, las invitaciones pendientes, las cuentas a la espera de la verificación de su correo y un
[administrador inicial](#initial-admin) a la espera de su configuración alcanzan `LIBREFOLIO_MAX_USERS`:

- nadie puede registrarse sin una invitación, sea cual sea el modo de [Registro](settings/index.md);
- un enlace de invitación ya enviado sigue funcionando: su plaza se contó cuando se creó;
- los administradores no pueden crear invitaciones ni reactivar cuentas, salvo desde la
  [línea de comandos](users/command_line.md): `user create`, `user invite` y `user activate` imprimen una advertencia
  y después continúan. `user activate` no imprime ninguna para una cuenta que ya ocupa su plaza: una
  a la espera de la verificación de su correo mientras su enlace está vigente, o el administrador inicial a la espera
  de su configuración.

Se libera una plaza cuando se desactiva o se elimina una cuenta, cuando se revoca o
caduca una invitación, o cuando caduca el enlace de una cuenta a la espera de la verificación de su correo (consulta
*Verificación por correo* en [Correo](email.md)). La primera cuenta de una instancia nueva siempre se puede
crear.

### 📉 Cuando el plan se reduce {: #user-limit-over }

Si las cuentas **activas** superan `LIBREFOLIO_MAX_USERS` — porque bajaste el límite y reiniciaste, o porque
restauraste una copia de seguridad con más usuarios de los que permite el límite — la instancia está *por encima del límite*. LibreFolio
no elimina a nadie: pide a un administrador que elija.

- **A quién afecta**: solo a `active > limit`. Con exactamente tantas cuentas activas como el límite, no pasa
  nada. Las invitaciones y las cuentas a la espera de su verificación ocupan plazas pero nunca inician este estado.
- **Qué ve todo el mundo** hasta que se hace la elección: un mensaje de que un administrador tiene que elegir quién
  conserva el acceso. Nadie excepto un administrador entra, y los administradores no ven nada más que esta
  elección.
- **Un límite que LibreFolio no puede leer** (`LIBREFOLIO_MAX_USERS=abc`, `0`) nunca inicia este estado: el servidor
  no arranca hasta que corrijas el valor, así que una errata no puede dejar a todo el mundo fuera.

**Dónde**: en la aplicación, como administrador.

1. Inicia sesión. Antes de cualquier otra página, aparece la lista de las cuentas activas: tú estás marcado y no se te puede
   desmarcar; cada fila indica cuántos brókeres posee la cuenta **en solitario** (esos brókeres se quedan, pero nadie más
   puede acceder a ellos hasta que se reactive la cuenta); un contador muestra cuántas cuentas están elegidas frente
   a cuántas permite el límite.
2. Antes que nada, haz la copia de seguridad completa: la misma página la ofrece, para que los datos se puedan sacar antes de que se
   desactive a nadie.
3. Elige quién conserva el acceso y después pulsa **Desactiva a los demás y continúa**. La página indica cuántas
   invitaciones cancelará antes de que confirmes.

   Resultado: las cuentas no elegidas se **desactivan**, no se eliminan: se cierra su sesión, no pueden iniciar sesión y
   conservan todos sus datos; puedes reactivar una cuando se libere una plaza
   ([Cuando la instancia está llena](#user-limit)). Las invitaciones pendientes se cancelan, de la más reciente a la más antigua, solo en la medida en que
   las cuentas elegidas necesiten sus plazas.

No hace falta ningún paso especial tras una restauración: las cuentas restauradas se cuentan del mismo modo.

### 🚦 Inicios de sesión fallidos {: #login-limit }

Cuando los inicios de sesión siguen fallando, LibreFolio deja de comprobar contraseñas durante un tiempo: nadie puede probar contraseña tras
contraseña hasta que una funcione. El límite está activo a menos que lo desactives.

| Límite | Al superarlo |
| --- | --- |
| 10 inicios de sesión fallidos cada 15 minutos con el mismo nombre de usuario o dirección de correo, tenga o no una cuenta ese dato | Se rechaza todo inicio de sesión con ese nombre de usuario o dirección de correo, incluida la contraseña correcta, hasta que el fallo más antiguo tenga 15 minutos. |
| 50 inicios de sesión fallidos cada 15 minutos desde la misma dirección, sea cual sea el nombre de usuario o la dirección de correo que usen; una dirección IPv6 cuenta por su /64, el bloque que suele tener un abonado. No cuentan los inicios de sesión que llegan a través de un proxy en el que LibreFolio no confía, en una dirección local: consulta *Detrás de un proxy inverso* más abajo | Se rechaza todo inicio de sesión desde esa dirección, para cualquier cuenta, hasta que el fallo más antiguo tenga 15 minutos. |

**Lo que ve el usuario**: la página de inicio de sesión dice *Demasiados intentos de inicio de sesión: espera unos minutos y vuelve a intentarlo.*
La espera es de 15 minutos como máximo. La respuesta es la misma exista o no una cuenta: el límite no
revela qué cuentas existen.

**Qué cuenta como fallo**:

- una contraseña incorrecta, o un nombre de usuario o una dirección de correo que ninguna cuenta tiene;
- **una contraseña actual incorrecta** en **Cambiar contraseña**, o cuando un usuario cambia su propia dirección de correo en la
  pestaña Perfil ([Perfil](../user/settings/profile/index.md)): cuenta como un inicio de sesión fallido con el nombre de usuario de la cuenta,
  desde la misma dirección. Así, 10 contraseñas actuales incorrectas también bloquean el inicio de sesión con ese nombre de usuario,
  y los inicios de sesión fallidos con el nombre de usuario bloquean esas dos comprobaciones: **Cambiar contraseña** y la pestaña Perfil entonces
  dicen *Demasiadas contraseñas incorrectas: espera unos minutos y vuelve a intentarlo.* Eliminar la propia cuenta no pide
  contraseña: no hay nada que limitar ahí;
- **una contraseña incorrecta en Enviar el enlace de nuevo**: en la página de inicio de sesión, una cuenta a la espera de la verificación de su correo
  tiene **Enviar el enlace de nuevo**, que comprueba el nombre de usuario o la dirección de correo y la contraseña como lo hace un
  inicio de sesión ([Verificación por correo](email_flows/verification.md#verification)). Cuenta como un inicio de sesión fallido con lo que
  se escribió, desde la misma dirección; superado el límite, se rechaza antes de comprobar la contraseña, y
  la página indica en cuántos minutos volver a intentarlo. La contraseña correcta borra los fallos de lo que se escribió, como lo hace un
  inicio de sesión correcto. Sus propios límites siguen aplicándose
  ([Límites de los correos de verificación](email_flows/verification_limits.md#verification-limits)).

**Qué no cuenta**:

- la contraseña correcta de una cuenta desactivada, o de una que aún espera la verificación de su correo: ni un
  fallo ni un éxito;
- un inicio de sesión que el límite rechaza: no se cuenta y su contraseña ni siquiera se comprueba, así que volver a intentarlo
  no alarga la espera;
- los enlaces de invitación y de restablecimiento de contraseña: sus tokens son valores aleatorios largos que nadie puede adivinar, y un límite
  por dirección podría rechazarlos a todos los usuarios detrás del mismo router.
  **¿Olvidaste tu contraseña?** no pide contraseña y tiene sus propios límites: consulta
  [Contraseñas olvidadas](email_flows/forgot_password.md#forgot-password).

**Cómo se cuentan**:

- **un inicio de sesión correcto** borra los fallos del nombre de usuario o de la dirección de correo que usó, no los de la
  dirección desde la que llegó;
- **el nombre de usuario y la dirección de correo cuentan por separado**, incluso para una misma cuenta: quien adivina su contraseña
  tiene 10 intentos con el nombre de usuario y 10 con la dirección de correo cada 15 minutos, siempre dentro de los 50 de
  su propia dirección. Las mayúsculas y minúsculas no importan: `Alice` y `alice` comparten un mismo recuento;
- **se guardan en memoria**, por cada proceso del servidor: un reinicio olvida todos los recuentos, lo que también permite a un usuario que
  no puede esperar volver a entrar de inmediato. Con varios procesos del servidor (`./dev.py server --workers N`), cada uno mantiene sus
  propios recuentos, así que los límites son N veces estos; la imagen de Docker ejecuta uno.

**Detrás de un proxy inverso**, la dirección que cuenta es la del visitante, tal como la lee LibreFolio. Indica a LibreFolio
cuál es tu proxy, incluyéndolo en `FORWARDED_ALLOW_IPS` o nombrando la cabecera que establece en
`LIBREFOLIO_CLIENT_IP_HEADER`: dónde y cómo, en [La dirección del visitante](connection_proxy.md#client-address).
Hasta entonces, LibreFolio ve a todos los visitantes con la dirección del proxy, y lo que ocurre depende de dónde esté el
proxy:

| Proxy en el que LibreFolio no confía | Qué ocurre |
| --- | --- |
| En una **dirección local** (una red de Docker, tu propia red o tu VPN), como un contenedor de proxy delante de la imagen de Docker, la configuración habitual | LibreFolio deja los inicios de sesión a través de él fuera del límite por dirección, para que 50 inicios de sesión fallidos de cualquiera no puedan rechazar todos los inicios de sesión. El límite por nombre de usuario o dirección de correo sigue contándolos. El registro tiene una advertencia por proceso del servidor, la primera vez que una petición a través de tal proxy se encuentra con un límite por dirección: `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER` |
| En una **dirección pública**, como una CDN | Todos los visitantes comparten la dirección del proxy y su recuento: 50 inicios de sesión fallidos de cualquiera rechazan todos los inicios de sesión a través del proxy, incluidas las contraseñas correctas, hasta 15 minutos |

**Desactivarlo**, solo para una instancia de pruebas, cuyas pruebas automatizadas inician sesión mal a propósito:
entonces cualquiera puede probar contraseñas sin pausa.

**Dónde**: en el `.env` de LibreFolio.

1. Añade la línea (no importan las mayúsculas y minúsculas):

    ```env
    LIBREFOLIO_LOGIN_LIMIT=off
    ```

2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

    Ya no se cuenta nada y no se rechaza nada. Cada inicio registra una
    [advertencia](configuration_security/startup_checks.md#startup-checks), con `accounts.login_limit` en `check`:
    `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance`.
    La misma comprobación, bajo demanda, está en la pestaña **Seguridad** de **Configuración › Administración**: una advertencia,
    contada en el número de la pestaña, hasta que el límite vuelva a estar activo («Seguridad» en
    [Configuración global](settings/index.md)).

3. Para volver a activar el límite, elimina la variable o ponla en `on`, y después reinicia: se aplica desde el siguiente inicio.
   Cualquier otro valor detiene el servidor al iniciar ([Cuentas y altas de usuario](#accounts)).

### 👑 El administrador inicial {: #initial-admin }

LibreFolio puede crear por sí mismo el administrador de una instancia nueva, en su primer inicio, para la dirección que le
indiques: nadie puede registrarse antes y ocupar su lugar. Está pensado para instalaciones hechas con un script o Docker
Compose. Sin estas variables nada cambia, y la primera cuenta registrada se convierte en el administrador
([Quién puede registrarse](settings/index.md)).

| Variable | Predeterminado | Qué hace |
| --- | --- | --- |
| `LIBREFOLIO_ADMIN_EMAIL` | _no definida_ | La dirección de correo del administrador. Definirla activa el administrador inicial. |
| `LIBREFOLIO_ADMIN_USERNAME` | `admin` | El nombre de usuario del administrador: de 3 a 50 caracteres, sin `@`, como en el registro. |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` | _no definida_ | Opcional: el token del enlace de configuración, para un script que entregue el enlace por sí mismo. De 32 a 200 caracteres, solo letras, dígitos y `-` `.` `_` `~`, ya que viaja en un enlace: la salida de `openssl rand -hex 32`, por ejemplo. `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` lo lee de un archivo en su lugar: consulta [Secretos](configuration_secrets/secrets.md#secrets). No definida: LibreFolio genera el token. |

Un valor vacío cuenta como no definido. Los espacios alrededor del correo y del nombre de usuario no importan; el token se usa
exactamente como está escrito, así que un espacio en él, incluso al final, lo vuelve inutilizable.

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
    2. pone el [ajuste global](settings/index.md) **Registro** en **Por invitación**; `LIBREFOLIO_REGISTRATION`,
       cuando está definida, sigue decidiendo;
    3. emite un **enlace de configuración**, `/setup#token=…`, que funciona una vez, durante 72 horas.

3. Entrega el enlace al administrador. Quién lo entregue depende del token:

    - **Con `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`**, quien lo haya elegido: el enlace es la dirección de la instancia seguida
      de `/setup#token=` y el token. LibreFolio ni lo registra ni lo envía por correo.
    - **Sin él**, LibreFolio genera el token y entrega el enlace por sí mismo:
        - escribe el enlace **una vez** en su registro, como advertencia:
          `Setup link of the initial administrator, single use: open it to choose the password`, con el enlace en
          `link` (con Docker: `docker compose logs librefolio`). El enlace es la dirección completa cuando
          `LIBREFOLIO_PUBLIC_URL` está definida; de lo contrario es la ruta, y `note` te pide que le antepongas la dirección de
          tu servidor;
        - envía el enlace por correo a `LIBREFOLIO_ADMIN_EMAIL` cuando el correo funciona, es decir, con un servidor SMTP configurado
          ([Correo](email.md)) y `LIBREFOLIO_PUBLIC_URL` definida. El correo está en el idioma predeterminado de la instancia
          y se envía una vez que el servidor está en marcha, así que un servidor de correo lento nunca retrasa el inicio. Si no se puede
          enviar, el registro tiene
          `Setup link of the initial administrator not emailed`, con el motivo, y el enlace del registro sigue funcionando.

4. El administrador abre el enlace: la página de configuración de la instancia, donde elige la contraseña e inicia sesión.
   A partir de entonces las variables no crean nada más: cada inicio registra
   `LIBREFOLIO_ADMIN_* ignored: this instance already has accounts`, como en una instancia que ya tiene cuentas
   y ningún administrador en espera.

**Mientras el administrador espera**: nadie puede registrarse como la primera cuenta, y el administrador ocupa una
plaza de `LIBREFOLIO_MAX_USERS`. Un reinicio no emite nada nuevo ni vuelve a escribir el enlace en el registro.

**Cuando ya no funciona ningún enlace**, cada inicio registra una advertencia:

| Advertencia en el registro | Cuándo |
| --- | --- |
| `The initial administrator's setup link has expired: run ./dev.py user setup-link…` | El enlace ha caducado |
| `The initial administrator's setup link was withdrawn (cancelled, or its address changed): run ./dev.py user setup-link…` | El enlace se [canceló](users/waiting.md#cancel-setup) o cambió la dirección del administrador |

Ese comando imprime un nuevo enlace ([Un nuevo enlace de configuración](users/command_line.md#setup-link)). Un nuevo valor de
`LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` también da un nuevo enlace, en el siguiente inicio.

**Valor inutilizable**: **detiene el servidor al iniciar**, en cualquier instancia, incluida una que ya tiene cuentas:

- `LIBREFOLIO_ADMIN_USERNAME` o `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` definidos sin `LIBREFOLIO_ADMIN_EMAIL`;
- un correo que no es una dirección;
- un nombre de usuario de menos de 3 o más de 50 caracteres, o con una `@`: el inicio de sesión lee un nombre con
  `@` como una dirección de correo, y el administrador inicia sesión con la dirección de `LIBREFOLIO_ADMIN_EMAIL` de todos modos;
- un token de menos de 32 o más de 200 caracteres, o con un carácter distinto de letras, dígitos y `-` `.` `_`
  `~`, incluido un espacio;
- un `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` que no puede dar el token
  ([Secretos en archivos](configuration_secrets/secrets.md#secret-files)).

El error está en la salida de consola del servidor (`docker compose logs librefolio` con Docker): nombra la
variable, nunca el token. Corrige el valor y después inicia de nuevo.

---

## 🥇 El orden de los proveedores de precios en la búsqueda {: #provider-order }

Cuando creas un activo, la búsqueda consulta a todos los proveedores de precios a la vez y enumera los resultados proveedor por
proveedor. Cada proveedor declara su nivel, **premium** (una fuente que una instancia avala, como datos con licencia) o
**community** (el predeterminado), y su prioridad dentro del nivel. Los resultados de los proveedores premium
van primero. Ninguno de los proveedores incluidos con LibreFolio es premium, así que sin un proveedor premium la búsqueda mantiene su orden.

**Dónde**: en el `.env` de LibreFolio. Reinicia LibreFolio tras un cambio: el servidor recibe las variables de `.env` cuando
arranca, y las aplica desde la siguiente búsqueda.

| Variable | Predeterminado | Qué hace |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_PREMIUM` | _no definida_ | Los proveedores que hay que contar como premium, por código, separados por comas, como `yfinance,justetf`: exactamente estos, sea lo que sea lo que declaren. No definida: lo que declara cada proveedor. |
| `LIBREFOLIO_ASSET_PROVIDERS_ORDER` | _no definida_ | Los proveedores que hay que listar primero, en este orden, por código, separados por comas; los demás siguen en el orden que declaran. Los proveedores premium siguen yendo antes que los demás. No definida: lo que declara cada proveedor. |

- Los códigos de los proveedores incluidos con LibreFolio son `yfinance`, `justetf`, `borsa_italiana`, `coingecko`, `css_scraper`
  y `scheduled_investment`; un proveedor que añadas tiene el suyo. Las mayúsculas y minúsculas y los espacios alrededor de los códigos no
  importan.
- Un código que ningún proveedor tiene se ignora, y el servidor lo registra una vez.

---

## 🔌 Los proveedores activos {: #enabled-providers }

De forma predeterminada, todos los proveedores de precios, todos los proveedores de tipos de cambio y todos los enriquecedores (una fuente del perfil del activo)
incluidos con LibreFolio, o añadidos a él, están activos.
Una instancia puede conservar solo algunos de ellos: los demás entonces no existen para ella. No se listan, no se buscan, no se
ofrecen cuando asignas un proveedor a un activo o a una ruta de tipos de cambio, y su configuración no se muestra. Un
proveedor que llega con una actualización permanece desactivado hasta que lo incluyas.

**Dónde**: en el `.env` de LibreFolio. Reinicia LibreFolio tras un cambio: el servidor recibe las variables de `.env` cuando
arranca.

| Variable | Predeterminado | Qué hace |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` | _no definida_ | Los proveedores de precios que hay que conservar, por código, separados por comas, como `yfinance,justetf`. No definida: todos. |
| `LIBREFOLIO_FX_PROVIDERS_ENABLED` | _no definida_ | Los proveedores de tipos de cambio que hay que conservar, por código, separados por comas, como `ecb,fed`. No definida: todos. Los tipos introducidos a mano (`MANUAL`) siempre se quedan. |
| `LIBREFOLIO_ENRICHERS_ENABLED` | _no definida_ | Los enriquecedores que hay que conservar, las fuentes del perfil del activo, por código, separados por comas, como `justetf`. No definida: todos. Un activo vinculado a uno excluido conserva su vínculo y su perfil, y deja de leerse desde él. |

- Las mayúsculas y minúsculas y los espacios alrededor de los códigos no importan. Un código que ningún proveedor tiene se ignora, y el servidor lo registra una vez.
  Una lista formada solo por tales códigos no deja ningún proveedor activo (salvo `MANUAL`): revisa el registro tras un cambio.
- No se elimina nada. Un activo ya asignado a un proveedor que excluyes conserva su asignación y sus precios
  guardados, y no obtiene nuevos. Nunca se piden tipos de cambio a un proveedor excluido: un par toma sus tipos de
  su siguiente ruta, y se guardan bajo el nombre del proveedor que los dio.
- La configuración compartida por varios proveedores o enriquecedores (como una clave de API) desaparece con el último que la lee.

---

## 🔎 Opcional: búsqueda web de nuevos activos {: #optional-web-search-for-new-assets }

Cuando creas un activo, también desde el asistente de importación de brókeres, y la búsqueda propia de un proveedor no encuentra nada,
LibreFolio puede encontrar la página del activo con una búsqueda web mediante la
biblioteca [`ddgs`](https://pypi.org/project/ddgs/). Está activa de forma predeterminada y nunca se usa para las
actualizaciones de precios.

**Dónde**: en el `.env` de LibreFolio: descomenta una línea de `.env.example` para cambiar una. Todas opcionales. Después reinicia
LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

| Variable | Predeterminado | Qué hace |
| --- | --- | --- |
| `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` | `1` | `0` desactiva la búsqueda web; la búsqueda propia de los proveedores sigue funcionando. |
| `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` | `ddgs` | `ddgs` no necesita configuración. `apikey` está reservado para un servicio de búsqueda de pago y aún no devuelve resultados. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` | `wt-wt` | Región de búsqueda. `wt-wt` (mundial) evita que los sitios nacionales como Borsa Italiana queden relegados. Ejemplos: `it-it`, `us-en`. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` | `auto` | Motores que consulta `ddgs`: `auto` los rota para la mayor cobertura; una lista como `google,bing,duckduckgo` da resultados más estables. |
| `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` | `6` | Límite de tiempo de una búsqueda, en segundos: como mínimo `1`. Cualquier otro valor significa el predeterminado. |
| `LIBREFOLIO_WEB_LINK_FINDER_MAX` | `5` | Máximo de enlaces devueltos por una búsqueda: un número entero, como mínimo `1`. Cualquier otro valor significa el predeterminado. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | _vacío_ | Clave para el motor `apikey`. `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` la lee de un archivo en su lugar: consulta [Secretos](configuration_secrets/secrets.md#secrets). |

??? tip "🔁 Los resultados cambian entre intentos — cuando un activo conocido a veces no se encuentra"

    Con `auto`, cada búsqueda puede llegar a motores distintos, así que la misma consulta puede ir mejor o peor
    de un intento a otro. Vuelve a intentarlo una vez, o define
    `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND=google,bing,duckduckgo`.

---

## 🔗 Relacionado

- 📄 **[Configuración](configuration/index.md)** — Crear el archivo `.env`, opciones principales, parámetros definidos por las herramientas, …
- 📄 **[Configuración: secretos y configuración de plugins](configuration_secrets/index.md)** — Secretos, configuración de plugins
- 📄 **[Configuración: comprobaciones y protecciones](configuration_security/index.md)** — Comprobaciones de inicio, protecciones del navegador, detener el servidor
