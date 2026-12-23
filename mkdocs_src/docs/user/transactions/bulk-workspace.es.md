# 🧰 El espacio de trabajo masivo {: #bulk-workspace }

El espacio de trabajo es una cuadrícula de filas en borrador, marcadas como **nueva**, **editar** o **eliminar**, donde preparas los cambios antes de escribirlos. Nada se guarda hasta **Guardar todo**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="El espacio de trabajo con una fila nueva, una transferencia de activos con sus mitades Origen y Destino, bajo la barra de herramientas con Buscar y agregar, Máx. Δ días, Importar y Añadir fila, y Validar ahora, válido y Guardar todo en la parte inferior" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ✍️ Preparar y guardar

1. Añade filas con **Añadir fila** o **Importar**, incorpora las guardadas con **Buscar y agregar**, o edita las filas que abriste desde la lista.
2. Corrige los problemas que aparecen arriba en *Se han encontrado errores de validación*: al hacer clic vas a la fila. Con muchas filas, la comprobación automática se pausa: pulsa **⚡ Validar ahora**.
3. Haz clic en **Guardar todo**: todo se escribe de una vez.

**Restablecer todo** devuelve cada fila editada a lo que está guardado. **Cancelar** cierra el espacio de trabajo y pregunta antes si tienes cambios sin guardar.

### 🔍 Buscar y agregar {: #search-add }

**Buscar y agregar** abre tus transacciones guardadas, con los filtros de la lista, para que puedas cambiar varias filas encontradas en lugares distintos en un solo **Guardar todo**. Una pareja entra entera: marca una mitad y su compañera la sigue.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="picker-modal" alt="La ventana Seleccionar transacciones para añadir sobre el espacio de trabajo: las transacciones guardadas con sus casillas y filtros, y Añadir 0 en la parte inferior" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## ✏️ Actuar sobre una fila

Cada fila tiene sus propias acciones:

- **Editar fila** y **Clonar fila**;
- **Marcar para eliminación**: una fila guardada se elimina en **Guardar todo**, y **Restaurar** la recupera; una fila nueva simplemente sale del espacio de trabajo;
- en una fila guardada, **Quitar del lote** la saca del espacio de trabajo, y **Restablecer fila** deshace tus cambios.

**Separar par** en una fila vinculada divide la pareja. En una pareja guardada, la división espera a **Guardar todo**: el espacio de trabajo la cuenta (*1 separación en cola*), y **Deshacer** en la fila la descarta.

Una pareja es una sola fila en el espacio de trabajo y se elimina entera. Para eliminar solo un lado, divide primero la pareja.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-delete-pair-modal" alt="El espacio de trabajo con una pareja de transferencia de activos como una sola fila marcada eliminar, sus mitades Origen y Destino apiladas en cada celda, y el aviso Para eliminar solo un lado, usa primero Dividir para desvincular la pareja" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## ☑️ Actuar sobre las filas marcadas

Marca filas para mostrar la barra de selección en la parte superior de la tabla; baja a la parte inferior al desplazarte. Ofrece **Restablecer seleccionados**, **Vincular los gastos**, **Desenlazar los gastos**, **Eliminar seleccionadas** y, para una pareja coincidente, **🔗 Promover par**, cada una con el número de filas que afecta.

- Una acción que no se aplica a las filas marcadas no se muestra.
- Una que se aplica pero está bloqueada se muestra desactivada, y dice por qué: **Promover par**, por ejemplo, cuando una de las dos filas todavía tiene gastos enlazados.

---

## 🔀 Fusionar las dos mitades de una transferencia

Cuando dos filas parecen las dos mitades de una misma transferencia o intercambio, un banner verde ofrece **Unir**. Cuando propone más de una pareja, **Unir todos (N)** las fusiona de una vez.

El banner propone dos mitades con una separación máxima de **Máx Δ días**: el control deslizante situado encima de la cuadrícula va de 0 a 14 días, 3 al principio, y conserva tu elección hasta que cierres la pestaña del navegador.

