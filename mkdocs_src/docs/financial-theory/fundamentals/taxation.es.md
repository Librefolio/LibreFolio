# 💰 Fiscalidad y eficiencia fiscal

Comprender la fiscalidad es esencial para maximizar la rentabilidad de las inversiones a largo plazo. Esta página cubre los fundamentos teóricos —**no las normas específicas de cada jurisdicción**— de cómo interactúan los impuestos con el crecimiento de la cartera.

!!! warning "No es asesoramiento financiero"

    LibreFolio no proporciona asesoramiento fiscal. Cada jurisdicción tiene normas diferentes en materia de tipos impositivos, períodos de tenencia, arrastre de minusvalías y métodos de emparejamiento. Consulte a un profesional fiscal cualificado para su situación concreta.

---

## 📊 Plusvalías y minusvalías

Cuando vende un activo, la diferencia entre el precio de venta y el precio de compra determina su **plusvalía** o **minusvalía**:

$$
\text{Plusvalía} = P_{sell} - P_{buy} - \text{Comisiones}
$$

- **Plusvalía** ($> 0$): vendió por más de lo que pagó → hecho imponible en la mayoría de las jurisdicciones
- **Minusvalía** ($< 0$): vendió por menos de lo que pagó → puede compensar plusvalías futuras

### 🔄 Realizadas frente a no realizadas

| Tipo | Definición | Impacto fiscal |
|------|-----------|------------|
| **No realizada** (plusvalía/minusvalía latente) | El activo aún se mantiene; la plusvalía/minusvalía existe solo sobre el papel | No tributa (en la mayoría de las jurisdicciones) |
| **Realizada** | El activo se ha vendido; la plusvalía/minusvalía queda fijada | Normalmente da lugar a un hecho imponible |

Esta distinción es la base del **diferimiento fiscal**: al no vender, se difiere el hecho imponible indefinidamente.

### 📋 Métodos de emparejamiento

Cuando ha comprado el mismo activo varias veces a precios diferentes, ¿con qué compra se empareja una venta?

| Método | Regla | Efecto |
|--------|------|--------|
| **FIFO** (First In, First Out) | Se venden primero las participaciones más antiguas | Opción predeterminada más común |
| **LIFO** (Last In, First Out) | Se venden primero las participaciones más recientes | Puede minimizar/maximizar las plusvalías |
| **Precio medio de compra (PMC)** | No se empareja ningún lote: cada unidad lleva el precio medio de compra (PMC) del conjunto | Suaviza el resultado a lo largo de las compras |
| **Identificación específica** | Usted elige qué lote vender | Máxima optimización fiscal |

Un pequeño ejemplo. Se compraron 10 unidades a 100 en enero y 10 a 120 en marzo; se vendieron 10 a 130 en junio:

| Método | Lote cerrado | Realizado | Qué queda |
|--------|-----------|----------|------------|
| FIFO | Enero | $10 \times (130 - 100) = 300$ | 10 a 120 |
| LIFO | Marzo | $10 \times (130 - 120) = 100$ | 10 a 100 |
| PMC (110) | ninguno | $10 \times (130 - 110) = 200$ | 10 a 110 |

A lo largo de toda la vida de una posición, los métodos acaban generando el mismo total; difieren en **cuándo** se realiza la plusvalía y, por tanto, en qué ejercicio fiscal se imputa.

!!! info "LibreFolio empareja en FIFO y en LIFO"

    El análisis de lotes calcula ambos emparejamientos en tiempo de ejecución, en una sola solicitud, y el panel de lotes alterna entre ellos (primero FIFO, sin guardar). El emparejamiento se calcula bajo demanda y nunca se almacena en la base de datos. El resto de la aplicación —el panel, las páginas del bróker— calcula según el **precio medio de compra (PMC)**, que no es un método de emparejamiento: las líneas de [precio medio de compra (PMC)](../technical-analysis/performance-metrics/weighted-average-cost.md) existen junto a los lotes. No se ofrece la identificación específica (elegir el lote).

### 🇮🇹 Italia: qué método nombra la ley { #italy }

La ley italiana nombra un método distinto para cada uno de sus dos regímenes fiscales para personas físicas:

| Régimen | Quién calcula el impuesto | Método | Fuente |
|--------|----------------------|--------|--------|
| **Dichiarativo** (autodeclarado) | Usted, en su declaración de la renta | **LIFO**: las unidades vendidas primero son las adquiridas más recientemente | Art. 67, apartado 1-bis, TUIR (d.P.R. 917/1986), para las rentas de 2026; desde el 1 de enero de 2027, art. 76, apartado 2, del nuevo TUIR (d.lgs. de 19 de junio de 2026, n.º 117), sin cambios sustanciales. La Agenzia delle Entrate lo denomina «metodo L.I.F.O.» (Risposta n.º 204/2023) |
| **Amministrato** (gestionado por el bróker) | El intermediario, como agente de retención | **Precio medio de compra (PMC)** de cada categoría homogénea: no se empareja ningún lote | Art. 6, apartado 4, d.lgs. 461/1997; desde 2027, art. 306, apartado 5, del nuevo TUIR |

