# 🧬 Motor FIFO — Ciclo de vida de los lotes y modelo de emparejamiento

## 💡 Resumen

Mientras que el [Precio medio de compra (PMC)](../weighted-average-cost.md) fusiona cada adquisición de una posición en un único promedio acumulado, el motor FIFO de LibreFolio hace un seguimiento de los **lotes individuales** —uno por cada tanda de adquisición— a lo largo de todo su ciclo de vida: apertura, cierres parciales, traspasos entre brókers, desdoblamientos y, finalmente, el cierre total.

Esta página describe la **mecánica** de ese motor: cómo se crean, se emparejan y se cierran los lotes. Para consultar las **métricas** derivadas de este motor (rentabilidad abierta/total, escalado qbq, asignación de ingresos, un ejemplo resuelto), véase [Análisis de lotes FIFO](fifo-lot-analysis/index.md).

El motor FIFO es independiente de la fuente de precios. Reproduce cantidades, lotes, fragmentos, traspasos y cierres realizados. Los niveles de valoración actuales quedan fuera de él: [Resolución de precios](../portfolio-engine/price-resolution.md) y `LotsAnalysisService` proporcionan los precios de referencia y actuales, así como el comportamiento de estimación a coste.

!!! info "Dos motores, dos preguntas"

    El [Motor de cartera](../portfolio-engine/index.md) (basado en PMC) responde: _"¿Cuál es mi coste base combinado para esta posición?"_

    El motor FIFO responde a una pregunta estructuralmente distinta: _"¿Qué tanda concreta de unidades estoy vendiendo y cómo ha rendido exactamente esa tanda?"_

---

## 🧱 ¿Qué es un lote?

Un **lote** es una tanda económica de adquisición de un activo: una única compra (BUY), el remanente abierto de un ajuste de inventario o una entrada por traspaso que conserva su coste base original. Un lote mantiene su propia identidad durante toda su vida, incluso cuando se mueve entre brókers o se divide en fragmentos.

| Propiedad | Significado |
|----------|---------|
| Dirección | `LONG` (comprado primero) o `SHORT` (vendido primero, solo donde el bróker permite posiciones cortas) |
| Fecha de apertura y bróker | Dónde y cuándo se creó el lote |
| Cantidad y coste originales | Fijados en la apertura; posteriormente solo se reescalan por desdoblamientos — nunca por traspasos |
| Cantidad abierta | Cuánto del lote **no** se ha emparejado todavía con una transacción opuesta |
| Custodia | Qué bróker (o brókers, a lo largo del tiempo) mantiene actualmente la cantidad abierta |
| Precio de referencia | `reference_unit_price` más `reference_price_source` (`exact`, `fallback`, `unavailable`) para las comparaciones de rentabilidad abierta |

---

## 🔁 Estados del ciclo de vida de un lote

| Estado | Significado |
|-------|---------|
| **OPEN** | Todavía no se ha emparejado nada — se sigue manteniendo la cantidad original completa |
| **PARTIALLY_CLOSED** | Parte del lote, pero no todo, se ha emparejado con transacciones opuestas posteriores |
| **CLOSED** | Todo el lote se ha emparejado — no queda nada abierto |

```mermaid
stateDiagram-v2
    direction LR
    [*] --> OPEN
    OPEN --> PARTIALLY_CLOSED: parte emparejada
    OPEN --> CLOSED: todo emparejado
    PARTIALLY_CLOSED --> CLOSED: el resto emparejado
    CLOSED --> [*]
```

Un lote pasa de OPEN → PARTIALLY_CLOSED → CLOSED estrictamente hacia adelante en el tiempo a medida que el emparejamiento lo consume; nunca se reabre. Independientemente de este ciclo de vida, un lote también puede etiquetarse:

