# 📥 <img src="https://www.credit-agricole.it/favicon.ico" alt=""> Crédit Agricole

Crédit Agricole es a la vez tu **banco y tu bróker**, y muestra las mismas operaciones en dos listas: un cupón, una compra, un reembolso de fondo o un bono vencido aparece en la lista de tus **valores** y en la lista de tu **cuenta**.

Para importarlos sin contar nada dos veces, descarga **ambas listas y súbelas juntas**: LibreFolio reconoce que dos filas son la misma operación y la importa una sola vez, con el efectivo que realmente se movió en tu cuenta.

!!! warning "El archivo de la cuenta no puede ir solo"

    El archivo de valores es el necesario: con él solo, cada fila con dinero se importa con su propio efectivo ([cómo](before-your-account-export.md)). Un archivo de la cuenta subido por sí solo no se importa: el asistente pide la exportación de valores.

## 📤 Exportar desde el banco

Descargas dos listas de la banca en línea: los movimientos de la cuenta, tan atrás como permita el banco, y los movimientos de valores, desde el día en que se abrió tu dossier.

![Crédit Agricole — exportación de los movimientos de la cuenta con aviso del periodo](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/03C_CA_ExportMovimentiContiConWarning.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Paso a paso: **[Exportar desde el banco](export-from-the-bank.md)**. Tu lista de valores puede empezar antes que tu lista de la cuenta: consulta **[Antes de la exportación de la cuenta](before-your-account-export.md)**.

## 🧺 Sube el conjunto {: #upload-the-set }

Sube el archivo o los archivos de la cuenta y el archivo o los archivos de valores en la misma subida. El asistente de importación los muestra como un **conjunto** con las dos exportaciones, cuántas filas tiene cada una y el periodo que cubre. Si falta una, lo indica (**Falta un archivo**) y ofrece **Subir el archivo que falta**.

Después de **Analizar**, el detalle del conjunto muestra el panel **Emparejamiento valores ↔ efectivo**: lo que hizo LibreFolio con cada fila.

- **pares** — una operación encontrada en ambas listas, importada una sola vez;
- **filas independientes** — filas importadas por sí solas: todo lo de la cuenta que no tiene contrapartida en la lista de valores (salario, facturas, comisiones…), los valores traspasados desde otro dossier y las filas de valores con dinero en días que [ningún archivo de la cuenta cubre](before-your-account-export.md), con su propio efectivo;
- **excluidas** — filas que *no* se importan, cada una con su motivo (más abajo).

### 🔄 Cómo se importa una pareja

LibreFolio busca el mismo tipo de operación, el mismo importe (al céntimo) y la misma **fecha valor** en las dos listas. Por ejemplo, con números inventados:

| Lista de valores | Lista de la cuenta | Importado |
|:----------------|:-------------|:---------|
| `CEDOLA`, BTP Demo 2033, 87.50, fecha valor 22/03 | Cupón de BTP Demo 2033, 87.50 abonado, retención (`RITENUTA`) 12.50, fecha valor 22/03 | **Interés** 100.00, más un **Impuesto** de −12.50 |
| `ACQ.CONT.SU MERC.`, BTP Demo 2033, 5,010.00, fecha valor 10/03 | Cargo de 5,010.00, fecha valor 10/03 | **Compra**, con un importe de efectivo de −5,010.00 |

La fecha de la transacción es siempre la **fecha de operación** (el día en que se dio la orden o se contabilizó el cupón), nunca la fecha valor; las dos pueden diferir en días. El efectivo es el de tu cuenta, así que no se añade ningún depósito ni retiro automático.

LibreFolio nunca adivina: cuando dos filas podrían ser la misma operación y no hay forma de saberlo, deja fuera la fila de valores y lo indica; la fila de la cuenta es efectivo real, así que se importa igualmente por sí sola.

## 🚫 Filas que se quedan fuera

Las filas excluidas se muestran en los avisos del importador con el detalle de las filas, para que puedas añadirlas a mano si son movimientos reales. *Aún no liquidadas* y *Sustituidas por otro archivo que cubre los mismos días* son solo informativas; las demás son advertencias.

| Motivo | Qué significa | Qué hacer |
|:-------|:--------------|:-----------|
| Sin contrapartida | La exportación de la cuenta cubre ese día, pero no tiene ninguna fila con el mismo tipo, el mismo importe al céntimo y la misma fecha valor | Compara las dos filas o introduce la operación a mano |
| Ambiguas | Varias filas podrían ser la misma operación (solo se deja fuera la fila de valores; la fila de la cuenta se importa como efectivo) | Introduce los movimientos reales a mano |
| Aún no liquidadas | El efectivo llega después del último día de la exportación de la cuenta | Nada: la fila llegará con tu próxima importación |
| Liquidadas antes del inicio del extracto | Un día de la operación está cubierto por un archivo de la cuenta y el otro no (en el borde de un archivo, o junto a un hueco) | Descarga la lista de la cuenta de ese periodo o introdúcela a mano |
| Sustituidas por otro archivo que cubre los mismos días | Otro archivo para los mismos días tiene más filas | Nada |
| Tipo desconocido | Una operación de valores que LibreFolio no conoce | Abre una incidencia con el enlace que hay bajo el aviso |

Una fila de la cuenta nunca se queda fuera por falta de pareja: es efectivo real que se movió, así que siempre se importa. Solo se omite una fila cuyo importe no se puede leer, con un aviso, y una fila de importe cero se deja fuera.

## 🕳️ Un mes sin archivo de la cuenta {: #month-without-account-file }

Imagina que el archivo de la cuenta termina el 30 de junio con un saldo de 1,000.00 y el siguiente empieza el 1 de agosto con un saldo inicial de 900.00. Nada dice qué pasó en julio: julio es un **hueco**.

LibreFolio ve que los saldos difieren en −100.00 a lo largo de un periodo que ningún archivo cubre, te lo dice (**Ninguna exportación de la cuenta cubre 01/07 – 31/07**) y, en el paso **[Alinear con el banco](../how-to/align-with-the-bank.md)**, propone una corrección de efectivo de −100.00 el 31/07 (**Después del hueco**).

Qué hacer:

- Si el banco todavía tiene julio, **descarga la lista de la cuenta de ese mes y súbela con las demás**: entonces los saldos cuadran y la corrección desaparece por sí sola.
- Si no puedes, mantén la corrección: así tu efectivo coincidirá con el banco.

El mismo paso muestra un **Punto de partida** — el efectivo al inicio de la exportación de la cuenta y las posiciones que tus archivos demuestran — y una **Comprobación de fin de periodo** con el saldo del banco al final de cada archivo.

Una comprobación que **no coincide** nunca se corrige automáticamente: si todas las filas están ahí, normalmente significa que falta un movimiento o que se dejó fuera más arriba.

!!! note "Saldos que no cuadran"

    Cuando los saldos de dos archivos difieren aunque haya movimientos entre medias, LibreFolio no corrige nada: te avisa de que los saldos no cuadran y solo los compara. Un hueco posterior a ese punto también se compara solamente. Comprueba que a ninguna exportación le falte un día o que no se haya cortado a medias.

!!! info "Archivo de la cuenta sin saldos"

    Con solo el **CSV** de la cuenta (o un Excel sin saldos) LibreFolio no puede comprobar tu efectivo frente al banco, y un CSV que empieza antes del primer saldo de un Excel parte de un [saldo que calcula LibreFolio](before-your-account-export.md#a-starting-balance-worked-out-for-you). Sin ningún saldo, añade tú el saldo inicial: lee **Saldo Iniziale** y **Data dal** en la exportación Excel del banco y añade un **Depósito** de ese importe en esa fecha con el [formulario de transacción](../../form.md).

## 🔄 Qué se importa

| En las exportaciones | Se importa como |
|:---------------|:------------|
| Cupón encontrado en ambas listas | **Interés**, con una retención indicada (`RITENUTA`) como **Impuesto** aparte |
| Compra encontrada en ambas listas (`ACQ.CONT.SU MERC.`, `SICAV: SOTTOSCR`) | **Compra** |
| Reembolso de fondo encontrado en ambas listas (`FONDI: RIMBORSO`) | **Venta** |
| Bono vencido encontrado en ambas listas (`TITOLI SCADUTI`) | **Venta** a la par (100), más **Interés** por cualquier importe pagado por encima de la par |
| `GIRO ALTRO DOSSIER`, `VERS.TITOLI` | **Ajuste**: valores traspasados desde otro dossier, como una herencia, a su precio contable y sin efectivo |
| Salario o pensión, pagos con tarjeta, facturas, retiros de efectivo, transferencias | **Depósito** o **Retiro**, según el signo del importe |
| Cupones y dividendos sin fila de valores | **Interés** o **Dividendo**, vinculados al valor cuando la línea da su ISIN |
| Intereses de la cuenta y la comisión mensual (`INTERESSI/COMPETENZE`) | **Interés** cuando se abona, **Comisión** cuando se carga |
| Comisiones y cargos | **Comisión**, o **Impuesto** para el impuesto sobre plusvalías, el impuesto de timbre y las retenciones |
| Compras y ventas de valores que no tienen fila de valores | **Compra** o **Venta** cuando los cupones del mismo bono dan la cantidad; de lo contrario, una fila de efectivo para que la completes |
| Un reembolso de fondo pagado por transferencia bancaria sin fila de valores | Un **Depósito** para que lo completes: el banco indica el dinero, no las participaciones vendidas |
| Cualquier otra operación | **Depósito** o **Retiro** según el signo, incluida en un aviso para que la compruebes |

**Gastos enlazados a su operación.** Tres gastos nombran la fila por la que se pagaron y quedan [enlazados](../../form.md#linked-charges) a ella:

- la retención (`RITENUTA`) de un cupón, a ese cupón;
- los gastos de desprendimiento de cupón (`SPESE STACCO CEDOLA DEL <date>`), al único cupón de ese valor en esa fecha;
- el impuesto sobre las plusvalías (`ADDEBITO CAPITAL GAIN … DATA:<date>`), a la única venta de esa fecha: enlazado, toma el valor de la venta y ya no te pide que asignes uno.

Cuando ninguna fila coincide, o podría coincidir más de una (un cobro de ese día aún sin resolver cuenta como una), el gasto sigue siendo una **Comisión** o un **Impuesto** por sí solo, igual que las demás comisiones y cargos. Gastos ya guardados sin enlace: [Gastos de una importación](../../linked-charges/index.md#import).

## ⚠️ Conviene saber

- **Algunas filas piden tu ayuda** en el paso **Correcciones** del asistente ([cómo funciona](../how-to/extra-steps.md)):
    - operaciones sin cantidad y reembolsos de fondos: elige el tipo, el valor y la cantidad;
    - operaciones cuyo importe puede incluir intereses devengados y comisiones: añádelos en **¿Separar el precio de los gastos?**, a partir de tu nota de contrato (*nota informativa*). Cada uno se convierte en una **Comisión** o un **Impuesto** (los intereses devengados son una **Comisión**) [enlazado a la operación](../../form.md#linked-charges), que queda esperando debajo de ella en el editor, tras la ficha **N gastos**;
    - gastos que no nombran ningún valor: asígnalos o déjalos en la cuenta.
- **Los valores se emparejan por nombre.** La exportación de valores no da ISIN. Una pareja toma el ISIN de su fila de cupón en la lista de la cuenta, cuando la hay; empareja los demás valores en el panel **Resolver Activos** de [Revisión](../how-to/review.md).
- **Importes tal como están escritos**, en la moneda de cada fila, sin conversión. Las fechas son las fechas de operación.
- **Mensajes en italiano.** La mayoría de los avisos del importador sobre estos archivos están en italiano, igual que el informe.

## 🚧 Limitaciones conocidas

- **El impuesto sobre las plusvalías y su venta.** El enlace del impuesto sobre las plusvalías con la venta de su fecha aún no se ha comprobado con extractos reales: revísalo en la vista previa de la importación y, si cae en la venta equivocada, [abre una issue](https://github.com/Librefolio/LibreFolio/issues).

## 🔗 Referencia para desarrolladores

→ [Importador de Crédit Agricole — Detalles de implementación](../../../../developer/backend/brim/credit_agricole/index.md)