FIFO no es el método de ninguno de los dos regímenes. Por tanto, para quien declara en Italia, la **vista LIFO** del panel de lotes es la que se aproxima a la ley; para quien está en el régimen gestionado, la cifra más cercana es la plusvalía realizada según el PMC que muestran el panel y las páginas del bróker.

!!! warning "Tres límites del emparejamiento de LibreFolio"

    1. **Un lote se fecha con los datos de que dispone LibreFolio.** Cuando en el análisis están incluidos todos los brókeres de una transferencia, un lote transferido conserva su fecha de compra y la cola del bróker de llegada lo ordena por esa fecha. Visto desde un solo bróker, las unidades llegan sin fecha de compra, así que el lote nace el día en que llega. Por tanto, el panel y la página de un bróker pueden fechar de forma distinta un lote, y cerrar uno diferente, en cualquiera de los dos métodos.
    2. **La cola es por bróker.** Una venta cierra los lotes mantenidos en el bróker que vende, tanto en FIFO como en LIFO. La regla sobre LIFO no menciona la cuenta: las fuentes discrepan sobre si se aplica por cuenta (la Agenzia, sobre cuentas en moneda extranjera: «per ciascun conto», Risposta n.º 204/2023) o a todas las cuentas del contribuyente (un comentario en Il Sole 24 Ore, 8 de diciembre de 2018).
    3. **El régimen gestionado no empareja lotes.** En ese régimen la ley utiliza el precio medio de compra (PMC): lea la plusvalía realizada según el PMC, no una vista de lotes.

