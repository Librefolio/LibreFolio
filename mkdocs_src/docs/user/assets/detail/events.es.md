# 📅 Eventos de activos

Los eventos de activos son cosas que le ocurren al propio activo, para todos los que lo poseen: un dividendo, un desdoblamiento, un pago de intereses. No son tus [transacciones](../../../financial-theory/instruments/transaction-types/index.md), que registran lo que ocurre en tu cartera.

---

## 📊 Tipos de evento

Cada tipo, con su efecto sobre el precio y su página de teoría:

- 💰 **Dividendo** (`DIVIDEND`) — efectivo pagado por una acción o un ETF; el precio baja aproximadamente ese importe en la fecha ex → [📖](../../../financial-theory/instruments/asset-events/dividend.md)
- 📈 **Interés** (`INTEREST`) — interés pagado por un bono, un préstamo o un depósito; el valor baja en el importe pagado → [📖](../../../financial-theory/instruments/asset-events/interest.md)
- ✂️ **Desdoblamiento** (`SPLIT`) — las unidades se desdoblan; cambia su número, no el valor total → [📖](../../../financial-theory/instruments/asset-events/split.md)
- 📊 **Ajuste de precio** (`PRICE_ADJUSTMENT`) — un cambio de valor sin movimiento de efectivo, al alza o a la baja: una depreciación, un recorte de valor, una revalorización → [📖](../../../financial-theory/instruments/asset-events/price-adjustment.md)
- 🏁 **Liquidación al Vencimiento** (`MATURITY_SETTLEMENT`) — el activo llega a su vencimiento y devuelve su capital; su valor deja de cambiar → [📖](../../../financial-theory/instruments/asset-events/maturity-settlement.md)

