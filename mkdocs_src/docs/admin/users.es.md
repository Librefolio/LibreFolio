# 👥 Usuarios e invitaciones

Un administrador gestiona las cuentas de la instancia —quién puede iniciar sesión, quién es administrador, quién está invitado— en una sola pestaña.

**Dónde:** **Configuración › Administración › Usuarios**. Lo mismo en todas las instalaciones.

---

## 🧭 Abrir la pestaña {: #open-the-tab }

1. Abre **Configuración** (icono de engranaje en la barra lateral), luego **Administración** y después la pestaña **Usuarios**, junto a **Configuración global**.

    Solo los administradores ven esta pestaña.

La pestaña tiene tres partes: las **plazas** ocupadas, arriba; las **Cuentas**; los **Enlaces de cuenta**. Después de cada cambio recarga sus listas: siempre muestra lo que el servidor tiene.

!!! tip "💻 En un servidor sin navegador"

    La [línea de comandos](cli_tools.md) hace la mayoría de estas cosas, en el servidor, en la carpeta de LibreFolio:

    ```bash
    pipenv run ./dev.py user invite
    pipenv run ./dev.py user reset-link <username>
    pipenv run ./dev.py user deactivate <username>
    pipenv run ./dev.py user activate <username>
    pipenv run ./dev.py user promote <username>
    pipenv run ./dev.py user demote <username>
    pipenv run ./dev.py user reset-onboarding <username>
    ```

    Con Docker, el comando se ejecuta en el contenedor: «Dónde ejecutar los comandos» en [Herramientas de línea de comandos](cli_tools.md).
    La línea de comandos también omite el límite de usuarios. No puede eliminar una cuenta ni revocar una invitación.

---

## 📏 Plazas {: #places }

El encabezado cuenta las plazas ocupadas: **3 / 10 cuentas** con límite de usuarios, **3 cuentas** sin él.

