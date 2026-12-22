# 💸 Transacciones

Las transacciones son todos los movimientos de tu cartera: compras, ventas, dividendos, comisiones, transferencias y entradas o salidas de efectivo.
LibreFolio calcula tus posiciones, rendimiento y costes a partir de ellas, por lo que un registro completo mantiene correctas todas las cifras.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list"
         alt="La página Transacciones: Reenlazar eventos, Importar y Añadir transacción encima de la lista, una fila por transacción con su fecha, tipo, cantidad, efectivo, precio unitario, vínculos y activo, y las páginas en la parte inferior">
</div>

La página **Transacciones** enumera las transacciones de todos los brókers a los que puedes acceder, de la más reciente a la más antigua. Cada bróker también
muestra las suyas en su [pestaña Transacciones](../brokers/import.md).

---

## 🔎 Buscar y abrir una transacción

- **Ordenar**: haz clic en la cabecera de una columna.
- **Filtrar**: abre el filtro de una columna (fecha, tipo, activo, bróker, etiquetas, descripción…). Tus filtros se conservan en
  la dirección de la página, así que un marcador reabre la misma vista.
- **Abrir**: haz doble clic en una fila (en un teléfono, mantén pulsada y elige **Ver**) para verla en solo lectura; el lápiz
  cambia a edición.

En el filtro de fecha, una fecha en **Desde** solo muestra las transacciones desde ese día en adelante, y una fecha en **Hasta** solo aquellas
hasta ese día. Los dos extremos de un intervalo deben ser días diferentes.

La columna **Precio unitario**, junto al importe, muestra el precio por unidad que implica una operación: el importe dividido por la
cantidad, según la base de cotización del activo. Es de solo lectura y está vacía para las partes de un par vinculado o para una fila sin
cantidad ni importe.

Sin filtros ni ordenación, las dos filas de un par vinculado (una transferencia o un cambio de divisas) permanecen juntas,
y el icono de vínculo salta a la fila asociada.

---

## ➕ Añadir o importar transacciones

- **Agregar Transacción** abre el [espacio de trabajo masivo](bulk-workspace.md) en un formulario de **Nueva transacción**: rellénalo
  ([Formulario de transacción](form.md)), haz clic en **Aplicar** y luego en **Guardar todo**.
- **Importar** abre el espacio de trabajo con el **Asistente de importación**, que lee los archivos exportados por tu bróker.

<div class="lf-screenshot-carousel" data-carousel="transactions-add" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title="Compra"
         alt="El formulario de Nueva transacción para una compra">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="transactions" data-name="form-modal-dividend" data-title="Dividendo"
         alt="El formulario de Nueva transacción para un dividendo">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="transactions" data-name="form-modal-transfer" data-title="Transferencia de activos"
         alt="El formulario de Nueva transacción para una transferencia de activos">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="brokers" data-name="import-wizard-step1" data-title="Importar"
         alt="Importar transacciones en su paso de subida: la zona para soltar los informes del bróker y Siguiente: Seleccionar archivos">
</div>

→ **[Formulario de transacción](form.md)** · **[Importar desde el bróker](import/index.md)**

---

## ✏️ Editar, clonar o eliminar transacciones

- **Una fila**: haz clic derecho en ella (en un teléfono, manténla pulsada) o usa sus acciones de fila: **Ver**, **Editar**, **Clonar**,
  **Separar par** o **Eliminar**. El mismo menú abre la guía del tipo de transacción, selecciona la fila y copia
  la celda o la fila.
- **Varias filas**: márcalas y luego elige **Editar**, **Clonar** o **Eliminar** en la barra de selección situada encima de la tabla.
  Cuando te desplazas hacia abajo, la barra pasa a la parte inferior, encima de las páginas.

Solo ves las acciones que permite tu rol en ese bróker. Cada acción indica sobre cuántas filas actúa: **Editar** y
**Eliminar** dejan fuera las filas de los brókers en los que solo eres lector.

