# 🖱️ Restaurar desde Configuración › Administración › Copia de seguridad {: #restore-settings }

La tarjeta **Restaurar un archivo**, bajo **Copia de seguridad de la instancia**, restituye una copia de seguridad en lugar de los datos de todos los usuarios. El servidor comprueba primero el archivo sobre una copia, te muestra un informe y no cambia nada hasta que confirmes: si es posible que quieras recuperar los datos de hoy, [haz primero una copia de seguridad](create_app.md#settings-backup).

---

## ♻️ Restaurar un archivo {: #restore-steps }

1. **Elige el archivo de copia de seguridad.** Haz clic en **Elegir un archivo…** y escoge un `.zip` o un `.lfbk` seguro creado por LibreFolio, aquí o en otro lugar. Se abre la ventana **Restaurar un archivo** y los pasos siguientes continúan en ella. Un `.zip` se envía al servidor de inmediato, con una barra de progreso: **Detener el envío** lo detiene y no se conserva nada.
2. **Escribe la contraseña**, para una copia de seguridad segura: la ventana la pide antes de enviar nada. Rellena **Contraseña de la copia de seguridad** y haz clic en **Comprobar la copia de seguridad**. Una contraseña incorrecta responde *Contraseña incorrecta, o el archivo fue modificado: vuelve a escribir la contraseña.*; el archivo de copia de seguridad permanece en el servidor y el siguiente intento no lo vuelve a enviar. **Cancelar** olvida el archivo de copia de seguridad.
3. **Deja que se compruebe.** El servidor comprueba el archivo de copia de seguridad sobre una copia, como hace `backup restore --dry-run` ([Comprobar una copia de seguridad](check.md#check)), fase por fase. **Detener la comprobación** la descarta; una comprobación aún en curso se descarta en cuanto termina.
4. **Lee el informe**, en la ventana **Lo que haría esta restauración** ([más abajo](#what-the-report-says)). Cerrar la ventana, durante la comprobación o después, conserva la comprobación para más tarde.
5. **Escribe la palabra.** La ventana muestra una palabra real, elegida al azar, de 6 a 10 letras en el idioma de la interfaz: escríbela a mano, ya que el campo rechaza el texto pegado y soltado. Encima, cuando hay datos que proteger, la ventana indica el espacio máximo que ocupa la copia de seguridad previa del inicio. Para un archivo de copia de seguridad que no se puede restaurar, no aparecen ni la palabra ni **Restaurar y reiniciar**: solo el botón que lo descarta. Si la ventana enumera copias de seguridad que eliminar, [marca también la casilla](#allow-removing).
6. **Restaurar y reiniciar.** En una instancia gestionada, una ventana pregunta antes [quién es el propietario](#restore-owner). LibreFolio se reinicia de inmediato, para todos, y una ventana cubre la página: **LibreFolio se está reiniciando**. Ese inicio hace la copia de seguridad previa y luego aplica la restauración ([El inicio tras una restauración](next_start.md#next-start)).

!!! tip "🗃️ Restaurar una copia de seguridad que conserva el servidor"

    **Restaurar**, en una fila de [Copias de seguridad en el servidor](kept.md#kept-backups) (aquí o en **Archivos › Copias de seguridad**), abre la ventana **Restaurar una copia de seguridad**: el servidor toma esa copia de seguridad como el archivo, sin descarga ni subida, y los pasos continúan desde la contraseña. Una copia de seguridad sellada de un panel de alojamiento solo se abre con la clave privada de sus destinatarios: aquí no se restaura.

!!! info "🔤 Por qué hay que escribir una palabra"

    La palabra protege contra un clic precipitado, no contra un administrador: la API y la línea de comandos prescinden de ella.

---

## 📋 Qué dice el informe {: #what-the-report-says }

La comprobación se ejecuta sobre una copia y no cambia nada: la ventana muestra qué haría la restauración, parte por parte.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-report" alt="La ventana Lo que haría esta restauración: el archivo de copia de seguridad, la base de datos, los totales del libro mayor, los administradores de la copia de seguridad y la palabra que hay que escribir"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🏷️ **El archivo de copia de seguridad**: quién lo creó, con qué versión de LibreFolio y cuándo.
- 🗄️ **La base de datos**: en la versión de este LibreFolio, o llevada a ella en la copia, con las migraciones enumeradas y las correcciones aplicadas a la copia.
- 📦 **El tamaño**: los archivos y su tamaño, el tamaño de la base de datos, las tablas cuyas filas cambió la actualización y una barra de lo que contiene la copia de seguridad.
- 🗝️ **Las claves**: si la copia de seguridad lleva la clave de instancia de donde procede (en cualquier caso, este LibreFolio conserva la suya) y cuántas claves guardadas de los proveedores de datos se vuelven a cifrar o deben introducirse de nuevo ([La clave de instancia](instance_key.md#instance-key)).
- 🧮 **Los totales del libro mayor**: los mismos que cuando se hizo la copia de seguridad, distintos en las líneas indicadas ([cómo leerlos](../backup_moving.md#check-refused)), no registrados, registrados por otra versión del método o ilegibles.
- 👑 **Los administradores de la copia de seguridad**: después de la restauración, inicias sesión con uno de ellos, con la contraseña de entonces; todas las sesiones abiertas en este momento finalizan, y las invitaciones y los enlaces enviados antes caducan.
    - 🗝️ En una instancia gestionada el propietario es la excepción: lo [eliges cuando confirmas](#restore-owner).
- 🔑 **Comprueba una contraseña antes de restaurar**: elige un administrador en **Administrador de la copia de seguridad**, escribe **Su contraseña** y haz clic en **Verificar**. La contraseña solo se compara con la copia de seguridad: nunca se almacena, se escribe en el registro ni se devuelve. En una instancia gestionada el informe no tiene este recuadro: quién pasa a ser el propietario, y con qué contraseña, se decide [cuando confirmas](#restore-owner).
    - 🪪 Un administrador que entra solo con el [proveedor](../configuration_accounts/sso.md#sso) no tiene una contraseña que probar. Después de la restauración entra del mismo modo, si este LibreFolio usa el mismo proveedor: si no, [crea un enlace en el servidor](../users/command_line/reset_link.md#reset-link).
- 🚫 **Advertencias y bloqueos**: las advertencias permiten que la restauración continúe; en cambio, una copia de seguridad sin un administrador activo, o una restauración que superaría el [límite de espacio](space.md#past-the-limit), impiden restaurar. Una comprobación así libera su espacio de inmediato y el informe permanece en pantalla hasta que lo cierres.
- ⏰ **Hasta cuándo** se conserva el archivo de copia de seguridad subido: 24 horas después de la comprobación.

Debajo del informe: **Descartar este archivo** descarta la comprobación y su copia, y no se restaura nada. **Lo decido después** cierra la ventana y conserva la comprobación: la tarjeta muestra *Una restauración espera tu decisión hasta …*, con **Retomar**, que vuelve a abrir el mismo informe, y **Descartar**, desde cualquier pestaña o dispositivo de un administrador.

### 🗝️ El propietario de una instancia gestionada {: #restore-owner }

En una instancia gestionada, **Restaurar y reiniciar** abre la ventana **¿Quién es el titular de esta instancia?**. Elige la cuenta de la copia de seguridad que pasa a ser del propietario y haz clic en **Confirmar y restaurar**. La cuenta toma la dirección de correo del propietario; si una ya la tiene, es la única opción.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-owner" alt="La ventana ¿Quién es el titular de esta instancia?: tres administradores de la copia de seguridad con su dirección de correo, el primero elegido, el campo de su contraseña, el enlace No tengo esta contraseña y la nota sobre lo que hará la restauración"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| En la ventana | Después de la restauración |
| --- | --- |
| Escribe su contraseña, la que tenía en la copia de seguridad | El propietario entra con ella. Un correo a la dirección del propietario dice que se ha restaurado una copia de seguridad |
| Haz clic en **No tengo esta contraseña** | La contraseña de entonces deja de funcionar: el propietario elige una nueva desde el enlace enviado a su dirección |

- 👤 **Solo el propietario actual puede escribir la contraseña.** Para cualquier otro administrador, y para una cuenta que entra solo con el [proveedor](../configuration_accounts/sso.md#sso), el enlace es el único modo.
- ❌ **Una contraseña incorrecta no confirma nada**: escríbela de nuevo, o usa el enlace. Después de diez incorrectas en quince minutos, la ventana te hace esperar.
- 🪪 **Los vínculos de la cuenta con el proveedor se eliminan**, en ambos casos.
- ✉️ **Si el enlace no ha llegado**, quien aloja la instancia [envía uno nuevo](../users/command_line/owner_link.md#owner-link).

### 🧹 Cuando pueden eliminarse copias de seguridad {: #allow-removing }

Si al servidor puede faltarle espacio para la copia de seguridad previa, un recuadro amarillo sobre la palabra enumera las copias de seguridad conservadas en el servidor que la restauración puede eliminar.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-allow" alt="El final de la ventana de restauración: un recuadro amarillo con dos copias que pueden eliminarse, cada una con su tamaño y un botón Descargar, la casilla que hay que marcar y la palabra que hay que escribir"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Con **Descargar**, en su fila, baja las que necesites.
2. Marca **Entiendo: las copias de la lista pueden eliminarse**. **Restaurar y reiniciar** necesita tanto la marca como la palabra.

Cuando la ventana dice que el espacio debería bastar, la marca es opcional. Sin ella no se elimina ninguna copia, y la restauración queda en espera si el espacio no basta.

La restauración elimina solo las que necesita, primero las que tienen la base de datos dañada y luego las más antiguas ([Cuando la copia de seguridad previa no tiene espacio](next_start.md#safety-room)).

---

## 🏁 Cómo fue

Cuando LibreFolio vuelve a responder, la página muestra el resultado.

<div class="lf-screenshot-carousel" data-carousel="restore-outcome" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="restore-rolled-back" data-title="La restauración no se completó" alt="La ventana que cubre la página tras una restauración que se revirtió, con el motivo y el botón Volver a la copia de seguridad">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="restore-last-result" data-title="El último resultado en la tarjeta de restauración" alt="La tarjeta Restaurar un archivo con el último resultado: los datos están como antes, con cuándo y por qué">
</div>

| Resultado | Lo que ves | Qué hacer |
| --- | --- | --- |
| ✅ **Funcionó** | La página de inicio de sesión, sin ningún mensaje: todas las sesiones han terminado | Inicia sesión con un administrador de la copia de seguridad, con la contraseña que este tenía cuando se hizo la copia de seguridad. El propietario de una instancia gestionada: [según lo que elegiste](#restore-owner) |
| ↩️ **No se llevó a cabo** | **La restauración no se completó**, con el motivo. *Los datos están como antes: …* significa que se revirtió, *… repuestos desde la copia de seguridad hecha antes de la restauración* cuando los datos volvieron desde ella | **Volver a la copia de seguridad** y después [Qué dice Configuración › Administración › Copia de seguridad](../backup_moving.md#restore-settings-problems) |
| ⏳ **Sigue esperando** | **La restauración sigue en espera**, con *LibreFolio se reinició, pero la restauración no se aplicó.* y el motivo: ese inicio la dejó esperando | **Volver a la copia de seguridad**: la tarjeta dice qué necesita ([Una restauración en espera](#a-restore-waiting)) |
| ⏳ **Tarda mucho** | Después de un minuto: *LibreFolio aún no ha vuelto …* o, si nunca se detuvo, *LibreFolio no se ha detenido …*, con **Volver a la copia de seguridad** | Inicia o reinicia LibreFolio tú mismo: la restauración se aplica en ese inicio ([Qué dice Configuración › Administración › Copia de seguridad](../backup_moving.md#restore-settings-problems)) |

??? info "🎟️ Cómo sabe la página el resultado"

    La página lee el resultado con un ticket de un solo uso recibido de la solicitud de reinicio, válido una hora y conservado solo en la memoria de la pestaña: no se necesita sesión.

    Sin el ticket (página recargada, más de una hora de espera, reinicio desde la línea de comandos), la página se guía por su sesión. Sin `JWT_SECRET`, que cierra la sesión de todos en cada inicio ([Mantener a los usuarios con la sesión iniciada tras un reinicio](../index.md#session-persistence)), va a la página de inicio de sesión sea cual sea el resultado; una vez dentro, **Configuración › Administración › Copia de seguridad** indica si la restauración se llevó a cabo.

    **Volver a la copia de seguridad** pasa por la página de inicio de sesión si el reinicio terminó tu sesión, o por la página de bloqueo en una instancia bloqueada mientras tanto.

---

## ⏳ Una restauración en espera {: #a-restore-waiting }

Una restauración confirmada y aún no aplicada ocupa el lugar de **Elegir un archivo…**: una confirmada desde la línea de comandos, o aquí cuando LibreFolio no se detuvo o un inicio la dejó esperando. La tarjeta dice **Una restauración espera el próximo inicio de LibreFolio**, con la copia de seguridad, quién la confirmó (`cli` desde la línea de comandos), cuándo y el motivo si un inicio la dejó esperando.

Espera como máximo 24 horas desde su confirmación, y solo en el mismo contenedor: pasado ese plazo, o en un contenedor recreado mientras tanto, ningún inicio la aplica y los datos se quedan como están ([El inicio tras una restauración](next_start.md#next-start)).

| Botón | Qué hace |
| --- | --- |
| **Reiniciar ahora y restaurar** | Reinicia LibreFolio, como hace **Restaurar y reiniciar**; la página lo espera de la misma manera |
| **Cancelar la restauración** | La descarta junto con su copia comprobada, como hace `backup pending --cancel`: los datos permanecen como están |

Mientras un inicio aplica la restauración, la tarjeta dice *Un inicio de LibreFolio está aplicando la restauración.*

### 🧹 Cuando no había espacio {: #restore-waiting-room }

Un inicio sin espacio para la [copia de seguridad previa](next_start.md#safety-room) deja la restauración en espera. La tarjeta dice entonces qué necesita ahora:

| La tarjeta | Qué hacer |
| --- | --- |
| Enumera las copias conservadas que habría que eliminar, con una casilla para marcar | Descarga las que necesites, marca la casilla y pulsa **Reiniciar ahora y restaurar**: hasta entonces está desactivado. O libera de otra forma el espacio indicado |
| Enumera las mismas copias, con el permiso ya dado | **Reiniciar ahora y restaurar** |
| Indica el espacio que hay que liberar | Libéralo en el disco de los datos y reinicia |
| Dice que ahora hay sitio | **Reiniciar ahora y restaurar** |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-waiting" alt="La tarjeta Restaurar un archivo con una restauración que espera espacio: un recuadro amarillo con dos copias que habría que eliminar, cada una con su tamaño y un botón Descargar, la casilla para marcar y el botón de reinicio aún desactivado"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💡 Conviene saber {: #restore-app-notes }

- 👑 **Una comprobación a la vez**, dondequiera que se haya iniciado: aquí, en otra pestaña o en la línea de comandos (*Se está comprobando otro archivo: inténtalo cuando termine.*).
- 🔄 **Al recargar la página, la comprobación y el informe se siguen mostrando**, y cualquier otra pestaña o dispositivo de un administrador puede retomarlos desde la pestaña Copia de seguridad. Después de 24 horas, la confirmación responde *La comprobación es demasiado antigua: vuelve a comprobar el archivo.*
- ⏻ **Un reinicio de LibreFolio descarta una comprobación aún sin confirmar**, con su copia: vuelve a comprobar el archivo. Una restauración confirmada conserva su copia hasta su inicio.
- 📏 **Límites de tamaño.** Si la instalación limita el tamaño de los archivos de copia de seguridad, la tarjeta lo indica (*Archivos de copia de seguridad de hasta 500 MB.*) y rechaza un archivo mayor antes de enviar nada: [Límites de tamaño de la restauración](restore_limits.md#restore-upload-limit).
- 💽 **Espacio en el disco** de la [carpeta de trabajo](../filesystem.md#work-folder) para el archivo de copia de seguridad, su copia durante la comprobación y, para una copia de seguridad segura, el archivo de copia de seguridad descifrado: cuánto espacio, en [Comprobar una copia de seguridad](check.md#compare). Una comprobación que se detiene por falta de espacio indica cuánto hay que liberar allí. La comprobación también bloquea una restauración cuyo inicio no encontraría espacio para su copia de seguridad previa ([El inicio tras una restauración](next_start.md#what-changes)).
- 🔑 **La contraseña** de una copia de seguridad segura solo se envía al servidor con la solicitud que inicia la comprobación, que la prueba de inmediato: nunca se almacena, se escribe en el registro ni se devuelve. El campo se vacía en cuanto la envías.
- ❌ **Un rechazo** de la subida, de la comprobación o de la confirmación, o un servidor que no responde, se muestran en la tarjeta con el motivo. **Reintentar** vuelve a leer el estado de la restauración; para volver a enviar un archivo de copia de seguridad, **Elegir un archivo…** ([La comprobación rechaza el archivo de copia de seguridad](../backup_moving.md#check-refused)).
- 🖥️ **Un servidor iniciado directamente con uvicorn** solo se detiene: [inicia el servidor](../cli_tools/server.md#start-the-server) tú mismo una vez que se haya detenido; la página lo espera ([Quién inicia LibreFolio de nuevo](next_start.md#supervisors)).

---

<nav class="lf-step-nav" markdown>
[← 2. Comprobar una copia de seguridad](check.md){ .lf-step-nav__prev }
[Qué sigue →](index.md#what-follows){ .lf-step-nav__next }
</nav>
