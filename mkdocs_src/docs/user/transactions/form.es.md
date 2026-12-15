# 📝 Formulario de transacción

El formulario de transacción añade o edita una transacción —o un par vinculado— en el [espacio de trabajo masivo](index.md#bulk-workspace). También muestra una transacción en modo de solo lectura cuando haces doble clic en ella en una lista. Solo aparecen los campos que necesita el tipo elegido.

<div class="lf-screenshot-carousel" data-carousel="transactions" data-carousel-interval="3000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> COMPRA' alt="Compra">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> VENTA' alt="Venta">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-dividend" data-title='<img src="/LibreFolio/static/icons/transactions/dividend.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DIVIDENDO' alt="Dividendo">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-interest" data-title='<img src="/LibreFolio/static/icons/transactions/interest.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> INTERÉS' alt="Interés">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-deposit" data-title='<img src="/LibreFolio/static/icons/transactions/deposit.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> DEPÓSITO' alt="Depósito">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-withdrawal" data-title='<img src="/LibreFolio/static/icons/transactions/withdrawal.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> RETIRO' alt="Retiro">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fee" data-title='<img src="/LibreFolio/static/icons/transactions/fee.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> COMISIÓN' alt="Comisión">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-tax" data-title='<img src="/LibreFolio/static/icons/transactions/tax.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> IMPUESTO' alt="Impuesto">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-adjustment" data-title='<img src="/LibreFolio/static/icons/transactions/adjustment.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> AJUSTE' alt="Ajuste">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TRANSFERENCIA' alt="Transferencia de activos">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-fxconversion" data-title='<img src="/LibreFolio/static/icons/transactions/fx-conversion.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> CONVERSIÓN FX' alt="Conversión FX">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-cash-transfer" data-title='<img src="/LibreFolio/static/icons/transactions/cash-transfer.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> TRANSFERENCIA DE FONDOS' alt="Transferencia de fondos">
</div>

---

## ✍️ Rellenar el formulario

1. Elige el **Tipo** y después el **Bróker**, si aún no está establecido.
2. Completa la sección **Obligatorio**: la **Fecha**, el **Activo** y su cantidad cuando el tipo la tenga, y el importe en efectivo.
3. Abre **Opcional** para las **Etiquetas**, una **Descripción** o, en dividendos, intereses y ajustes, un **Evento vinculado**.
4. Haz clic en **Aplicar** para colocar la fila en el espacio de trabajo; **Guardar todo** en el espacio de trabajo la guarda.

Algunas reglas agilizan la introducción:

- **Los importes son totales** — el importe que guardas es el total pagado o recibido, nunca el precio por acción (*Importe total (no por acción)*). En una compra o una venta puedes escribir en su lugar el precio unitario: consulta [Total o precio unitario](#unit-price).
- **Escribe números positivos** — el formulario añade el signo menos donde sale dinero o unidades: el pago de una compra, las unidades de una venta, un retiro, una comisión, un impuesto. Solo la cantidad de un **Ajuste** lleva signo: positiva añade unidades, negativa las quita.
- **Comprobaciones sobre la marcha** — una vez rellenados los campos obligatorios, el formulario comprueba la entrada con tu libro mayor y las demás filas del espacio de trabajo, y enumera cualquier problema en la parte superior. Un valor que no puede leer, o con el signo incorrecto, se vuelve rojo y **Aplicar** espera: consulta [Validar ahora](#validate-now).
- **¿Falta el bróker o el activo?** — **Crear nuevo** en la lista de brókers, o **Nuevo activo** en la lista de activos, lo crea sin salir del formulario.
- **¿Falta un evento?** — **+ Nuevo evento** en el campo **Evento vinculado** crea el evento del activo y lo vincula. Si el activo ya tiene un evento de ese tipo en esa fecha, la ventana muestra ese en su lugar, sin sobrescribirlo nunca: úsalo, o edítalo si lo introdujiste a mano ([Nuevo evento desde una transacción](../assets/detail/events.md#new-event)).

??? info "📅 Fechas que el formulario rechaza o pone en duda"

    - Una fecha que no puede leer, o una en el futuro, permanece en pantalla en rojo; no se usa la fecha anterior en su lugar.
    - Las fechas de transacción pueden remontarse hasta el año 1 y llegar hasta mañana, pero el formulario en sí no pasa de hoy. Una fecha posterior a mañana se rechaza con un mensaje como *Fecha: No posterior a 2026-10-18*, cuando hoy es 17 de octubre de 2026.
    - Una fecha anterior a 1900 casi siempre es un error tipográfico: un aviso ámbar lo pregunta y **Aplicar** espera hasta que pulses **Sí, la fecha es correcta**. Cambia la fecha y vuelve a preguntar; una vez confirmada, la fecha se guarda como cualquier otra.

<div id="cost-basis"></div>

??? info "💰 Coste base de las unidades entrantes — para Ajustes y Transferencias de activos"

    Cuando un **Ajuste** añade unidades, o en el lado receptor de una **Transferencia de activos**, el formulario pregunta cuánto costaron esas unidades:

    - **Automático** — LibreFolio lo calcula como un [precio medio de compra (PMC)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md); pulsa **⚡ Validar ahora** para verlo.
    - **Manual** — lo escribes tú.

    Un **Ajuste** que quita unidades no pide coste: no tiene valor. Las unidades solo salen de la cantidad, y lo que costaron cuenta como una pérdida realizada. Para registrar una venta, usa una **Venta**.

    - **Automático** calcula el promedio en el bróker de origen de una transferencia, o en el bróker del propio ajuste. Si ese bróker no tiene ninguna unidad del activo ese día, o solo unidades cuyo coste es desconocido, no hay nada que promediar: se rechaza **Automático** y no se guarda nada. Elige **Manual** en su lugar.
    - **Manual** no puede quedar vacío ni ser negativo: la fila se marca y no se guarda nada hasta que escribas 0 o más, o cambies a **Automático**. Esto vale también al editar una transacción guardada: necesita un coste base.
    - **0** es el coste de las nuevas acciones de un desdoblamiento de acciones. Las unidades a 0 cuentan como gratuitas, no como desconocidas: un promedio **Automático** posterior en su bróker las cuenta a 0.
    - **Un regalo**: escribe 0, o lo que el donante pagó por esas unidades. El coste del donante mantiene más cerca de los valores reales el precio medio de compra y la ganancia que te pueden gravar.
    - Si falta un tipo de cambio, el enlace **Sincronizar tipos FX** lo obtiene.

---

## 🧮 Total o precio unitario {: #unit-price }

En una **Compra** o una **Venta**, y en cualquier otro tipo individual que tenga tanto una cantidad como un importe en efectivo, **Total** y **Precio unitario** junto al campo del importe indican cómo leer el número que escribiste. El formulario calcula el otro debajo del campo; lo que se guarda es siempre el **total**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-unit-price" alt="El formulario de una Compra con una cantidad de 12 y Precio unitario activado: el campo del importe contiene 83,4 y la línea de debajo dice = 1.000,80 en total" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! example "Cuando el total del bróker es distinto"

    Compraste 12 acciones a 83,40: **Precio unitario** lee *= 1.000,80 en total*. Tu bróker cobró en realidad 1.000,90: pulsa **Total** y escribe *1.000,90*; debajo lees *= 83,408333333333 por unidad*. El importe guardado es *1.000,90*.

- Al cambiar de botón se conserva el número que escribiste y se lee de la otra forma.
- El activo y la cantidad deben estar rellenados; sin ellos no se calcula nada.
- Un bono cotizado por 100 funciona tal como se lee su cotización (*= 98,55 por 100 unidades*): la cantidad se divide por el *precio por N unidades* del activo.
- Una transacción guardada se abre en **Total**, con el precio unitario calculado debajo; los botones solo aparecen mientras puedes editar.
- Los tipos sin cantidad o sin importe, las transferencias y los cambios de divisas no tienen botones, y la cuadrícula del [espacio de trabajo masivo](bulk-workspace.md) tampoco.

??? info "🔢 Cómo calcula y redondea el formulario"

    El formulario calcula al instante, sobre los dígitos exactos que escribiste, sin errores de redondeo de números en coma flotante. Los importes conservan 6 decimales y los precios unitarios 12; los empates se redondean al dígito par (*half-even*). Un valor demasiado largo se marca en rojo. El precio unitario está en la divisa del importe.

---

## ⚡ Validar ahora {: #validate-now }

**⚡ Validar ahora** siempre se puede pulsar, incluso en un formulario que acabas de abrir, y funciona igual para una transacción individual, un par de transferencia y un cambio de divisas. Examina el formulario en dos pasos, antes de que nada salga de tu ordenador:

1. **Campos obligatorios** — la fecha, el bróker, el activo y su cantidad cuando el tipo la tenga, y el importe en efectivo. Para un par, también comprueba el otro lado: el bróker receptor y la segunda fecha; y, para un cambio de divisas, ambos importes y ambas divisas.
2. **Lo que escribiste** — una fecha que no se puede leer, una cantidad o un importe que no es un número válido o tiene demasiados dígitos, un signo incorrecto (como una cantidad negativa en una compra), o la misma divisa o el mismo bróker en ambos lados.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-validate-now" alt="Un formulario de transacción nuevo tras Validar ahora: la fecha ilegible abc y la cantidad 0 en rojo, y el contador 2 campos necesitan corrección junto al botón" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Un valor **ausente** recibe un contorno rojo, uno **mal escrito** se muestra en rojo en el campo, y el foco se sitúa en el primero, contando desde arriba. Cada marca desaparece en cuanto corriges su campo.

Mientras el contador no se despeje, no se envía nada al servidor, no aparece *válido* y **Aplicar** permanece deshabilitado. Después, la siguiente pulsación consulta al servidor, que muestra *válido* o los problemas que encuentra en tu libro mayor y en las demás filas del espacio de trabajo.

---

## 📎 Gastos enlazados {: #linked-charges }

Una **Comisión** o un **Impuesto** puede enlazarse a la transacción por la que se pagó. El formulario de una Compra, una Venta, un Dividendo, un Interés, un Depósito, un Retiro o una Recompensa enumera sus gastos en **Gastos enlazados**, con **+ Comisión** y **+ Impuesto**; el formulario de una Comisión o de un Impuesto muestra **Enlazada a**.

Cómo usar ambos: [Gastos enlazados en el formulario](linked-charges/form.md).

---

## 🏷️ Tipos de transacción

La [guía de Teoría financiera](../../financial-theory/instruments/transaction-types/index.md) explica cada tipo en profundidad.

### 🧾 Transacciones individuales

| Tipo | Qué registra | Teoría |
|------|-----------------|--------|
| ![](../../static/icons/transactions/buy.png){: width="24" style="vertical-align: middle;" } **Compra** | Unidades compradas de un activo y el total pagado | [📖 Leer](../../financial-theory/instruments/transaction-types/buy-sell.md) |
| ![](../../static/icons/transactions/sell.png){: width="24" style="vertical-align: middle;" } **Venta** | Unidades vendidas de un activo y el total recibido | [📖 Leer](../../financial-theory/instruments/transaction-types/buy-sell.md) |
| ![](../../static/icons/transactions/dividend.png){: width="24" style="vertical-align: middle;" } **Dividendo** | Efectivo pagado por un activo que tienes | [📖 Leer](../../financial-theory/instruments/transaction-types/dividend-interest.md) |
| ![](../../static/icons/transactions/interest.png){: width="24" style="vertical-align: middle;" } **Interés** | Intereses recibidos, con o sin activo | [📖 Leer](../../financial-theory/instruments/transaction-types/dividend-interest.md) |
| ![](../../static/icons/transactions/deposit.png){: width="24" style="vertical-align: middle;" } **Depósito** | Efectivo que ingresas en el bróker | [📖 Leer](../../financial-theory/instruments/transaction-types/deposit-withdrawal.md) |
| ![](../../static/icons/transactions/withdrawal.png){: width="24" style="vertical-align: middle;" } **Retiro** | Efectivo que sacas del bróker | [📖 Leer](../../financial-theory/instruments/transaction-types/deposit-withdrawal.md) |
| ![](../../static/icons/transactions/fee.png){: width="24" style="vertical-align: middle;" } **Comisión** | Una comisión u otro coste, opcionalmente vinculado a un activo | [📖 Leer](../../financial-theory/instruments/transaction-types/fee.md) |
| ![](../../static/icons/transactions/tax.png){: width="24" style="vertical-align: middle;" } **Impuesto** | Un impuesto pagado, opcionalmente vinculado a un activo | [📖 Leer](../../financial-theory/instruments/transaction-types/fee.md) |
| ![](../../static/icons/transactions/adjustment.png){: width="24" style="vertical-align: middle;" } **Ajuste** | Unidades añadidas o eliminadas sin efectivo: un desdoblamiento, un regalo, una posición abierta en otro lugar | [📖 Leer](../../financial-theory/instruments/transaction-types/adjustment.md) |
| ![](../../static/icons/transactions/reward.png){: width="24" style="vertical-align: middle;" } **Recompensa** | Unidades recibidas en especie —staking, un airdrop, una acción gratuita— con su valor el día en que llegaron, que cuenta como ingreso. El formulario sugiere ese valor a partir del historial de precios del activo (el cierre de ese día, por unidad); cámbialo si la plataforma muestra otro | [📖 Leer](../../financial-theory/instruments/transaction-types/reward.md) |

### 🔗 Transacciones vinculadas {: #composite-transactions }

Una operación vinculada se registra como dos transacciones enlazadas, que el formulario muestra como una sola, con un lado **Desde** y otro **Hasta**. Cada lado tiene su propia fecha, y la flecha **Intercambiar lados** invierte la dirección. En un cambio de divisas, las dos fechas suelen coincidir: difieren cuando el bróker abona la nueva divisa otro día.

| Tipo | Qué registra | Teoría |
|------|-----------------|--------|
| ![](../../static/icons/transactions/transfer.png){: width="24" style="vertical-align: middle;" } **Transferencia de activos** | Unidades de un activo movidas entre dos de tus brókers | [📖 Leer](../../financial-theory/instruments/transaction-types/transfer.md) |
| ![](../../static/icons/transactions/cash-transfer.png){: width="24" style="vertical-align: middle;" } **Transferencia de fondos** | Efectivo movido entre dos de tus brókers, en una sola divisa | [📖 Leer](../../financial-theory/instruments/transaction-types/cash-transfer.md) |
| ![](../../static/icons/transactions/fx-conversion.png){: width="24" style="vertical-align: middle;" } **Cambio de divisas** | Una divisa convertida en otra, dentro de un mismo bróker | [📖 Leer](../../financial-theory/instruments/transaction-types/fx-conversion.md) |

Una transferencia necesita dos brókers diferentes; un cambio de divisas, dos divisas diferentes. También se pueden vincular más adelante dos filas individuales para formar un par, y volver a separar un par — consulta [Vincular o desvincular un par](index.md#link-pairs).

---

## 🔗 Relacionado

- 📋 **[Transacciones](index.md)** — la lista, los filtros y el espacio de trabajo masivo
- 📎 **[Gastos enlazados](linked-charges/index.md)** — qué son, en el formulario, en la lista y en el espacio de trabajo
- 📥 **[Importar desde el bróker](import/index.md)** — omite la introducción manual con una importación BRIM