- **IN_TRANSIT** — parte de su cantidad abierta está actualmente en tránsito entre brókers
- **DISTRIBUTED** — su cantidad abierta está actualmente repartida entre más de una ubicación de custodia a la vez
- **DEGRADED** — se ha registrado un problema de calidad de datos en este lote concreto (véase [Calidad de datos](#data-quality-best-effort-not-all-or-nothing) más abajo)

---

## 📅 Procesamiento cronológico de eventos

LibreFolio reproduce cada transacción de un activo **en orden cronológico**, clasificando cada una en un tipo de evento:

| Evento | Efecto |
|-------|--------|
| BUY | Primero cierra los lotes SHORT abiertos en ese bróker; cualquier remanente abre un nuevo lote LONG |
| SELL | Cierra los lotes LONG abiertos en orden FIFO en ese bróker; cualquier remanente abre un nuevo lote SHORT solo donde el bróker permite posiciones cortas |
| Ajuste de entrada | La misma lógica de emparejamiento que BUY, con el coste base por unidad del ajuste (cero si no lo tiene): cualquier remanente abre un nuevo lote LONG a ese coste — en la moneda del coste base cuando lo tiene |
| Ajuste de salida | Cierra los lotes LONG abiertos en orden FIFO en ese bróker, como un SELL, a cero: no tiene valor, así que cada lote realiza una pérdida igual al coste de las unidades que entrega; nunca abre un lote SHORT |
| REWARD | Ingreso en especie (unidades recibidas sin efectivo): como un BUY al valor de las unidades en el momento de la recepción, abre un lote propio, con fecha de recepción |
| REWARD (vista fusionada) | En la vista MERGED, las unidades recibidas no constituyen un lote propio: se reparten entre los lotes que el bróker mantenía el día anterior |
| SPLIT | Reescala la cantidad y el coste unitario de todos los lotes abiertos del activo |
| Traspaso (salida / llegada) | Mueve la custodia de la cantidad abierta de un lote de un bróker a otro |

!!! info "Ordenación del mismo día"

    Cuando varios eventos caen en la misma fecha, LibreFolio siempre los procesa en un orden fijo — primero las salidas de traspaso, después las llegadas de traspaso, luego los desdoblamientos, luego los REWARD fusionados, después las **entradas** (BUY, REWARD, ajuste de entrada) y por último las **salidas** (SELL, ajuste de salida) — de modo que los traspasos y desdoblamientos del mismo día siempre ven un estado de custodia coherente. Como todas las entradas de un día se procesan antes que todas las salidas, una venta registrada antes que una compra del mismo día sigue cerrando esa compra.

---

## ⛏️ Emparejamiento FIFO

Cuando un evento de cierre (un SELL, o la pata en dirección opuesta de un ajuste) necesita consumir una cantidad $Q$, LibreFolio empareja contra los lotes abiertos en ese mismo bróker, en el orden del **método de emparejamiento** elegido para la reproducción: **FIFO** (el predeterminado) toma **primero el lote abierto más antiguo**, **LIFO** toma primero el **más reciente**. El análisis de lotes puede reproducir la misma historia con cualquiera de los dos métodos, o con ambos. Para FIFO:

$$
\text{MatchOrder} = \text{sort by } (\text{OpeningDate}, \text{LotId})
$$

En LIFO se invierte la misma ordenación. El motor recorre esta lista ordenada, consumiendo cantidad del primer lote hasta que $Q$ queda totalmente emparejada, y solo pasa al siguiente lote una vez agotado el actual. El P&L realizado se calcula **por cada pieza emparejada**, usando el precio que lleva el fragmento exacto del lote consumido:

$$
\text{RealizedPnL}_{\text{LONG}} = \text{MatchedQuantity} \times (\text{ClosePrice} - \text{LotUnitCost})
$$

$$
\text{RealizedPnL}_{\text{SHORT}} = \text{MatchedQuantity} \times (\text{LotUnitCost} - \text{ClosePrice})
$$

$\text{ClosePrice}$ es el precio unitario de la operación en un SELL, o en un BUY que cierra un lote SHORT. Un ajuste no negocia nada: uno de entrada cierra a su **valor sobrescrito del coste base por unidad**, o a **cero** si no lo tiene. Un ajuste de salida no tiene valor: siempre cierra a **cero**, de modo que cada lote que consume realiza una pérdida igual al coste de esas unidades, sea cual sea el coste base que tenga la fila (véase [Ajustes de salida](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).

Por eso dos lotes del mismo activo, comprados en momentos y a precios distintos, pueden mostrar resultados realizados muy diferentes aunque después se emparejen el mismo día al mismo precio — véase el ejemplo resuelto en [Análisis de lotes FIFO](fifo-lot-analysis/index.md).

Ambas fórmulas toman los dos precios en la moneda propia del lote. En la moneda objetivo del análisis, cada pata del cierre se convierte a su propia fecha —el coste del lote a la fecha de apertura y el precio de cierre, en su propia moneda, a la fecha de cierre— y el P&L realizado es su diferencia (véase [Lotes en otra moneda](fifo-lot-analysis/lots-in-another-currency.md#lots-in-another-currency)).

---

## ✂️ Desdoblamientos — reescalado de cantidad y precio

Un desdoblamiento de acciones (o desdoblamiento inverso) con ratio $r$ reescala cada fragmento **actualmente abierto** de cada lote afectado:

$$
\text{NewQuantity} = \text{Quantity} \times r
\qquad
\text{NewUnitCost} = \frac{\text{UnitCost}}{r}
$$

El coste económico de la posición es invariante ante un desdoblamiento — solo se mueven la cantidad y el coste por unidad, en direcciones opuestas, de modo que $\text{Quantity} \times \text{UnitCost}$ se mantiene constante en cada lote.

Los precios de referencia se reescalan junto con la cantidad abierta cuando los desdoblamientos alteran la cantidad del lote, preservando la comparación en el eje de unidades posterior al desdoblamiento.

---

## 🚚 Traspasos — movimiento de custodia, no una venta

Un traspaso entre brókers se modela como un **cambio de custodia**, nunca como una enajenación:

- **Salida** — LibreFolio extrae la cantidad traspasada del bróker de origen en orden FIFO. Si el traspaso tarda más de un día en liquidarse, abre mientras tanto un fragmento temporal de custodia **en tránsito**.
- **Llegada** — Al llegar, el fragmento en tránsito se cierra y se reabre un fragmento equivalente en el bróker de destino, manteniendo la **misma cantidad y el mismo coste unitario**.

La identidad del lote, su fecha de apertura y su coste original nunca cambian por un traspaso — solo cambia *dónde* se custodia en cada momento. Un traspaso nunca realiza ningún beneficio ni ninguna pérdida.

Este historial de custodia —qué bróker (o la custodia en tránsito) mantenía la cantidad abierta de un lote, y cuánta, en cada momento— es exactamente lo que alimenta la línea temporal de **Vida y custodia del lote** en el [panel de Análisis de lotes FIFO](../../../../user/dashboard/positions/lots.md): cada segmento de barra se colorea según el bróker de custodia que lo mantiene, y su grosor refleja la cantidad mantenida durante ese segmento.

---

## ⚠️ Calidad de datos: lo mejor posible, no todo o nada {: #data-quality-best-effort-not-all-or-nothing }

Si el historial de transacciones contiene algo que el motor no puede resolver por completo —por ejemplo, una transacción de cierre sin ningún lote abierto con el que emparejar en ese bróker, o un traspaso al que le falta su pata emparejada—, LibreFolio **no** aborta la reproducción: registra el problema concreto, marca el lote o los lotes afectados y continúa procesando el resto del historial. Lo que muestre después el resultado depende del tipo de problema.

El resultado global lleva uno de tres estados: **complete**, **degraded** o **failed**. Los problemas aislables a un lote o a un conjunto (por ejemplo, ingresos o costes sin ningún lote al que asignarse, o un precio de referencia o un tipo de cambio ausentes) dejan el resultado en **degraded**: los gráficos y las tablas se siguen mostrando con normalidad para todos los lotes que **no** se vieron afectados.

Los problemas cuantitativos, en cambio, hacen que toda la reconstrucción no sea fiable, por lo que el resultado queda en **failed**: un traspaso al que le falta su pata emparejada, una transacción de cierre (una venta o un ajuste de salida) sin ningún lote abierto que consumir, o un traspaso o ajuste que requeriría una posición corta. Con un resultado failed no se muestra ninguna cifra de lote: el servicio oculta todos los lotes y responde únicamente a los análisis que no dependen de la reproducción. Es posible que esto aparezca reflejado como un banner de calidad de datos en el [panel de Análisis de lotes FIFO](../../../../user/dashboard/positions/lots.md).

---

## 🔗 Relacionado

- 🔬 **[Análisis de lotes FIFO](fifo-lot-analysis/index.md)** — Métricas derivadas de este motor: rentabilidad abierta/total por lote, escalado qbq, asignación de ingresos, ejemplo resuelto
- 🧭 **[Resolución de precios](../portfolio-engine/price-resolution.md)** — Niveles de valoración usados por el servicio de lotes
- ⚙️ **[Motor de cartera](../portfolio-engine/index.md)** — El motor complementario basado en agregados/PMC, y cómo se relacionan ambos
- 📊 **[Precio medio de compra (PMC)](../weighted-average-cost.md)** — Coste base combinado a nivel de posición
- 🧬 **[Motor de lotes FIFO (manual del desarrollador)](../../../../developer/backend/transactions/fifo_lot_engine/index.md)** — Análisis en profundidad de la implementación: clases, despacho de eventos, restricciones a nivel de código
- 📈 **[Resumen de métricas de rendimiento](../index.md)** — Todas las métricas de rendimiento de un vistazo
