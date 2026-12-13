# 🛠️ Edita un activo {: #editing-an-asset }

1. En la [página de detalle](../detail/index.md) del activo, haz clic en **Editar** (✏️).
2. Cambia lo que necesites en el formulario **Editar activo**.
3. Haz clic en **Guardar cambios**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="edit-modal" alt="El formulario Editar Activo de un activo existente"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

El proveedor de precios tiene su propia página: [Cambiar o quitar el proveedor](provider.md#changing-or-removing-the-provider).

---

## 💱 Cambiar la divisa {: #changing-the-currency }

Siempre se permite una nueva **Divisa**. Pero los precios y los eventos se guardan en la divisa en la que se
cotizaron, así que los antiguos no pueden quedarse junto a los nuevos: cambiar la divisa elimina parte de lo que
está guardado para el activo.

| Guardado para el activo | Después del cambio |
|----------------------|------------------|
| Su **historial de precios** | Eliminado |
| Sus **dividendos, intereses y otros eventos**, introducidos por ti o por el proveedor | Eliminados |
| Tus **transacciones** | Siempre **conservadas**. Las vinculadas a un evento eliminado se quedan, pero pierden ese vínculo |
| Sus **desdoblamientos** | **Conservados**, con las transacciones vinculadas a ellos: un desdoblamiento es una proporción, igual en cualquier divisa |

1. Cambia la **Divisa** y haz clic en **Guardar cambios**. El formulario pregunta al servidor qué se eliminaría.
2. Si se eliminaría algo, el diálogo **Cambiar la divisa del activo** lo enumera: los puntos de precio con su periodo,
   los eventos manuales y los del proveedor, las transacciones que pierden su vínculo, los desdoblamientos que se conservan.
3. Descarga una **copia de seguridad** de los precios y de los eventos (CSV o JSON), si quieres una.
4. Haz clic en **Eliminar y cambiar la divisa**, o en **Cancelar** para dejar el activo como estaba.

Si no se eliminaría nada, el cambio simplemente se guarda. Si no se puede leer la respuesta del servidor, el
formulario muestra el error y no guarda nada.

!!! example "De GBP a EUR"

    Un activo en GBP tiene 800 precios y 4 dividendos; registraste 4 transacciones de dividendo sobre ellos. Tras el
    cambio a EUR se eliminan los precios y los 4 eventos. Las 4 transacciones se quedan, sin un evento vinculado.

Después del cambio, un activo con proveedor vuelve a descargar sus precios, desde la fecha más antigua que tenías, en
la nueva divisa. Sin proveedor, vuelves a importar tú mismo los precios. Vuelve a vincular las transacciones de una
vez con [Revincular eventos](../../transactions/relink-events.md).

---

## 🏷️ Editar identificadores {: #one-instrument-several-codes }

Un mismo valor puede tener varios códigos. LibreFolio mantiene **un solo activo** con todos ellos, en
**Más información** del formulario del activo:

- **Identificadores**: los códigos principales, uno por tipo (ISIN, ticker…). **Añadir identificador** añade una fila y
  **Preguntar al proveedor** los obtiene. Marca varias filas y **Eliminar** aparece junto al título
  de la sección; pregunta antes de quitarlas.
- **Otros identificadores**: cualquier código adicional o etiqueta del bróker. Escribe uno y pulsa Intro, coma, punto y coma
  o Tab. Estos códigos son buscables y ayudan a reconocer el activo en importaciones posteriores.

!!! tip "Mantén el código cotizado como ISIN principal"

    Un precio es el valor de la última negociación, así que solo un código negociable tiene precio. Pon ese código en
    **ISIN** y todo lo demás en **Otros identificadores**, o ningún proveedor podrá poner precio al activo.

### 🏛️ Bonos del Estado italianos para particulares (BTP Valore, BTP Più, BTP Italia)

Estos bonos se suscriben con un ISIN y se negocian con otro:

| Fase | Código | Qué hace |
|---|---|---|
| Suscripción en la emisión | el ISIN "CUM" | Da derecho a la **prima de fidelidad** si mantienes el bono hasta el vencimiento. **No es negociable**, así que ningún proveedor lo cotiza |
| Mercado secundario | un ISIN diferente | Se negocia libremente y está **cotizado**: este es el que tiene precio |

Mantén ambos códigos en un solo activo:

1. Pon el **ISIN de mercado** en **ISIN**.
2. Pon el **ISIN CUM** en **Otros identificadores**.
3. Registra la **prima de fidelidad**, cuando se pague, como una transacción de tipo **Interés** sobre ese activo.
   Esto también funciona después del vencimiento: un activo desactivado sigue siendo seleccionable.

Cuando una importación trae el código CUM para un activo que ya tiene el de mercado, LibreFolio pregunta qué código
debe ser el principal y conserva el otro en **Otros identificadores**.

---

## 🧲 Fusionar activos duplicados {: #merge-duplicate-assets }

Si el mismo instrumento acabó como dos activos, cada uno contiene parte de su historial. Para integrar uno en el
otro:

1. En la página **Activos**, usa **Fusionar con…** en el activo que deba desaparecer: el botón de su tarjeta, o el menú del clic derecho en la tabla.
2. Elige el activo que se conservará (también los inactivos) y haz clic en **Continuar**.
3. Lee **Qué se mueve**: los recuentos exactos de transacciones, precios y eventos. Cuando ambos activos
   tengan un código diferente del mismo tipo, elige el que deba ser el principal.
4. Haz clic en **Fusionar y eliminar**. El primer activo se elimina; esto no se puede deshacer.

En un día en el que ambos tengan precio, prevalece el precio del activo conservado; también prevalece su proveedor de
precios, si tiene uno. No se pierde ningún identificador: cada código del activo eliminado rellena un campo vacío del
conservado o se añade a sus **Otros identificadores**. Los eventos idénticos se fusionan.

Durante una importación, cuando dos de tus activos llevan el ISIN de un mismo valor, su tarjeta **Resolver activos** dice
*Dos activos guardados coinciden con este valor* y ofrece **Fusionar**. La coincidencia de nombres por sí sola nunca lo
activa.

---

## 🔗 Relacionado

- 🔌 **[Proveedor de precios](provider.md)** — conectarlo, comprobarlo, cambiarlo o quitarlo
- 🔁 **[Revincular eventos](../../transactions/relink-events.md)** — volver a vincular las transacciones a sus eventos
