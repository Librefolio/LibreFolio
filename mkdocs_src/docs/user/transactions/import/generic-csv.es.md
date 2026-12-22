# <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6m1.8 18H14v-2h1.8v2m0-3H14v-2h1.8v2m0-3H14V9.8h1.8v4.2M13 9V3.5L18.5 9H13M6 20V4h5v7h7v9H6z"/></svg> CSV genérico

El importador **CSV genérico** lee un archivo CSV que prepares tú mismo. Nombra sus columnas como en la
[referencia de columnas](#column-reference) — `date` y `type` como mínimo — y LibreFolio las reconoce
por sus nombres: no hay que asignar nada manualmente.

## 🎯 Cuándo usarlo

- Tu bróker no está en la [lista de brókers compatibles](index.md).
- Tu bróker ha cambiado su exportación y su importador aún no la lee.
- Llevas tu propia hoja de cálculo o un script escribe el CSV por ti.

## ⚙️ Cómo importarlo

1. **Prepara el archivo.** Guárdalo como `.csv` (desde Excel, guarda una copia como CSV). Su primera fila contiene los nombres de las
   columnas, como en la [referencia de columnas](#column-reference); las demás columnas se ignoran.
2. **Súbelo** en el **[Asistente de importación](how-to/index.md)** y asígnalo a su bróker.
3. **Comprueba el plugin** en **Seleccionar archivos**: si **CSV genérico** no está ya elegido, selecciónalo en
   la columna **Plugin** del archivo.
4. **Analiza y revisa.** Cada fila se convierte en una transacción.

!!! tip "Un archivo por bróker — no un archivo por divisa"

    Cada fila de un archivo se importa al bróker que asignes a ese archivo, así que nunca mezcles dos
    brókers en un mismo CSV. Las filas en distintas divisas pueden compartir el mismo archivo, ya que cada fila lleva
    su propio `currency`; también puedes dividir el historial de un bróker en varios archivos, uno por año
    por ejemplo, e importarlos juntos.

!!! tip "¿Varias columnas de fecha? Usa la fecha de la operación"

    LibreFolio lee **una** columna de fecha por archivo, nunca dos. Si la cabecera contiene varias columnas
    con un nombre de fecha aceptado (por ejemplo, `trade_date` y `settlement_date`, consulta la
    [referencia de columnas](#column-reference)), toma la **primera, leyendo de izquierda a derecha**,
    e ignora las demás. Una columna con otro nombre, como `order date`, no se lee en absoluto.

    En la columna de fecha pon la **fecha de la operación**: el día en que se realizó la operación o la transacción, no
    el día de liquidación o de registro, que puede llegar días después. Esto es especialmente importante cuando escribes
    el CSV a mano o haces que otra IA lo escriba por ti: dile que use la fecha de la operación y que
    deje las demás fechas fuera del archivo.

### 🧯 Si algo sale mal

- **"no se encontró la columna obligatoria 'date'"** (o `type`): la primera fila no tiene esa columna o le da
  otro nombre. Añádela, o cambia el nombre de la columna por uno aceptado, y vuelve a subir el archivo.
- **Falta una fila**: las filas que LibreFolio no puede leer — un tipo desconocido, una fecha en un formato desconocido,
  un `currency` vacío — se omiten y se listan entre las advertencias del paso **Analizar**; las filas con
  un signo incorrecto aparecen como problemas de validación. Corrígelas en el archivo y vuelve a subirlo.
- **El espacio de trabajo masivo pide un coste en una fila `ADJUSTMENT`**: introduce el coste de **una** unidad,
  no el valor total de la posición. Solo lo pide una fila que añade unidades: una que quita
  unidades (una cantidad negativa) no tiene valor. Escríbelo en el archivo con la
  [columna `cost_basis`](#cost-basis) y la pregunta no aparece.
- **El espacio de trabajo masivo pide un valor en una fila `REWARD`**: introduce el valor de **una** unidad el día en que
  la recibiste, no el total. Escríbelo en el archivo con la columna `cost_basis` para evitar la pregunta.

### 📅 Formato de fecha {: #day-month-order }

Una fecha como `03/04/2025` puede significar el 3 de abril o el 4 de marzo, y un año puede escribirse con dos dígitos
(`03/04/26`). LibreFolio te permite elegir cómo lee el importador CSV genérico las fechas de tus archivos. La
elección es solo tuya: otras personas del mismo LibreFolio conservan la suya.

Abre **Configuración › Plugins**, busca **Importaciones de brókers** y establece **Formato de fecha**. Cada opción muestra la
forma de la fecha y un ejemplo completo:

| Opción | Ejemplo |
|--------|---------|
| `dd/mm/yyyy` (la opción predeterminada) | `03/04/2025` = **3 de abril de 2025** |
| `mm/dd/yyyy` | `03/04/2025` = **4 de marzo de 2025**, tal como se escribe en Estados Unidos |
| `dd/mm/yy` | `03/04/26` = **3 de abril de 2026** |
| `mm/dd/yy` | `03/04/26` = **4 de marzo de 2026** |
| `yy/mm/dd` | `26/04/03` = **3 de abril de 2026** |
| `yyyy-mm-dd` | `2026-04-03` = **3 de abril de 2026** |

`dd/mm/yyyy` es la forma en que LibreFolio siempre ha leído las fechas, así que nada cambia si nunca abres la configuración.
Con `dd/mm/yyyy` y `mm/dd/yyyy`, una fecha que solo se puede leer en un orden siempre se lee bien: `25/12/2025`
es el 25 de diciembre, porque no existe el mes 25. Con las opciones de año de dos dígitos, el orden que elijas es el
único que se usa, y `yy` sigue la regla habitual: `00`–`68` son 2000–2068, `69`–`99` son 1969–1999. Las fechas
escritas como `2025-12-25`, `20251225` o `25 Dec 2025` tienen un único significado y nunca se desplazan.

Una fila cuya fecha no se pueda leer en el formato elegido se deja fuera, y el análisis lo indica para cada fila
(*Fila 4: 25/12/26 no es una fecha válida en el formato mm/dd/yy…*), con indicaciones de dónde corregirla: corrige la fecha
en el archivo, o cambia el **Formato de fecha** en **Configuración › Plugins** y pulsa **Volver a analizar todo**. Después de la
vigésima fila de este tipo, una sola nota contabiliza las restantes.

!!! tip "Vuelve a analizar el archivo después de cambiarlo"

    Un archivo que ya analizaste conserva las fechas con las que se leyó. Después de cambiar la configuración, el archivo
    el estado del archivo en el asistente indica **Obsoleto**: pulsa **Reanalizar** (o **Reanalizar todos**) y luego revisa
    las filas.

---

## 💸 Comisiones e impuestos {: #fees-and-taxes }

Una comisión o un impuesto puede llegar ya [vinculado](../form.md#linked-charges) a su operación, de dos maneras.

### ➕ En dos columnas más

Escribe el coste en la columna `fee` o `tax` de la fila de la operación, y deja `amount` solo para la operación.

```csv
date,type,quantity,amount,currency,asset,fee,tax,description
2025-01-02,BUY,10,-1000.00,EUR,AAPL,2.00,1.00,Buy with its costs
2025-03-15,DIVIDEND,,20.00,EUR,AAPL,,5.20,Dividend with its withholding
```

La compra recibe una **Comisión** de 2,00 EUR y un **Impuesto** de 1,00 EUR, el dividendo un **Impuesto** de 5,20 EUR, cada uno con la fecha,
la moneda y el instrumento de la fila. Un signo menos en estas dos columnas no cambia nada: siempre son costes.

!!! warning "No cuentes un coste dos veces"

    `amount` no debe incluir la comisión ni el impuesto. Si tu total los incluye, réstalos primero.

### 🔗 En filas propias

Para un coste con otra fecha u otra moneda, escribe su propia fila `fee` o `tax`. Dale un nombre a la operación en la
columna `ref`, y escribe el mismo nombre en la columna `parent_ref` del coste.

```csv
date,type,quantity,amount,currency,asset,ref,parent_ref,description
2025-01-02,BUY,5,-500.00,USD,MSFT,order-1,,Buy
2025-01-03,FEE,,-1.50,EUR,,,order-1,Order fee billed the next day
```

??? info "Un coste que queda solo"

    Un coste se importa sin vincular cuando su `parent_ref` no nombra ninguna fila o nombra dos, una fila que no puede tener costes, o una
    fila con otro instrumento. El paso **Analizar** te avisa con el número de fila.

    También te avisa cuando una celda `fee` o `tax` no es un número, y cuando una fila `fee` o `tax` rellena esas
    dos columnas: ahí no se leen.

---

## 💱 Cambio de divisa {: #currency-exchange }

Un cambio de divisa son dos filas de tipo `FX_CONVERSION`: el dinero que sale y el dinero que llega. Dale
a ambas el mismo texto en la columna `link`, el que quieras.

```csv
date,type,amount,currency,link,description
2025-01-03,FX_CONVERSION,-1000.00,EUR,fx-1,Euros sold
2025-01-03,FX_CONVERSION,1090.00,USD,fx-1,Dollars bought
```

Las dos filas pueden estar lejos una de otra en el archivo. Un `link` que nombra una fila, o tres, no importa ninguna de ellas y lo dice
en el paso **Analizar**, con las filas que encontró.

??? info "Una comisión en un cambio de divisa"

    Una comisión por el cambio es una fila `FEE` propia, importada sin vincular: un cargo no puede pertenecer a una de las dos
    filas de una pareja. Un `parent_ref` que nombra una fila así recibe el mismo aviso que cualquier coste que queda solo.

---

## 🧩 Más columnas {: #more-columns }

Todas son opcionales, y solo se lee su nombre exacto: no hay nombres alternativos.

### 🏷️ Etiquetas {: #tags }

Escribe las etiquetas de una fila en `tags`, separadas por `|` (una coma también sirve): `growth|us`. Van después de las dos que LibreFolio
añade siempre, `import` y `csv`, y la comisión o el impuesto escritos en las columnas `fee` y `tax` de la fila también las llevan.

### 📈 Coste de adquisición {: #cost-basis }

Para un `ADJUSTMENT` que añade unidades, o un `REWARD`, escribe el coste de **una** unidad en `cost_basis`: la pregunta del
espacio de trabajo masivo no aparece. Su moneda es `cost_basis_currency`, o el `currency` de la propia fila cuando está vacío.
Un coste de `0` es un coste: un regalo recibido a 0.

`cost_basis_mode` está vacío o es `manual` para conservar el coste que escribiste. Con `auto` o `auto-detail` LibreFolio calcula el
coste por sí mismo al guardar. Cualquier otra palabra deja la fila fuera, y también un `cost_basis` que no sea un número.

### 🔎 El activo en tres columnas {: #asset-columns }

`asset` adivina si su texto es un ISIN, un símbolo o un nombre. Cuando sabes cuál es, dilo:
`asset_isin`, `asset_symbol` y `asset_name` rellenan cada campo tal como está escrito, así que `VWCE.DE` sigue siendo un símbolo. Las filas con el mismo
ISIN, o si no el mismo símbolo, o si no el mismo nombre, son un solo activo.

!!! example "Un archivo con las columnas nuevas"

    ```csv
    date,type,quantity,amount,currency,asset_isin,asset_symbol,asset_name,tags,cost_basis,cost_basis_currency
    2025-01-10,BUY,10,-1500.00,USD,US0378331005,AAPL,Apple Inc.,growth|us,,
    2025-02-01,ADJUSTMENT,5,,EUR,,VWCE.DE,Vanguard FTSE All-World,gift,40.00,EUR
    ```

---

## 🔄 Convertir un informe personalizado

Si tus datos provienen de otra herramienta, un script breve puede convertirlos en un CSV genérico. La
**[especificación técnica de CSV genérico](../../../developer/backend/brim/generic_csv.md)** describe
el formato por completo — signos, qué tipo usar en cada caso y ejemplos resueltos. Puedes pegarla en un asistente de IA
(ChatGPT, Claude, Gemini…) junto con algunas filas de ejemplo de tu archivo y pedirle el script.

---

## 📋 Referencia de columnas {: #column-reference }

Estas son las columnas que LibreFolio reconoce en un archivo CSV genérico. Los nombres de columna no distinguen entre mayúsculas y minúsculas y los espacios que los rodean se ignoran.

| Columna | ¿Obligatoria? | Alias aceptados | Descripción |
|--------|-----------|-----------------|-------------|
| **`date`** | ✅ Siempre | `data`, `settlement_date`, `value_date`, `trade_date`, `fecha`, `datum`, `transaction_date`, `exec_date` | Fecha de la transacción |
| **`type`** | ✅ Siempre | `tipo`, `transaction_type`, `operation`, `operazione`, `action`, `azione`, `trans_type`, `op_type` | Tipo de transacción — consulta los valores a continuación |
| **`quantity`** | Obligatoria para BUY/SELL/ADJUSTMENT | `quantità`, `qty`, `shares`, `azioni`, `units`, `unità`, `amount_shares`, `num_shares` | Número de unidades. **Negativo para SELL, positivo para BUY.** |
| **`amount`** | Obligatoria para la mayoría de los tipos | `importo`, `value`, `cash`, `cash_amount`, `total`, `totale`, `net_amount`, `gross_amount`, `price` | Impacto en efectivo. **Negativo cuando sale efectivo, positivo cuando entra efectivo.** Vacío para ADJUSTMENT. |
| **`currency`** | Opcional (por defecto, EUR) | `valuta`, `ccy`, `curr`, `currency_code`, `divisa`, `währung` | Código de divisa ISO 4217. EUR solo se aplica cuando el archivo no tiene columna de divisa: si la tiene, rellénala en cada fila con un `amount`, o esa fila se omite. |
| **`asset`** | Obligatoria para BUY/SELL/DIVIDEND/ADJUSTMENT/REWARD | `symbol`, `ticker`, `isin`, `asset_id`, `instrument`, `strumento`, `security`, `titolo`, `name`, `nome` | Ticker, ISIN o una cadena de texto con un nombre coherente para activos no cotizados |
| **`description`** | Opcional | `descrizione`, `notes`, `memo`, `note`, `details`, `dettagli`, `comment`, `commento` | Notas de texto libre |
| **`fee`** | Opcional | — | Una comisión pagada por la operación de la fila ([Comisiones e impuestos](#fees-and-taxes)) |
| **`tax`** | Opcional | — | Un impuesto pagado por la operación de la fila |
| **`ref`** | Opcional | — | Un nombre que le das a una operación |
| **`parent_ref`** | Opcional | — | En una fila `fee` o `tax`: el `ref` de su operación |
| **`link`** | En `FX_CONVERSION` | — | El mismo texto en las dos filas de un [cambio de divisa](#currency-exchange) |
| **`tags`** | Opcional | — | [Etiquetas](#tags) de la fila, separadas por `\|` |
| **`cost_basis`** | Opcional | — | El coste de una unidad de un `ADJUSTMENT` entrante o de un `REWARD` ([Coste de adquisición](#cost-basis)) |
| **`cost_basis_currency`** | Opcional | — | Su moneda; el `currency` de la fila cuando está vacío |
| **`cost_basis_mode`** | Opcional | — | `auto`, `auto-detail` o `manual` |
| **`asset_isin`**, **`asset_symbol`**, **`asset_name`** | Opcional | — | Los identificadores del activo, [leídos tal como están escritos](#asset-columns) |

??? info "Un texto que empieza por `=`, `+`, `-` o `@`"

    Escribe un apóstrofo delante, para que una hoja de cálculo no lo ejecute como fórmula: `'=note`. La importación quita
    un apóstrofo. Los archivos de [Descargar mis datos](../../settings/profile/index.md#your-data) ya lo llevan.

### 🏷️ Valores válidos de `type`

`BUY` · `SELL` · `DIVIDEND` · `INTEREST` · `DEPOSIT` · `WITHDRAWAL` · `FEE` · `TAX` · `ADJUSTMENT` · `REWARD` · `FX_CONVERSION`

Un `REWARD` es una recompensa recibida en unidades de un activo (staking, airdrop): una `quantity` positiva, sin `amount`. También
se lee como `reward`, `rewards`, `staking`, `staking reward`, `airdrop` o `premio`.

!!! warning "No admitidos: TRANSFER y CASH_TRANSFER"

    Cada uno es una pareja de filas entre dos brókers, y un archivo es de un solo bróker: esas filas se dejan fuera con una advertencia.
    Importa los dos lados como filas sueltas, una en cada bróker (`ADJUSTMENT`, o `WITHDRAWAL` y `DEPOSIT`), y vincúlalas
    después con las sugerencias del espacio de trabajo masivo.

---

## 🔗 Relacionados

- 🧙 **[Cómo importar](how-to/index.md)** — el Asistente de importación, paso a paso
- 🏦 **[Brókers compatibles](index.md)** — comprueba primero si tu bróker tiene su propio importador
- 🛠️ **[Especificación técnica de CSV genérico](../../../developer/backend/brim/generic_csv.md)** — el formato completo, para scripts y desarrolladores
