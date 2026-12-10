# 📦 Paso 4: Revisar {: #review }

Todas las filas por importar en una cuadrícula — estado, fecha, tipo, valor, bróker, cantidad, efectivo y etiquetas, además del archivo cuando importas varios.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-bulk-staging" alt="Cuadrícula de Revisar e importar" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🗂️ Empareja cada valor

El panel **Resolver activos** encima de la cuadrícula enumera los valores de tus archivos. Empareja cada uno:

- Busca **En esta importación** y **En el archivo** (tu biblioteca) desde un solo campo. Las coincidencias probables aparecen primero, con una insignia de confianza (**Exacta** a **Baja**); una única coincidencia ya está seleccionada.
- **Crear “…”** abre el formulario de nuevo activo, rellenado con el nombre y los códigos del informe.
- ✏️ **Inspeccionar / editar** abre el activo elegido; **Combinar** aparece cuando dos de tus activos coinciden.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step4-resolution" alt="Panel de resolución de activos" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Si el código del informe difiere del código del activo o del proveedor de precios, LibreFolio pregunta cuál es el principal. El código del proveedor, el que tiene precios, está preseleccionado; los demás permanecen como alternativas. Una nota ámbar en un activo nuevo, como un posible vencimiento, es solo un aviso.

## 🚦 Lee las insignias de estado

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-duplicate" alt="Insignias de detección de duplicados" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Insignia | Significado | ¿Marcada al principio? |
| :--- | :--- | :--- |
| **✓ Única** | No hay nada similar guardado | ✅ |
| **ℹ Posible duplicado** | Una transacción guardada tiene el mismo tipo, fecha, cantidad e importe, pero otra descripción | ✅ — compruébalo |
| **⚠ Probable duplicado** | Una transacción guardada coincide, incluida la descripción | ⬜ |
| **⧉ Duplicado en el lote** | Copia exacta de otra fila de esta importación, o del espacio de trabajo masivo | ⬜ |
| **≈ Posible duplicado en el lote** | Lo mismo, con otra descripción | ✅ — compruébalo |
| **✗ Sin resolver** | Su valor aún no está emparejado | ✅ — emparéjalo o desmárcalo |
| **⛔ Antes de la apertura** | Con fecha anterior a la fecha de apertura del bróker | No se puede importar |
| **⏮ Ya en LibreFolio** | Conjuntos de informes: anterior al historial que conserva LibreFolio; oculto tras un contador | No se puede importar |

Haz clic en una insignia de duplicado para comparar la fila con su gemela; un aviso indica por qué hay filas desmarcadas. Una conversión de divisa es una sola fila, que se importa entera.

Una comisión o un impuesto que el informe asocia a una operación, un dividendo o un interés es un [gasto vinculado](../../form.md), que se muestra como en la tabla Transacciones: **↳** antes de su tipo y el chip **N gastos** después del tipo de la fila a la que pertenece. Apunta al tipo de un gasto, o tócalo, para ver a qué fila pertenece. Cada gasto queda justo bajo su fila hasta que ordenas una columna. Las marcas muestran lo que conservará la importación: desmarca una fila y sus gastos pierden el **↳**, porque llegarán como filas propias.

## ⛔ Filas anteriores a la fecha de apertura del bróker {: #opening-date }

Las filas con fecha anterior a la fecha de apertura del bróker no se pueden importar (el día de apertura sí vale). Si la fecha es incorrecta, el aviso ofrece **Establecer apertura en ‹fecha›** — la fecha de la fila más antigua — y **Editar fecha del bróker**; después, las filas se comprueban de nuevo.

## 📥 Importar las filas

**Importar N transacciones** se habilita cuando al menos una fila está marcada y todas las filas marcadas tienen su valor. Antes se ejecuta una última comprobación de duplicados: los duplicados modificados entre archivos te devuelven a **Duplicados**, y una selección modificada te mantiene aquí con un mensaje — comprueba las marcas y haz clic de nuevo.