| Ocupa una plaza | |
|---|---|
| Cuenta activa | ✅ |
| Invitación abierta | ✅ |
| Cuenta [esperando su correo electrónico](#waiting) | ✅ mientras su enlace esté vigente |
| Administrador inicial [esperando su enlace de configuración](#pending-setup) | ✅ |
| Cuenta desactivada | ❌ |

**Dónde se establece el límite:** en el archivo `.env` de LibreFolio, con `LIBREFOLIO_MAX_USERS`: «Cuando la instancia está llena» en [Variables de entorno](configuration_accounts.md#user-limit).

Cuando **Invitar** está desactivado:

| Motivo | Lo que dice la pestaña | Qué puedes hacer |
|---|---|---|
| 🚫 La instancia está llena | Un aviso: *La instancia está llena: no se pueden crear nuevas invitaciones hasta que desactives o elimines una cuenta, o revoques una invitación.* Ni siquiera se puede reactivar una cuenta desactivada, a menos que esté [esperando su correo electrónico](#waiting) con un enlace vigente | Desactivar o eliminar una cuenta, o revocar una invitación |
| 🔒 La configuración global **Registro** está en **Cerrado** | Te indica que la cambies en [Configuración global](settings.md), «Quién puede registrarse» | Cámbiala allí o en [Quién puede registrarse](#registration) más abajo |
| 🔒 El servidor cierra el registro con `LIBREFOLIO_REGISTRATION` | Indica el nombre de la variable | Solo la configuración del servidor puede volver a abrirlo |

### 🚪 Quién puede registrarse {: #registration }

**Dónde:** el selector **Quién puede registrarse**, junto a **Invitar**. Es la configuración global **Registro**, la misma que en [Configuración global](settings.md) («Quién puede registrarse»).

1. Elige **Abierto**, **Por invitación** o **Cerrado**.

    La elección se guarda al instante, sin botón **Guardar**, y la pestaña vuelve a leer la configuración.

- ⚠️ Solo **Abierto** te pide confirmación primero: deja entrar a cualquiera que llegue a la página de inicio de sesión. Si cancelas, el modo se queda como estaba.
- 🔒 Si el servidor establece el modo con `LIBREFOLIO_REGISTRATION`, el selector está desactivado y la pestaña indica el nombre de la variable.

---

## 👤 Cuentas {: #accounts }

Una fila por cuenta, de la más antigua a la más reciente: avatar, nombre de usuario con sus insignias, correo electrónico, fecha de creación. El avatar es la imagen que el usuario eligió en su [Perfil](../user/settings/profile.md); sin avatar, la primera letra del nombre de usuario dentro de un círculo.

| Insignia | Significado |
|---|---|
| **Tú** | Tu propia cuenta |
| **Administrador** | Un administrador: gestiona la instancia, su configuración, sus usuarios y sus invitaciones |
| **Desactivada** | La cuenta no puede iniciar sesión y no ocupa plaza |
| **Protegida** | El propietario que paga por una instancia gestionada: nadie puede desactivarla, degradarla ni eliminarla, restablecer su contraseña o cerrar su sesión. Se muestra junto a las demás insignias |
| **Esperando configuración** | El [administrador inicial](configuration_accounts.md#initial-admin), aún no activo: nadie ha usado su enlace de configuración ni lo ha configurado de otra forma. En lugar de **Desactivada**: consulta [Esperando su enlace de configuración](#pending-setup) |
| **Esperando verificación** | Una cuenta que todavía no ha abierto el enlace de verificación enviado a su dirección, incluso después de que el enlace haya caducado. No puede iniciar sesión y ocupa una plaza mientras el enlace esté vigente. En lugar de **Desactivada**: consulta [Cuentas esperando su correo electrónico](#waiting) |
| **Cambio de correo pendiente** | La cuenta solicitó una nueva dirección desde su [Perfil](../user/settings/profile.md#email-change-verified) y espera el enlace enviado a ella: el correo que se muestra en la fila sigue siendo el antiguo. Se añade junto a las demás insignias, sea cual sea el estado de la cuenta. Su enlace está en [Enlaces de cuenta](#account-links), donde puedes revocarlo; no puedes confirmar en lugar del usuario |

**Dónde están las acciones:** haz clic en una fila para abrirlas y de nuevo para cerrarlas. Tu propia fila no tiene ninguna: dice *Esta es tu cuenta. Gestiónala desde:* con un enlace a **Perfil**, donde cambias tus datos o [eliminas tu cuenta](../user/settings/profile.md).

### ⚙️ Qué hace cada acción {: #actions }

| Acción | Qué hace | Pide confirmación |
|---|---|---|
| **Desactivar** | La cuenta ya no puede iniciar sesión y se cierra la sesión en todos los dispositivos. Los brókers y las transacciones se conservan; se libera su plaza. Solo para una cuenta activa | ✅ |
| **Reactivar** | La cuenta vuelve a iniciar sesión, con sus datos; las sesiones antiguas no vuelven. Ocupa una plaza de nuevo, así que necesita una libre, a menos que esté [esperando su correo electrónico](#waiting) con un enlace vigente (la plaza ya está contada). Para una cuenta desactivada, incluida una que espera su correo electrónico, pero no para el administrador inicial [esperando su enlace de configuración](#pending-setup) | — |
| **Cancelar enlace de configuración** | El enlace de configuración del administrador inicial [esperando su configuración](#pending-setup) deja de funcionar, incluido el que ya se había entregado; la cuenta sigue esperando un enlace nuevo. Solo para esa cuenta, en lugar de **Reactivar**: consulta [Cancelar su enlace de configuración](#cancel-setup) | ✅ |
| **Hacer administrador** | La cuenta también gestiona la instancia: configuración, usuarios e invitaciones | ✅ |
| **Quitar administrador** | La cuenta se conserva como usuario normal y se cierra la sesión en todos los dispositivos | ✅ |
| **Enlace para restablecer contraseña** | Un enlace para elegir una nueva contraseña: consulta [Enlaces para restablecer contraseña](#reset-links) | Su propio diálogo |
| **Cerrar sesión en todos los dispositivos** | Se cierra la sesión de la cuenta en todos los dispositivos y vuelve a iniciar sesión en cada uno. Sigue activa | ✅ |
| **Reiniciar las guías** | La próxima vez que se abra LibreFolio, la [Configuración de bienvenida](../user/getting-started.md#welcome-setup) y todas las guías vuelven a empezar, como en una cuenta nueva. Los datos y las preferencias se conservan | ✅ |
| **Eliminar** | Elimina la cuenta definitivamente: consulta [Eliminar una cuenta](#delete) | Su propio diálogo |

### 🔒 Cuando una acción está desactivada {: #action-off }

LibreFolio desactiva las acciones que el servidor rechazaría y explica por qué debajo de los botones:

| El panel dice | Desactivada | Qué puedes hacer |
|---|---|---|
| *Es el único administrador activo: no se puede desactivar ni degradar.* | **Desactivar**, **Quitar administrador** | Haz primero administradora a otra cuenta |
| *La instancia está llena: libera una plaza para reactivarla.* | **Reactivar** | Desactiva o elimina otra cuenta, o revoca una invitación; `user activate` de la línea de comandos omite el límite |
| *Hay que degradar a un administrador antes de poder eliminarlo.* | **Eliminar** | **Quitar administrador** primero y luego **Eliminar** |
| *Espera su configuración: conserva su rol hasta entonces.* | **Quitar administrador**, para el administrador inicial [esperando su enlace de configuración](#pending-setup) | [Cancela su enlace de configuración](#cancel-setup) o **Elimina** la cuenta, sin **Quitar administrador** primero |
| *Esta cuenta de administrador se activa mediante su enlace de configuración. Si el enlace se pierde, ejecuta «dev.py user setup-link» en el servidor, o pregunta a tu proveedor de alojamiento.* | Sin **Reactivar**: **Cancelar enlace de configuración** en su lugar | Haz que se use su enlace de configuración o proporciona uno nuevo: consulta [Esperando su enlace de configuración](#pending-setup) |
| *Esta cuenta está protegida: nadie puede desactivarla, degradarla ni eliminarla.* | **Desactivar**, **Cancelar enlace de configuración**, **Quitar administrador**, **Eliminar**, **Enlace para restablecer contraseña**, **Cerrar sesión en todos los dispositivos** | Nada: el servidor los rechaza para la cuenta **Protegida** |

- 👑 La instancia siempre conserva un administrador activo. Tu propia fila no tiene acciones: para renunciar, haz administradora a otra cuenta y luego pídele que te quite los derechos.

### ⏳ Cuentas esperando su correo electrónico {: #waiting }

Con **Requerir verificación de correo electrónico** activado ([Configuración global](settings.md)), una cuenta nueva espera hasta que su propietario confirme la dirección con el enlace que LibreFolio le envía por correo. Hasta entonces:

- 🏷️ la fila muestra **Esperando verificación** en lugar de **Desactivada**, incluso después de que el enlace haya caducado. Pasa el cursor sobre el icono de información junto a la insignia, o haz clic en él, para ver la pista: *Su propietario aún no ha abierto el enlace de verificación: al iniciar sesión se ofrece enviar uno nuevo. Reactivar deja entrar a la cuenta de inmediato, sin el correo*;
- 📏 ocupa una plaza mientras su enlace está vigente: 24 horas después de que se envió el último enlace;
- ✅ **Reactivar** la deja entrar de inmediato: puede iniciar sesión y los enlaces ya enviados dejan de funcionar. Con el enlace aún vigente, no hace falta una plaza libre (la suya ya está contada): funciona incluso en una instancia llena, como hace `user activate` en la [línea de comandos](cli_tools.md), sin aviso de límite. Con el enlace caducado, hace falta una plaza libre, como para cualquier cuenta desactivada;
- 🗑️ **Eliminar** la borra, como cualquier cuenta;
- ⛔ la pestaña no ofrece **Desactivar** para una cuenta que no está activa. En el servidor, `user deactivate`, o la API de administración (`PATCH /api/v1/users/{id}` con `is_active: false`), la conserva pero termina la espera: sus enlaces dejan de funcionar, su plaza queda libre, la fila vuelve a mostrar **Desactivada** y solo puede iniciar sesión una vez reactivada.

Cómo funciona la verificación y sus límites: [Verificación de correo electrónico](email_flows.md#verification).

### 👑 Esperando su enlace de configuración {: #pending-setup }

Cuando LibreFolio crea el administrador de `LIBREFOLIO_ADMIN_EMAIL` en el primer arranque, la cuenta espera, inactiva, hasta que alguien abre su enlace de configuración y elige la contraseña, o la configura de otra forma (más abajo): [El administrador inicial](configuration_accounts.md#initial-admin). Hasta entonces:

- 🏷️ la fila muestra **Esperando configuración** en lugar de **Desactivada**, incluso después de que el enlace haya caducado o se haya [cancelado](#cancel-setup);
- 📏 ocupa una plaza, como una cuenta activa;
- ⛔ el panel no tiene **Reactivar**: nadie conoce su contraseña, y activarla también haría que el enlace de configuración dejara de funcionar. En su lugar está **Cancelar enlace de configuración** ([más abajo](#cancel-setup)), con el motivo de la [tabla anterior](#action-off);
- 🔒 **Quitar administrador** está desactivado, con su motivo ([tabla anterior](#action-off)). Para detener el enlace ya entregado, cancélalo; para detener la cuenta por completo, elimínala;
- 🗑️ **Eliminar** no necesita **Quitar administrador** primero, a diferencia de cualquier otro administrador;
- las demás acciones son las de cualquier cuenta desactivada.

El servidor se niega a activarla o a degradarla: `PATCH /api/v1/users/{id}` con `is_active: true`, o con `is_superuser: false`, responde `409`, código `PENDING_SETUP`, y no cambia nada. Si aun así una modificación de ese tipo llega al servidor, por ejemplo desde una lista cargada antes, la pestaña dice *Este administrador espera su configuración: aquí no se puede ni reactivar ni degradar.* `GET /api/v1/users` la marca con `pending_setup: true`.

**Un nuevo enlace de configuración.** Esta versión no tiene ningún botón para crearlo.

**Dónde:** en el servidor, en la carpeta de LibreFolio:

```bash
pipenv run ./dev.py user setup-link
```

El comando imprime el enlace: «Un nuevo enlace de configuración para el administrador inicial» en [Herramientas de línea de comandos](cli_tools.md). Una vez usado, la cuenta queda activa como cualquier otra.

**Configurarla de otra forma, sin su enlace.** La cuenta también deja de esperar así:

| Dónde | Cómo | Resultado |
|---|---|---|
| En el servidor | `user activate` | La línea de comandos no lo rechaza, a diferencia de la pestaña, y no muestra ningún aviso de límite: la cuenta ya tiene su plaza. Su contraseña sigue siendo la que nadie conoce, hasta que `user reset` o un enlace de restablecimiento le asigne una |
| En el servidor | `user reset` | Se asigna una contraseña. La cuenta sigue inactiva hasta que se active |
| En su panel o en el servidor | Se usa un [enlace para restablecer contraseña](#reset-links): desde **Enlace para restablecer contraseña**, o impreso por `user reset-link` | Como antes: inactiva hasta que se active |

A partir de entonces, todos los enlaces de configuración dejan de funcionar: la página de configuración dice *Este enlace se ha retirado.*, y `user setup-link` no encuentra ningún administrador en espera. La pestaña la muestra como cualquier otra cuenta: **Desactivada** hasta que esté activa, con **Reactivar**, y `GET /api/v1/users` la marca con `pending_setup: false`. Ya no ocupa plaza, así que **Reactivar** necesita una libre. Un enlace de restablecimiento que nadie usa la deja esperando, como hace [cancelar su enlace de configuración](#cancel-setup).

### 🚫 Cancelar su enlace de configuración {: #cancel-setup }

Cuando el enlace llegó a la persona equivocada, o puede que otra persona lo haya visto (un correo reenviado, el registro del servidor).

**Dónde:** en la fila de la cuenta **Esperando configuración**, botón **Cancelar enlace de configuración**. En el servidor, `user deactivate` sobre esta cuenta cancela el enlace de la misma forma.

1. Abre la fila y haz clic en **Cancelar enlace de configuración**.

    El diálogo pregunta *¿Cancelar el enlace de configuración de {username}?* y explica: *El enlace ya entregado deja de funcionar. La cuenta sigue esperando su configuración: un enlace nuevo se obtiene con «dev.py user setup-link» en el servidor, o de tu proveedor de alojamiento.*

2. Haz clic en **Cancelar el enlace**.

    Un mensaje confirma: *El enlace de configuración de {username} ya no funciona.*

Qué ocurre:

- 🔗 todos los enlaces de configuración de la cuenta dejan de funcionar, incluido el que ya se entregó: quien lo abra lee *Este enlace se ha retirado.* y no puede configurar la cuenta;
- ⏳ la cuenta sigue esperando: la fila aún muestra **Esperando configuración**, conserva su plaza y aquí no se puede reactivar;
- 🔁 para dejar entrar al administrador, proporciona un enlace nuevo con `user setup-link` en el servidor (más arriba). Reiniciar el servidor con el mismo `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` no genera un enlace nuevo: la instancia ya ha visto ese token. Cada arranque registra un aviso de que el enlace de configuración se retiró y pide ejecutar `dev.py user setup-link` o establecer un token nuevo.

Casos especiales:

| Caso | Qué ocurre |
|---|---|
| El administrador completó la configuración después de que se cargara tu lista | No hay nada que cancelar: LibreFolio no cambia nada y dice *Este administrador completó su configuración mientras tanto: no se cambió nada.* La pestaña se recarga: la fila muestra un administrador activo, con **Desactivar** en lugar de **Cancelar enlace de configuración**; su propietario ha iniciado sesión |
| Quieres eliminar la cuenta | **Eliminar** ([Eliminar una cuenta](#delete)), sin **Quitar administrador** primero. La cuenta se elimina con sus enlaces de configuración, se libera la plaza y ya nadie espera una configuración: `user setup-link` no encuentra a nadie, y las variables `LIBREFOLIO_ADMIN_*` no crean nada en los siguientes arranques, ya que la instancia tiene cuentas |
| Quieres eliminarla, pero la configuración se completó mientras tanto | No se elimina nada: el diálogo dice *Hay que degradar a un administrador antes de poder eliminarlo.*, ya que ahora es un administrador activo |

### 🔤 Nombres de usuario con @ {: #usernames-with-at }

Un nombre de usuario nuevo no puede contener `@`: al iniciar sesión, LibreFolio interpreta cualquier cosa con un `@` como una dirección de correo electrónico. El registro, un cambio de nombre de usuario en el Perfil y `user create` en la [línea de comandos](cli_tools.md) lo rechazan; un `LIBREFOLIO_ADMIN_USERNAME` con un `@` detiene el servidor al arrancar («El administrador inicial» en [Variables de entorno](configuration_accounts.md#initial-admin)). Los espacios, las letras acentuadas y los signos como `.`, `_`, `-` o `+` están permitidos.

??? info "Datos de una versión anterior"

    Una cuenta creada por una versión anterior puede tener un nombre de usuario con `@`, por ejemplo `anna@example.com`:

    - 🏷️ el nombre de usuario se queda como está: nada lo renombra. El usuario puede cambiarlo en su propio [Perfil](../user/settings/profile.md), por un nombre sin `@`;
    - 🔑 la cuenta inicia sesión con su propia dirección de correo electrónico. El nombre de usuario funciona al iniciar sesión solo mientras ninguna cuenta lo tenga como dirección de correo electrónico: una dirección escrita identifica a la cuenta que la posee;
    - 📧 ninguna otra cuenta puede tomar ese nombre de usuario como su dirección de correo electrónico, con cualquier combinación de mayúsculas y minúsculas: el registro, el Perfil, `user create` y `user set-email` lo rechazan con *El correo electrónico ya está registrado*. La propia cuenta sí puede tomarlo como su dirección.

---

## ✉️ Invitaciones {: #invitations }

**Dónde:** **Usuarios**, botón **Invitar**. En el servidor: `pipenv run ./dev.py user invite` ([línea de comandos](cli_tools.md)).

1. Haz clic en **Invitar**.

2. Opcional: escribe su dirección en **Correo electrónico (opcional)**.

    Solo sirve para anotar para quién es la invitación: el enlace funciona para quien lo abra. La lista de invitaciones muestra esa dirección y el formulario de registro se rellena a partir de ella, pero se puede editar.

3. Marca **Administrador** si la nueva cuenta debe gestionar la instancia.

4. Haz clic en **Crear el enlace**.

    *Comparte este enlace: funciona una vez, durante 7 días.* Comprueba la [dirección del servidor](#server-address), haz clic en **Copiar** y envía el enlace tú mismo (mensaje o correo electrónico), o deja que LibreFolio lo envíe: [Enviar por correo electrónico](#send-by-email).

5. Haz clic en **Listo**.

    La invitación aparece en [Enlaces de cuenta](#account-links). La persona abre el enlace y crea la cuenta con el nombre de usuario, el correo electrónico y la contraseña que elija: [Primeros pasos](../user/getting-started.md) muestra lo que ve.

- 🔗 El enlace se muestra solo una vez, cuando lo creas. Si se pierde, revoca la invitación y crea una nueva.
- 📏 Una invitación ocupa una plaza desde que la creas hasta que se usa, se revoca o caduca; la cuenta que crea ocupa después esa plaza.
- 🔤 Una dirección de correo electrónico pertenece a una sola cuenta, sin importar las mayúsculas y minúsculas (`Anna@example.com` es `anna@example.com`), pero solo las letras A a Z se comparan así: `Émile@example.com` y `émile@example.com` son dos direcciones diferentes.

---

## 🔑 Enlaces para restablecer contraseña {: #reset-links }

Cuando alguien haya olvidado su contraseña, envíale un enlace para que elija una nueva por sí mismo. Con correo electrónico, también puede pedir uno desde la página de inicio de sesión: [Contraseñas olvidadas](email_flows.md#forgot-password).

**Dónde:** en la fila de la cuenta, botón **Enlace para restablecer contraseña**. En el servidor: `pipenv run ./dev.py user reset-link <username>` ([línea de comandos](cli_tools.md)).

1. Abre la fila y haz clic en **Enlace para restablecer contraseña**.

    El diálogo explica: *Un enlace de un solo uso para establecer una nueva contraseña, válido durante 30 minutos. Los enlaces creados antes para esta cuenta dejan de funcionar.*

2. Haz clic en **Crear el enlace**.

3. Comprueba la [dirección del servidor](#server-address), haz clic en **Copiar** y envía el enlace, o haz clic en **Enviar por correo electrónico** ([Enviar por correo electrónico](#send-by-email)). Luego **Listo**.

    La persona abre el enlace y elige la contraseña: [Primeros pasos](../user/getting-started.md).

- ⏱️ El enlace funciona una vez, durante 30 minutos; solo el enlace más reciente de una cuenta es válido.
- 🔒 También deja de funcionar en cuanto la persona cambia su contraseña o su dirección de correo electrónico, o cuando ejecutas `user reset` o `user set-email` en la [línea de comandos](cli_tools.md).
- 🚪 Crear el enlace no cierra la sesión de nadie. Cuando la persona establece la nueva contraseña, se cierra la sesión de la cuenta en todos los dispositivos.
- 🔗 El enlace se muestra solo una vez: si se pierde, crea uno nuevo.

---

## 📋 Enlaces de cuenta {: #account-links }

Todos los enlaces de un solo uso de la instancia y su estado: invitaciones, enlaces para restablecer contraseña, verificaciones de correo electrónico, el enlace de configuración del primer administrador, el cambio de correo electrónico del propietario de una instancia gestionada y los cambios de dirección que los usuarios solicitaron desde su Perfil. El enlace en sí nunca se muestra aquí: solo se muestra una vez, cuando se crea.

**Dónde:** **Usuarios**, sección **Enlaces de cuenta**, debajo de las cuentas.

| Columna | Qué muestra |
|---|---|
| **Tipo** | *Invitación*, *Restablecimiento de contraseña*, *Verificación de correo electrónico*, *Configuración del administrador* o *Cambio de correo electrónico* |
| **Para** | La cuenta sobre la que actúa el enlace; para una invitación, la dirección escrita en ella, o *Cualquiera con el enlace*; una insignia **Administrador** cuando la invitación crea un administrador |
| **Creado por** | El administrador que lo creó; *—* cuando lo pidió LibreFolio o la persona (una verificación, un restablecimiento desde la página de inicio de sesión) |
| **Creado**, **Caduca** | Fecha y hora |
| **Estado** | *Abierto*; *Usado*, con cuándo y por quién; *Caducado*; *Revocado*, con cuándo |

Los enlaces abiertos están en la primera tabla. Los cerrados —usados, caducados o revocados— están en **Enlaces cerrados**, plegados: haz clic para abrirlos. Cada tabla ordena por una columna (haz clic en su encabezado), filtra por una columna (el embudo de su encabezado), oculta o muestra columnas (el ojo) y pagina las listas largas.

**Revocar**, en el menú (⋮) de un enlace abierto, lo retira tras una confirmación: el enlace deja de funcionar de inmediato y una invitación libera su plaza. Las invitaciones, los enlaces para restablecer contraseña, las verificaciones de correo electrónico y los cambios de dirección que un usuario solicitó desde su Perfil se pueden revocar aquí: revocar el último enlace de ese tipo cancela la solicitud y la cuenta conserva su dirección. El enlace de configuración del administrador en espera se cancela desde su cuenta ([Cancelar su enlace de configuración](#cancel-setup)); el cambio de correo electrónico del propietario sigue la dirección que estableció el host y no se revoca aquí.

---

## 🌐 La dirección del servidor de un enlace {: #server-address }

Los enlaces de invitación y de restablecimiento de contraseña se muestran en el mismo panel:

- **Dirección del servidor**: dónde empieza el enlace. Se rellena con `LIBREFOLIO_PUBLIC_URL` cuando el servidor define esa variable; de lo contrario, con la dirección que usa tu navegador ahora. *Cámbiala si tus usuarios llegan a LibreFolio por otra dirección*: por ejemplo, tú estás en `http://192.168.1.10:6040` en casa y tus usuarios pasan por `https://librefolio.example.com`.
- **Enlace**: la dirección del servidor seguida de la ruta del enlace. **Copiar** lo pone en el portapapeles; si el navegador lo rechaza, se selecciona el enlace para que puedas copiarlo a mano. *Válido hasta…* indica su caducidad.

Cuando cambias la dirección, medio segundo después de que dejes de escribir, el navegador comprueba que **esta** instancia responde allí, y no un servidor cualquiera: carga `<address>/api/v1/auth/address-probe.png?nonce=…`. La dirección escrita en sí no se comprueba.

| Mensaje | Qué significa |
|---|---|
| *Comprobando que este LibreFolio responde en esta dirección…* | La comprobación está en curso |
| *Esta instancia responde en esta dirección.* | El enlace llega a este LibreFolio |
| *Algo responde en esta dirección, pero no es esta instancia: compruébalo antes de compartir.* | Allí responde otro LibreFolio: probablemente no sea la dirección que querías |
| *No se pudo comprobar esta dirección desde este navegador: aun así puedes compartir el enlace.* | El navegador no cargó la imagen. No responde nada allí (una dirección incorrecta o cerrada, o ninguna respuesta en 8 segundos); una página `https://` comprueba una dirección `http://`, que el navegador bloquea; una página en una dirección pública comprueba una dirección local, que algunos navegadores bloquean o permiten solo después de pedirte permiso; una instancia bloqueada no sirve la imagen; o responde un LibreFolio más antiguo, que no se puede comprobar |
| *Introduce una dirección que empiece por http:// o https://, sin ? ni #.* | No es una dirección: **Copiar** permanece desactivado hasta que la corrijas |

Sea cual sea el resultado, excepto si la dirección no es válida, puedes copiar el enlace: la comprobación solo es un consejo. Al volver a la dirección escrita, el mensaje desaparece. Cómo funciona: [Sonda de dirección](../developer/architecture/security/address-probe.md#address-probe), para desarrolladores.

!!! tip "🌐 Configura la dirección una vez"

    **Dónde:** en el archivo `.env` de LibreFolio, la dirección que abren tus usuarios:

    ```bash
    LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
    ```

    El panel parte de ahí: «Cuentas y registros» en [Variables de entorno](configuration_accounts.md#accounts). La [línea de comandos](cli_tools.md) también la pone delante de los enlaces que imprime.

---

## 📧 Enviar por correo electrónico {: #send-by-email }

Condición: correo electrónico **Listo** y `LIBREFOLIO_PUBLIC_URL` establecida en una dirección que LibreFolio pueda usar ([Correos con un enlace](email_flows.md#public-url)). Entonces ambos diálogos de enlace tienen **Enviar por correo electrónico** debajo del enlace. Sin correo electrónico, el botón no aparece: copia el enlace.

| | Invitación | Enlace para restablecer contraseña |
|---|---|---|
| **Destinatario** | **Enviar a** parte de la dirección escrita en la invitación; puedes cambiarla. Si se deja vacío, el correo va a la dirección de la invitación; si no hay ninguna, el diálogo pide una dirección | Ningún campo: va a la dirección de la cuenta, y solo mientras la cuenta está activa |
| **Idioma** | **Idioma del correo electrónico**: el **Idioma predeterminado** de la instancia, a menos que elijas otro | El idioma de la cuenta |

- 🌐 **El enlace del correo electrónico empieza por `LIBREFOLIO_PUBLIC_URL`**, sea cual sea la **Dirección del servidor** que se muestre arriba: el diálogo lo indica.
- 📨 **El resultado** aparece en el diálogo: *Enviado a…* con la dirección y el idioma del correo electrónico, y un recordatorio de que el destinatario también debería revisar la carpeta de spam si no llega; o el motivo por el que el correo no se envió ([Errores de envío](email_troubleshooting.md#sending-errors)).

Reglas y límites: [Enlaces enviados por un administrador](email_flows.md#admin-links).

---

## 🗑️ Eliminar una cuenta {: #delete }

**Dónde:** en la fila de la cuenta, botón **Eliminar**. Para un administrador, primero **Quitar administrador**; no para el administrador inicial [esperando su enlace de configuración](#cancel-setup), al que eliminas directamente. La línea de comandos no elimina cuentas.

La eliminación sigue la misma regla que eliminar la propia cuenta ([Perfil](../user/settings/profile.md)):

1. Para una cuenta activa, el diálogo ofrece primero **Desactivar** como alternativa.

    Conserva todos los brókers y transacciones y se puede deshacer; la cuenta simplemente deja de iniciar sesión.

2. El diálogo muestra qué se llevaría la eliminación:

    - **Se eliminan, con todas sus transacciones y archivos**: los brókers de los que la cuenta es la única propietaria, cada uno con su número de transacciones. También se eliminan para los usuarios con los que los compartía. Si no hay ninguno: *No se elimina ningún bróker*;
    - **Brókers compartidos que se conservan (solo se pierde el acceso)**: los demás brókers que la cuenta puede abrir, con su rol en cada uno;
    - un aviso cuando las transacciones en otros brókers son mitades de transferencias con los brókers eliminados: se conservan, sin la otra mitad. Una transferencia recibida pasa a ser un ajuste por su coste; una transferencia enviada a uno de esos brókers, un ajuste que saca los activos del bróker que los envió, sin valor: su coste cuenta como una pérdida realizada en ese bróker ([Editar o eliminar un bróker](../user/brokers/index.md)).

3. Escribe el nombre de usuario de la cuenta y haz clic en **Eliminar permanentemente**.

    La cuenta, su configuración y los brókers indicados se eliminan de inmediato.

!!! danger "Eliminar una cuenta no se puede deshacer"

    Quien tenga la sesión iniciada con esa cuenta perderá la sesión en la siguiente solicitud. Si la eliminación falla por un motivo técnico, no se elimina nada. Si el diálogo no puede cargar qué se llevaría la eliminación, no te deja eliminar: ciérralo e inténtalo de nuevo.

Cómo funciona la regla: [Eliminar una cuenta](../developer/architecture/access_control/account_deletion.md#admin-account-deletion), para desarrolladores.

---

## 🔗 Relacionado

- 📝 **[Variables de entorno](configuration_accounts.md#accounts)** — «Cuentas y registros»: `LIBREFOLIO_MAX_USERS`, `LIBREFOLIO_REGISTRATION` y `LIBREFOLIO_PUBLIC_URL`
- ⚙️ **[Configuración global](settings.md)** — «Quién puede registrarse»: la configuración **Registro**
- 🛠️ **[Herramientas de línea de comandos](cli_tools.md)** — «Gestionar usuarios»: la mayoría de estas tareas, sin navegador
- 👤 **[Perfil](../user/settings/profile.md)** — Tu propia cuenta y cómo eliminarla
- 🧑‍💻 Para desarrolladores: **[API de administración](../developer/architecture/access_control/admin_api.md#admin-user-api)** y **[Componentes de configuración](../developer/frontend/components/features/settings/users.md#userstab)**
