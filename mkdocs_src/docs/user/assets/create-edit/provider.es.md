# 🔌 Proveedor de precios

## 🔌 Conecta un proveedor de precios

Elegir un resultado de **Buscar en línea** conecta su proveedor por ti. Para configurar uno a mano, despliega
**Asignación de proveedor** (desmarca primero **Sin proveedor** si está marcado):

1. Elige el **Proveedor** y luego introduce el **Identificador**, su **Tipo de identificador** y cualquier configuración
   que pida el proveedor.
2. Haz clic en **Probar configuración**: LibreFolio obtiene un **Precio actual** y unos días de
   **Historial**. ⚠️ significa que el proveedor no ofrece esos datos o no tiene ninguno ahora mismo (CSS Scraper
   no tiene historial, por ejemplo); la prueba aun así se supera. ❌ es un error: revisa el identificador y
   la configuración. Cuando **Historial** responde, ⚠️ incluido, una nota recuerda que la prueba solo lee
   los últimos días: un activo nuevo recibe todo su historial de precios al crearse.

⚠️ *En pausa por demasiadas solicitudes hasta …* significa que el proveedor ha rechazado las solicitudes de
LibreFolio porque había demasiadas: LibreFolio no vuelve a intentarlo hasta la hora indicada, en tu hora local,
con la fecha si la pausa termina otro día. Puede que tu configuración sea correcta, por lo que la prueba se supera
igualmente. Cuando no se conoce el final de la pausa, ves *Demasiadas solicitudes: inténtalo más tarde*.
Mientras tanto, la lista de Activos y la página del activo siguen mostrando el último precio guardado.

Un activo tiene como máximo un proveedor; marca **Sin proveedor** si vas a introducir sus precios tú mismo. Consulta
[Proveedores](../providers/index.md) para ver qué ofrece cada uno.

## ⚖️ Comprueba los datos del proveedor {: #provider-data-comparison }

LibreFolio compara los detalles del proveedor con tu formulario después de que elijas un resultado de **Buscar en
línea**, y cuando haces clic en **Preguntar al proveedor**: en la parte superior de **Detalles del activo** para
todo, o junto a **Identificadores** solo para los códigos. Necesita un proveedor y un identificador.

- Los campos vacíos se rellenan, y los códigos adicionales del proveedor se añaden a **Otros identificadores**.
- *Todos los datos coinciden con el proveedor* significa que no hay nada que revisar.
- Cualquier diferencia abre el diálogo **Comparación de datos del proveedor**.

