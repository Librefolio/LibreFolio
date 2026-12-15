# 📥 <img src="https://danskebank.fi/favicon.ico" alt=""> Danske Bank

!!! warning "Alpha — creado con un usuario, en proceso de mejora"

    Este plugin es una **primera versión**, creada a partir de las exportaciones de una única cuenta, compartidas en la
    [incidencia #26](https://github.com/Librefolio/LibreFolio/issues/26). Revisa cada fila importada. Si tus archivos
    son distintos, o una fila se importa de una forma que parece incorrecta, abre una nueva incidencia y menciona la #26.

LibreFolio importa la **cuenta de ahorro para acciones** (*osakesäästötili*) de **Danske Bank Finlandia**. El banco la divide en **dos exportaciones**, y ninguna basta por sí sola:

- los **movimientos de valores** (XLSX): operaciones, dividendos y escisiones, con cantidades y precios, pero sin depósitos, retiros ni saldo;
- el **extracto de la cuenta de efectivo** (CSV): todos los movimientos de efectivo y el saldo, pero sin cantidades.

Por eso los subes **juntos**: LibreFolio los lee como un único **conjunto de informes**, empareja cada operación con su pago y comprueba sus saldos con los del banco.

---

## 📤 Qué exportar {: #what-to-export }

| Exportación (nombre en LibreFolio) | Dónde encontrarlo en eBanking | Formato | Hasta dónde se remonta |
|:--|:--|:--|:--|
| **Movimientos de valores** (`Transactions.xlsx`) | **Sijoitukset → Tapahtumat** | XLSX | como máximo **un año** por exportación |
| **Extracto de la cuenta de efectivo** | las transacciones de la cuenta de efectivo de tu cuenta de ahorro para acciones | CSV | hasta **cinco años** |

- Movimientos de valores: **todo el año** que permite el banco.
- Extracto de la cuenta de efectivo: el mismo período, desde el día anterior a este y, idealmente, **unos días después** de su final; las operaciones se pagan unos días hábiles después de realizarse.
- El extracto de la cuenta de efectivo debe ser el **CSV** de los movimientos de la cuenta, con las columnas `Pvm`, `Saaja/Maksaja`, `Määrä`, `Saldo` y `Tila` (y `Tarkastus`), separadas por `;`. Conserva `Saldo`: LibreFolio lo compara con su propio efectivo.
- Importa los archivos **tal como se descargaron**, sin volver a guardarlos en Excel.

---

## 🧺 Sube ambos archivos juntos

1. Abre el **[Asistente de importación](../how-to/index.md)**, arrastra **ambos** archivos a **Subir**, asígnalos a tu bróker Danske Bank y haz clic en **Siguiente: Seleccionar archivos**.
2. En **Seleccionar archivos**, los dos archivos forman **una tarjeta**, ya marcada: comprueba que diga **Completo**.
3. Haz clic en **Analizar**: LibreFolio combina los dos archivos en un **archivo combinado**. Su detalle, **Emparejamiento de valores ↔ efectivo**, muestra cómo se emparejaron las operaciones con sus pagos y por qué se dejó fuera alguna fila.
4. Continúa como de costumbre hasta **Importar N transacciones**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-card" alt="Tarjeta del conjunto Danske Bank en Seleccionar archivos" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-pairing" alt="Emparejamiento de valores ↔ efectivo, en el detalle de Analizar del conjunto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Los archivos subidos juntos desde la página [Archivos](../../../files/index.md#broker-reports) o desde el formulario **Informes subidos** de un bróker también forman un conjunto.

### 🧩 Si falta un archivo

- **¿Solo has arrastrado un archivo?** **Siguiente: Seleccionar archivos** te mantiene en **Subir**, indicando la exportación que falta y su período. Arrástralo allí: se une al **mismo conjunto**.
- **¿Quieres continuar sin él?** La tarjeta muestra **Falta un archivo** y ofrece **Subir el archivo que falta**. Mientras tanto, el conjunto marcado bloquea **Analizar**: desmárcalo para importar primero tus otros archivos.
- **Los archivos subidos en momentos distintos nunca se unen.** Vuelve a subir el que falta con **Subir el archivo que falta** en la tarjeta correcta y luego elimina la copia anterior y solitaria.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-missing" alt="Tarjeta del conjunto con Falta un archivo y Subir el archivo que falta" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔀 Cómo se lee el conjunto {: #how-the-set-is-read }

Normalmente no hay nada que cambiar: **Leer como**, en el encabezado de la tarjeta, muestra **Danske Bank (detectado)**.

- **Un archivo que no pertenece al conjunto**, como un extracto de otra cuenta: elige **Quitar del conjunto** en su menú **⋮**. Pasa a **Otros archivos de este bróker**; para volver a ponerlo, elige *Danske Bank* en su columna **Plugin** de allí.
- **Un conjunto marcado solo en parte** (su casilla muestra un guion) bloquea **Analizar**: haz clic en la casilla para marcarlo entero o desmarcarlo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-read-as" alt="Tarjeta del conjunto con la lista Leer como abierta" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-file-menu" alt="Tarjeta del conjunto con el menú ⋮ de un archivo abierto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗓️ Importa al menos una vez al año

La exportación de valores solo se remonta un año, así que importa **al menos una vez al año**, y que cada nueva exportación de valores llegue hasta donde terminó la anterior. ¿Te has saltado más de un año? Ese período es un [hueco](../how-to/align-with-the-bank.md#gaps): sus depósitos, retiros, impuestos, comisiones e intereses se importan igualmente con su propia fecha desde el extracto de la cuenta de efectivo, mientras que sus operaciones se resumen en la corrección **Después del hueco**.

Los solapamientos no son problema: lo que LibreFolio ya tiene se oculta en la **Revisión** (*N ya en LibreFolio (ocultos)*) o llega desmarcado como [duplicado](../index.md#duplicate-detection).

??? info "Datos de una versión anterior"

    - **Exportaciones sin conjunto.** Una exportación subida con una versión de LibreFolio anterior a la 1.2 no se puede leer por sí sola: el asistente mantiene **Analizar** deshabilitado mientras esté seleccionada. Sube de nuevo todas las exportaciones del conjunto juntas y luego selecciona ese conjunto; las copias antiguas se pueden eliminar.
    - **Las operaciones importadas con LibreFolio 1.2** llevan el día en que se movió el dinero, no el día en que operaste, y si se importaran de nuevo contarían dos veces. Una sola vez, elimina las transacciones de Danske Bank creadas por esas importaciones, también las correcciones `gap_fix`, y vuelve a importar todo el conjunto. O importa solo desde el día siguiente al último día importado.
    - **Las operaciones importadas antes de separar las comisiones** llegan ahora con un importe distinto y contarían dos veces. Una sola vez, elimina las transacciones de Danske Bank importadas de esos archivos y luego vuelve a importar los archivos. Los depósitos, retiros, dividendos e impuestos se reconocen como antes.

---

## 📝 Qué se importa

| En tus archivos | Se importa como |
|:--|:--|
| Una compra (`Määrä` positivo) y su pago `Osto …` | **Compra** |
| Una venta (`Määrä` negativo) y su pago `Myynti …` | **Venta** |
| `Tuotto` y su abono | **Dividendo** |
| Una etiqueta cuya primera palabra es `Nosto` (p. ej. `Nosto osakesäästötililtä`) | **Retiro** |
| Una etiqueta cuya primera palabra es `Vero` (p. ej. `Vero osakesäästötililtä`) | **Impuesto**, [enlazado](../../linked-charges/index.md) al retiro de su día cuando hay exactamente uno |
| `Palvelumaksu…` (comisiones de servicio) | **Comisión** |
| Una etiqueta cuya primera palabra es `Korko` o `Hyvityskorko` | **Interés** |
| Cualquier otro abono (solo se puede depositar tu propio dinero) | **Depósito**, enumerado en un aviso |
| Cualquier otro cargo, o una etiqueta conocida con el signo contrario | **No se importa**, se deja fuera como *tipo desconocido* con un aviso |
| `Jakautuminen, vanha` / `uusi` (una escisión) | **Ajustes** sin efectivo: consulta [Escisiones](#demergers) |

- Cada operación se registra el **día en que la hiciste** (`Kauppapäivä`), no el día en que el banco mueve el dinero. Los movimientos de efectivo conservan su fecha en el extracto de la cuenta de efectivo.
- Los importes están en **euros**, tal como los escribió el banco.
- Un **Impuesto** enlazado a su retiro evita que ese retiro se fusione en una transferencia en el espacio de trabajo masivo: desenlaza primero el impuesto y luego fusiona ([Gastos enlazados en el espacio de trabajo](../../bulk-workspace.md#bulk-linked-charges)).
- Los archivos no indican ISIN ni ticker: confirma cada valor en la [asignación de activos](../index.md#asset-mapping) del asistente.
- Revisa las operaciones emparejadas que un aviso señale porque sus nombres difieren.

### 🧾 Filas que se quedan fuera y advertencias

**Todas las filas están contabilizadas.** Una fila que se queda fuera, como una operación pagada después de que termine el extracto, se cuenta en el detalle del conjunto con su motivo. Los avisos del importador la enumeran.

Una fila con un estado que LibreFolio no conoce llega con una **advertencia** y un enlace para abrir una incidencia en GitHub: abre una. Si la fila es un movimiento real, añádela a mano mientras tanto. La [referencia para desarrolladores](../../../../developer/backend/brim/danske_bank/index.md) enumera cada motivo y aviso.

### 💶 Las comisiones están incluidas en los importes de las operaciones

Los archivos dan **un total por operación**, comisión incluida. LibreFolio compara ese total con cantidad × precio de la operación:

- **La diferencia puede ser una comisión** (no negativa, y como máximo 15 € o el 1 % de la operación, lo que sea mayor): la operación se registra a cantidad × precio y la diferencia se convierte en una **Comisión** [enlazada a la operación](../../linked-charges/index.md). Una nota azul enumera estas operaciones.
- **Sin diferencia**: la operación se registra tal cual.
- **Cantidad × precio no explica el total** (el precio está en otra divisa, o es 0): el paso **Correcciones** pregunta por esa operación.

Cuando el precio está en una divisa cercana al euro, cantidad × precio puede parecer un importe en euros y la operación se divide con una comisión equivocada: revisa la comisión de esas operaciones.

!!! example "Una compra con su comisión"

    10 acciones a 50,00 € pagadas 509,00 € se convierten en una **Compra** de −500,00 y una **Comisión** de −9,00. Juntas son el total que movió el banco, así que tu efectivo no cambia.

En el paso **Correcciones**, elige **¿Separar el precio de los cargos?**, y luego **Aplicar corrección**, con las cifras de la confirmación de la operación en eBanking. O **Mantener tal como se registró**: la operación conserva su importe completo, y tu efectivo queda bien de cualquiera de las dos formas. **Mantener las N filas restantes tal como se leyeron** resuelve el resto con un clic.

### ✂️ Escisiones {: #demergers }

Una escisión (`Jakautuminen`) llega como **ajustes sin efectivo**: la línea antigua (`vanha`) elimina tus acciones antiguas y cada línea nueva (`uusi`) añade otras nuevas. En el editor, cada línea nueva necesita su **coste por acción**; **Guardar todo** espera a que lo introduzcas.

!!! example "El coste de una línea nueva"

    Tus acciones antiguas costaron 1.000 €. La Administración Tributaria finlandesa ([vero.fi](https://www.vero.fi/)) asigna el 20 % de ese coste a la nueva sociedad, y recibes 50 acciones nuevas: cada una cuesta 1.000 × 20 % ÷ 50 = 4,00 €.

---

## 🏦 Alinear con el banco {: #align-with-the-bank }

Tras la **Revisión**, el paso [Alinear con el banco](../how-to/align-with-the-bank.md) compara el efectivo y las acciones que tendrá LibreFolio con lo que declara el banco y propone las correcciones. Para un conjunto de Danske Bank, el [punto de partida](../how-to/align-with-the-bank.md#per-bank) cae el día anterior a la exportación de valores.

### 📅 Si tu extracto de la cuenta de efectivo empieza más tarde {: #cash-statement-starts-later }

Cuando el extracto de la cuenta de efectivo empieza después de la exportación de valores, el punto de partida sigue cayendo en el día anterior a la exportación de valores y toma el saldo con el que empieza tu extracto de la cuenta de efectivo.

- Una operación que hiciste antes de que empiece el extracto de la cuenta de efectivo y que se pagó dentro de él se importa como de costumbre, el día en que la hiciste.
- Una operación ya pagada antes de que empiece el extracto de la cuenta de efectivo no se puede importar una a una: un aviso la enumera y su dinero ya está en el saldo inicial. Sus acciones también, cuando tus archivos demuestren la posición; de lo contrario, comprueba ese valor en la web del banco.

Para que cada operación se importe en su propio día, exporta el extracto de la cuenta de efectivo desde el día anterior a la exportación de valores.

---

## 🔗 Referencia para desarrolladores

→ [Importador de Danske Bank (referencia para desarrolladores)](../../../../developer/backend/brim/danske_bank/index.md)
