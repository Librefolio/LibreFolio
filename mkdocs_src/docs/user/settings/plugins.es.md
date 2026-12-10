# 🧩 Configuración de plugins

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Configuración de plugins">
</div>

La pestaña **Plugins** contiene lo que solicitan las fuentes de precios y de tipos de cambio: la clave de API de una fuente de datos de pago, una región o una preferencia propia. Abre **Configuración** (el icono de engranaje de la barra lateral) y luego la pestaña **Plugins**, después de **Preferencias** (en un teléfono, la pestaña con el icono de pieza de puzle). Todos los usuarios la tienen; lo que puedes cambiar allí depende de [de quién sea el ajuste](#personal-and-instance). El icono de libro de su parte superior abre esta página.

Se enumeran los plugins que piden algo y también cada plugin que llama a un servicio externo, por su bloque [Llamadas](#calls): en **Precios**, para los [proveedores de precios](../assets/providers/index.md), en **Tipos de cambio**, para los [proveedores de tipos de cambio](../fx/providers/index.md), y en **Importaciones**, para los [plugins de importación de brókeres](../transactions/import/index.md), cada encabezado después del icono de su familia (un gráfico de columnas para precios, monedas para tipos de cambio); un encabezado que no tenga ningún plugin de ese tipo se omite.

De los plugins incluidos con LibreFolio, **JustETF** y **Borsa Italiana** tienen cada uno una preferencia personal de búsqueda (consulta [Preferencias de búsqueda](#search-preferences)); otros plugins piden otra cosa: **CoinGecko** tiene una tarjeta de cuenta (clave de API y plan) y algunas opciones de configuración propias, y los proveedores de tipos de cambio **Banxico** y **BOK** necesitan cada uno una clave (un token para Banxico). El plugin de importación **CSV genérico** tiene un **Formato de las fechas** personal, el orden de día, mes y año en tus archivos ([Formato de fecha](../transactions/import/generic-csv.md#day-month-order)). Los demás que llaman a un servicio externo, como **Yahoo Finance** y la mayoría de los bancos centrales para tipos de cambio, muestran solo su bloque **Llamadas**. Un plugin añadido a tu instalación puede pedir más. La pestaña también tiene un grupo **Herramientas**, para las [Herramientas](../tools/index.md) que tienen configuración propia; ninguna de ellas la tiene todavía, por lo que hoy no lo verás. Cuando ningún plugin pide nada, la pestaña dice *Ningún plugin instalado solicita configuración.*

## 🧭 El menú {: #menu }

A la izquierda de la pestaña, como en **Configuración global**, un menú elige lo que muestra la página:

- **Todos**, cada plugin una vez, bajo su familia (las tarjetas de configuración compartida no se repiten aquí: están en **Compartida**, y un plugin que lee una de ellas enlaza a esa tarjeta);
- **Por configurar**, solo los plugins a los que todavía les falta algo (aparece cuando hay alguno);
- una familia: **Precios**, **Tipos de cambio**, **Importaciones** (los plugins de importación de brókeres, con el icono de Transacciones), **Herramientas**, **Perfil de activo** y **Compartida** (una tarjeta de configuración que comparten varios plugins, como la [cuenta de CoinGecko](coingecko-key.md)).

Cada entrada muestra cuántos plugins contiene; un punto ámbar marca una familia con un plugin por configurar. En un teléfono, el menú es la lista **Categoría** encima de la página. **Abrir** en la fila de configuración compartida de un plugin la muestra incluso cuando el menú la oculta.

### 🔎 Búsqueda {: #search }

El campo **Buscar plugins o configuración** situado encima de las tarjetas conserva las tarjetas que contienen **todas las palabras** que escribes, en cualquiera de sus textos: el nombre y el código del plugin, su descripción, y los nombres y descripciones de sus opciones de configuración, en el idioma de la página. Las mayúsculas y los acentos no importan; las palabras deben escribirse tal como son (*gecko*, no *geko*). Los números nunca se buscan: un recuento o un límite no es una palabra.

- *swiss* encuentra el **Banco Nacional Suizo**, cuya descripción lo dice (*svizzera* en italiano);
- *gecko daily limit* encuentra solo la tarjeta de la cuenta de **CoinGecko**: el plugin de precios de CoinGecko no tiene un límite propio.

Los números del menú siguen a la búsqueda, y sus entradas permanecen (con 0). Cuando no coincide nada, la página lo indica; dentro de una opción del menú, un enlace busca en todas las familias.

La dirección de la página conserva la opción y la búsqueda, como en `…/settings/plugins?family=fx&q=swiss`: puedes guardarla en marcadores o enviarla, y **Atrás** vuelve a la opción anterior. El enlace de la ventana *por configurar* abre la página en su plugin.

## 🧾 Un plugin, un formulario {: #form }

Cada plugin tiene su propio formulario: su icono y su nombre (una pieza de puzle cuando el plugin no tiene icono), una [insignia](#configured) que indica si puede funcionar y, después, su configuración. Cada ajuste muestra su nombre, un **\*** rojo cuando es obligatorio, de quién es —**Personal** o **Toda la instancia**— y qué hace.

- Cambia lo que necesites y luego haz clic en **Guardar** al final del formulario de ese plugin: cada plugin se guarda por separado. **Descartar** descarta los cambios que no hayas guardado.
- **Guardar** conserva todos los cambios del plugin, o ninguno: cuando uno se rechaza, no se guarda nada, y el ajuste problemático indica por qué.
- Antes de guardar, LibreFolio comprueba lo que has escrito según las reglas del plugin —un número, un número entero, un mínimo o un máximo, una longitud, una de las opciones— e indica bajo el ajuste qué está mal, por ejemplo, *Al menos 8 caracteres*. **Guardar** permanece deshabilitado hasta que se corrija.
- Un cambio guardado se muestra en el propio ajuste, sin ningún mensaje. Un plugin cuya configuración no puedes cambiar no tiene botones.

??? note "💬 Cuando un guardado no se completa"

    | Mensaje | Qué ocurrió |
    |---|---|
    | *No se guardó nada: revisa la configuración a continuación.* | Se rechazó un ajuste. Debajo: *El valor no es válido para este ajuste.*, *Solo un administrador puede cambiar este ajuste.*, *Una variable del servidor lo establece: no se puede cambiar aquí.* o *Este ajuste ya no existe: recarga la página.* |
    | *Esta configuración ha cambiado mientras tanto: se ha recargado; vuelve a guardar.* | Alguien guardó la misma configuración en el mismo momento: no se guardó nada de lo tuyo. Revisa los valores mostrados y vuelve a guardar. |
    | *Los secretos no se pueden guardar: no se puede usar la clave de esta instancia (consulta las comprobaciones de configuración).* | No se guardó nada: no se puede cifrar un secreto. Un administrador encuentra la causa en las [comprobaciones de inicio](../../admin/configuration_security/startup_checks.md#startup-checks). |
    | *No se pudo guardar la configuración.* | No hay respuesta del servidor: inténtalo de nuevo. |

---

## 👥 Configuración personal y de toda la instancia {: #personal-and-instance }

Junto a su nombre, cada ajuste indica de quién es:

| | **Personal** | **Toda la instancia** |
|---|---|---|
| **Su valor** | El tuyo: cada usuario tiene el suyo | Uno para todos en este LibreFolio |
| **Quién lo cambia** | Tú | Un administrador |
| **Quién lo ve** | Solo tú: ni siquiera un administrador | Todos; los usuarios que no son administradores lo ven en solo lectura, con *Solo un administrador puede cambiarlo.* De un secreto, solo ven si está establecido |
| **Qué cambia** | Lo que LibreFolio hace solo para ti: tus búsquedas y las comprobaciones de proveedor del diálogo de activos, como **Probar configuración** | Todo lo que hace el plugin, incluidos los precios y los tipos de cambio |

Los precios, los historiales de precios y los tipos de cambio los comparte todo el mundo, así que nunca dependen de la elección de un usuario: para ellos, un ajuste personal siempre toma el valor predeterminado del plugin.

!!! info "🛡️ Para administradores"

    Aquí cambias la configuración de toda la instancia, igual que los demás cambian la suya personal. Una opción de configuración de toda la instancia también puede venir dada por la configuración del servidor: consulta [Establecido por el servidor](#set-by-the-server) y [Configuración de plugins](../../admin/configuration_secrets/plugin_settings.md#plugin-settings) en el manual de administradores para las variables.

---

## 🔐 Secretos {: #secrets }

Algunas opciones de configuración son secretas, como una clave de API. Un secreto es de solo escritura:

- **Escríbelo y luego guarda.** Lo que escribiste se envía una vez y después se elimina de la página: a partir de entonces, el ajuste solo muestra *Establecido el* con la fecha y la hora en que se guardó, nunca el secreto en sí, ni siquiera para ti. El campo está marcado como una contraseña nueva, de modo que el navegador no lo rellena con una de tus contraseñas guardadas.
- **Reemplazar** abre el campo para un nuevo valor; **Cancelar** conserva el guardado.
- **Borrar** elimina el secreto cuando haces clic en **Guardar** (*Se eliminará cuando guardes.*); **Deshacer** lo conserva.

Los usuarios que no son administradores ven un secreto de toda la instancia como *Establecido el …* (*Establecido* cuando lo [establece el servidor](#set-by-the-server)) o *No establecido*, y nada más. LibreFolio mantiene cifrado un secreto guardado: consulta [Secretos guardados y la clave de la instancia](../../admin/configuration_secrets/plugin_settings.md#plugin-secrets).

---

## 🔒 Establecido por el servidor {: #set-by-the-server }

Un administrador también puede proporcionar un ajuste de toda la instancia mediante la configuración del servidor, con una variable de entorno. El ajuste muestra entonces su valor en solo lectura; un secreto, solo como *Establecido*, con :material-lock-outline: *Establecido por el servidor*: nadie puede cambiarlo aquí, ni siquiera un administrador. Los administradores también ven el nombre de la variable, *Establecido por la variable del servidor*, seguido de dicho nombre.

Para cambiar un ajuste así, un administrador cambia la variable y reinicia LibreFolio: consulta [Una variable bloquea el ajuste](../../admin/configuration_secrets/plugin_settings.md#plugin-variable-lock).

---

## ↩️ Volver al valor predeterminado {: #use-the-default }

Una vez que hayas guardado un valor propio en un ajuste que puedes cambiar, aparece **Usar el valor predeterminado** debajo. Elimina el valor guardado cuando haces clic en **Guardar**, y el ajuste vuelve al valor predeterminado del plugin: *El valor guardado se eliminará cuando guardes: se aplica el valor predeterminado.*, con **Deshacer**. Vaciar un campo de texto que muestra un valor guardado hace lo mismo. Un secreto no tiene valor predeterminado: **Borrar** lo elimina ([Secretos](#secrets)).

---

## ⚠️ Cuando un ajuste tiene un problema {: #problems }

| El ajuste dice | Qué ocurrió | Qué hacer |
|---|---|---|
| *La variable del servidor … no es válida: el plugin permanece sin configurar hasta que se corrija.* | La variable que lo establece contiene un valor que el ajuste rechaza, o nombra un archivo que no se puede leer. LibreFolio nunca recurre a un valor guardado ni al valor predeterminado. Los administradores ven el nombre de la variable | Un administrador corrige la variable y reinicia LibreFolio |
| *El valor guardado ya no es válido: se aplica el valor predeterminado.* | El plugin ya no acepta el valor guardado anteriormente, por ejemplo, después de una actualización | Elige de nuevo un valor y guárdalo, o déjalo: mientras tanto, se aplica el valor predeterminado |
| *Guardado, pero la clave de esta instancia no puede leerlo. Si un administrador puede restaurar la clave anterior, eso tiene prioridad; de lo contrario, vuelve a introducirlo.* | Un secreto guardado ya no se puede leer porque la clave de cifrado de la instancia ha cambiado. LibreFolio lo conserva, pero nunca lo usa | Si un administrador todavía puede restaurar la clave anterior de la instancia, eso tiene prioridad: un secreto guardado con la clave nueva quedaría ilegible una vez restaurada la clave anterior (consulta [Secretos guardados y la clave de la instancia](../../admin/configuration_secrets/plugin_settings.md#plugin-secrets)). De lo contrario, vuelve a escribir el secreto y guárdalo; para un secreto de toda la instancia, lo hace un administrador |

---

## 🚦 Configurado o por configurar {: #configured }

La insignia junto al nombre de cada plugin indica si puede funcionar:

- **Configurado**: cada ajuste obligatorio tiene un valor que LibreFolio puede usar.
- **Por configurar**: un ajuste obligatorio no tiene un valor utilizable —nunca se estableció, o es un secreto que ya no se puede leer— o una variable del servidor que establece una de sus opciones de configuración no es válida.

LibreFolio no llama a un plugin que está **Por configurar**: sus precios o tipos de cambio no se actualizan, una búsqueda indica que debe configurarse y **Probar configuración** falla con ❌ *Este proveedor debe configurarse antes de usarse*. Algunos plugins incluidos con LibreFolio no necesitan ningún ajuste para funcionar: **JustETF** y **Borsa Italiana** siempre están **Configurados**. Otros permanecen **Por configurar** hasta que se establece una clave obligatoria: **CoinGecko** (la clave de API de la cuenta), **Banxico** (el token) y **BOK** (la clave de API).

---

## 📊 Llamadas y sus límites {: #calls }

Todo plugin que llama a un servicio externo tiene un bloque **Llamadas** en su formulario, después de su propia configuración: cuántas llamadas ha hecho este LibreFolio a ese servicio y cuántas puede hacer. Tiene cinco casillas, **Minuto**, **Hora**, **Día**, **Semana** y **Mes**: cinco una al lado de otra en una pantalla ancha, tres y dos donde la tarjeta es más estrecha, una por línea en un teléfono. Cada una muestra las llamadas de la ventana actual y su límite, *412 / 2,000*, o solo las llamadas y *Sin límite*.

- **Ventanas de calendario, en UTC**: el día vuelve a empezar a las 00:00 UTC, la semana el lunes, el mes el día 1. Los recuentos se leen cuando se abre la página y después de guardar: recarga la página para ver los más recientes.
- **Los límites forman parte de la configuración de toda la instancia.** Un administrador escribe un número entero en una casilla y hace clic en **Guardar** del formulario; una casilla vacía significa sin límite. **0** detiene el plugin: no sale ninguna llamada hasta que un administrador lo cambie. Los demás usuarios ven los límites en solo lectura, con *Solo un administrador puede cambiar los límites.*
- **Una ventana llena** pone su casilla en ámbar, y una línea indica cuándo se reanuda, por ejemplo, *Límite diario alcanzado: 2,000 de 2,000. Se reanuda el 18 de noviembre a las 00:00 UTC.* (las de minuto y hora solo indican la hora). Hasta entonces, LibreFolio no hace ninguna llamada a ese servicio, y las llamadas se reanudan por sí solas.
- **Un límite establecido por el servidor** muestra su valor con un candado y, debajo de las casillas, *Mes — Establecido por el servidor* ([Establecido por el servidor](#set-by-the-server)).
- **Una variable de límite con un valor no válido** detiene el plugin: el formulario lo indica en la parte superior, en rojo, y la casilla dice *valor no válido*. La variable necesita un número entero de 0 o más, o nada: un administrador la corrige en el servidor.
- **Una cuenta compartida por varios plugins** (CoinGecko): las llamadas de todos los plugins que la usan cuentan en la cuenta, así que el bloque **Llamadas** está en la tarjeta de la cuenta, en **Configuración compartida**. El formulario de cada plugin dice *Sus llamadas cuentan en CoinGecko: el contador y los límites están allí.*, y **Abrir** trae esa tarjeta a la vista.
- **Un servicio alojado** puede establecer los límites por sí mismo: el bloque muestra entonces solo los recuentos, sin los límites, y *Límite de la instancia alcanzado: se reanuda …* cuando una ventana está llena.

---

## 🛠️ Configurar desde un activo {: #configure }

No tienes que salir de un activo para cambiar la configuración de su proveedor: **Configurar** abre el mismo formulario que esta pestaña, para ese proveedor de precios, sobre el diálogo en el que estás.

- **En el diálogo de activos** (**+ Añadir activo**, o **Editar** en un activo), en **Asignación de proveedor**: cuando el proveedor elegido tiene configuración, **Configurar** aparece junto a su enlace de ayuda :material-help-circle-outline: —en un teléfono, solo su icono :material-tune:. Cuando el proveedor todavía no puede funcionar, un triángulo de advertencia amarillo sustituye al icono de controles deslizantes en **Configurar**, con una información emergente que indica que necesita configurarse (en un panel de solo lectura, solo el triángulo, sin **Configurar**). Después de guardar, el triángulo se actualiza, y el activo que estás editando se deja tal como estaba.
- **En Búsqueda en línea**: cuando un proveedor debe configurarse antes de poder buscar, la lista de resultados comienza con una línea *… debe configurarse antes de poder buscar*, con el nombre del proveedor, y su propio botón **Configurar**. Una vez que guardas, la búsqueda se ejecuta de nuevo. Así, un proveedor que no pudo buscar nunca se confunde con uno que no encontró nada.

---

## 🔎 Preferencias de búsqueda: JustETF y Borsa Italiana {: #search-preferences }

Ambas son opciones de configuración de tipo **Personal**, y ambas muestran todo hasta que elijas lo contrario. Solo eligen qué filas enumeran tus propias búsquedas: no cambian ningún precio, ni tampoco un activo que ya tengas. Tampoco desaparece ningún instrumento: cada uno existe en todas las monedas o idiomas, así que una preferencia solo conserva una de sus filas.

| Plugin | Ajuste | Opciones | Qué cambia en **Búsqueda en línea** |
|---|---|---|---|
| **JustETF** | **Moneda preferida** | **Todas las monedas** (el valor predeterminado), 🇪🇺 EUR, 🇺🇸 USD, 🇨🇭 CHF, 🇬🇧 GBP | Con una moneda, cada fondo aparece una vez, en esa moneda. Con **Todas las monedas**, cada fondo aparece cuatro veces, una por moneda |
| **Borsa Italiana** | **Idioma preferido** | **Ambos idiomas** (el valor predeterminado), 🇮🇹 Italiano, 🇬🇧 Inglés | Con un idioma, cada instrumento aparece una vez, en ese idioma: aquel en el que aparecen su nombre y sus detalles. Con **Ambos idiomas**, primero italiano y luego inglés. El sitio web de Borsa Italiana se busca de la misma manera elijas lo que elijas |

Configúralas aquí, en **JustETF** y **Borsa Italiana**, o con **Configurar** en el diálogo de activos mientras ese proveedor esté elegido.

**CoinGecko** también tiene una **Moneda preferida**, también **Personal**, pero funciona de otra manera: su búsqueda siempre muestra cada criptomoneda una vez, en esa moneda (EUR de forma predeterminada), y esa moneda se convierte en la moneda de precio de un activo que crees a partir de un resultado. Consulta [CoinGecko](../assets/providers/coingecko.md#preferred-currency).

### 👑 La corona en los resultados de JustETF {: #crown }

👑 marca la moneda propia de un fondo, aquella en la que se calcula su NAV —no necesariamente aquella en la que operas. Siempre que un resultado la muestra, una línea al final de la lista lo indica: *👑 la moneda propia del fondo*. Con una moneda preferida, 👑 aparece solo en los fondos calculados en esa moneda: con 🇪🇺 EUR, un fondo calculado en dólares estadounidenses muestra solo 🇪🇺.

Cómo funciona la moneda de un activo de justETF: [Elegir la moneda en la búsqueda](../assets/providers/justetf.md).

---

## 🔗 Temas relacionados

- 🎛️ **[Preferencias del usuario](preferences.md)** — Idioma, moneda base, tema y guías
- ⚙️ **[Resumen de configuración](index.md)** — Cada pestaña de Configuración
- 📡 **[justETF](../assets/providers/justetf.md)** y 🇮🇹 **[Borsa Italiana](../assets/providers/borsa-italiana.md)** — Los dos proveedores con una preferencia de búsqueda
- 🔑 **[Obtener y establecer la clave de CoinGecko](coingecko-key.md)** — Una cuenta compartida: la clave que usa cada plugin de CoinGecko
- 🛠️ **[Configuración de plugins para administradores](../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Las variables del servidor, la clave de la instancia y el cifrado de los secretos
- 🧩 **[Configuración de plugins para desarrolladores](../../developer/architecture/patterns/plugin_settings/index.md)** — Cómo declara su configuración un plugin
