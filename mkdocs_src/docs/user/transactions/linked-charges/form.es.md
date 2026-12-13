# 📝 Gastos enlazados en el formulario

El [formulario de transacción](../form.md) muestra los vínculos de una transacción y de un gasto. Los cambias en el
[espacio de trabajo masivo](../bulk-workspace.md); **Guardar todo** los guarda junto con el resto. Una transacción abierta desde la lista
es de solo lectura: ves sus vínculos y te mueves entre ellos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-charges" alt="El formulario de una Compra con su Comisión y su Impuesto listados en Gastos enlazados, y la línea Cargo total que los suma al importe" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💳 Añadir los gastos de una transacción {: #add }

El formulario de una **Compra**, una **Venta**, un **Dividendo**, un **Interés**, un **Depósito** o un **Retiro** tiene una sección **Gastos enlazados**.

1. Haz clic en **+ Comisión** o **+ Impuesto**.
2. Escribe el importe. Está en la moneda de la transacción a menos que elijas otra.
3. Añade una nota si quieres, como *tasa Tobin*.
4. Haz clic en **Aplicar** y luego en **Guardar todo**.

El nuevo gasto hereda el bróker, el activo y la fecha de la transacción. Un gasto sin importe muestra *Introduce el importe de
este gasto*, y **Aplicar** espera.

Para adjuntar un gasto que ya tienes, haz clic en **Enlazar un gasto existente…**. Esta opción enumera las Comisiones y los Impuestos del mismo bróker
y activo que aún no están enlazados. En el espacio de trabajo también enumera las filas no guardadas, denominadas por su número de fila, y los gastos
que desenlazaste allí; deja fuera una fila marcada para eliminación o enlazada a otra transacción. Al elegir una fila, esta pasa a estar
bajo esta transacción: nunca se copia.

!!! example "Una compra con una comisión y un impuesto"

    Compras acciones por 1.000,00 EUR. El bróker cobra una comisión de 2,00 EUR y un impuesto de transacción de 1,00 EUR.

    Añade **+ Comisión** con *2,00* y **+ Impuesto** con *1,00*. Debajo de la lista, el formulario muestra **Cargo total 1.003,00 EUR**.

---

## 🧮 Leer el total {: #total }

Debajo de los gastos, una línea de solo lectura los suma:

| Transacción | Línea | Suma |
|---|---|---|
| **Compra**, **Retiro** | **Cargo total** | el importe más sus gastos |
| **Venta**, **Dividendo**, **Interés**, **Depósito** | **Neto cobrado** | el importe menos sus gastos |

Hay una cifra por moneda: un gasto en otra moneda nunca se convierte. En el ejemplo anterior, un impuesto de
1,00 USD mostraría **1.002,00 EUR** y **1,00 USD**.

---

## 🔗 Enlazar un gasto a su transacción {: #link }

El formulario de una **Comisión** o de un **Impuesto** tiene una sección **Enlazada a**: la transacción a la que pertenece, con su tipo, número,
fecha e importe.

- **Enlazar a una transacción…** aparece en un gasto sin enlace. Elige una transacción del mismo bróker y activo. La
  sección muestra *Se enlazará al guardar*; **Deshacer** descarta la elección.
- En el espacio de trabajo, la lista también incluye las filas aún no guardadas, denominadas por su número de fila, como *fila 3*. Deja fuera las
  transacciones que marcaste para eliminación o cambiaste allí. Una vez enlazados, el gasto y esa nueva transacción conservan el
  mismo bróker y activo.

---

## ✂️ Desenlazar o eliminar un gasto {: #unlink }

- **Desenlazar** saca un gasto de su transacción. Sigue siendo una transacción independiente.
- **Eliminar** lo elimina. Un gasto que aún estás escribiendo solo tiene **Eliminar**.

Ambas acciones están en **Gastos enlazados** de la transacción; **Desenlazar** aparece además en **Enlazada a** del gasto. Nada se
guarda antes de **Guardar todo**.

---

## 👁️ Moverse entre una transacción y sus gastos {: #open }

**Abrir** (el ojo) en un gasto, o en su transacción en **Enlazada a**, muestra ese elemento en la misma ventana. Al pasar de un gasto
a su transacción, se resalta el gasto en la lista. Si cambiaste algo, el formulario pregunta primero si quieres
descartar los cambios.

Desde la lista de Transacciones, la ventana permanece de solo lectura. En el espacio de trabajo, **Abrir** también:

- incorpora esa transacción como una fila, lista para editar. Incorporarla no es un cambio: al cerrar el espacio de trabajo después
  no se pregunta nada;
- pregunta primero si se quiere restaurar una transacción marcada para eliminación;
- permite moverse entre filas aún no guardadas.

---

## 🔗 Relacionado

- 📎 **[Gastos enlazados](index.md)** — qué son y por qué enlazarlos
- 📋 **[En la lista y el espacio de trabajo](list.md)** — enlazar y desenlazar varias filas a la vez
- ⚠️ **[Cuando un cambio rompe un vínculo](changes.md)** — cambiar el tipo, el bróker o el activo de una fila vinculada
