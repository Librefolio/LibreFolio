# 📎 Gastos enlazados

Un **gasto enlazado** es una **Comisión** o un **Impuesto** que indica para qué transacción se pagó: la comisión de una
compra, el impuesto retenido sobre un dividendo. Sigue siendo una transacción propia, con su propia fecha, importe y moneda;
el vínculo solo indica a qué pertenece.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open" alt="La lista de Transacciones con los gastos de una Compra abiertos debajo: la insignia de 2 gastos tras su tipo, y la Comisión y el Impuesto debajo, cada uno marcado con ↳" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🎯 Por qué vincular un gasto {: #why }

LibreFolio coloca un gasto enlazado donde corresponde, sea cual sea la fecha del gasto:

- enlazado a una **Compra** o una **Venta**, en los lotes que abrió o cerró esa operación;
- enlazado a un **Dividendo** o un **Interés**, en los lotes que lo devengaron.

Lo ves en **Comisiones**, **Impuestos** y **P&L neto** del lote ([Posiciones](../../dashboard/positions/index.md)). En un
**Depósito** o un **Retiro**, que no tienen ningún activo, el vínculo mantiene el gasto junto a su transacción y lo suma al
total del formulario ([Consulta el total](form.md#total)).

Un gasto sin vínculo se asigna según su fecha: en las operaciones de ese día o del día anterior; si no, se reparte entre
los lotes de ese activo que tengas en ese bróker.

!!! example "Una comisión cobrada dos días después"

    Compras 10 acciones el 3 de marzo por 1.000,00 EUR. El bróker cobra la comisión de 2,00 EUR el 5 de marzo.

    - **Vinculada** a la Compra: los 2,00 EUR van al lote del 3 de marzo. Su P&L neto es la ganancia menos 2,00 EUR.
    - **Sin enlazar**: no hay ninguna operación el 4 ni el 5 de marzo, así que los 2,00 EUR se reparten entre todos los
      lotes de ese activo que tengas en ese bróker.

---

## 🧩 Qué se puede vincular con qué {: #what-fits }

| | |
|---|---|
| **Gastos** | **Comisión** e **Impuesto** |
| **Transacciones que pueden tener gastos** | **Compra**, **Venta**, **Dividendo**, **Interés**, **Depósito**, **Retiro**, **Recompensa** |
| **Deben coincidir** | El bróker y el activo (o ningún activo, cuando la transacción no tiene ninguno) |
| **Libres** | La fecha, la moneda, el importe y la nota |

Una transacción puede tener cualquier número de gastos, de ambos tipos. Un gasto pertenece a una sola transacción.

??? info "Filas que no se pueden vincular"

    - **Un lado de una transferencia o de un intercambio** no puede tener gastos ni ser un gasto. Separa primero el par
      ([Vincular o desvincular un par](../index.md#link-pairs)).
    - **Un gasto sin activo** no puede unirse a una transacción que tiene uno. Clona el gasto con ese activo y luego
      vincula la copia.

---

## 📥 Gastos procedentes de una importación {: #import }

La mayoría de los importadores vinculan por sí solos cada comisión e impuesto a su operación, dividendo o interés. En la
revisión de la importación, un gasto muestra **↳** delante de su tipo, y su transacción muestra **N gastos**
([Cómo importar](../import/how-to/index.md)).

Cuando el archivo del bróker no indica a qué transacción pertenece un gasto, el gasto llega por su cuenta. Vincúlalo
desde la lista ([En la lista y el espacio de trabajo](list.md#link)). La página de cada bróker indica qué vincula su
importador.

Al volver a importar un archivo, el importador reconoce sus filas guardadas como ya importadas y no les añade ningún vínculo:
vincula esos gastos desde la lista de la misma forma. Cuando un par no se puede vincular, el botón **Vincular**, atenuado, indica
por qué.

---

## 📚 En esta sección

- 📝 **[En el formulario](form.md)** — añade, vincula y desvincula los gastos de una transacción, y consulta su total.
- 📋 **[En la lista y el espacio de trabajo](list.md)** — consulta los gastos bajo su transacción, vincúlalos, desvincúlalos o elimínalos.
- ⚠️ **[Cuando un cambio rompe un vínculo](changes.md)** — las ventanas que preguntan antes de que un cambio deje un gasto
  sin su transacción.
