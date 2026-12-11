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
       formulario, conecta ese proveedor y [comprueba sus datos](provider.md#provider-data-comparison). ¿Ningún resultado?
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
  ([Yahoo Finance](../providers/yahoo-finance.md) sugiere 100 para un valor de Londres cotizado en peniques, por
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
administrador [cambie el orden](../../../admin/configuration_accounts/providers.md#provider-order).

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
[tipos de activo](../../../financial-theory/instruments/asset-types/index.md). **ETF** y
**Crowdfunding** son familias: abre una para ver primero su miembro genérico (**ETF**, **Crowdfund**),
y después los específicos, como **ETF de renta variable** o **Crowdfunding inmobiliario**. Escribe unas letras para
buscar en ambos niveles, por nombre o por código (por ejemplo, `etf_bond`).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="type-picker-open" alt="Menú de tipos con la familia ETF desplegada, cada tipo específico de ETF mostrando su icono compuesto">
</div>

!!! note "Un activo con transacciones no puede convertirse en un Índice"

    **Índice** sirve para un índice de referencia que sigues, no para uno que negocias: no se puede registrar una
    transacción contra un Índice. Por tanto, un activo que ya tiene transacciones no puede cambiarse a ese
    tipo, ni en este formulario ni en [el editor para varios activos](bulk-edit.md): se rechaza el guardado y
    se indica por qué. Un Índice que ya contiene transacciones se deja tal cual.

**Buscar en línea** suele establecer un tipo general, como **ETF**. Si sabes qué contiene el fondo, refínalo, por
ejemplo a **ETF de renta variable**: entonces su insignia e icono muestran qué contiene. Una
[comprobación posterior con los datos del proveedor](provider.md#provider-data-comparison) conserva tu elección.

## 🔌 Conecta un proveedor de precios

Conectar un proveedor, comparar sus datos con el formulario, cambiarlo o quitarlo: [Conecta un proveedor de precios](provider.md#conecta-un-proveedor-de-precios).

## 🛠️ Edita un activo {: #editing-an-asset }

Cambiar los datos de un activo o su divisa: [Edita un activo](edit.md).

## 🏷️ Editar identificadores {: #one-instrument-several-codes }

Un solo activo con todos sus códigos: [Editar identificadores](edit.md#one-instrument-several-codes).

## 🗺️ Configura la descripción, los sectores y los países {: #set-sector-and-country-distributions }

La descripción y los desgloses por sector y por país: [Configura la descripción, los sectores y los países](profile-data.md).

### 📥 Importar una distribución desde CSV {: #importing-a-distribution-csv }

Cargar un desglose desde un archivo: [Importar una distribución desde CSV](profile-data.md#importing-a-distribution-csv).

## 🧺 Editar varios activos a la vez {: #bulk-edit }

Dar el mismo tipo, estado o enlace a varios activos a la vez: [Editar varios activos a la vez](bulk-edit.md).

## 🧲 Fusionar activos duplicados

Fundir un activo duplicado en el que conservas: [Fusionar activos duplicados](edit.md#fusionar-activos-duplicados).

## 🔗 Relacionado

- 📊 **[Página de detalle del activo](../detail/index.md)** — Consulta y analiza los datos del activo
- 👤 **[Perfil](../detail/profile/index.md)** — El perfil del activo y sus enriquecedores
- 🔌 **[Proveedores](../providers/index.md)** — Proveedores de precios disponibles
- 🧬 **[Identidad del activo](../../../developer/frontend/components/features/asset-identity.md)** — Para desarrolladores: cómo funcionan los identificadores, las comparaciones con proveedores y las fusiones
