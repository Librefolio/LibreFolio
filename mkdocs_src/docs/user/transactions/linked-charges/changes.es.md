# ⚠️ Cuando un cambio rompe un enlace

Un gasto y su transacción comparten bróker y activo, y solo algunos tipos se pueden enlazar
([qué se puede enlazar](index.md#what-fits)). Así que cambiar el tipo, el bróker o el activo de una fila
enlazada puede dejar el enlace inválido. Entonces el espacio de trabajo masivo o bien mueve el grupo en conjunto, o bien te pregunta, de inmediato, en una
ventana.

Sea cual sea la ventana, nada cambia hasta que se pulsa **Aplicar** en el formulario, y nada se guarda hasta que se pulsa **Guardar todo**.

---

## 🧭 Qué ocurre {: #overview }

| Cambias | En | Resultado |
|---|---|---|
| Fecha, moneda, importe, nota | Cualquier fila | El enlace se mantiene |
| El tipo, a otro tipo que se pueda enlazar: Comisión ↔ Impuesto, Compra ↔ Venta… | Cualquier fila (una fila guardada solo ofrece estos tipos) | El enlace se mantiene |
| Bróker o activo | Una transacción nueva cuyos gastos son todos nuevos | [El grupo se mueve en conjunto](#group) |
| Bróker o activo | Una fila nueva enlazada a una guardada | [«¿Desenlazar una transacción guardada?»](#unlink-saved) |
| El tipo, a un tipo que no se pueda enlazar | Una fila nueva | [«Este vínculo no puede quedarse»](#cannot-stay) |
| Bróker o activo | Una fila guardada | No es posible: una fila guardada conserva su bróker y su activo |

---

## 🧩 El grupo se mueve en conjunto {: #group }

Siempre que una transacción y sus gastos sean todos nuevos, comparten bróker y activo. Cambia cualquiera de los dos en el formulario de la
transacción o en el de uno de sus gastos, y todas las filas del grupo cambian también. Cada una conserva su propia fecha. El formulario lo indica
debajo del bróker.

!!! example "Corregir el activo de una compra nueva"

    Añades una nueva Compra de *ACME* por 1.000,00 EUR con una nueva Comisión de 2,00 EUR. Te das cuenta de que el activo es *ACME B*, no
    *ACME*. Cámbialo en la Compra: la Comisión también pasa a ser *ACME B*.

Una Compra que pasa a ser un **Depósito** o un **Retiro**, que no tienen activo, también les quita el activo a sus nuevos gastos.

---

## 🔓 «¿Desenlazar una transacción guardada?» {: #unlink-saved }

Se abre cuando cambias el bróker o el activo de una fila **nueva** enlazada a una **guardada**. Una fila guardada no puede seguir el cambio,
así que el enlace se rompería.

- **Cancelar** — vuelve el valor anterior.
- **Desenlazar** — el cambio se aplica; las filas guardadas se desenlazan y permanecen como están.

La ventana también ofrece la forma de mantenerlas juntas: clona las filas guardadas con los nuevos valores y luego elimina las
originales.

!!! example "Una nueva comisión en una compra guardada"

    Tu Compra guardada de *ACME* tiene una nueva Comisión de 2,00 EUR que acabas de añadir. Cambias el activo de la Comisión a *BETA*. La ventana
    nombra la Compra guardada: **Desenlazar** deja la Compra como está y mantiene la Comisión en *BETA*, como una fila propia.

---

## 🚫 «Este vínculo no puede quedarse» {: #cannot-stay }

Se abre cuando una fila **nueva** toma un tipo que rompe el enlace:

- un gasto enlazado pasa a ser algo distinto de una Comisión o un Impuesto, como un Depósito;
- una transacción con gastos pasa a un tipo que no puede tenerlos, como un Ajuste;
- un gasto nuevo recibe un activo mientras que su transacción, un Depósito o un Retiro, no tiene ninguno.

Las opciones:

- **Cancelar** — vuelve el tipo o el activo anterior.
- **Desenlazar** — el cambio se aplica; las filas del otro extremo permanecen como filas propias, con su bróker, su activo y
  su fecha.
- **Eliminar…** — solo cuando todo lo del otro extremo es nuevo. El botón indica lo que elimina, como **Eliminar la
  compra** o **Eliminar los gastos (2)**.

---

## 🔁 Transferencias y cambios {: #pairs }

Una transacción con gastos enlazados no puede convertirse en la mitad de una transferencia o de un cambio. **Promover par** y las sugerencias
de fusión permanecen desactivadas para ella, e indican por qué. Desenlaza sus gastos, o márcalos para eliminarlos, y la oferta vuelve.

---

## 🔗 Relacionado

- 📎 **[Gastos enlazados](index.md)** — qué se puede enlazar con qué
- 📋 **[En la lista y el espacio de trabajo](list.md)** — desenlazar y eliminar desde la barra de selección
- 🧰 **[El espacio de trabajo masivo](../bulk-workspace.md)** — borradores, comprobaciones y **Guardar todo**
