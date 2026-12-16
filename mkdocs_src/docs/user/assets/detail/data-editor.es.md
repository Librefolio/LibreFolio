# ✏️ Editor de datos

El editor de datos te permite corregir y completar a mano los datos de un activo: sus precios diarios y sus eventos, como los dividendos. Úsalo para corregir un precio erróneo de un proveedor, añadir el historial de un activo que no lo tenga, rellenar un hueco o registrar un evento que el proveedor haya pasado por alto.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-editor" alt="Editor de datos del activo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🛠️ Editar precios y eventos

1. En el modo **Precios**, haz clic en **✏️ Editar precios y eventos** en la esquina superior derecha del gráfico. El editor se abre debajo del gráfico, con una pestaña **Precios** y otra **Eventos**.
2. Cambia lo que necesites:
    - **Añadir fila** añade una fila en una fecha libre: cambia la fecha si es necesario y luego rellena los valores.
    - Haz clic en una celda para editarla.
    - **Eliminar**, en el menú **⋮** de una fila, marca la fila para eliminarla. **Deshacer**, en el mismo menú, recupera una fila eliminada y también descarta los cambios de una fila editada o nueva. Marca varias filas para eliminarlas juntas: la barra superior de la tabla ofrece **Eliminar** con el número de filas que marca (una fila ya marcada no se cuenta de nuevo).
    - **Importar CSV** carga muchas filas a la vez ([más abajo](#import-from-csv)).
    - **Exportar** abre una ventana en la que eliges el formato de archivo y descarga los precios del activo (en la pestaña **Precios**) o sus eventos (en la pestaña **Eventos**) como archivo de copia de seguridad.
3. Haz clic en **Guardar (n)**, donde *n* cuenta tus cambios, o en **Cancelar** para descartarlos. Ambos cierran el editor y vuelven a mostrar los demás paneles; ✕ también lo hace, sin guardar.

Hasta que guardes, los precios nuevos y modificados se muestran en el gráfico como una línea morada. Un precio guardado fuera de las fechas en pantalla amplía estas para incluirlo.

---

## 💰 Pestaña Precios

- **Cierre** es obligatorio y debe ser mayor que 0; **Apertura**, **Máximo**, **Mínimo** y **Volumen** son opcionales, de 0 en adelante, y el borrador de una celda borra su valor. LibreFolio no guarda precios negativos: una fila con un precio negativo, que solo puede provenir de un archivo importado, no se guarda y cuenta como omitida.
- Los precios están en la divisa del activo, indicada junto a las pestañas (*Precios en USD*).
- Las **filas obsoletas** son días sin un precio propio, rellenados con el último conocido. Cuando las hay, aparecen un recuento ⚠️ y un interruptor: actívalo para ocultarlas.
- **Se indica el precio que el servidor rechaza.** Si rechaza algunos de tus precios, como un cierre por encima del **Máximo** de la fila o por debajo de su **Mínimo**, guarda los demás. Un aviso indica entonces hasta cinco fechas rechazadas, cada una con su motivo, y cuenta el resto; el aviso permanece visible durante 20 segundos para que puedas anotarlas y volver a introducirlas. Si rechaza todo el guardado, por ejemplo porque una fecha es posterior a mañana, no se guarda nada: el mensaje explica por qué y el editor permanece abierto con tus cambios.

---

## 📅 Pestaña Eventos

Cada fila tiene un **Tipo** (Dividendo, Interés, Desdoblamiento, Ajuste de precio o Vencimiento), un **Importe** en la divisa del activo (por acción en el caso de un dividendo, el ratio en el caso de un desdoblamiento) y **Notas** opcionales. Consulta [Eventos de activos](events.md) para saber qué hace cada tipo.

- **Los eventos de un proveedor son de solo lectura**: una edición se sobrescribiría en su siguiente sincronización. Puedes eliminar uno, pero el proveedor lo vuelve a añadir en su siguiente sincronización; para quitarlo definitivamente, cambia la configuración del proveedor del activo.
- **Editar uno de tus eventos cambia ese evento**, incluido su **Tipo**: no se añade un segundo evento. Una transacción vinculada a él sigue vinculada y se lee según el nuevo tipo: un **Ajuste** vinculado a un desdoblamiento, por ejemplo, deja de contar como desdoblamiento en cuanto el evento pasa a ser un Ajuste de precio.
- **Los cambios de tus eventos se guardan todos juntos, o ninguno.** Las eliminaciones, ediciones y filas nuevas van en un solo paso, primero las eliminaciones. Si se rechaza algo, no se almacena ningún cambio de evento, incluidas las eliminaciones: *Error al guardar: …* te dice por qué, en tu idioma, y tus cambios permanecen en el editor para que los corrijas. Los cambios de precios del mismo guardado se almacenan igualmente, ya que los precios se guardan primero.

Se rechaza un guardado, con un mensaje que indica el evento problemático, cuando:

- **un evento está en una divisa distinta de la del activo**: esto proviene de una línea de CSV, que conserva la divisa con la que se escribió ([más abajo](#import-from-csv));
- **el nuevo Tipo de un evento es el que otro de tus eventos tiene en esa fecha**: intercambiar los tipos de dos eventos en un mismo guardado funciona, y también lo hace eliminar ese otro evento en el mismo guardado;
- **eliminas un evento al que está vinculada una transacción**: el mensaje indica el evento y cuántas transacciones lo usan. Quita primero el vínculo de esas transacciones;
- **cambias el Tipo de un desdoblamiento cuyos ajustes vinculados no tienen coste de compra**: sin el desdoblamiento, esas unidades contarían como compradas a un precio desconocido. El mensaje cuenta esos ajustes, incluidos los de un bróker que no puedas ver; asígnales primero un coste de compra y luego cambia el Tipo;
- **un Importe tiene demasiados dígitos**: un evento conserva como máximo 12 dígitos antes del punto decimal y 15 cifras significativas, con tantos decimales como estas permitan;
- **la proporción de un desdoblamiento no es mayor que 0**: escribe 2 para un desdoblamiento de 2 por 1, 0,5 para un contrasplit de 1 por 2;
- **un Tipo no es uno de los cinco**: esto también proviene de una línea de CSV.

---

## 📥 Importar desde CSV {: #import-from-csv }

**Importar CSV** abre una ventana en la que sueltas un archivo o pegas su texto, y cada fila se comprueba antes de importarla. La primera línea debe nombrar las columnas, en cualquier orden.

=== "Precios"

    ```text
    date;currency;close;open;high;low;volume
    2024-01-15;USD;145.50;144.00;146.20;143.80;1500000
    2024-01-16;USD;146.10;;;;
    ```

    `date`, `currency` y `close` son obligatorios: escribe la divisa del activo.

=== "Eventos"

    ```text
    date;currency;type;amount;notes
    2024-03-15;USD;DIVIDEND;1.25;Q1 payout
    2024-06-01;;SPLIT;2;2:1 split
    ```

    `date`, `type` y `amount` son obligatorios. `type` es uno de `DIVIDEND`, `INTEREST`, `SPLIT`, `PRICE_ADJUSTMENT` y `MATURITY_SETTLEMENT`: cualquier otro valor se rechaza al guardar.

    Se acepta `value` en lugar de `amount`, de modo que un archivo de eventos exportado por LibreFolio (la copia de seguridad que se ofrece cuando [cambias la divisa de un activo](../create-edit/edit.md)) se puede volver a importar, ignorando sus demás columnas. Ten en cuenta dos límites:

    - **Un evento por fecha y tipo**: las filas que comparten fecha y tipo se omiten todas como duplicados; un dividendo y un desdoblamiento del mismo día se importan juntos.
    - **Filas marcadas como `PROVIDER`**: cuando el activo tiene un proveedor, se omiten y el editor te dice cuántas; sincroniza el activo para cargarlas. Cuando el activo no tiene proveedor, se añaden como eventos propios.

    En ese archivo, una nota que empieza por `=`, `+`, `-` o `@` lleva un apóstrofo delante, para que una hoja de cálculo la muestre como texto en lugar de ejecutarla como fórmula: la importación elimina ese apóstrofo y la nota vuelve tal como era.

- Las fechas son `YYYY-MM-DD`, y los decimales pueden usar `.` o `,`.
- Un número con más de 15 cifras significativas se redondea a 15, y el contador bajo la tabla indica cuántos antes de importar (*1 valor redondeado a 15 cifras significativas*).
- Las columnas se separan con `;` o `,`; con `,`, escribe los decimales con `.`.
- Las demás columnas se ignoran, así que un archivo de precios exportado por LibreFolio se importa tal cual.
- La columna `currency` nunca se convierte. En una línea de precios tampoco se comprueba: el precio se almacena en la divisa del activo tal cual. Una línea de evento conserva su divisa, y una que esté en una divisa distinta de la del activo se rechaza al guardar; una vacía toma la del activo. Por lo tanto, antes de importar una copia de seguridad tomada antes de un cambio de divisa, convierte sus importes y escribe la nueva divisa del activo.
- Una línea de precios actualiza el precio de su fecha; una línea de evento actualiza tu evento con la misma fecha y tipo. Una línea que solo coincide con un evento de un proveedor se omite, ya que una importación nunca cambia esos; las demás se añaden. No se almacena nada hasta que hagas clic en **Guardar**.

---

## 🖱️ Saltar desde el gráfico

Con el editor abierto, haz doble clic en un punto del gráfico (o mantén pulsado en un teléfono) para saltar a esa fecha: a la pestaña **Eventos** cuando la fecha tiene un evento, a **Precios** en caso contrario.

---

## 🔗 Relacionado

- 📈 **[Gráfico interactivo](chart.md)** — Visualización del gráfico con marcadores de eventos
- 📅 **[Eventos de activos](events.md)** — Tipos de evento y sus fuentes
- 📚 **[Eventos de activos (Teoría financiera)](../../../financial-theory/instruments/asset-events/index.md)** — Análisis detallado del impacto de cada tipo de evento
- 🔌 **[Proveedores](../providers/index.md)** — Obtención automática de precios
- 🛠️ **[Componentes del editor de puntos de datos](../../../developer/frontend/components/core-ui/data-editor.md)** — Para desarrolladores: cómo el editor comprueba, combina y guarda las filas