!!! info "Puntos que las fuentes dejan abiertos"

    - **ETF y fondos**: una plusvalía es renta del capital, una minusvalía un «reddito diverso»; la regla de retención habla del precio medio de compra (PMC) de suscripción o adquisición, mientras que la minusvalía sigue el art. 67. En el régimen autodeclarado, las guías discrepan y ningún documento de la Agenzia lo resuelve.
    - **Criptoactivos**: el apartado 1-bis no los menciona; el LIFO para ellos en el régimen autodeclarado es una práctica señalada por fuentes secundarias, no el texto de la ley.

    Fuentes: [Agenzia delle Entrate, Risposta n.º 204/2023](https://www.agenziaentrate.gov.it/portale/documents/20143/4988698/Risposta+n.+204_2023.pdf/5189c15d-4fe7-f043-606b-2843bc00df74);
    [art. 67 TUIR](https://www.brocardi.it/testo-unico-imposte-redditi/titolo-i/capo-vii/art67.html);
    [d.lgs. 117/2026, nuevo TUIR (Gazzetta Ufficiale)](https://www.gazzettaufficiale.it/eli/id/2026/07/03/26G00131/sg);
    [art. 6 d.lgs. 461/1997 (Normattiva)](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:1997-11-21;461~art6).

---

## 🔄 Arrastre de minusvalías

La mayoría de las jurisdicciones permiten **arrastrar** las minusvalías para compensar plusvalías futuras:

$$
\text{Plusvalía imponible}_t = \max(0, \text{Plusvalías realizadas}_t - \text{Minusvalías arrastradas}_{t-1})
$$

Parámetros clave que varían según la jurisdicción:

- ⏳ **Duración**: cuánto tiempo pueden arrastrarse las minusvalías (p. ej., 4 años en Italia, sin límite en Alemania, 7 años en EE. UU. para determinados tipos)
- 📊 **Alcance**: si las minusvalías de una clase de activos pueden compensar plusvalías de otra
- 🚫 **Normas sobre ventas ficticias (wash sale)**: restricciones a recomprar un activo vendido dentro de un plazo corto para reclamar la minusvalía

---

## ⏳ Ventaja del diferimiento fiscal { #tax-deferral-advantage }

Uno de los conceptos más potentes de la inversión fiscalmente eficiente es **diferir** el hecho imponible el mayor tiempo posible. Las matemáticas favorecen claramente el diferimiento:

### 📐 La fórmula

Compare dos escenarios a lo largo de $n$ años con una rentabilidad anual $r$ y un tipo impositivo $\tau$:

**Escenario A — Tributación anual** (p. ej., fondo de reparto):

$$
V_A = P \cdot (1 + r \cdot (1 - \tau))^n
$$

**Escenario B — Tributación al final** (p. ej., fondo de acumulación):

$$
V_B = P \cdot (1 + r)^n - \tau \cdot [P \cdot (1 + r)^n - P] = P \cdot [(1 + r)^n \cdot (1 - \tau) + \tau]
$$

### 📊 Ejemplo numérico

Con $P = 10{,}000$, $r = 7\%$, $\tau = 26\%$, $n = 20$ años:

| Escenario | Valor final | Rentabilidad efectiva |
|----------|------------|-----------------|
| Tributación anual | 27.458 € | 5,18 % anual |
| Tributación al final | 31.236 € | 5,86 % anual |
| **Ventaja del diferimiento** | **+3.778 €** | **+0,68 % anual** |

```mermaid
xychart-beta
    title "10.000 € al 7 %, impuesto 26 %"
    x-axis "Años" [0, 5, 10, 15, 20, 25, 30]
    y-axis "Valor final (€)" 10000 --> 60000
    line [10000, 12873, 16570, 21330, 27458, 35345, 45498]
    line [10000, 12979, 17157, 23017, 31236, 42763, 58931]
```

La línea superior es el impuesto pagado al final; la inferior, el impuesto pagado cada año. La diferencia es pequeña durante una década y luego crece más rápido que cualquiera de las dos líneas: a lo largo de 30 años supera los 13.000 € sobre la misma inversión de 10.000 €.

---

## 📦 Instrumentos de acumulación frente a distribución

Esta ventaja del diferimiento se manifiesta directamente en la elección entre vehículos de inversión de acumulación y de distribución:

### 📈 Acumulación (p. ej., ETF Acc)

- Los dividendos son **reinvertidos internamente** por el fondo
- **Ningún hecho imponible** hasta que venda las participaciones del fondo
- Pleno beneficio del [crecimiento compuesto](../technical-analysis/synthetic-benchmarks/compound.md) sobre el importe antes de impuestos
- Ideal para inversores a largo plazo que buscan el máximo crecimiento

### 💵 Distribución (p. ej., ETF Dist)

- Los dividendos se **abonan** periódicamente
- Cada distribución es un **hecho imponible** (tributa de inmediato)
- Recibe efectivo, pero pierde el beneficio de la capitalización compuesta sobre la parte gravada
- Útil si necesita ingresos de sus inversiones

### 🔗 Conexión con los modelos de crecimiento

- **[Crecimiento lineal](../technical-analysis/synthetic-benchmarks/linear.md)** aproxima el comportamiento cuando los dividendos se reciben pero **no se reinvierten**: el crecimiento es aditivo
- **[Crecimiento compuesto](../technical-analysis/synthetic-benchmarks/compound.md)** representa el caso ideal con reinversión total: el crecimiento es multiplicativo y es el que más se beneficia del diferimiento fiscal

---

## ⚠️ Consideraciones específicas de cada jurisdicción

Cada país tiene su propio marco fiscal. Parámetros clave que varían:

| Parámetro | Ejemplos |
|-----------|---------|
| **Tipo impositivo sobre las plusvalías** | 26 % (Italia), 25 % (Alemania), 0-20 % (EE. UU., según el período de tenencia) |
| **Ventajas por período de tenencia** | Algunos países reducen los tipos para posiciones a largo plazo |
| **Duración del arrastre de minusvalías** | 4 años (Italia), sin límite (Alemania), 7 años (EE. UU. para algunos tipos) |
| **Convenios para evitar la doble imposición** | Afectan a los dividendos de acciones extranjeras |
| **Mínimos exentos** | Umbrales anuales por debajo de los cuales las plusvalías no tributan |
| **Normas específicas para criptoactivos** | En rápida evolución; a menudo reciben un tratamiento distinto del de los activos tradicionales |

!!! abstract "El papel de LibreFolio"

    LibreFolio registra sus transacciones y calcula las plusvalías y minusvalías realizadas según el precio medio de compra (PMC), y por lote en FIFO y en LIFO. Proporciona la **base de información** para la declaración fiscal, pero no genera declaraciones de impuestos ni aplica normas específicas de cada jurisdicción. Exporte los datos de sus transacciones y consulte a un profesional fiscal.

---

## 🔗 Relacionado

- 📈 **[Rentabilidades y tasas de crecimiento](returns.md)** — Cómo medir y anualizar las rentabilidades
- 🎯 **[Benchmarks sintéticos](../technical-analysis/synthetic-benchmarks/index.md)** — Visualización del crecimiento lineal frente al compuesto
- 📅 **[Convenciones de recuento de días](day-count.md)** — Cómo afectan los períodos de tiempo a los cálculos