Cada una de ellas abre el espacio de trabajo masivo, y nada cambia antes de **Guardar todo**. Editar o eliminar un lado de un
par vinculado arrastra consigo a su pareja. Al eliminar una transacción que tiene gastos enlazados, primero se pregunta qué hacer con ellos:
consulta [Gastos enlazados](#linked-charges).

**Clonar** conserva la fecha original: así vuelves a registrar una fila histórica, por ejemplo con otro tipo. Clonar una
transacción también copia sus gastos enlazados ([Clonar](linked-charges/list.md#clone)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="Espacio de trabajo masivo con una fila de transacción clonada">
</div>

### 📋 Copiar filas

Marca las filas y abre **Copiar** en la barra de selección: **Copiar N filas** o **Copiar N filas con cabecera**. Copia cada
fila que hayas marcado, también en otras páginas, como texto para una hoja de cálculo, con los valores tal como los muestra la pantalla, salvo
los números: la tabla los muestra cortos (los importes con los decimales de su divisa, los demás números con 2, y las
2 primeras cifras significativas de un número más pequeño: 0,026 para 0,02600996), y **Copiar** copia todas las cifras.

En un teléfono, **Copiar** está en la barra de la parte inferior, y el menú de una fila marcada también ofrece esa opción.

---

## 🔗 Vincular o desvincular un par {: #link-pairs }

Algunas operaciones son dos transacciones vinculadas: consulta [Transacciones emparejadas](form.md#composite-transactions). Ambas acciones
piden confirmación y luego guardan de inmediato, sin el espacio de trabajo.

- **Vincular**: marca dos filas individuales que vayan juntas y haz clic en **🔗 Promover par**. Dos **Ajustes** se convierten en una
  **Transferencia de activos** (mismo activo, dos brókers, cantidades opuestas); un **Retiro** y un **Depósito** se convierten en un **Cambio de divisas** (mismo bróker, dos divisas)
  o en una **Transferencia de fondos** (dos brókers, misma divisa e importe).
- **Desvincular**: **Separar par** en una fila vinculada la convierte de nuevo en dos filas individuales.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="promote-merge-modal" alt="El diálogo Promover a transferencia de fondos: las descripciones de las dos filas una al lado de la otra, el texto combinado debajo con su contador de 500, y los botones Todo a la izquierda, combinar y Todo a la derecha" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Cuando las dos filas difieren, el diálogo pregunta qué conservar; cada fila mantiene su propia fecha. **Confirmar promoción** espera
hasta que la descripción quepa en 500 caracteres.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="action-modal" alt="El diálogo ¿Desvincular este par?: el par de Transferencia de activos antes, y los dos Ajustes en que se convierte después, con sus fechas, cantidades, brókers, etiquetas y descripciones" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Las dos mitades de una **Transferencia de activos** dividida no tienen el mismo peso. El **Ajuste** receptor conserva su coste; el
emisor saca las unidades sin un valor, por lo que su coste cuenta como una pérdida realizada en su bróker (consulta
[Ajustes de salida](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments)).

---

## 📎 Gastos enlazados {: #linked-charges }

Una **Comisión** o un **Impuesto** pueden vincularse a la transacción por la que se pagaron. En la lista, los gastos de una transacción se pliegan bajo
ella, tras la insignia **N gastos**; la barra de selección los vincula, desvincula y elimina.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open"
         alt="La lista de Transacciones con los gastos de una compra abiertos debajo de ella: la insignia de 2 gastos después de su tipo, y la Comisión y el Impuesto debajo, cada uno marcado con ↳">
</div>

→ **[Gastos enlazados](linked-charges/index.md)** · los gestos de la lista: **[En la lista y el espacio de trabajo](linked-charges/list.md)**

---

## 🔁 Reenlazar eventos {: #relink-events }

Encuentra los dividendos, pagos de intereses y ajustes que perdieron su evento, y vuelve a vincularlos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="relink-events-modal"
         alt="La ventana Reenlazar eventos con sus tres grupos, Con un evento, Sin evento y Varios eventos: cada fila contiene la transacción, su fecha y movimiento, el evento encontrado y la acción">
</div>

→ **[Reenlazar eventos](relink-events.md)**

---

## 🧰 El espacio de trabajo masivo {: #bulk-workspace }

Prepara muchos cambios en una cuadrícula de filas de borrador y guárdalos juntos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner"
         alt="Espacio de trabajo masivo con el banner ámbar de campos por verificar desplegado, una entrada por fila con su motivo, encima de las filas importadas">
</div>

→ **[El espacio de trabajo masivo](bulk-workspace.md)**

---

## 🧭 Guías contextuales

La página Transacciones, el formulario **Agregar Transacción**, el espacio de trabajo masivo y el
[Asistente de importación](import/how-to/index.md#guided-first-import) tienen cada uno una guía breve. Una guía solo se inicia cuando su pantalla está
lista, y nunca edita un borrador ni pulsa un botón por ti. En el espacio de trabajo muestra un aviso a la vez, que se cierra
con **Entendido**.

Puedes repetir cualquier guía desde [Configuración → Preferencias → Introducción y guías](../settings/preferences.md#onboarding-and-guides).

---

## 🔗 Relacionados

* 📝 **[Formulario de transacción](form.md)** — campos y tipos de transacción
* 📥 **[Importar desde el bróker](import/index.md)** — el flujo de trabajo de importación BRIM
* 📖 **[Tipos de transacción](../../financial-theory/instruments/transaction-types/index.md)** — la teoría financiera detrás de cada tipo
