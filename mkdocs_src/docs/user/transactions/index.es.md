# 💸 Transacciones

Las transacciones son cada movimiento de tu cartera: compras, ventas, dividendos, comisiones, transferencias y entradas o salidas de efectivo. LibreFolio calcula tus posiciones, tu rendimiento y tus costes a partir de ellas, así que un registro completo mantiene correctas todas las cifras.

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="list" alt="Lista de transacciones">
</div>

La página **Transacciones** enumera las transacciones de todos los brókeres a los que tienes acceso, de la más reciente a la más antigua. Cada bróker también muestra las suyas en su [pestaña Transacciones](../brokers/import.md).

---

## 🔎 Buscar y abrir una transacción

- **Ordenar** — haz clic en la cabecera de una columna.
- **Filtrar** — abre el filtro de una columna (fecha, tipo, activo, bróker, etiquetas, descripción…). En el filtro de fecha, escribe una fecha solo en **Desde** para ver las transacciones desde ese día en adelante, o solo en **Hasta** para las anteriores hasta ese día; los dos extremos de un rango deben ser días distintos. Tus filtros se guardan en la dirección de la página, así que un marcador reabre la misma vista.
- **Abrir** — haz doble clic en una fila para verla en modo de solo lectura; el lápiz cambia al modo de edición.
- **Precio unitario** — una columna junto al importe muestra el precio por unidad que implica una operación (el importe dividido entre la cantidad, según la base de cotización del activo); es de solo lectura y está vacía en una fila sin cantidad ni importe, y en las partes de un par vinculado. Ocúltala desde el menú de columnas si no la necesitas. El editor masivo tiene la misma columna.

Sin filtros ni ordenación, las dos filas de un par vinculado (una transferencia o un cambio de divisas) permanecen juntas, y el icono de enlace salta a la fila asociada.

---

## ➕ Añadir o importar transacciones

- **Añadir transacción** abre el [espacio de trabajo masivo](bulk-workspace.md) en un formulario **Nueva transacción**: rellénalo ([Formulario de transacción](form.md)), haz clic en **Aplicar** y luego en **Guardar todo**.
- **Importar** abre el espacio de trabajo con el **Asistente de importación**, que lee los archivos exportados por tu bróker — consulta [Importar desde el bróker](import/index.md).

---

## ✏️ Editar, clonar o eliminar transacciones

- **Una fila** — haz clic derecho en ella o usa sus acciones de fila: **Ver**, **Editar**, **Clonar**, **Separar par** o **Eliminar**. Solo ves las acciones que permite tu rol en ese bróker.
- **Varias filas** — márcalas y elige **Editar**, **Clonar** o **Eliminar** en la barra de selección. **Editar** y **Eliminar** omiten las filas de los brókeres en los que solo eres lector.

Cada una de estas acciones abre el espacio de trabajo masivo, y nada cambia antes de **Guardar todo**. Editar o eliminar un lado de un par vinculado arrastra consigo a su pareja.

**Clonar** conserva la fecha original: así es como vuelves a registrar una fila histórica, por ejemplo con otro tipo. Clonar una transacción con gastos vinculados copia también sus gastos, vinculados a la copia; clonar un gasto solo da una copia libre, sin vínculo, y su transacción no se clona. Si quitas del lote la copia de una transacción, se van con ella las copias de sus gastos que no has cambiado. Mientras la copia y sus gastos son todos nuevos, comparten bróker y activo: corrige el activo de la copia, o de uno de sus gastos, y los demás la siguen, cada uno con su fecha.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="Espacio de trabajo masivo con una fila de transacción clonada">
</div>

---

## 🔗 Vincular o desvincular un par {: #link-pairs }

Algunas operaciones son dos transacciones vinculadas — consulta [Transacciones emparejadas](form.md#composite-transactions).

- **Vincular** — marca dos filas sueltas que vayan juntas y haz clic en **🔗 Promover par**. Dos **ajustes** se convierten en una **transferencia de activos**; un **retiro** y un **depósito** se convierten en un **cambio de divisas** (mismo bróker, dos divisas) o en una **transferencia de fondos** (dos brókeres, misma divisa e importe). Si las filas tienen descripciones distintas o etiquetas distintas, eliges qué conservar; cada fila mantiene su propia fecha. Una descripción admite como máximo 500 caracteres: el diálogo los cuenta y mantiene **Confirmar promoción** desactivado hasta que la descripción se ajuste al límite.
- **Desvincular** — **Separar par** en una fila vinculada la convierte de nuevo en dos filas sueltas. Una **transferencia de activos** se convierte en dos **ajustes**: el ajuste receptor conserva su coste y el ajuste emisor saca las unidades sin valor: en su bróker solo se descuenta la cantidad, y su coste se contabiliza como una pérdida realizada (consulta [Ajustes salientes](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments)).

Ambas piden confirmación y luego guardan al instante, sin el espacio de trabajo.

---

## 🔁 Revincular eventos {: #relink-events }

Encuentra los dividendos, intereses y ajustes que perdieron su evento y vuelve a vincularlos: [Revincular eventos](relink-events.md).

---

## 🧰 El espacio de trabajo masivo {: #bulk-workspace }

Prepara muchos cambios en una cuadrícula de filas borrador y guárdalos juntos: [El espacio de trabajo masivo](bulk-workspace.md).

---

## 🧭 Guías contextuales

La página Transacciones, el formulario **Añadir transacción**, el espacio de trabajo masivo y el [Asistente de importación](import/how-to/index.md#guided-first-import) tienen cada uno una guía breve. Una guía solo se inicia cuando su pantalla está lista y nunca edita un borrador ni pulsa un botón por ti; en el espacio de trabajo muestra un aviso a la vez, que se cierra con **Entendido**.

Puedes repetir cualquier guía desde [Configuración → Preferencias → Introducción y guías](../settings/preferences.md#onboarding-and-guides).

---

## 🔗 Relacionado

* 📝 **[Formulario de transacción](form.md)** — campos y tipos de transacción
* 📥 **[Importar desde el bróker](import/index.md)** — el flujo de importación BRIM
* 📖 **[Tipos de transacción](../../financial-theory/instruments/transaction-types/index.md)** — la teoría financiera detrás de cada tipo
