# 🔁 Reenlazar eventos {: #relink-events }

Un dividendo, un pago de intereses o un ajuste pueden vincularse al **evento** del activo: el dividendo que anunció el
proveedor, un desdoblamiento… **Reenlazar eventos** busca las transacciones que no tienen evento y propone el que hay que vincular.

Una transacción pierde su evento cuando [cambiar la divisa de un activo](../assets/create-edit/edit.md#changing-the-currency)
elimina el evento. Un dividendo que registraste antes de que se descargara su evento nunca lo tuvo.

---

## 🔗 Vincular los eventos

1. En la página **Transacciones**, haz clic en **Reenlazar eventos** en la barra de herramientas situada encima de la tabla.
2. Lee los tres grupos (más abajo): cada fila empareja una transacción con el evento que podría corresponderle.
3. **Vincular** una fila, **Elegir evento** cuando hay varios o **Crear evento** cuando no hay ninguno.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="relink-events-modal" alt="La ventana Reenlazar eventos con sus tres grupos, Con un evento, Sin evento y Varios eventos: cada fila contiene la transacción, su fecha y movimiento, el evento encontrado y la acción: Vincular, Crear evento o Elegir evento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La ventana lista tus **dividendos, pagos de intereses y ajustes** que tienen un activo y ningún evento, en los brókers
donde eres al menos editor, con las transacciones más recientes primero. No se vincula nada hasta que hagas clic.

| Grupo | Significado | Qué puedes hacer |
|-------|---------|-----------------|
| **Con un evento** | Exactamente un evento del mismo activo, el mismo día y del tipo correspondiente | **Vincular** la fila o **Vincular todas** |
| **Sin evento** | El activo no tiene ese evento en ese día | **Crear evento** (o **Crear todos**): introduce su valor; se crea el evento y se vincula la fila |
| **Varios eventos** | Más de un candidato | **Elegir evento**: elige uno de la lista y luego **Vincular** |

Un grupo sin transacciones no se muestra. La acción de cada fila también está en el menú que aparece al hacer clic con
el botón derecho sobre la fila (en un teléfono, mantén pulsada la fila).

!!! example "Un dividendo del 12 de marzo"

    Registraste un dividendo de 25,00 EUR el 12 de marzo. El activo tiene un evento de dividendo con fecha 12 de marzo: la fila está en
    **Con un evento**, y **Vincular** los une.

---

## ☑️ Actuar sobre varias filas

- **Vincular todas** y **Crear todos** actúan sobre las filas que dejan los filtros del grupo e indican cuántas son.
- Para actuar solo sobre algunas filas, márcalas en los dos primeros grupos. La barra situada encima de las tablas muestra **Vincular** y
  **Crear evento**, cada uno con el número de filas sobre las que actúa.
- Las filas vinculadas salen de la lista. Las demás filas marcadas siguen marcadas, así que después de **Vincular** la barra sigue ofreciendo
  **Crear evento** para las restantes.

Cuando te desplazas hacia abajo por la ventana, la barra pasa a la parte inferior; allí, al pulsar **Esc**, se borra la selección y la ventana permanece abierta.

??? info "Cuando se rechaza una vinculación"

    - **Vincular todas** vincula sus filas en un único guardado: si alguna se rechaza, no se vincula ninguna.
    - Tras **Crear evento**, una fila solo se vincula si, después de la creación, ese día tiene exactamente un evento para esa fila. Una fila que acabe teniendo varios eventos esperará a **Elegir evento**.
    - Si se rechaza la vinculación, los eventos permanecen creados y las filas aparecen en **Con un evento**, listas para **Vincular**.

---

## 📅 El evento debe ser el mismo día

Un candidato se propone solo si es **el mismo día** que la transacción, para el mismo activo y del tipo
correspondiente: un dividendo con un dividendo, un pago de intereses con un evento de intereses o de vencimiento, un ajuste con un ajuste de precio o
un desdoblamiento.

!!! example "Un dividendo abonado dos días después"

    Tu bróker abonó el dividendo el **12 de marzo**; el evento tiene fecha **10 de marzo**. La fila está en **Sin evento**, con el evento *por crear*. Para usar en su lugar el evento del 10 de marzo, abre la transacción y elígelo tú mismo
    en **Evento vinculado** ([Formulario de transacción](form.md)).

---

## 🔗 Relacionado

- 💸 **[Transacciones](index.md)** — la lista, sus filtros y sus acciones
- ✏️ **[Cambiar la divisa](../assets/create-edit/edit.md#changing-the-currency)** — qué elimina los eventos de un activo
