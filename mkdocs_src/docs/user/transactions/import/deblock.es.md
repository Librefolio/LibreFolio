# <img src="https://www.deblock.com/favicon.ico" alt=""> Deblock

!!! warning "Alpha — creado con un usuario, en proceso de refinamiento"

    Este plugin es una **primera versión**, creada con un usuario que compartió la estructura de la exportación real y nos está ayudando a refinarla. Revisa cada fila importada; cualquier aviso nos ayuda a mejorarlo o a mejorar la guía sobre cómo obtener la exportación.

Deblock te ofrece una cuenta con un IBAN y, junto a ella, un monedero cripto de autocustodia. En LibreFolio, los dos son **un único bróker**: crea un único bróker Deblock e importa allí sus archivos.

## 📥 Cómo exportar {: #export }

LibreFolio lee la exportación de **transacciones cripto** de Deblock: un archivo **CSV** que cubre un mes, disponible una vez cerrado ese mes. Descarga el archivo de cada mes que quieras y súbelo en LibreFolio. Para el flujo de importación paso a paso, consulta la **[Guía de importación](how-to/index.md)**.

LibreFolio reconoce el archivo por sus columnas (`External ID`, `Transaction Timestamp`, `Timezone`, `Transaction Type`, `Transaction Description`, `Amount Sent`, `Currency Sent`, `Amount Received`, `Currency Received`, `Processing Fee Amount`…), no por su nombre.

## 📝 Qué se importa {: #imported }

| Fila del archivo (`Transaction Type` / `Transaction Description`) | En LibreFolio |
|---|---|
| `Deposit` / `crypto transfer in` — criptomonedas recibidas desde otro monedero | Un **Ajuste** entrante de la criptomoneda: la cantidad recibida, sin efectivo. |
| `Trade` / `onramp` — euros (u otra divisa) enviados, una criptomoneda recibida | Una **Compra** de la criptomoneda: la cantidad es `Amount Received`, el efectivo es `Amount Sent`, ambos tal como figuran en el archivo. |
| La `Processing Fee` y la `Gas Fee` de un `onramp`, en la divisa pagada | Una **Comisión** por cada una, vinculada a la compra de la misma fila. |

La descripción de cada transacción termina con el `External ID` de la fila, para que puedas encontrarla en el archivo.

Las filas nombran la criptomoneda solo por su ticker (`BTC`, `ETH`, `SOL`…): LibreFolio la asocia a un activo de tu biblioteca cuando hay exactamente una coincidencia; de lo contrario, seleccionas el activo en el panel **Resolver activos** (consulta [Asignación de activos](index.md#asset-mapping)).

## 🚧 Aún no importado {: #not-yet }

El plugin solo lee lo que se ha visto hasta ahora en una exportación real de Deblock. Estas filas se **dejan fuera**:

- retiros (por ejemplo, `Withdrawal` / `crypto transfer out`: criptomonedas enviadas a otro monedero);
- ventas de una criptomoneda de vuelta a euros;
- staking a través de Kamino;
- metales preciosos, o una divisa recibida en lugar de una criptomoneda;
- una comisión pagada en una divisa distinta de la de la compra (en una criptomoneda, por ejemplo), o una comisión sobre un depósito: aquí se deja fuera la **fila completa**, incluida la compra;
- cualquier otro tipo de fila.

Se enumeran en las advertencias de importación, en una advertencia ámbar con las filas del archivo y un enlace para abrir una incidencia en GitHub. Abre esa incidencia, por favor: con un archivo real (anonimizado) podemos añadirlas. Mientras tanto, añádelas a mano.

## 🕛 Fechas {: #dates }

El archivo registra cada instante en UTC (por ejemplo, `2026-10-01T22:05:00Z`), y su columna `Timezone` indica la zona horaria de la exportación. LibreFolio registra la fila en el **día de ese instante en esa zona horaria**: con `Europe/Paris`, el ejemplo anterior es el 2 de octubre; con `UTC`, es el 1 de octubre.

Una fila cuya `Timezone` esté vacía o sea desconocida para LibreFolio (nunca la adivina), o cuyo día sea posterior a hoy, no se importa: se incluye en la segunda advertencia ámbar, la de las filas que no se pueden leer.

## 🔢 Números {: #numbers }

Todavía no se ha confirmado el separador decimal del archivo: LibreFolio supone un **punto** (`100.00`). Un importe que contenga una coma, un espacio o un símbolo de moneda no se adivina: la fila se enumera entre las filas que no se pueden leer, con el mismo enlace para abrir una incidencia. Si tu archivo escribe `100,00`, infórmalo, por favor.

## 📝 Notas {: #notes }

- El plugin se creó a partir de las columnas y los tipos de fila de una exportación mensual real, sin sus cifras: el primer archivo real puede mostrar algo nuevo, y es posible que las filas inusuales aún no estén cubiertas.
- ¿Algo no cuadra? Por favor, [abre una incidencia](https://github.com/Librefolio/LibreFolio/issues) con un archivo de ejemplo anonimizado.

## 🔗 Referencia para desarrolladores {: #developer-reference }

→ [Proveedor Deblock — Detalles de implementación](../../../developer/backend/brim/providers_list.md)
