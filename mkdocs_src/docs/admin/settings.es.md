# ⚙️ Configuración global

La configuración global se aplica a toda la instancia y a cada usuario. Se guarda en la base de datos.
Solo los administradores tienen la pestaña para verla y cambiarla. No es secreta: la aplicación la lee para cada usuario con sesión iniciada (el límite de carga, los valores predeterminados de las [Preferencias](../user/settings/preferences.md)…) y cualquier usuario con sesión iniciada puede leerla a través de la API.

Algunos tienen una variable en el archivo `.env` que los fija o que prevalece: la columna **Dónde** de cada tabla lo indica.

---

## 🗂️ Configuración › Administración {: #administration }

**Dónde:** **Configuración** (icono de engranaje en la barra lateral) › **Administración**, en el extremo derecho de la barra de pestañas en una pantalla ancha. Solo los administradores tienen el grupo.
Haz clic en **Administración**: se abren **Configuración global** y una segunda fila de pestañas debajo de la primera.

| Pestaña | Para qué sirve |
|---|---|
| ⚙️ **Configuración global** | La configuración de esta página |
| 👥 **Usuarios** | Las cuentas, las invitaciones y los enlaces de restablecimiento de contraseña: [Usuarios e invitaciones](users/index.md) |
| 💾 **Copia de seguridad** | Toda la instancia en un único archivo y su restauración: [Copia de seguridad, restauración y traslado](backup_restore/index.md); para crear una desde la aplicación, empieza por el [inicio rápido](backup_restore/index.md#quick-start) |
| ✉️ **Correo electrónico** | Si LibreFolio puede enviar correos electrónicos y un correo de prueba: [Correo electrónico](email.md) |
| 🛡️ **Seguridad** | Cómo está configurada la instancia y qué requiere tu atención: [Seguridad](#security-tab), más abajo |

- 👤 Un usuario que no es administrador no tiene ni el grupo ni sus pestañas: su **Configuración** termina con **Acerca de**, y un enlace a una pestaña del grupo abre su **Perfil**.
- 🔁 Haz clic en **Administración** mientras una de sus pestañas está abierta: esa pestaña permanece abierta.
- 🔗 Cada pestaña tiene su propia dirección, para un marcador o un enlace: `/settings/admin/global`, `/settings/admin/users`, `/settings/admin/backup`, `/settings/admin/email`, `/settings/admin/security`; `/settings/admin` abre la primera pestaña del grupo. La dirección sigue a la pestaña abierta, y **Atrás** vuelve a la anterior.
- 🔢 Un número en **Seguridad**, repetido en **Administración**, cuenta los errores y advertencias de las [comprobaciones de seguridad](#security-tab).
- 📱 En un teléfono, las pestañas muestran solo sus iconos; el título de la página nombra la pestaña abierta.

---

## ✏️ Cambiar una configuración

### 🔓 1. Desbloquear la pestaña

**Dónde:** **Configuración › Administración › Configuración global**. El panel agrupa la configuración por categoría.
Haz clic en el **icono de candado** (🔒) de la cabecera.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Configuración global" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 💾 2. Editar y guardar

- No se escribe nada hasta que hagas clic en **Guardar** junto a una configuración o en **Guardar todo** en la cabecera. **Deshacer** y **Deshacer todo** recuperan los valores guardados.
- **Restablecer al valor predeterminado** y **Restablecer todo a los valores predeterminados** rellenan los valores predeterminados, listos para guardar.
- Los valores guardados se aplican de inmediato, sin reiniciar.

??? note "🔒 Bloquear con cambios sin guardar — cuándo un diálogo pregunta antes"

    Haz clic en el candado con cambios sin guardar: pregunta si quieres descartarlos. **Cancelar** conserva tus ediciones; **Descartar** recupera los valores guardados y bloquea la pestaña.

??? tip "💻 Configuraciones faltantes — recréalas desde la línea de comandos"

    Cada inicio del servidor recrea las configuraciones faltantes con su valor predeterminado. Para hacerlo sin reiniciar, **en la terminal del servidor**, con la [herramienta de línea de comandos](cli_tools.md):

    ```bash
    pipenv run ./dev.py user init-settings
    ```

    Los valores que cambiaste se conservan.

---

## 📋 Qué hace cada configuración

**Dónde:** la categoría indicada de la pestaña **Configuración global**.

| Dónde | Configuración | Valor predeterminado | Qué hace: cuándo cambiarla |
|---|---|---|---|
| ⏳ Sesión | **Duración de la sesión** | 24 horas | Cuánto tiempo permanecen los usuarios con la sesión iniciada. Redúcela en dispositivos compartidos. Un nuevo valor se aplica desde el siguiente inicio de sesión de cada usuario. |
| 🛡️ Seguridad | **Registro** | Por invitación | Quién puede crear una cuenta: **Abierto**, **Por invitación** o **Cerrado**. **Abierto** permite entrar a cualquiera que llegue a la página de inicio de sesión: evítalo si se puede acceder a la instancia desde internet. Modos, advertencia y `LIBREFOLIO_REGISTRATION`: [Quién puede registrarse](#registration). |
| 🛡️ Seguridad | **Requerir verificación por correo electrónico** | Desactivado | Las cuentas nuevas deben abrir un enlace enviado a su dirección antes de poder iniciar sesión; la primera cuenta nunca espera y las cuentas existentes no se ven afectadas. Solo se activa mientras el correo electrónico funciona y se puede usar `LIBREFOLIO_PUBLIC_URL`: hasta entonces, el interruptor está deshabilitado. Consulta *Verificación por correo electrónico* en [Correo electrónico](email.md). |
| 🔄 Tarea de actualización | **Planificador habilitado** | Activado | Activa o desactiva las actualizaciones automáticas de precios y tipos de cambio, y la lectura semanal del perfil de los activos: [Planificador de datos de mercado](#market-data-scheduler). |
| 🧠 Memoria | **Tamaño máximo de archivo para cargar** | 10 MB | El archivo más grande que los usuarios pueden cargar, incluidos los informes del bróker. Auméntalo si se rechaza una exportación grande. |
| 🧠 Memoria | **Espacio total de LibreFolio (MB)** | `0`, sin límite | El máximo de megabytes que puede ocupar la instancia: es la referencia con la que se dibuja la barra de espacio de **Archivos**. `0` significa sin límite: entonces la barra muestra el disco. El mismo campo está debajo de esa barra, en **Avanzado**. `LIBREFOLIO_STORAGE_LIMIT_MB`, cuando está definida, tiene prioridad y lo bloquea: el campo es de solo lectura e indica que lo establece quien aloja la instancia ([Variables de entorno](configuration/index.md)). **Abrir la configuración**, ante un rechazo por el límite, abre esta pestaña con la fila resaltada; la pestaña permanece bloqueada. Consulta [La barra de espacio](backup_restore/space.md#space-used). |
| 🌍 Valores predeterminados | **Moneda predeterminada** | `EUR` | La moneda con la que los usuarios nuevos registran sus datos. Antes del primer guardado, decide `LIBREFOLIO_DEFAULT_CURRENCY` (más abajo). |
| 🌍 Valores predeterminados | **Idioma predeterminado** | `en` | 🇬🇧 `en`, 🇮🇹 `it`, 🇫🇷 `fr` o 🇪🇸 `es`. También es el idioma de los correos electrónicos enviados a personas que aún no tienen cuenta. Antes del primer guardado, decide `LIBREFOLIO_DEFAULT_LANGUAGE` (más abajo). |
| 🌍 Valores predeterminados | **Tema predeterminado** | `auto` | ☀️ `light`, 🌙 `dark` o 🖥️ `auto`, que sigue al dispositivo. Se aplica a cada usuario que no haya elegido un tema propio, no solo a los usuarios nuevos; un cambio les llega en su siguiente inicio de sesión. |
| 🌍 Valores predeterminados | **Forma de línea predeterminada de los gráficos** | `segments` | `segments`, `steps` o `spline` (curva suave). Se aplica a cada usuario que no haya elegido una forma de línea propia; un cambio les llega en su siguiente carga de página. |

**En el archivo `.env`**, dos variables deciden, si están definidas, solo hasta que guardes la configuración por primera vez: desde el primer guardado, prevalece tu valor, incluso cuando vuelve a ser el predeterminado (`EUR`, `en`). Consulta [Variables de entorno](configuration_accounts.md#accounts).

```env
LIBREFOLIO_DEFAULT_CURRENCY=EUR
LIBREFOLIO_DEFAULT_LANGUAGE=en
```

Los usuarios nuevos parten de los tres valores predeterminados: la [Configuración de bienvenida](../user/getting-started.md#welcome-setup) muestra el idioma y la moneda ya rellenados. Cambiar un valor predeterminado más adelante no afecta a las [Preferencias](../user/settings/preferences.md) de los usuarios existentes.

---

## 🚪 Quién puede registrarse {: #registration }

**Dónde:** **Configuración global › Seguridad › Registro**, o la pestaña [Usuarios](users/places.md#registration), junto a **Invitar**: allí el modo se guarda de inmediato, y solo se pregunta antes para **Abierto**.

| Modo | Quién puede crear una cuenta |
|---|---|
| 🌐 **Abierto** | Cualquiera que llegue a la página de inicio de sesión, con **Regístrate aquí**. |
| ✉️ **Por invitación** (predeterminado) | Solo las personas con un enlace de invitación. Crea un enlace por persona desde la pestaña [Usuarios](users/invitations.md#invitations) o desde la [línea de comandos](users/command_line.md#invite), y envíalo. La página de inicio de sesión no muestra **Regístrate aquí**. |
| 🔒 **Cerrado** | Nadie, ni siquiera con un enlace de invitación. La página de inicio de sesión no muestra **Regístrate aquí**. |

- 👑 La primera cuenta de una instancia nueva siempre se puede crear, sea cual sea el modo: consulta la advertencia de más abajo.
- 🆕 Una instancia nueva empieza en **Por invitación**.
- ✉️ Un enlace de invitación funciona una vez, durante 7 días, y puede hacer que la nueva cuenta sea administradora. Con **Abierto**, nadie necesita uno, pero un enlace sigue otorgando su rol.
- 💻 Sea cual sea el modo, la [línea de comandos](cli_tools.md) puede crear cuentas con `user create`.
- 📏 Con un límite de usuarios, nadie puede registrarse sin una invitación una vez que la instancia está llena: [Cuando la instancia está llena](configuration_accounts.md#user-limit).
- 🔒 **En el archivo `.env`**, `LIBREFOLIO_REGISTRATION` fija el modo: el campo lo muestra en ambos lugares, no se puede cambiar y dice *Establecido en el servidor por LIBREFOLIO_REGISTRATION: cámbialo allí*. **Restablecer todo a los valores predeterminados** no lo toca. Consulta [Cuentas y registros](configuration_accounts.md#accounts).

??? info "Datos de una versión anterior"

    Una instancia actualizada desde una versión anterior conserva el modo que tenía, y su interruptor **Habilitar registro** pasa a **Abierto** si estaba activado, y a **Cerrado** si estaba desactivado. Una instancia en **Abierto** permanece así hasta que lo cambies (**Restablecer al valor predeterminado** propone **Por invitación**): cuando todos tengan una cuenta, elige **Por invitación** o **Cerrado**.

!!! warning "🆕 Una instancia nueva: crea tu cuenta primero"

    Hasta que exista la primera cuenta, cualquiera que llegue a la página de inicio de sesión puede crearla con **Regístrate aquí**, sea cual sea el modo, incluido `LIBREFOLIO_REGISTRATION`, y esa cuenta pasa a ser la administradora. Regístrate en cuanto el servidor esté en marcha, antes de hacerlo accesible desde internet. A partir de la segunda cuenta, se aplica el modo: con **Por invitación**, el valor predeterminado, la página de inicio de sesión ya no muestra **Regístrate aquí**.

    O crea el primer administrador **en la terminal del servidor**, sin navegador ([línea de comandos](cli_tools.md)):

    ```bash
    pipenv run ./dev.py user create <username> <email> <password>
    ```

    Con Docker: `docker compose exec librefolio python dev.py user create <username> <email> <password>`.

    O define `LIBREFOLIO_ADMIN_EMAIL` **en el archivo `.env`** antes del primer inicio: LibreFolio crea el administrador por sí mismo, con un enlace de configuración para ti, y nadie puede registrarse en su lugar ([El administrador inicial](configuration_accounts.md#initial-admin)).

### 📢 La advertencia de registro abierto {: #open-registration-warning }

Mientras **Registro** está en **Abierto**, un administrador que abra LibreFolio en una dirección fuera de la red local lee, encima de las páginas de la aplicación:

*El registro está abierto y se puede acceder a esta instancia desde fuera de tu red local: cualquiera que la encuentre puede crear una cuenta.*

Su enlace, **Cambiar quién puede registrarse**, abre **Configuración › Administración › Configuración global**. Cuando `LIBREFOLIO_REGISTRATION` fija el modo, la advertencia nombra esa variable en su lugar y no tiene enlace: solo la configuración del servidor (archivo `.env`) puede cambiarlo ([Cuentas y registros](configuration_accounts.md#accounts)).

- 👑 Solo los administradores la ven.
- 🌐 Tu navegador decide, a partir del nombre o la dirección IP de la barra de direcciones (el puerto no importa). No se envía nada al servidor ni se comprueba si realmente se puede acceder a la instancia desde internet. Estas cuentan como locales, sin advertencia:
    - `localhost` y todos los nombres que terminan en `.localhost`;
    - un nombre sin punto, como `nas`, y todos los nombres que terminan en `.local`, `.lan`, `.home.arpa` o `.internal`;
    - las direcciones IPv4 de `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` y `100.64.0.0/10` (NAT de nivel de operador, el rango en el que Tailscale numera sus dispositivos);
    - la dirección IPv6 `::1` y las de `fc00::/7` y `fe80::/10`; una dirección IPv4 escrita como IPv6, como `::ffff:192.168.1.10`, cuenta como la dirección IPv4 que contiene.

    Las mayúsculas y un punto final no cambian nada. Cualquier otra dirección cuenta como externa, incluidos los nombres de Tailscale que terminan en `.ts.net`: Tailscale Funnel puede publicarlos en internet.
- ✖️ El botón de cerrar la oculta hasta que la página se vuelva a cargar.
- 🔄 Desaparece en cuanto el modo deja de ser **Abierto**: guardar **Registro** la actualiza de inmediato.
- 🛡️ La pestaña [Seguridad](#security-tab) enumera la misma advertencia entre sus hallazgos mientras se mantenga, incluso después de que la hayas cerrado.

Cómo lo decide, para desarrolladores: [La advertencia de registro abierto](../developer/architecture/security/endpoints.md#open-registration-warning).

---

## 🕐 Planificador de datos de mercado {: #market-data-scheduler }

El planificador actualiza precios, tipos de cambio y perfiles de activos por sí solo, incluso cuando nadie tiene la sesión iniciada:

- 💰 **Actualización del precio actual** — cada pocos minutos, el último precio de cada activo que esté activo y tenga un proveedor de precios.
- 📊 **Sincronización del historial** — en los días y a las horas que elijas, los precios diarios de esos activos y los tipos de cada par FX con proveedor, durante al menos el **Horizonte de retrospectiva**, para rellenar los huecos. Si el último precio o tipo guardado es más antiguo, retrocede hasta ese día, como máximo un año; un activo sin ningún precio guardado recibe solo el horizonte: el planificador nunca descarga un historial completo. Los pares FX que solo tienen tipos manuales se omiten.
- 🪪 **Lectura del perfil de los activos** — una vez a la semana, de forma predeterminada los sábados a las `03:00`, el [perfil](../user/assets/detail/profile/index.md) de cada activo que esté activo con al menos un enriquecedor: descripción, países, sectores, costes, cupones… Los perfiles cambian pocas veces: una vez a la semana es suficiente. A una fuente que rechaza por demasiadas solicitudes se le pregunta una vez más, después de su pausa.

Si el servidor está apagado o suspendido a la hora de la sincronización, la sincronización omitida se ejecuta en cuanto el servidor vuelve, sin esperar a la siguiente hora. Un servidor apagado durante semanas rellena todo su hueco. Una lectura de perfil omitida en los últimos siete días también se ejecuta en cuanto el servidor vuelve.

### ⚙️ Configurar la planificación

**Dónde:** **Configuración global › Tarea de actualización › Configuración de la planificación › Configurar…**, con la pestaña desbloqueada. El diálogo tiene su propio botón **Guardar**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-config" alt="Modal de configuración del planificador" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Campo | Valor predeterminado | Qué establece |
|---|---|---|
| **Zona horaria** | `UTC` | La zona horaria de las horas y los días siguientes; junto a ella, el reloj UTC del servidor. Antes del primer guardado de la planificación, decide `LIBREFOLIO_DEFAULT_TIMEZONE` **en el archivo `.env`**, si está definida; desde el primer guardado, prevalece tu valor, incluso cuando vuelve a ser `UTC` ([Variables de entorno](configuration_accounts.md#accounts)). |
| **Actualizar cada** | 10 minutos | Con qué frecuencia se actualizan los precios actuales, de 1 a 1440 minutos. |
| **Horas de sincronización** | `06:00`, `23:00` | Cuándo se ejecuta la sincronización del historial; **Añadir hora** añade un horario. |
| **Días de sincronización** | Lun a sáb | Los días de la sincronización del historial. |
| **Horizonte de retrospectiva** | 14 días | Cuántos días pasados comprueba cada sincronización como mínimo, de 1 a 365. Retrocede más, hasta un año, cuando el último precio o tipo guardado es más antiguo. |
| **Horas de lectura** | `03:00` | En **Lectura del perfil de los activos**: cuándo se ejecuta la lectura semanal del perfil; **Añadir hora** añade un horario. |
| **Días de lectura** | Sáb | En **Lectura del perfil de los activos**: los días de la lectura del perfil. |

Mantén al menos una hora y un día, para la sincronización del historial y para la lectura del perfil. Una sincronización después del cierre de los mercados (por ejemplo, `22:00`) obtiene los datos más completos.

??? warning "🌍 Cambiar la zona horaria — las tareas se desplazan en el tiempo"

    Las horas y los días conservan sus valores, pero cuentan en la nueva zona horaria: las tareas se ejecutan en otro momento. También siguen el horario de verano de la zona horaria: `06:00` en `Europe/Rome` se ejecuta a las 05:00 UTC en invierno y a las 04:00 UTC en verano.

### 📜 Leer el log del planificador

**Dónde:** **Configuración global › Tarea de actualización › Estado del planificador**. Solo los administradores leen el estado y el log.

La fila muestra la última actualización del precio actual, con un punto para su resultado. Mientras hay un reintento pendiente, una línea adicional indica su hora: **Falló: siguiente intento a las …** después de una actualización que no pudo terminar; de lo contrario, **Elementos pausados reintentados a las …** para los precios aplazados porque su proveedor estaba en pausa.
Haz clic en la fila (o en **Detalles…**): se abre el **Log de ejecución del planificador**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-log" alt="Modal del log del planificador" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Cada entrada es una ejecución: tarea (la lectura semanal es **Lectura del perfil**), hora, duración y cuántos elementos se completaron correctamente. 🟢 **OK**: todos, o nada que hacer; 🟡 **Parcial**: algunos fallaron o se aplazaron porque su proveedor se pausó tras demasiadas solicitudes; 🔴 **Error**: ninguno se completó correctamente y ninguno se aplazó.
- Haz clic en una entrada: cada activo o par FX, su proveedor y los precios modificados (**Delta**). Pasa el cursor sobre un error para leerlo completo; haz doble clic (mantén pulsado en un teléfono) para copiarlo.
- Un elemento aplazado muestra un icono de pausa y **Aplazado: proveedor en pausa**: pasa el cursor sobre la etiqueta para leer el mensaje del proveedor. La entrada cuenta los elementos aplazados con ⏸, junto a ✓ y ✗ (por ejemplo, `3/5 ✓ · 1 ⏸ · 1 ✗`), y **Reintentar a las** en la cabecera indica la hora del reintento.
- Filtra por tarea, estado o período, desde la última hora hasta los últimos 30 días. Solo se conservan las ejecuciones más recientes.

---

## ⏸️ Pausas de los proveedores {: #provider-pauses }

Cuando un proveedor de precios o tipos de cambio (Yahoo Finance, el Banco Central Europeo…) responde «demasiadas solicitudes» (HTTP 429), LibreFolio lo pausa: hasta que termina la pausa, ninguna solicitud llega a él, ni desde el [planificador de datos de mercado](settings.md#market-data-scheduler) ni desde un usuario. Una pausa se aplica a todos los usuarios y a todas las tareas del servidor.

Las pausas están activadas de forma predeterminada. `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=0` las desactiva.

**Dónde:** **en el archivo `.env`** (o en el entorno del contenedor). Estos son los valores predeterminados:

```env
LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=60
LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS=3600
```

| Variable | Valor predeterminado | Qué hace |
| --- | --- | --- |
| `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` | `60` | La primera pausa, en segundos, que se duplica con cada rechazo consecutivo: un número entero de `0` a `86400` (un día). `0` desactiva las pausas. |
| `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` | `3600` | La pausa más larga que alcanza la duplicación, en segundos: un número entero de `1` a `86400`, no inferior a la primera pausa mientras las pausas están activadas. El `Retry-After` de un proveedor aún puede pedir más, hasta un día. |

Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

- Un valor que LibreFolio no puede usar no detiene el servidor: el log contiene un error ([En el log](#provider-pauses-log)) y se aplican ambos valores predeterminados, 60 y 3600: las pausas siguen activadas.
- Con las pausas desactivadas, cada solicitud vuelve a ir al proveedor; el planificador sigue contando una solicitud rechazada como aplazada ([más abajo](#provider-pauses-effects)).

### ⏱️ Cuánto dura una pausa {: #provider-pauses-length }

- **El primer rechazo** pausa el proveedor durante `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS`, 60 segundos de forma predeterminada.
- **Cada rechazo consecutivo** duplica la pausa, hasta `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS`. Con los valores predeterminados: 2 minutos, luego 4, 8, 16 y 32, y después una hora en cada rechazo adicional. Las solicitudes rechazadas a la vez cuentan como un solo rechazo.
- **Un `Retry-After`**, cuando el proveedor lo envía, es la pausa mínima que aplica LibreFolio: se respeta incluso más allá de la pausa más larga, hasta un día.
- **Un extra aleatorio** de hasta un 10 % se añade a cada pausa, nunca más allá de un día.
- **Cuando termina una pausa**, se deja pasar una solicitud para probar el proveedor; las demás siguen contando como en pausa hasta que haya un resultado, como máximo un minuto. Una respuesta termina la serie: el siguiente rechazo empieza de nuevo desde la primera pausa. Lo mismo ocurre con un rechazo que llega, desde el final de la pausa anterior, después de un intervalo mayor que la pausa más larga.
- **Una pausa se aplica a todo el proveedor**, excepto con el CSS Scraper: un sitio que rechaza pausa solo las páginas de ese sitio; los demás sitios se siguen leyendo.

### 👀 Quién espera y qué ves {: #provider-pauses-effects }

| Dónde | Durante una pausa |
| --- | --- |
| 🕐 [Planificador de datos de mercado](settings.md#market-data-scheduler) | Los activos y pares FX de un proveedor en pausa se **aplazan**: ni se actualizan ni fallan, y su tarea es **Parcial**. La tarea se ejecuta de nuevo cuando termina la primera de esas pausas, o a su hora habitual si esta llega antes. Cómo lo muestran **Estado del planificador** y el **Log de ejecución del planificador**: «Leer el log del planificador», más arriba. |
| 💰 Precios en vivo, en la lista de activos y en la página de un activo | Se mantiene el último precio guardado, sin ningún mensaje nuevo. Cuando todos los activos sobre los que pregunta la página tienen su proveedor en pausa, la página vuelve a preguntar por sí misma únicamente cuando termina la primera de esas pausas; mientras un proveedor siga respondiendo, la actualización continúa y LibreFolio no llama a los que están en pausa. Después de una actualización que falla, la siguiente espera el doble, y así hasta diez minutos, hasta que una vuelva a funcionar. |
| 🔌 **Probar configuración**, en el diálogo del activo | ⚠️ *En pausa por demasiadas solicitudes hasta …*, con la hora en que termina la pausa; la prueba se supera igualmente. Consulta [Conectar un proveedor de precios](../user/assets/create-edit/index.md). |
| 🔎 Búsqueda de activos | Un proveedor en pausa no devuelve resultados hasta que termina su pausa; los demás responden como de costumbre. |
| 💱 Tipos de cambio | Un proveedor en pausa cuenta como una ruta que ha fallado: un par FX con otra ruta obtiene su tipo allí, como cuando un banco central no responde ([Configuración del proveedor](../user/fx/detail/provider.md)). De lo contrario, el planificador aplaza el par, igual que hace con un activo. |

### 💤 En memoria {: #provider-pauses-memory }

- **Cada proceso del servidor mantiene sus propias pausas en memoria.** Un reinicio las olvida, incluido un despliegue. Con varios procesos del servidor (`--workers N`), cada uno aprende una pausa a partir de un rechazo propio; la imagen de Docker ejecuta uno.

### 📋 En el log {: #provider-pauses-log }

| Nivel | El log dice | Cuándo |
| --- | --- | --- |
| ⚠️ `warning` | `Provider refused for too many requests: paused`, con `domain` (`asset` o `fx`), `provider`, `scope` (el sitio, con el CSS Scraper), `wait_s`, los segundos de pausa por delante, y `retry_after`, la espera que pidió el proveedor, si la hay | Un proveedor rechazó una solicitud |
| ℹ️ `info` | `Provider answering again after a pause`, con `refusals`, los rechazos consecutivos anteriores | La primera respuesta después de una pausa |
| ❌ `error` | `Provider pause settings cannot be used: the defaults apply`, con `variable`, `code` (`PROVIDER_COOLDOWN_BASE_INVALID` o `PROVIDER_COOLDOWN_MAX_INVALID`) y `reason` | Una de las dos variables tiene un valor que no se puede usar: una vez por proceso del servidor, la primera vez que LibreFolio está a punto de llamar a un proveedor |

En el nivel `DEBUG`, `Provider call skipped: paused after too many requests`, con `wait_s`, marca cada solicitud que una pausa impidió enviar. Las líneas del planificador, `Scheduler: current-price refresh` y `Scheduler: history sync`, indican los elementos aplazados en `deferred`, con `retry_at`.

---

## 🗄️ Cachés del servidor {: #server-caches }

LibreFolio mantiene en memoria las respuestas recientes de los proveedores y los resultados calculados.

**Dónde:** **Configuración global › Memoria › Estado de la caché**, al final de la categoría. El panel enumera cada caché con **Tamaño / Máx.** y **TTL** (cuánto se conserva una entrada). Haz clic en la cabecera de una columna para ordenar; **Actualizar** actualiza las cifras.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="cache-panel" alt="Panel de cachés del servidor en Configuración global (categoría Memoria)">
</div>

El panel muestra sus cifras incluso con la pestaña bloqueada. Con la pestaña desbloqueada, **Vaciar** vacía una caché y **Vaciar todo** todas ellas, para forzar datos nuevos sin reiniciar. Un reinicio también vacía todas las cachés.

!!! warning "Vaciar una caché ralentiza la siguiente obtención"

    Ambas acciones piden confirmación primero. Después de vaciar, la siguiente solicitud de esos datos vuelve a los proveedores: espera una ralentización similar a la de un reinicio del servidor hasta que las cachés se vuelvan a llenar.

??? note "🧵 Varios workers — cuando el servidor se ejecuta con `--workers`"

    Cada proceso worker tiene sus propias cachés. El panel muestra y vacía las del worker que respondió; reinicia el servidor para vaciarlas todas.

---

## 🛡️ Seguridad {: #security-tab }

**Dónde:** **Configuración › Administración › Seguridad**. Solo los administradores tienen la pestaña. Comprueba cómo está configurada la instancia y enumera primero lo que requiere tu atención.
No es la categoría 🛡️ **Seguridad** de Configuración global, que contiene **Registro** y **Requerir verificación por correo electrónico**.

### 🚦 Qué enumera {: #security-findings }

Cada hallazgo indica qué va mal, con un icono y un color: ❌ un **error**, ⚠️ una **advertencia** o ℹ️ una **información**. Primero los errores, luego las advertencias y después la información; a igual gravedad, el orden de esta tabla.

| Comprobación | Cuándo genera un hallazgo | Su enlace |
|---|---|---|
| Clave de firma de sesión | ℹ️ La clave es aleatoria: cada reinicio cierra la sesión a todos; define `JWT_SECRET` para mantener la sesión iniciada. ⚠️ La clave tiene menos de 32 caracteres. ❌ No se puede leer su `JWT_SECRET_FILE` | — |
| Secretos definidos dos veces | ⚠️ Un secreto está definido tanto directamente como mediante su variable `_FILE`: prevalece el valor directo | — |
| Clave de la instancia | ❌ No se puede usar. ⚠️ Su carpeta o su archivo está abierto a otros usuarios | — |
| Cookie de sesión | ⚠️ `SESSION_COOKIE_SECURE=never`: la cookie también viaja por HTTP sin cifrar | — |
| Dirección del visitante | ⚠️ Desde el inicio, las solicitudes llegaron a través de un proxy inverso en el que LibreFolio no confía: los límites por dirección del visitante no se aplican a esas solicitudes. ℹ️ Desde el inicio, se ignoraron las cabeceras de reenvío procedentes de una dirección pública. Qué hacer: [La dirección del visitante](connection_proxy.md#client-address) | — |
| Nivel de log | ℹ️ `DEBUG` o `TRACE` | — |
| Modo de prueba | ❌ `LIBREFOLIO_TEST_MODE` está activado fuera de las ejecuciones de prueba de LibreFolio: se sirven proveedores de datos que existen solo para las pruebas y los datos se guardan en la carpeta de datos de prueba | — |
| Límite de carga de una restauración | ❌ `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` no se puede usar (un número entero de megabytes, `0` para sin límite): las cargas de restauración se rechazan hasta que se corrija. Se considera superada con un límite, como *Una restauración acepta archivos de hasta 500 MB.*, o sin ninguno | — |
| Tamaño descomprimido de una restauración | ❌ `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` no se puede usar (un número entero de megabytes, `0` para sin límite): las comprobaciones de restauración se rechazan hasta que se corrija. Se considera superada con un límite, como *Una comprobación de restauración acepta archivos que se descomprimen hasta 4000 MB.*, o sin ninguno | — |
| Inicios de sesión fallidos | ⚠️ El límite está desactivado: `LIBREFOLIO_LOGIN_LIMIT=off` | — |
| Servidor de correo electrónico | ❌ Un valor de `LIBREFOLIO_SMTP_*` no se puede usar: el correo electrónico permanece desactivado hasta que se corrija | **Abrir la pestaña Correo electrónico** |
| Cifrado del correo electrónico | ⚠️ Los correos electrónicos, sus enlaces y la contraseña SMTP viajan sin cifrar a un servidor fuera de tu red local | **Abrir la pestaña Correo electrónico** |
| Enlaces en los correos electrónicos | ℹ️ El correo electrónico funciona, pero `LIBREFOLIO_PUBLIC_URL` no está definida. ⚠️ `LIBREFOLIO_PUBLIC_URL` no se puede usar al inicio de un enlace | **Abrir la pestaña Correo electrónico** |
| Secretos de los plugins | ❌ Los secretos de plugins de toda la instancia no se pueden leer con la clave de la instancia | **Abrir la configuración de plugins**, en **Configuración › Plugins** |
| Comprobación de la clave | ❌ La clave de la instancia no es aquella con la que se escribieron los datos de esta instancia: vuelve a poner la clave correcta, o acepta la nueva a propósito ([La comprobación de la clave](configuration_secrets/instance_key.md#instance-key-check)) | **Abrir la configuración de plugins**, en **Configuración › Plugins** |
| Registro abierto, comprobado por tu navegador | ⚠️ **Registro** está en **Abierto** y llegaste a LibreFolio en una dirección fuera de tu red local, como en [la advertencia sobre las páginas](#open-registration-warning) | **Cambiar quién puede registrarse**, en **Configuración global**. Ninguno cuando `LIBREFOLIO_REGISTRATION` establece el modo: en su lugar, el hallazgo nombra esa variable |
| Un script bloqueado, comprobado por tu navegador | ⚠️ Un script que LibreFolio no envió, añadido por un proxy, una CDN o una extensión del navegador, fue bloqueado en esta pestaña del navegador: el hallazgo nombra sus fuentes. Desaparece cuando cierras la pestaña. No se corrige en el servidor, sino en el proxy, la CDN o la extensión: [Un script que no enviaste](configuration_security/csp.md#csp-blocked-script) | — |

Cada fila tiene un botón de ayuda, elegido según quién puede resolver la comprobación:

- 📖 **Guía**: puedes resolverla por tu cuenta, en el servidor. El botón, que también se muestra en las comprobaciones superadas, abre la página de esta guía que explica esa comprobación, en una pestaña nueva y en tu idioma cuando está traducida.

Una comprobación sin página propia y sin soporte no tiene botón.

Los hallazgos sin enlace se corrigen en la configuración del servidor (**archivo `.env`**) y requieren un reinicio: qué hacer para cada uno está en la tabla de [Comprobaciones al arrancar](configuration_security/startup_checks.md#startup-checks), donde el log del servidor informa de las mismas comprobaciones.

### 🔢 El número en la pestaña {: #security-badge }

**Seguridad** muestra cuántos errores y advertencias enumera; **Administración** muestra el mismo número, visible desde cada pestaña de Configuración. La información se enumera, pero nunca se cuenta: si solo hay información, no hay número, y la pestaña tampoco dice *Nada requiere tu atención.*

Fuera de Configuración, el mismo recuento te acompaña en cada página, como un punto en la línea de conexión situada al final de la barra lateral: rojo con al menos un error, ámbar solo con advertencias, ninguno solo con información. Haz clic en la línea: después de su motivo, los detalles enlazan a esta pestaña con el recuento, por ejemplo **2 advertencias de seguridad**, errores incluidos. En un teléfono, el botón de menú también lleva el punto. Cómo se ve: [Advertencias de seguridad para administradores](../user/connection-security.md#security-warnings).

### 🔄 Cuándo comprueba {: #security-refresh }

LibreFolio lee las comprobaciones una vez, en cuanto se abre en tu navegador, sea cual sea la página: la línea de conexión de la barra lateral las solicita, así que el punto y el número de la pestaña ya están ahí cuando abres **Configuración**. Si esa lectura falla, abrir **Configuración** lo vuelve a intentar. Las comprobaciones no cambian mientras usas la aplicación: después de cambiar la configuración del servidor (archivo `.env`) y reiniciar, haz clic en **Comprobar de nuevo**, en la parte superior de la pestaña, o recarga la página. El hallazgo de registro abierto sigue a **Registro** de inmediato: guardarlo en Configuración global actualiza la lista, el número y el punto.

- ⏳ Hasta la primera respuesta, la pestaña muestra filas de marcador de posición.
- ⚠️ Cuando no se pueden leer las comprobaciones, la pestaña dice *No se pudieron cargar las comprobaciones de seguridad.*, con **Reintentar**. Después de una **Comprobar de nuevo** que falla, los últimos resultados permanecen listados más abajo.

### ✅ Comprobaciones superadas {: #security-passed }

Sin ningún hallazgo, la pestaña dice *Nada requiere tu atención.* Debajo de los hallazgos, una sección plegada, **N comprobaciones superadas**, enumera las comprobaciones superadas, cada una con su propia frase (por ejemplo, *Las sesiones se firman con una clave establecida por el administrador.*): haz clic en ella para desplegarla. El correo electrónico desactivado, o enviado sin cifrar a un servidor de tu propia red, cuenta como superado y así lo indica allí.

---

## 🔗 Relacionado

- 📝 **[Variables de entorno](configuration/index.md)** — La configuración que, en su lugar, está en el archivo `.env`
- 👥 **[Usuarios e invitaciones](users/index.md)** — Las cuentas de la instancia, las invitaciones y los enlaces de restablecimiento de contraseña
- 👤 **[Preferencias del usuario](../user/settings/preferences.md)** — Lo que cada usuario puede cambiar por sí mismo
- 🧑‍💻 Para desarrolladores: **[Sistema de configuración](../developer/architecture/settings/index.md)**,
  **[Catálogo de cachés](../developer/architecture/settings_cache.md)**,
  **[Planificador de datos de mercado](../developer/backend/scheduler/index.md)** y
  **[Comprobaciones de configuración](../developer/architecture/security/configuration-checks.md#configuration-checks)**