La descripción, los sectores y los países no se comparan aquí: pertenecen al perfil del activo, que rellenan sus
enriquecedores (consulta [Configura la descripción, los sectores y los países](profile-data.md)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="El diálogo Comparación de datos del proveedor sobre el formulario Añadir activo: la fila TICKER preguntando qué código es el principal, con el código del proveedor elegido sobre el ya guardado, que se conserva como alternativo; la fila Tipo con sus valores actual y del proveedor como insignias de icono; y Seleccionar todo, Deseleccionar todo, Cancelar y Aplicar seleccionados">
</div>

Cada fila del diálogo muestra tu **Valor actual** junto al **Valor del proveedor**, y empieza marcada:

1. Desmarca las filas en las que quieras conservar tu valor (**Seleccionar todo** y **Deseleccionar todo** ayudan).
2. En una fila de identificador, elige el código principal; el otro se conserva en **Otros identificadores** (consulta
   [Editar identificadores](edit.md#one-instrument-several-codes)). Se propone el código del proveedor, ya que normalmente es
   el cotizado.
3. Haz clic en **Aplicar seleccionados**, que cuenta las filas que aceptas (por ejemplo, *Aplicar seleccionados (2/3)*),
   o en **Cancelar** para no cambiar nada.

Los valores aceptados solo rellenan el formulario: se guardan cuando guardas el activo.

- **Se conserva tu tipo refinado.** Borsa Italiana, por ejemplo, informa todos los instrumentos de ETFplus como
  **ETF** simple: si elegiste **ETF de renta variable**, eso cuenta como coincidencia y no aparece ninguna fila (lo mismo
  ocurre con **Crowdfunding**). Un tipo *más específico* que el tuyo sí se sigue ofreciendo.
- **Cada pregunta se hace una vez.** Cuando un resultado de búsqueda trae un ISIN (u otro código) distinto del que hay
  en el formulario, LibreFolio pregunta primero cuál es el principal, y la comparación no vuelve a preguntarlo.
- **Las unidades por precio unitario se proponen, nunca se rellenan.** Una comprobación de todo (tras elegir un
  resultado de búsqueda, o con **Preguntar al proveedor** en la parte superior de **Detalles del activo**) las compara
  con la sugerencia del proveedor o, si no hay ninguna, con 100 para un bono y 1 para cualquier otro tipo (el tipo que
  propone el proveedor, si propone otro). Una diferencia aparece como una fila marcada en **Detalles del activo**, con
  una nota que indica el motivo: la sugerencia del proveedor, o que los bonos suelen cotizarse por 100 (una fila que
  propone el 1 habitual no tiene ninguna). Desmárcala para conservar tu valor. Si una comprobación vuelve sin la
  sugerencia del proveedor (por ejemplo, porque tardó demasiado), la que dio antes para el mismo proveedor e
  identificador, en el resultado de búsqueda o en una comprobación anterior, sigue contando: LibreFolio no propone
  deshacerla.

## 🔄 Cambiar o quitar el proveedor {: #changing-or-removing-the-provider }

Algunos cambios de proveedor descartan datos que LibreFolio tenía guardados. Antes de guardar, el formulario pregunta
al servidor qué se eliminaría y, si se eliminaría algo, muestra **una** confirmación con las cifras. No se elimina nada
hasta que confirmas; **Cancelar** deja el activo como estaba.

| Qué cambias | Qué se elimina |
|-----------------|-----------------|
| Nueva configuración para un plan de [inversión programada](../providers/scheduled-investment.md) | Todos los precios del activo y los eventos que generó el plan: se vuelven a generar con la nueva configuración |
| Otro proveedor, cuando el activo estaba en un plan de inversión programada | Lo mismo: todos los precios y los eventos que generó el plan; después, el nuevo proveedor proporciona el historial |
| **Sin proveedor** | Los eventos que generó el proveedor (sus dividendos, desdoblamientos o cupones). Los precios que ya tienes se **conservan** |
| Otro proveedor en línea, o nueva configuración para uno en línea (Yahoo Finance, justETF…); un primer proveedor para un activo que no tenía ninguno | Nada, y no se hace ninguna pregunta |

Por ejemplo, al cambiar de un plan a Yahoo Finance se pregunta:

> El historial de este activo se generó con inversión programada. Cambiar a Yahoo Finance
> elimina 1.240 puntos de precio y 6 eventos generados por el proveedor. 3 transacciones pierden su
> vínculo con un evento eliminado (las transacciones en sí se conservan). […] Los eventos manuales se conservan.
> Esto no se puede deshacer. ¿Continuar?

Qué significa el diálogo:

- **Los puntos de precio y los eventos** se cuentan tal como están guardados ahora mismo. Los precios incluyen los que
  introdujiste tú mismo, cuando cambia la configuración o el proveedor de un plan; con **Sin proveedor** se conservan.
- **Las transacciones nunca se eliminan.** Una transacción que registraste contra un evento eliminado, como un
  dividendo o un cupón, se queda en tu cartera pero pierde su vínculo: su campo **Evento vinculado** queda vacío. El
  diálogo cuenta todas esas transacciones, incluidas las de brókers que no puedes ver, y no las nombra.
- **Los eventos que añadiste tú mismo se quedan**, con sus vínculos.
- Si no se perdería nada, o no se pudo obtener el recuento, el formulario guarda sin diálogo.

⚠️ **Hay un caso que se rechaza.** Si un desdoblamiento generado por el proveedor tiene ajustes vinculados sin un
[coste de compra](../../transactions/form.md), no se realiza el cambio ni la eliminación: sin el desdoblamiento, esas unidades
contarían como compradas a un precio desconocido. El formulario muestra el mensaje en lugar del diálogo, nombra el
desdoblamiento por su fecha y el resto de tu edición se guarda. Asigna un coste de compra a esos ajustes y vuelve a cambiar el
proveedor.
