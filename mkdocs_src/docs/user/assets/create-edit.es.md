# ➕ Crear y editar activos

Añade un instrumento que tengas o sigas, conéctalo a un proveedor de precios y mantén sus datos correctos.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-create" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="create-modal" data-title="➕ Formulario de creación manual" alt="Modal de creación manual">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="create-wizard-modal" data-title="🧙 Formulario de autocreación del asistente de importación" alt="Crear activo desde el asistente">
</div>

## 🚀 Crear un activo {: #asset-creation-flows }

=== "Desde la página Activos"

    1. En la página **Activos**, haz clic en **+ Añadir activo**.
    2. En **Buscar en línea**, escribe un nombre, ticker o ISIN y elige un resultado: LibreFolio rellena el
       formulario, conecta ese proveedor y [comprueba sus datos](#provider-data-comparison). ¿Ningún resultado?
       Rellena el formulario tú mismo y notifica la búsqueda con [**Avísanos**](#let-us-know).
    3. Revisa los campos de abajo y haz clic en **Crear activo**.

=== "Desde una importación de bróker"

    1. En la sección **Resolver activos** del asistente de importación, elige **Crear nuevo activo** en el
       selector del valor.
    2. El formulario se abre con los códigos y nombres del informe. Si el informe no tiene nombre, **Nombre**
       empieza por el ISIN (o el ticker).
    3. Haz clic en una de las **Sugerencias** bajo **Buscar en línea** para buscar el valor, o rellena
       el formulario tú mismo. Luego haz clic en **Crear activo**.

    Si el resultado que eliges tiene el mismo nombre que uno de tus activos, LibreFolio ofrece usar ese
    activo en su lugar; **Úsalo y añade la clave** también guarda los códigos del informe en él.

Revisa estos campos antes de guardar:

- **Nombre**: obligatorio y único; aparece una advertencia si otro activo ya lo usa.
- **Tipo**: consulta [Elige el tipo de activo](#choosing-the-asset-type).
- **Unidades por precio unitario**: a cuántas unidades se refiere un precio, normalmente 1, y 100 para la mayoría
  de los bonos. Elegir un resultado de **Buscar en línea** lo establece, igual que establece el nombre: con la
  sugerencia del proveedor si la hace, con una nota bajo el campo que explica por qué
  ([Yahoo Finance](providers/yahoo-finance.md) sugiere 100 para un valor de Londres cotizado en peniques, por
  ejemplo); si no, con 100 para un **Bono** y 1 para cualquier otro tipo. También lo hace en **Editar activo**,
  sobre el valor guardado, que solo cambia cuando guardas. Escribir en el campo elimina la nota. Elegir el
  **Tipo** tú mismo deja el campo como está; para un **Bono**, una pista te recuerda que los bonos suelen
  cotizarse por 100.
- **Divisa**: la divisa en la que se cotizan los precios. Para un fondo cotizado en euros, es EUR, aunque el
  fondo esté denominado en otra divisa.

Después de guardar desde la página **Activos**, la confirmación enlaza al nuevo activo. Si el activo tiene un
proveedor, su historial de precios empieza a descargarse de inmediato.

## 🔎 Resultados de Buscar en línea {: #search-online-results }

**Buscar en línea** pregunta a todos los proveedores a la vez y ordena sus resultados a medida que llegan:
primero las fuentes **premium** (aquellas que avala tu instancia, como datos con licencia), después las de
**comunidad**, cada grupo por prioridad. Ninguno de los proveedores incluidos con LibreFolio es premium, y todos
tienen la misma prioridad: los resultados aparecen a medida que responden los proveedores, a menos que tu
administrador [cambie el orden](../../admin/configuration_accounts.md#provider-order).

Cuando la búsqueda incluyó una fuente premium, la lista tiene dos partes:

- **Premium**: los resultados de las fuentes premium o *Ningún resultado de las fuentes premium.*
- **Fuentes no premium (comunidad) · N resultados**, cerrada. Al abrirla por primera vez se muestra una
  advertencia: son fuentes de terceros, LibreFolio no avala sus precios ni sus datos, y elegir una se aplica
  solo a este activo. La sección vuelve a estar cerrada la próxima vez que abras el formulario.

### 📨 ¿No lo encuentras? Avísanos {: #let-us-know }

Cuando una búsqueda ha terminado, encuentre lo que encuentre, incluso tras un error o un tiempo de espera
agotado, la lista ofrece *¿No lo encuentras?* **Avísanos** (entre las dos partes, cuando hay dos), siempre que
la aplicación sepa adónde enviar el informe. El informe va a quien presta soporte a tu instancia. Si la lista se
ha cerrado, haz clic en el cuadro de búsqueda para volver a mostrarla; vaciar el cuadro olvida la búsqueda.

Adónde lleva el enlace depende de la dirección de soporte de tu instancia; su información emergente te dice cuál es:

| Dirección de soporte | Qué hace **Avísanos** |
|---|---|
| Una dirección de correo electrónico | Tu aplicación de correo abre un mensaje con el asunto y los detalles ya rellenados |
| Una página web | La página se abre en una pestaña nueva con el asunto y los detalles en su dirección, para que un formulario de soporte pueda rellenarse solo. Los detalles también se copian, listos para pegar allí; un mensaje confirma la copia o indica que falló |
| Ninguna (la opción predeterminada), en una instancia autoalojada | Se abre una nueva incidencia de GitHub en una pestaña nueva, ya rellenada. Es **pública**: revísala antes de enviarla |

El enlace falta, incluso con una dirección de soporte, cuando la aplicación no pudo leer la configuración de tu
instancia; al recargar la página se vuelve a intentar.

Los detalles están en inglés: el texto que buscaste; cada proveedor consultado y su resultado (cuántos
resultados, *sin respuesta* o un error, con su código cuando lo tiene; nunca el mensaje del error); los
identificadores que ya están en el formulario, y su divisa y tipo, a menos que sigan siendo los valores
predeterminados de un formulario nuevo y vacío (tu divisa base y Acción); tu versión de LibreFolio, el perfil de la
instancia y el idioma de la aplicación. Cuando editas un activo, los detalles por tanto incluyen los identificadores
propios del activo (ISIN, ticker…), su divisa y su tipo, tal como los muestra el formulario. Nunca incluyen quién
eres, una dirección de correo electrónico, la dirección de tu instancia ni ningún dato de cartera. Tú envías el
informe, desde tu propio dispositivo: nunca pasa por el servidor de LibreFolio.

## 🗂️ Elige el tipo de activo {: #choosing-the-asset-type }

El campo **Tipo** abre un menú con búsqueda de
[tipos de activo](../../financial-theory/instruments/asset-types/index.md). **ETF** y
**Crowdfunding** son familias: abre una para ver primero su miembro genérico (**ETF**, **Crowdfund**),
y después los específicos, como **ETF de renta variable** o **Crowdfunding inmobiliario**. Escribe unas letras para
buscar en ambos niveles, por nombre o por código (por ejemplo, `etf_bond`).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="type-picker-open" alt="Menú de tipos con la familia ETF desplegada, cada tipo específico de ETF mostrando su icono compuesto">
</div>

!!! note "Un activo con transacciones no puede convertirse en un Índice"

    **Índice** sirve para un índice de referencia que sigues, no para uno que negocias: no se puede registrar una
    transacción contra un Índice. Por tanto, un activo que ya tiene transacciones no puede cambiarse a ese
    tipo, ni en este formulario ni en [el editor para varios activos](#bulk-edit): se rechaza el guardado y
    se indica por qué. Un Índice que ya contiene transacciones se deja tal cual.

**Buscar en línea** suele establecer un tipo general, como **ETF**. Si sabes qué contiene el fondo, refínalo, por
ejemplo a **ETF de renta variable**: entonces su insignia e icono muestran qué contiene. Una
[comprobación posterior con los datos del proveedor](#provider-data-comparison) conserva tu elección.

## 🔌 Conecta un proveedor de precios

Elegir un resultado de **Buscar en línea** conecta su proveedor por ti. Para configurar uno a mano, despliega
**Asignación de proveedor** (desmarca primero **Sin proveedor** si está marcado):

1. Elige el **Proveedor** y luego introduce el **Identificador**, su **Tipo de identificador** y cualquier configuración
   que pida el proveedor.
2. Haz clic en **Probar configuración**: LibreFolio obtiene un **Precio actual** y unos días de
   **Historial**. ⚠️ significa que el proveedor no ofrece esos datos o no tiene ninguno ahora mismo (CSS Scraper
   no tiene historial, por ejemplo); la prueba aun así se supera. ❌ es un error: revisa el identificador y
   la configuración. Cuando **Historial** responde, ⚠️ incluido, una nota recuerda que la prueba solo lee
   los últimos días: un activo nuevo recibe todo su historial de precios al crearse.

⚠️ *En pausa por demasiadas solicitudes hasta …* significa que el proveedor ha rechazado las solicitudes de
LibreFolio porque había demasiadas: LibreFolio no vuelve a intentarlo hasta la hora indicada, en tu hora local,
con la fecha si la pausa termina otro día. Puede que tu configuración sea correcta, por lo que la prueba se supera
igualmente. Cuando no se conoce el final de la pausa, ves *Demasiadas solicitudes: inténtalo más tarde*.
Mientras tanto, la lista de Activos y la página del activo siguen mostrando el último precio guardado.

Un activo tiene como máximo un proveedor; marca **Sin proveedor** si vas a introducir sus precios tú mismo. Consulta
[Proveedores](providers/index.md) para ver qué ofrece cada uno.

## ⚖️ Comprueba los datos del proveedor {: #provider-data-comparison }

LibreFolio compara los detalles del proveedor con tu formulario después de que elijas un resultado de **Buscar en
línea**, y cuando haces clic en **Preguntar al proveedor**: en la parte superior de **Detalles del activo** para
todo, o junto a **Identificadores** solo para los códigos. Necesita un proveedor y un identificador.

- Los campos vacíos se rellenan, y los códigos adicionales del proveedor se añaden a **Otros identificadores**.
- *Todos los datos coinciden con el proveedor* significa que no hay nada que revisar.
- Cualquier diferencia abre el diálogo **Comparación de datos del proveedor**.

La descripción, los sectores y los países no se comparan aquí: pertenecen al perfil del activo, que rellenan sus
enriquecedores (consulta [Configura la descripción, los sectores y los países](#set-sector-and-country-distributions)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="El diálogo Comparación de datos del proveedor sobre el formulario Añadir activo: la fila TICKER preguntando qué código es el principal, con el código del proveedor elegido sobre el ya guardado, que se conserva como alternativo; la fila Tipo con sus valores actual y del proveedor como insignias de icono; y Seleccionar todo, Deseleccionar todo, Cancelar y Aplicar seleccionados">
</div>

Cada fila del diálogo muestra tu **Valor actual** junto al **Valor del proveedor**, y empieza marcada:

1. Desmarca las filas en las que quieras conservar tu valor (**Seleccionar todo** y **Deseleccionar todo** ayudan).
2. En una fila de identificador, elige el código principal; el otro se conserva en **Otros identificadores** (consulta
   [Editar identificadores](#one-instrument-several-codes)). Se propone el código del proveedor, ya que normalmente es
   el cotizado.
3. Haz clic en **Aplicar seleccionados**, que cuenta las filas que aceptas (por ejemplo, *Aplicar seleccionados (2/3)*),
   o en **Cancelar** para no cambiar nada.

Los valores aceptados solo rellenan el formulario: se guardan cuando guardas el activo.

- **Se conserva tu tipo refinado.** Borsa Italiana, por ejemplo, informa todos los instrumentos de ETFplus como
  **ETF** simple: si elegiste **ETF de renta variable**, eso cuenta como coincidencia y no aparece ninguna fila (lo mismo
  ocurre con **Crowdfunding**). Un tipo *más específico* que el tuyo sí se sigue ofreciendo.
- **Cada pregunta se hace una vez.** Cuando un resultado de búsqueda trae un ISIN (u otro código) distinto del que hay
  en el formulario, LibreFolio pregunta primero cuál es el principal, y la comparación no vuelve a preguntarlo.
- **Las unidades por precio unitario se proponen, nunca se rellenan.** Una comprobación de todo (tras elegir un
  resultado de búsqueda, o con **Preguntar al proveedor** en la parte superior de **Detalles del activo**) las compara
  con la sugerencia del proveedor o, si no hay ninguna, con 100 para un bono y 1 para cualquier otro tipo (el tipo que
  propone el proveedor, si propone otro). Una diferencia aparece como una fila marcada en **Detalles del activo**, con
  una nota que indica el motivo: la sugerencia del proveedor, o que los bonos suelen cotizarse por 100 (una fila que
  propone el 1 habitual no tiene ninguna). Desmárcala para conservar tu valor. Si una comprobación vuelve sin la
  sugerencia del proveedor (por ejemplo, porque tardó demasiado), la que dio antes para el mismo proveedor e
  identificador, en el resultado de búsqueda o en una comprobación anterior, sigue contando: LibreFolio no propone
  deshacerla.

## 🛠️ Edita un activo {: #editing-an-asset }

En la [página de detalle](detail/index.md) del activo, haz clic en **Editar** (✏️), cambia lo que necesites en el
formulario **Editar activo** y haz clic en **Guardar cambios**.

### 💱 Cambiar la divisa {: #changing-the-currency }

Siempre se permite una nueva **Divisa**, pero los precios y los eventos se guardan en la divisa en la que se
cotizaron, así que los antiguos no pueden quedarse junto a los nuevos. Cambiar la divisa elimina parte de lo que
está guardado para el activo y conserva el resto:

| Guardado para el activo | Después del cambio |
|----------------------|------------------|
| Su **historial de precios** | Eliminado |
| Sus **dividendos, intereses y otros eventos**, los que introdujiste y los que generó el proveedor | Eliminados |
| Tus **transacciones** | Siempre **conservadas**. Las vinculadas a un evento eliminado se quedan, pero pierden ese vínculo |
| Sus **desdoblamientos** | **Conservados**, y también las transacciones vinculadas a ellos: los ajustes de un desdoblamiento conservan su vínculo y su coste |

Los desdoblamientos son una proporción, no una cantidad de dinero, así que significan lo mismo en cualquier divisa.

Antes de guardar nada, el formulario pregunta al servidor qué se eliminaría. Si no se puede leer la respuesta, el
formulario muestra el error y no guarda nada. Si no se eliminaría nada (el activo aún no tiene precios, eventos ni
transacciones vinculadas), el cambio simplemente se guarda. Si se eliminaría algo, un único diálogo **Cambiar la
divisa del activo** lo enumera:

- los **puntos de precio** que se eliminarán, con el periodo que cubren;
- los **eventos manuales** y los **eventos generados por el proveedor** que se eliminarán;
- las transacciones que **pierden su vínculo con un evento eliminado** (las transacciones en sí se conservan);
- los **eventos de desdoblamiento** que se conservan, con las transacciones vinculadas a ellos.

No se elimina nada hasta que haces clic en **Eliminar y cambiar la divisa**; **Cancelar** deja el activo como estaba.
El diálogo también te permite descargar primero una **copia de seguridad** de los precios y de los eventos (CSV o JSON),
cuando hay alguno.

Después del cambio, si el activo tiene un proveedor y tenía precios, se vuelven a descargar del proveedor, desde la
fecha más antigua que tenías, en la nueva divisa. Sin proveedor, vuelves a importar tú mismo los precios. Las
transacciones que perdieron el vínculo con un evento se pueden volver a vincular de una vez: consulta
[Revincular eventos](../transactions/index.md#relink-events).

Cambiar o quitar el proveedor tiene sus propias reglas, más abajo.

### 🔄 Cambiar o quitar el proveedor {: #changing-or-removing-the-provider }

Algunos cambios de proveedor descartan datos que LibreFolio tenía guardados. Antes de guardar, el formulario pregunta
al servidor qué se eliminaría y, si se eliminaría algo, muestra **una** confirmación con las cifras. No se elimina nada
hasta que confirmas; **Cancelar** deja el activo como estaba.

| Qué cambias | Qué se elimina |
|-----------------|-----------------|
| Nueva configuración para un plan de [inversión programada](providers/scheduled-investment.md) | Todos los precios del activo y los eventos que generó el plan: se vuelven a generar con la nueva configuración |
| Otro proveedor, cuando el activo estaba en un plan de inversión programada | Lo mismo: todos los precios y los eventos que generó el plan; después, el nuevo proveedor proporciona el historial |
| **Sin proveedor** | Los eventos que generó el proveedor (sus dividendos, desdoblamientos o cupones). Los precios que ya tienes se **conservan** |
| Otro proveedor en línea, o nueva configuración para uno en línea (Yahoo Finance, justETF…); un primer proveedor para un activo que no tenía ninguno | Nada, y no se hace ninguna pregunta |

Por ejemplo, al cambiar de un plan a Yahoo Finance se pregunta:

> El historial de este activo se generó con inversión programada. Cambiar a Yahoo Finance
> elimina 1.240 puntos de precio y 6 eventos generados por el proveedor. 3 transacciones pierden su
> vínculo con un evento eliminado (las transacciones en sí se conservan). […] Los eventos manuales se conservan.
> Esto no se puede deshacer. ¿Continuar?

Qué significa el diálogo:

- **Los puntos de precio y los eventos** se cuentan tal como están guardados ahora mismo. Los precios incluyen los que
  introdujiste tú mismo, cuando cambia la configuración o el proveedor de un plan; con **Sin proveedor** se conservan.
- **Las transacciones nunca se eliminan.** Una transacción que registraste contra un evento eliminado, como un
  dividendo o un cupón, se queda en tu cartera pero pierde su vínculo: su campo **Evento vinculado** queda vacío. El
  diálogo cuenta todas esas transacciones, incluidas las de brókers que no puedes ver, y no las nombra.
- **Los eventos que añadiste tú mismo se quedan**, con sus vínculos.
- Si no se perdería nada, o no se pudo obtener el recuento, el formulario guarda sin diálogo.

⚠️ **Hay un caso que se rechaza.** Si un desdoblamiento generado por el proveedor tiene ajustes vinculados sin un
[coste de compra](../transactions/form.md), no se realiza el cambio ni la eliminación: sin el desdoblamiento, esas unidades
contarían como compradas a un precio desconocido. El formulario muestra el mensaje en lugar del diálogo, nombra el
desdoblamiento por su fecha y el resto de tu edición se guarda. Asigna un coste de compra a esos ajustes y vuelve a cambiar el
proveedor.

## 🏷️ Editar identificadores {: #one-instrument-several-codes }

Un mismo valor puede tener varios códigos. LibreFolio mantiene **un solo activo** con todos ellos, en
**Más información** del formulario del activo:

- **Identificadores**: los códigos principales, uno por tipo (ISIN, ticker…). **Añadir identificador** añade una fila y
  **Preguntar al proveedor** los obtiene. Marca varias filas y **Eliminar**, con su número, aparece junto al título
  de la sección; pregunta antes de quitarlas.
- **Otros identificadores**: cualquier código adicional o etiqueta del bróker. Escribe uno y pulsa Intro, coma, punto y coma
  o Tab. Estos códigos son buscables y ayudan a reconocer el activo en importaciones posteriores.

!!! tip "Mantén el código cotizado como ISIN principal"

    Un precio es el valor de la última negociación, así que solo un código negociable tiene precio. Pon ese código en
    **ISIN** y todo lo demás en **Otros identificadores**, o ningún proveedor podrá poner precio al activo.

### 🏛️ Bonos del Estado italianos para particulares (BTP Valore, BTP Più, BTP Italia)

Estos bonos se suscriben con un ISIN y se negocian con otro:

| Fase | Código | Qué hace |
|---|---|---|
| Suscripción en la emisión | el ISIN "CUM" | Da derecho a la **prima de fidelidad** si mantienes el bono hasta el vencimiento. **No es negociable**, así que ningún proveedor lo cotiza |
| Mercado secundario | un ISIN diferente | Se negocia libremente y está **cotizado**: este es el que tiene precio |

Para vender antes del vencimiento, el bono se convierte al código de mercado. Mantén ambos códigos en un solo activo:

1. Pon el **ISIN de mercado** en **ISIN**.
2. Pon el **ISIN CUM** en **Otros identificadores**.
3. Registra la **prima de fidelidad**, cuando se pague, como una transacción de tipo **Interés** sobre ese activo.
   Esto también funciona después del vencimiento: un activo desactivado sigue siendo seleccionable.

Cuando una importación trae el código CUM para un activo que ya tiene el de mercado, LibreFolio pregunta qué código
debe ser el principal y conserva el otro en **Otros identificadores**.

## 🗺️ Configura la descripción, los sectores y los países {: #set-sector-and-country-distributions }

La descripción y los desgloses sectoriales y geográficos forman parte del **perfil** del activo. Los
enriquecedores del activo los rellenan cuando pueden; para otros activos, configúralos tú mismo. Los desgloses
alimentan los gráficos de asignación del panel y la exportación IA. Para elegir los enriquecedores (el botón
**Enriquecedores** junto a **Preguntar al proveedor**) y para el resto del perfil, consulta [Perfil](detail/profile.md).

- **La descripción** es el campo **Descripción** del formulario del activo. Lo que escribes ahí se guarda con el
  activo, como un cambio en su perfil.
- **Los sectores y los países** están en la ventana **Datos del perfil**:
    - en el formulario del activo, haz clic en la fila **Datos del perfil**, bajo la descripción. La ventana se abre sobre el formulario;
      **Conservar los cambios** devuelve tus cambios al formulario, que los guarda con el activo,
      y la fila los cuenta hasta entonces;
    - en la página del activo, haz clic en **Editar datos** en la pestaña **Perfil**. Allí **Guardar todo** los guarda
      de una vez.

En la ventana, **Distribución sectorial** y **Distribución geográfica** muestran cada una una fila por sector
o país, con su peso en porcentaje.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Distribución sectorial" alt="Editor de distribución sectorial en la ventana Datos del perfil">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Distribución geográfica" alt="Editor de distribución geográfica en la ventana Datos del perfil">
</div>

- **Añadir sector** / **Añadir país** añade una fila: elige la entrada y luego escribe su peso.
- El **Total** se vuelve verde al 100 %, ámbar cuando falta algo y rojo cuando te pasas.
- **Cuadrar al 100 %**, una acción de fila, traslada toda la diferencia a esa fila. Marca varias filas y la
  barra de la fila de título de la sección ofrece **Cuadrar** con su número: reparte la diferencia entre ellas, en proporción
  a sus pesos. Con un total del 100 % no hay diferencia y no aparece.
  **Eliminar** en la misma barra quita las filas marcadas, después de preguntar.
- **Quitar** elimina una fila, **Preguntar a la fuente** obtiene el desglose de los enriquecedores e **Importar CSV**
  carga uno desde un archivo. Quitar la última fila borra el desglose al guardar.

### 📥 Importar una distribución desde CSV {: #importing-a-distribution-csv }

**Importar CSV** espera una cabecera `name,weight`, y luego una fila por país o sector, con los pesos en porcentaje:

```csv
name,weight
USA,60
Italy,40
```

- **Los nombres** deben coincidir exactamente, ignorando mayúsculas y minúsculas y los espacios de alrededor. Países: un código ISO
  (`IT`, `ITA`) o el nombre en tu idioma. Sectores: la clave del sector (como `Government Bonds`)
  o el nombre en tu idioma.
- **Los pesos** van de `0` a `100` y deben sumar 100 (con un margen de 0,005 puntos); cada nombre aparece
  una vez.
- La importación es **todo o nada**: una fila incorrecta la bloquea. Cuando tiene éxito, **reemplaza** toda la
  distribución.

!!! warning "Comas decimales"

    El separador, `,` o `;`, se lee de la cabecera. Con `,`, la fila `Italy,12,5` se lee silenciosamente
    como `12`. Usa `;` en todo (`name;weight`, luego `Italy;12,5`), entrecomilla el valor
    (`Italy,"12,5"`) o escribe `Italy,12.5`.

## 🧺 Editar varios activos a la vez {: #bulk-edit }

Para dar el mismo tipo, estado o enlace a todo un grupo de activos, selecciónalos en lugar de abrir cada uno.

1. En la página **Activos**, cambia a la vista de **tabla** y marca los activos. Pueden estar en cualquiera de
   las tres tablas (los tuyos, los de otros usuarios y los seguidos); la selección los suma. La vista de tarjetas
   no tiene selección.
2. En la barra de selección que aparece en la parte inferior de la pantalla (permanece ahí mientras haya filas seleccionadas, también después de guardar), haz clic en **Editar seleccionados (N)** (en una pantalla estrecha el botón solo dice **Editar**). La ventana **Editar N activos**
   se abre en el paso **Campos**.

### 🧩 Paso 1: Campos {: #bulk-edit-fields }

Cada campo empieza en **Dejar como está** e indica lo que tienen ahora los activos seleccionados, con recuentos: los
tipos como insignias (*ETF ×3*, *ETF de renta variable ×1*…, los tres primeros y **+N** cuando hay más de
cuatro), las unidades, **Activo** e **Índice de referencia** como *Sí ×4* y *No ×1*, cuántos activos tienen un
icono y cuántos enlaces diferentes. Los campos están en dos zonas:

- **Detalles y clasificación**: **Icono** (haz clic en el círculo para elegir uno), **URL del usuario** y **Tipo**, el mismo menú que en [el formulario del activo](#choosing-the-asset-type).
- **Precio y estado**: **Unidades por precio unitario** (un número entero desde 1), **Activo** e
  **Índice de referencia** (los dos últimos) con tres opciones: **Dejar como está**, **Sí**, **No**.

Un campo que tocas recibe una etiqueta **modificado**, una línea que indica para cuántos activos cambia
(*Cambios para 4 de 5 · 1 ya lo tiene*) y su propio **Deshacer**, que lo devuelve a **Dejar como
está**; **Deshacer todo**, en la barra de título, lo hace para todos los campos. El valor que eliges es el mismo para
todos los activos, y **solo se envía lo que cambia**: un activo que ya lo tiene queda fuera.

!!! note "Quitar un icono o un enlace"

    Una **URL del usuario** vacía, o ningún icono elegido, significa **Dejar como está**. Para quitar un icono o un enlace
    a los activos que lo tienen, usa **Quitar icono** o **Quitar URL**: un activo que no lo tiene se deja como está, y el resumen
    solo enumera los activos que cambian. Elegir un icono deshace una eliminación de icono; para un enlace, pulsa el botón
    otra vez (el campo está desactivado mientras tanto) o usa **Deshacer**. El nombre, la divisa, los identificadores y el proveedor
    no están en esta ventana, ni tampoco la descripción y las distribuciones sectoriales y por país: usa el
    [formulario propio del activo](#editing-an-asset).

**Continuar al resumen** se activa en cuanto al menos un activo vaya a cambiar. Un valor de unidades que no sea un
número entero desde 1 muestra un error y lo mantiene desactivado.

### ⚡ Validar ahora {: #bulk-edit-validate }

**⚡ Validar ahora** es opcional: pregunta a LibreFolio qué ocurriría, sin guardar nada, y muestra la respuesta en la
parte superior de la ventana. Cuando no encuentra nada, no aparece nada.

- 🟥 **Los bloqueos** van primero. El que existe hoy: **"Índice" no acepta transacciones**, con los activos que las tienen y cuántas. El campo recibe una etiqueta **bloqueado**. Mientras haya un bloqueo, no se puede guardar nada.
- 🟧 **Las advertencias** nunca impiden el guardado. La que existe hoy es un **cambio de familia**, por ejemplo crowdfunding → ETF: está permitido, pero es poco habitual. Un activo que está bloqueado tampoco recibe una advertencia.

Cada aviso ofrece **Quitar de la edición**, que saca esos activos de este cambio (sus etiquetas se quedan en la lista,
tachadas, y la tabla detrás de la ventana no se toca), y una advertencia ofrece además **Está bien**, que la cierra
definitivamente. Cambiar cualquier campo, o los activos, descarta la respuesta, porque se refería a otra cosa.

### 📋 Paso 2: Resumen {: #bulk-edit-summary }

**Continuar al resumen** ejecuta la misma comprobación por sí solo y muestra qué cambiará: cuántos activos
cambian, cuántos por campo, y una tabla, una fila por activo, **antes → después**, con *ya …* donde el activo ya
tiene el valor. Una advertencia aún abierta pone su fila en ámbar; un bloqueo, en rojo, y desactiva **Guardar**. En
un teléfono, cada activo es una tarjeta en lugar de una fila de tabla.

**Atrás** vuelve a los campos tal como los dejaste. **Guardar N activos** envía todo a la vez, y el guardado es
**todo o nada**:

- Si todos los activos pasan, un mensaje indica cuántos activos y qué campos se actualizaron, y la lista se recarga.
  La ventana permanece abierta en el resumen con un **✓ Guardado** verde junto a los botones (**Cancelar** pasa a ser
  **Cerrar**) y tu selección se mantiene, así que puedes ir **Atrás** y cambiar los mismos activos otra vez; la
  comprobación desaparece en cuanto lo hagas.
- Si uno no pasa (por ejemplo, porque se eliminó mientras tanto), **no se guarda nada**: el resumen se queda,
  un aviso rojo dice *no se cambió ningún activo* y nombra el que lo impidió. Sácalo de la edición y guarda el resto, o vuelve atrás.

Cerrar la ventana sin guardar no cambia nada y mantiene tu selección.

## 🧲 Fusionar activos duplicados

Si el mismo instrumento acabó como dos activos, cada uno contiene parte de su historial. Para integrar uno en el
otro:

1. En la página **Activos**, usa **Fusionar con…** en el activo que deba desaparecer: el botón de su tarjeta, o el menú del clic derecho en la tabla.
2. Elige el activo que se conservará (también los inactivos) y haz clic en **Continuar**. En un día en el que ambos
   tengan precio, prevalece el precio del activo conservado; también prevalece su proveedor de precios, si tiene uno.
3. Lee **Qué se mueve**: los recuentos exactos de transacciones, precios y eventos. Cuando ambos activos
   tengan un código diferente del mismo tipo, elige el que deba ser el principal.
4. Haz clic en **Fusionar y eliminar**. El primer activo se elimina; esto no se puede deshacer.

No se pierde ningún identificador: cada código del activo eliminado rellena un campo vacío del conservado o se añade
a sus **Otros identificadores**. Los eventos idénticos se fusionan.

Durante una importación, cuando dos de tus activos llevan el ISIN de un mismo valor, su tarjeta **Resolver activos** dice
*Dos activos guardados coinciden con este valor* y ofrece **Fusionar**. La coincidencia de nombres por sí sola nunca lo
activa.

## 🔗 Relacionado

- 📊 **[Página de detalle del activo](detail/index.md)** — Consulta y analiza los datos del activo
- 👤 **[Perfil](detail/profile.md)** — El perfil del activo y sus enriquecedores
- 🔌 **[Proveedores](providers/index.md)** — Proveedores de precios disponibles
- 🧬 **[Identidad del activo](../../developer/frontend/components/features/asset-identity.md)** — Para desarrolladores: cómo funcionan los identificadores, las comparaciones con proveedores y las fusiones