Los códigos entre paréntesis son los que espera una [importación CSV](data-editor.md#import-from-csv).

---

## 📈 Eventos en el gráfico

En el modo **Precios**, los eventos aparecen como marcadores en el [gráfico de precios](chart.md), cada tipo con su propia forma: un triángulo para un dividendo, un rombo para el interés, un cuadrado para un ajuste de precio, un cuadrado redondeado para el vencimiento, una flecha para un desdoblamiento. Pasa el cursor sobre un marcador para ver su fecha, tipo, importe y notas. El importe indica para cuántas unidades se cotiza el precio y, si varios eventos caen el mismo día, un solo globo los lista todos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-events" alt="Gráfico del activo con el cursor sobre un marcador de evento">
</div>

- **En otra divisa**, el importe se convierte, con el importe original debajo; un evento que no se puede convertir se oculta.
- Los **activos comparados** muestran también sus eventos, en el color de su línea.

---

## ⚙️ De dónde vienen los eventos

- **De un proveedor**, en cada sincronización: dividendos y desdoblamientos de [Yahoo Finance](../providers/yahoo-finance.md), dividendos de [justETF](../providers/justetf.md), y de la [inversión programada](../providers/scheduled-investment.md), los pagos de intereses y la liquidación final al vencimiento correspondientes a **Generar Cupón**, además de los eventos indicados en su calendario de intereses (**Agregar Evento** en el formulario del activo).
- **De ti**: en la pestaña **Eventos** del [Editor de datos](data-editor.md), uno a uno o desde un archivo CSV, o con **+ Nuevo evento** en el campo **Evento Enlazado** de una transacción ([más abajo](#new-event)).

Una sincronización actualiza los eventos del proveedor y nunca toca los tuyos. Un evento de un proveedor es de solo lectura en el editor y, si lo borras, solo permanecerá borrado hasta que el proveedor lo vuelva a enviar: para cambiar los eventos de una inversión programada, edita su calendario de intereses. Quitar el proveedor (**Sin Proveedor** en el [formulario del activo](../create-edit/edit.md)) borra sus eventos y desvincula las transacciones que estaban vinculadas a ellos (las transacciones se mantienen). El único caso en que se rechaza: un desdoblamiento generado por el proveedor al que se hayan vinculado ajustes sin coste de compra, que se convertirían en adquisiciones de coste desconocido; asígnales primero un coste.

### ✨ Nuevo evento desde una transacción {: #new-event }

**+ Nuevo evento**, en el campo **Evento Enlazado** de un dividendo, un interés o un ajuste, crea un evento para el activo de la transacción y lo vincula a la transacción. Para un dividendo o un interés, el **Importe** se propone por unidad, tal como lo guarda un evento: el cobro dividido por la cantidad que tenías al inicio de ese día, multiplicado por la base de la cotización (12,50 cobrados sobre 2.000 de nominal cotizado por 100: 12,50 ÷ 2.000 × 100 = 0,625). Si ese día no tenías nada, o si la moneda es distinta de la del activo, queda vacío; en el espacio de trabajo masivo también queda vacío cuando un borrador modifica ese activo en ese bróker. Compruébalo, es solo una propuesta. Nunca sobrescribe un evento: si el activo ya tiene uno de ese tipo en esa fecha, introducido a mano o por un proveedor de datos, no se guarda nada y la ventana muestra lo que hay bajo *Este evento ya existe*. Para cada evento: su tipo, fecha, importe y notas, de dónde viene y cuántas transacciones están vinculadas a él. Después elige:

La ventana solo ofrece los eventos que ese tipo de transacción puede vincular: un dividendo acepta un dividendo, un interés acepta un interés o un vencimiento, un ajuste acepta una división o un ajuste de precio.

- **Usar este** — vincula ese evento a la transacción y no cambia nada más.
- **Editar este** — solo para un evento introducido a mano: la ventana pasa a ser *Editar evento para …*, rellenada con los valores de ese evento. Cambia lo que necesites y haz clic en **Guardar**: ese mismo evento se actualiza, también para las transacciones ya vinculadas a él, y esta transacción se vincula a él.
- **Cancelar** — vuelve al formulario, con lo que hayas escrito (el **Cancelar** de abajo cierra la ventana).

Un evento de un proveedor de datos ofrece solo **Usar este**, con una nota: el proveedor actualiza sus propios eventos. No hay forma de añadir desde aquí un segundo evento del mismo tipo en la misma fecha. En el [Editor de datos](data-editor.md), en cambio, una fila nueva o una línea CSV en la fecha y el tipo de uno de tus eventos actualiza ese evento.

Después de **Editar este**, el campo **Evento Enlazado** muestra el evento con sus nuevos valores.

---

## 🧮 Eventos en una inversión programada

Para una [inversión programada](../providers/scheduled-investment.md#how-value-is-calculated), los eventos forman parte del propio precio:

$$
P(d) = V_0 + I(d) - \sum \text{Interés} + \sum \text{Ajustes de precio}
$$

donde $V_0$ es el valor inicial e $I(d)$ el interés devengado hasta la fecha. Para un activo con precio de mercado, los eventos solo explican movimientos del precio, como la caída en una fecha ex-dividendo; no cambian los precios que envía el proveedor.

---

## 🔗 Relacionado

- 📈 **[Gráfico interactivo](chart.md)** — Marcadores de eventos en el gráfico
- ✏️ **[Editor de datos](data-editor.md)** — Gestión manual de eventos con importación CSV
- 🧮 **[Inversión programada](../providers/scheduled-investment.md)** — Proveedor que genera eventos a partir de calendarios de intereses
- 📚 **[Eventos de activos (teoría financiera)](../../../financial-theory/instruments/asset-events/index.md)** — Análisis detallado de cada tipo de evento
- 💸 **[Tipos de transacción (teoría financiera)](../../../financial-theory/instruments/transaction-types/index.md)** — Transacciones frente a eventos
- 🛠️ **[Eventos de activos (desarrollador)](../../../developer/backend/assets/events/index.md)** — Para desarrolladores: cómo se almacenan y actualizan los eventos