??? info "⚖️ Alinear con el banco — después de Revisar, solo para un conjunto de informes como Danske Bank"

    Para un conjunto de informes como [Danske Bank](../danske-bank/align-with-the-bank.md), LibreFolio compara lo que tendrá con los saldos y posiciones del banco. Las tarjetas muestran cada punto — **Punto de partida**, **Después de la brecha**, **Comprobación de fin de periodo** — encima de las correcciones propuestas, todas marcadas. Desmarca las que no quieras y haz clic en **Continuar**; si la comparación ha fallado, continúa sin ellas.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Alinear con el banco: las tarjetas Punto de partida, Después de la brecha y Comprobación de fin de periodo encima de las correcciones propuestas etiquetadas gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
    </div>

## 💾 Guardar en el espacio de trabajo masivo {: #save }

Las filas llegan al espacio de trabajo masivo sin guardar. Compruébalas o edítalas y luego haz clic en **Guardar todo**: espera a las filas listadas en rojo y pregunta antes de guardar los valores listados en ámbar que no hayas verificado (**Guardar de todos modos**). Una fila cuya cantidad tenga más de 10 decimales, cuyo importe en efectivo tenga más de 6, o cuyo coste base por unidad tenga más de 12, se rechaza al pulsar **Guardar todo**, con el máximo en el mensaje (*Cantidad: Como máximo 10 decimales*): LibreFolio nunca redondea ese valor. Las fechas de transacción pueden remontarse hasta el año 1 y llegar hasta mañana. Las filas con fecha anterior a 1900 se marcan en ámbar en la revisión (una nota encima de la tabla las cuenta) y el espacio de trabajo masivo pide que se confirmen una vez, ya que tales fechas suelen ser un error tipográfico; una vez confirmadas, se guardan como cualquier otra. Una fila con fecha posterior a mañana se rechaza al pulsar **Guardar todo**, con el último día permitido en el mensaje (*Fecha: No posterior a 2026-10-18* cuando hoy es 17 de octubre de 2026).

Una fila que incorpora unidades — un **Ajuste** que añade unidades, o el lado receptor de una **Transferencia de activos** — conserva el coste escrito en el informe, incluso 0, en **Manual**. Si el informe no indica ninguno, empieza en **Auto** (💡 en la columna **Anulación del coste base**): **Guardar todo** la guarda con el [coste medio](../../form.md#cost-basis) de las unidades que ya posees, a menos que la cambies a **Manual**. Si no hay nada que promediar, la fila se rechaza: elige **Manual** y escribe su coste, 0 para una donación.

Las filas a las que el importador señala un coste faltante son la excepción: una posición añadida por **Alinear con el banco**, una nueva línea de una [escisión](../danske-bank/index.md#demergers) de Danske Bank, una fila `ADJUSTMENT` de un archivo [CSV genérico](../generic-csv.md) que añade unidades sin coste. Se listan en rojo, y su formulario se abre en **Manual** con el coste vacío: escríbelo a mano, aunque sea 0 — elegir **Auto** no las quita de la lista.

Una **Recompensa** para la que el archivo no da valor (el staking de Bitvavo o CoinTracking, una fila `reward` de un CSV genérico) se lista en rojo del mismo modo: espera el valor de una unidad el día en que se recibió. **Rellenar desde el historial de precios**, en el aviso azul sobre la cuadrícula, las rellena todas a la vez con el cierre del activo de ese mismo día, en la divisa del precio, y dice cuántas rellenó, cuántas no tenían precio ese día y cuántas pertenecen a un activo sin precios guardados. Esas siguen en rojo para que las rellenes; un valor ya escrito nunca se sustituye, y todo valor rellenado se puede cambiar. Consulta [Recompensa](../../../../financial-theory/instruments/transaction-types/reward.md#the-value-on-receipt).

Cuando llegan las filas, y después de **⚡ Validar ahora** o de un **Guardar todo** rechazado, la cuadrícula pasa a la página de la primera fila cuyo [coste **Auto** fue rechazado](../../form.md#cost-basis), y la resalta: la más antigua por fecha, ya que corregirla puede permitir que pasen las filas posteriores del mismo activo en ese bróker. La comprobación automática que se ejecuta mientras editas no hace esto.

---

Volver a [Cómo importar transacciones](index.md)