Cuando las dos filas tienen una descripción distinta o etiquetas distintas, una elección se aplica a todas las parejas:

- **Todo izquierda**: la descripción y las etiquetas de la primera fila, tal como las enumera el banner;
- **Todo derecha**: las de la segunda fila;
- **Combinar** (predeterminado): ambas descripciones y las etiquetas de ambas filas.

!!! example "Combinar"

    El retiro dice *Ahorro mensual* con la etiqueta `pac`; el depósito dice *Desde el banco* con la etiqueta `transfer`. Con **Combinar**, la transferencia conserva ambas descripciones y ambas etiquetas.

Cuando la otra mitad ya está guardada pero no está en el espacio de trabajo, el botón 💡, encima de la cuadrícula y en el menú de la fila, ofrece añadirla. Una vez añadida, el banner ofrece la pareja.

??? info "Una descripción combinada de más de 500 caracteres"

    Una descripción admite como máximo 500 caracteres. Con **Combinar**, una pareja cuyas dos descripciones juntas superen ese límite no se fusiona, y un mensaje indica cuántas parejas quedaron sin fusionar. Fusiona las parejas una a una con **Unir**, donde puedes acortar la descripción.

??? info "Sugerencias que no has revisado"

    Si nunca abriste la lista 💡 ni hiciste clic en el banner verde, **Guardar todo** pregunta primero: **Mostrar las sugerencias** las pone a la vista, **Guardar de todos modos** continúa. Una vez que las has revisado, no vuelve a preguntar hasta que cierres el espacio de trabajo.

---

## 🚦 Banners tras una importación

Después de una importación, los banners encima de la cuadrícula indican qué hay que revisar antes de **Guardar todo**:

| Banner | Qué significa | Qué hace **Guardar todo** |
|---|---|---|
| **Rojo** | Filas que el importador no entendió del todo | Permanece desactivado hasta que las completes |
| **Ámbar** | Campos derivados automáticamente, para verificar | Te pide **Revisar** o **Guardar de todos modos** |
| **Ámbar, fechas** | Filas con fecha anterior al 1 de enero de 1900, normalmente una errata. Incluye también las filas escritas a mano | Pregunta una vez para todas ellas (*Sí, las fechas son correctas*) |
| **Ámbar, desdoblamientos** | Filas que pueden ser desdoblamientos de acciones (Revolut y Trading212) | Vincula un evento de desdoblamiento a cada una, o créalo desde el banner ([Revolut](import/revolut.md#stock-splits)) |

Haz clic en un banner para desplegar su lista y luego en una entrada: la cuadrícula pasa a la página de esa fila y la resalta. Si tus filtros de columna ocultan la fila, un mensaje te lo indica.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner" alt="Espacio de trabajo masivo con el banner ámbar de campos a verificar desplegado, una entrada por fila con su motivo, sobre las filas importadas" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📎 Gastos enlazados en el espacio de trabajo {: #bulk-linked-charges }

Los gastos de una transacción están debajo de ella y se guardan con ella, en el mismo **Guardar todo**. Vincular, desvincular y eliminar funcionan como en la lista ([En la lista y el espacio de trabajo](linked-charges/list.md)). Un cambio de tipo, bróker o activo que rompería un vínculo pregunta primero ([Cuando un cambio rompe un vínculo](linked-charges/changes.md)).

---

## ↩️ Después de guardar

Después de un guardado, de **Promover par** o de **Separar par**, la página de Transacciones limpia su selección, ya que esas filas pueden haber cambiado; cerrar o cancelar la mantiene. Si se rechaza **Promover par** o **Separar par**, nada cambia: un mensaje de error explica por qué y la confirmación permanece abierta.

---

## 🔗 Relacionado

- 💸 **[Transacciones](index.md)** — la lista y sus acciones
- 🔗 **[Vincular o desvincular una pareja](index.md#link-pairs)** — promover o dividir una pareja desde la lista
- 📥 **[Cómo importar](import/how-to/index.md)** — el asistente de importación que llena el espacio de trabajo
