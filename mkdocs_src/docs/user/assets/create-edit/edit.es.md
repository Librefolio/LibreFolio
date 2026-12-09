# 🛠️ Edita un activo {: #editing-an-asset }

En la [página de detalle](../detail/index.md) del activo, haz clic en **Editar** (✏️), cambia lo que necesites en el
formulario **Editar activo** y haz clic en **Guardar cambios**.

## 💱 Cambiar la divisa {: #changing-the-currency }

Siempre se permite una nueva **Divisa**, pero los precios y los eventos se guardan en la divisa en la que se
cotizaron, así que los antiguos no pueden quedarse junto a los nuevos. Cambiar la divisa elimina parte de lo que
está guardado para el activo y conserva el resto:

| Guardado para el activo | Después del cambio |
|----------------------|------------------|
| Su **historial de precios** | Eliminado |
| Sus **dividendos, intereses y otros eventos**, los que introdujiste y los que generó el proveedor | Eliminados |
| Tus **transacciones** | Siempre **conservadas**. Las vinculadas a un evento eliminado se quedan, pero pierden ese vínculo |
| Sus **desdoblamientos** | **Conservados**, y también las transacciones vinculadas a ellos: los ajustes de un desdoblamiento conservan su vínculo y su coste |

Los desdoblamientos son una proporción, no una cantidad de dinero, así que significan lo mismo en cualquier divisa.

Antes de guardar nada, el formulario pregunta al servidor qué se eliminaría. Si no se puede leer la respuesta, el
formulario muestra el error y no guarda nada. Si no se eliminaría nada (el activo aún no tiene precios, eventos ni
transacciones vinculadas), el cambio simplemente se guarda. Si se eliminaría algo, un único diálogo **Cambiar la
divisa del activo** lo enumera:

- los **puntos de precio** que se eliminarán, con el periodo que cubren;
- los **eventos manuales** y los **eventos generados por el proveedor** que se eliminarán;
- las transacciones que **pierden su vínculo con un evento eliminado** (las transacciones en sí se conservan);
- los **eventos de desdoblamiento** que se conservan, con las transacciones vinculadas a ellos.

No se elimina nada hasta que haces clic en **Eliminar y cambiar la divisa**; **Cancelar** deja el activo como estaba.
El diálogo también te permite descargar primero una **copia de seguridad** de los precios y de los eventos (CSV o JSON),
cuando hay alguno.

Después del cambio, si el activo tiene un proveedor y tenía precios, se vuelven a descargar del proveedor, desde la
fecha más antigua que tenías, en la nueva divisa. Sin proveedor, vuelves a importar tú mismo los precios. Las
transacciones que perdieron el vínculo con un evento se pueden volver a vincular de una vez: consulta
[Revincular eventos](../../transactions/relink-events.md).

Cambiar o quitar el proveedor tiene sus propias reglas, más abajo.

## 🏷️ Editar identificadores {: #one-instrument-several-codes }

Un mismo valor puede tener varios códigos. LibreFolio mantiene **un solo activo** con todos ellos, en
**Más información** del formulario del activo:

- **Identificadores**: los códigos principales, uno por tipo (ISIN, ticker…). **Añadir identificador** añade una fila y
  **Preguntar al proveedor** los obtiene. Marca varias filas y **Eliminar**, con su número, aparece junto al título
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

Para vender antes del vencimiento, el bono se convierte al código de mercado. Mantén ambos códigos en un solo activo:

1. Pon el **ISIN de mercado** en **ISIN**.
2. Pon el **ISIN CUM** en **Otros identificadores**.
3. Registra la **prima de fidelidad**, cuando se pague, como una transacción de tipo **Interés** sobre ese activo.
   Esto también funciona después del vencimiento: un activo desactivado sigue siendo seleccionable.

Cuando una importación trae el código CUM para un activo que ya tiene el de mercado, LibreFolio pregunta qué código
debe ser el principal y conserva el otro en **Otros identificadores**.

## 🧲 Fusionar activos duplicados

Si el mismo instrumento acabó como dos activos, cada uno contiene parte de su historial. Para integrar uno en el
otro:

1. En la página **Activos**, usa **Fusionar con…** en el activo que deba desaparecer: el botón de su tarjeta, o el menú del clic derecho en la tabla.
2. Elige el activo que se conservará (también los inactivos) y haz clic en **Continuar**. En un día en el que ambos
   tengan precio, prevalece el precio del activo conservado; también prevalece su proveedor de precios, si tiene uno.
3. Lee **Qué se mueve**: los recuentos exactos de transacciones, precios y eventos. Cuando ambos activos
   tengan un código diferente del mismo tipo, elige el que deba ser el principal.
4. Haz clic en **Fusionar y eliminar**. El primer activo se elimina; esto no se puede deshacer.

No se pierde ningún identificador: cada código del activo eliminado rellena un campo vacío del conservado o se añade
a sus **Otros identificadores**. Los eventos idénticos se fusionan.

Durante una importación, cuando dos de tus activos llevan el ISIN de un mismo valor, su tarjeta **Resolver activos** dice
*Dos activos guardados coinciden con este valor* y ofrece **Fusionar**. La coincidencia de nombres por sí sola nunca lo
activa.
