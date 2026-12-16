# 🔌 Proveedor de precios

Un proveedor de precios descarga los precios de un activo, y a menudo sus datos. Un activo tiene como máximo un
proveedor; consulta [Proveedores](../providers/index.md) para ver qué ofrece cada uno.

---

## 🔌 Conecta un proveedor de precios

Elegir un resultado de **Buscar en línea** conecta su proveedor por ti. Para configurar uno a mano:

1. En el formulario del activo, despliega **Asignación de proveedor** (desmarca primero **Sin proveedor** si está marcado).
2. Elige el **Proveedor** y luego introduce el **Identificador**, su **Tipo de identificador** y cualquier configuración
   que pida el proveedor.
3. Haz clic en **Probar configuración**: LibreFolio obtiene un **Precio actual** y unos días de **Historial**.

| Resultado | Qué significa |
|---|---|
| ✅ | El proveedor respondió |
| ⚠️ | El proveedor no ofrece esos datos o no tiene ninguno ahora mismo (CSS Scraper no tiene historial, por ejemplo). La prueba aun así se supera |
| ❌ | Un error: revisa el identificador y la configuración |

La prueba solo lee los últimos días: un activo nuevo recibe todo su historial de precios al crearse. Marca **Sin
proveedor** si vas a introducir los precios tú mismo.

En un proveedor guardado, **Historial actualizado**, bajo estos ajustes, indica cuándo LibreFolio descargó su historial de precios por última vez. El precio en pantalla puede ser más reciente.

??? info "⚠️ En pausa por demasiadas solicitudes"

    *En pausa por demasiadas solicitudes hasta …* significa que el proveedor ha rechazado las solicitudes de
    LibreFolio porque había demasiadas. LibreFolio no vuelve a intentarlo hasta la hora indicada, en tu hora local.
    Puede que tu configuración sea correcta, por lo que la prueba se supera igualmente.

    Cuando no se conoce el final de la pausa, ves *Demasiadas solicitudes: inténtalo más tarde*. Mientras tanto, la
    lista de Activos y la página del activo siguen mostrando el último precio guardado.

---

## ⚖️ Comprueba los datos del proveedor {: #provider-data-comparison }

LibreFolio compara los detalles del proveedor con tu formulario después de que elijas un resultado de **Buscar en
línea**, y cuando haces clic en **Preguntar al proveedor**: en la parte superior de **Detalles del activo** para
todo, o junto a **Identificadores** solo para los códigos.

- Los campos vacíos se rellenan, y los códigos adicionales del proveedor se añaden a **Otros identificadores**.
- *Todos los datos coinciden con el proveedor* significa que no hay nada que revisar.
- Cualquier diferencia abre el diálogo **Comparación de datos del proveedor**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="El diálogo Comparación de datos del proveedor sobre el formulario Añadir activo: la fila TICKER preguntando qué código es el principal, con el código del proveedor elegido sobre el ya guardado, que se conserva como alternativo; la fila Tipo con sus valores actual y del proveedor como insignias de icono; y Seleccionar todo, Deseleccionar todo, Cancelar y Aplicar seleccionados">
</div>

Cada fila muestra tu **Valor actual** junto al **Valor del proveedor**, y empieza marcada:

1. Desmarca las filas en las que quieras conservar tu valor (**Seleccionar todo** y **Deseleccionar todo** ayudan).
2. En una fila de identificador, elige el código principal; el otro se conserva en **Otros identificadores**. Se propone
   el código del proveedor, ya que normalmente es el cotizado.
3. Haz clic en **Aplicar seleccionados**, que cuenta las filas que aceptas (por ejemplo, *Aplicar seleccionados (2/3)*),
   o en **Cancelar**.

Los valores aceptados solo rellenan el formulario: se guardan cuando guardas el activo. La descripción, los sectores y
los países no se comparan aquí: pertenecen al [perfil del activo](profile-data.md).

!!! example "Se conserva un tipo refinado"

    Borsa Italiana informa todos los instrumentos de ETFplus como **ETF** simple. Si elegiste **ETF de renta
    variable**, eso cuenta como coincidencia y no aparece ninguna fila. Un tipo *más específico* que el tuyo sí se
    sigue ofreciendo.

??? info "Códigos y unidades en la comparación"

    - **Cada pregunta se hace una vez.** Cuando un resultado de búsqueda trae un ISIN distinto del que hay en el
      formulario, LibreFolio pregunta primero cuál es el principal, y la comparación no vuelve a preguntarlo.
    - **Las unidades por precio unitario se proponen, nunca se rellenan.** Una diferencia con la sugerencia del
      proveedor (o, si no hay ninguna, 100 para un bono y 1 para cualquier otro tipo) aparece como una fila marcada con
      una nota que indica el motivo. Desmárcala para conservar tu valor.

---

## 🔄 Cambiar o quitar el proveedor {: #changing-or-removing-the-provider }

Algunos cambios de proveedor descartan datos que LibreFolio tenía guardados. Antes de guardar, el formulario pregunta
al servidor qué se eliminaría. Si se eliminaría algo, **una** confirmación da las cifras. No se elimina nada hasta que
confirmas; **Cancelar** deja el activo como estaba.

| Qué cambias | Qué se elimina |
|-----------------|-----------------|
| Nueva configuración para un plan de [inversión programada](../providers/scheduled-investment.md) | Todos los precios del activo y los eventos que generó el plan: se vuelven a generar |
| Otro proveedor, cuando el activo estaba en un plan de inversión programada | Todos los precios y los eventos que generó el plan; el nuevo proveedor proporciona el historial |
| **Sin proveedor** | Los eventos que generó el proveedor (sus dividendos, desdoblamientos o cupones). Los precios se **conservan** |
| Otro proveedor en línea, o nueva configuración para uno en línea; un primer proveedor | Nada, y no se hace ninguna pregunta |

!!! example "De un plan a Yahoo Finance"

    > El historial de este activo se generó con inversión programada. Cambiar a Yahoo Finance
    > elimina 1.240 puntos de precio y 6 eventos generados por el proveedor. 3 transacciones pierden su
    > vínculo con un evento eliminado (las transacciones en sí se conservan). […] Esto no se puede deshacer.
    > ¿Continuar?

- **Las transacciones nunca se eliminan.** Una transacción registrada contra un evento eliminado, como un dividendo, se
  queda pero pierde su vínculo: su campo **Evento vinculado** queda vacío. Vuelve a vincularla con
  [Revincular eventos](../../transactions/relink-events.md).
- **Los eventos que añadiste tú mismo se quedan**, con sus vínculos.
- Si no se perdería nada, o no se pudo obtener el recuento, el formulario guarda sin diálogo.

!!! warning "Un desdoblamiento con ajustes sin coste de compra"

    Si un desdoblamiento generado por el proveedor tiene ajustes vinculados sin un [coste de compra](../../transactions/form.md),
    se rechaza el cambio: sin el desdoblamiento, esas unidades contarían como compradas a un precio desconocido.

    El mensaje nombra el desdoblamiento por su fecha y el resto de tu edición se guarda. Asigna un coste de compra a
    esos ajustes y vuelve a cambiar el proveedor.

---

## 🔗 Relacionado

- 🔌 **[Proveedores](../providers/index.md)** — qué ofrece cada proveedor
- 🛠️ **[Edita un activo](edit.md)** — la divisa, los identificadores, la fusión de duplicados
