# 📋 Gastos vinculados en la lista y el espacio de trabajo

La [lista de Transacciones](../index.md), la pestaña **Transacciones** de un bróker y el
[espacio de trabajo masivo](../bulk-workspace.md) muestran los gastos bajo su transacción, y permiten vincularlos, desvincularlos y eliminarlos
desde la barra de selección. Los gestos son los mismos; lo que cambia es cuándo se guardan:

| Gesto | Lista de Transacciones, pestaña **Transacciones** del bróker | Espacio de trabajo masivo |
|---|---|---|
| **Vincular**, **Desenlazar** | Al instante, tras una ventana de confirmación | Con **Guardar todo** |
| **Eliminar** | Abre el espacio de trabajo; se guarda con **Guardar todo** | Con **Guardar todo** |

---

## 👁️ Ver los gastos {: #see }

Haz clic en la insignia **N gastos** de una transacción para abrir o cerrar sus gastos. El espacio de trabajo los agrupa de la misma manera.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open" alt="La lista de Transacciones con los gastos de una Compra abiertos debajo: la insignia de 2 gastos después de su tipo, y la Comisión y el Impuesto debajo, cada uno marcado con ↳" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

En la lista:

- el 🔗 de un gasto te lleva a su transacción;
- el botón en el encabezado de la columna **Tipo** abre o cierra los gastos de todas las transacciones de la página;
- los gastos abiertos no ocupan espacio en la página: una página de 10 filas siempre muestra 10 transacciones;
- ordena la tabla, o fíltrala por el tipo, y cada gasto pasa a ser una fila propia, todavía marcada con **↳**.

---

## 🔗 Vincular gastos a una transacción {: #link }

1. Marca **una** transacción y los gastos que le pertenecen.
2. Haz clic en **Vincular** en la barra de selección.
3. Comprueba en qué se convierten las filas y haz clic en **Vincular**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="charges-link-modal" alt="La ventana Vincular: la Compra y la Comisión sin vincular tal como están, y debajo la Compra con la Comisión debajo, tal como quedarán después del vínculo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Cuando la selección no se puede vincular, el botón aparece atenuado. Púlsalo, o llega a él con el teclado, para leer el motivo: un
gasto en otro bróker o con otro activo, la mitad de un par, un gasto ya vinculado en otro lugar, dos transacciones.

En el espacio de trabajo también puedes vincular filas aún no guardadas; la ventana las identifica por número de fila, como *fila 3*.

---

## ✂️ Desvincular gastos {: #unlink }

1. Marca los gastos que quieres separar. Marcar una transacción no marca sus gastos.
2. Haz clic en **Desenlazar** en la barra de selección. Su número indica cuántas de las filas marcadas son gastos vinculados.
3. En la lista, una ventana muestra cada gasto y su transacción: haz clic en **Desenlazar**. En el espacio de trabajo, los gastos se
   desvinculan al instante, en el borrador.

Cada gasto permanece como una transacción propia.

En el espacio de trabajo, un gasto guardado que desvinculas dice **estaba bajo #id**: haz clic en él para saltar a su antigua transacción. La fila de esa
transacción dice **pierde N gastos**.

---

## 🗑️ Eliminar una transacción con gastos {: #delete }

Cuando eliminas una transacción cuyos gastos no están todos en tu selección, una ventana pregunta primero:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="charges-delete-modal" alt="La ventana que se muestra antes de eliminar una Compra con dos gastos: la Compra y su Comisión e Impuesto, con Cancelar, Conservar los gastos y Eliminar todo (3)" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Conservar los gastos** — permanecen, como transacciones propias;
- **Eliminar todo (N)** — los gastos se eliminan con ella; N incluye la transacción y sus gastos.

Desde la lista, cualquiera de las dos opciones abre el espacio de trabajo con las filas marcadas, y nada cambia antes de **Guardar todo**.
**Cancelar** no abre nada. En el espacio de trabajo, **Restaurar** la transacción también recupera sus gastos.

!!! example "Eliminar una compra registrada dos veces"

    Registraste la misma Compra de 1.000,00 EUR dos veces, cada una con una Comisión de 2,00 EUR. Elimina la copia y elige
    **Eliminar todo (2)**: la copia y su Comisión desaparecen; la original y su Comisión permanecen.

---

## 🧬 Clonar una transacción con gastos {: #clone }

**Clonar** también copia los gastos de una transacción, vinculados a la copia. Clonar un gasto por sí solo da una copia independiente, sin vincular a
nada. Mientras que la copia y sus gastos son todos nuevos, comparten bróker y activo: cambia uno y los demás cambian con él.

---

## 🔗 Relacionado

- 📎 **[Gastos vinculados](index.md)** — qué son y por qué vincularlos
- 📝 **[En el formulario](form.md)** — los gastos de una transacción
- ⚠️ **[Cuando un cambio rompe un vínculo](changes.md)** — qué pregunta el espacio de trabajo antes de perder un vínculo
