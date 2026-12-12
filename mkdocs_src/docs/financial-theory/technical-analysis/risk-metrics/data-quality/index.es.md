# 🧪 Calidad de datos

Una cifra de riesgo es tan fiable como las observaciones que la sustentan. Por eso, cada resultado de riesgo va acompañado de un informe de datos de origen, un estado derivado de dicho informe y —cuando faltaba algo— la lista de lo que faltaba.

| Página | La pregunta que responde |
|---|---|
| ⏳ **[Precios recientes y arrastrados](freshness.md)** | ¿Cuándo cuenta en contra de una cifra un precio arrastrado desde una fecha anterior? |
| 🧮 **[Calendario compartido y cobertura](alignment.md)** | ¿Qué les cuesta a los demás una posición que empieza tarde y qué miden los ratios de cobertura? |
| 🚫 **[Exclusiones](exclusions.md)** | ¿Cuándo sale un activo de un análisis, qué resultados lo detectan y qué peso deja atrás? |
| 💡 **[Estado del resultado](result-status.md)** | ¿Qué indican `ok`, `partial`, `unavailable` y `failed` sobre un resultado? |

---

## 🚦 Estado de los datos de origen {: #source-data-status }

Los datos de origen se clasifican en tres niveles:

| Estado | Qué significa |
|---|---|
| `ok` | No falta nada y nada se ha arrastrado durante más tiempo que el [umbral de antigüedad](freshness.md#staleness-threshold). La serie es lo que afirma ser. |
| `carried_forward` | No falta nada de forma absoluta, pero algunos precios o tipos de cambio se han arrastrado desde una fecha anterior durante más tiempo que el umbral de antigüedad: cotizaciones obsoletas, puntos de precio arrastrados, puntos FX arrastrados. |
| `partial` | Falta algo de forma absoluta: precios, pares FX, fechas dentro de la ventana analizada en las que no todas las posiciones pudieron valorarse, pares FX sin resolver o activos que no pudieron participar en absoluto. |

**Se deriva, no se declara.** El estado se recalcula a partir de lo que contiene el informe, de modo que un productor no puede declarar `ok` mientras informa de precios faltantes. `partial` tiene precedencia sobre `carried_forward`:

```mermaid
flowchart LR
    A{"Anything missing<br/>outright?"} -->|yes| P["partial"]
    A -->|no| B{"Anything held over<br/>past 7 days?"}
    B -->|yes| C["carried_forward"]
    B -->|no| O["ok"]
```

**Es categórico, no numérico.** El estado indica *qué tipo* de imperfección está presente, nunca *cuánta* es tolerable. Ningún grado de completitud hace que el sistema declare que una cifra no es fiable: ese juicio se deja al lector, a propósito.

---

## 📋 Qué registra el informe {: #what-the-report-records }

El informe es un inventario, no una puntuación:

| Señal | Qué recoge |
|---|---|
| Activos sin precio | Posiciones para las que no se pudo obtener ningún precio utilizable |
| Pares FX faltantes / sin resolver | Conversiones de divisa que no se pudieron resolver |
| Precios obsoletos | Posiciones cuyo último precio es anterior al [umbral de antigüedad](freshness.md#staleness-threshold) |
| Puntos de precio arrastrados | Cuántos puntos de precio se arrastraron más allá del umbral de antigüedad y para qué activos |
| Puntos FX arrastrados | Cuántos puntos de conversión se arrastraron más allá del umbral de antigüedad y para qué pares |
| Fechas incompletas | Fechas en las que la valoración, el NAV, el valor contable o la asignación no pudieron completarse para todas las posiciones |
| Activos no utilizables | Activos excluidos antes de intentar calcular cualquier métrica, cada uno con un motivo |
| Advertencias | Notas de formato libre adjuntadas por la etapa que las genera |

Cada entrada nombra el objeto al que se refiere: el activo, el par de divisas, la fecha. Así, un lector puede preguntar *cuál* degradó la cifra, no solo *si* algo lo hizo.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Un estado describe las entradas, no el modelo"

    `ok` indica que la serie estaba completa. No indica que la métrica sea apropiada, que la ventana sea suficientemente larga ni que el pasado se parezca al futuro: todas las advertencias de las páginas de métricas siguen aplicándose.

!!! warning "Los datos arrastrados embellecen una cifra de riesgo"

    Un precio arrastrado produce un rendimiento del periodo de exactamente cero en la moneda del propio instrumento; tras la conversión a la moneda objetivo, solo lo mueve el tipo de cambio. Todo precio arrastrado hace esto, por reciente que sea, y esos rendimientos entran en la muestra como cualquier otro.

    Dentro del [umbral de antigüedad](freshness.md#staleness-threshold), eso es normal: el instrumento no tuvo una nueva cotización y su siguiente cotización se pone al día.

    Un precio arrastrado durante más tiempo sustituye a días en los que el instrumento bien podría haberse movido, por lo que una serie rica en tales puntos informa de **menos** movimiento del que tuvo el instrumento. El estado `carried_forward` es la advertencia de que una cifra que parece tranquila puede estar tranquila por el motivo equivocado.

!!! warning "Una posición valorada a partir de sus operaciones no se mueve"

    En el TWRR de una cartera, una posición para la que no hay precios de mercado se valora [al precio de su última compra o venta](../../performance-metrics/portfolio-engine/price-resolution.md) —o, si solo se recibió por transferencia, al coste de esa transferencia.

    En su propia moneda no se mueve de una operación a la siguiente; sin ninguna de las dos cosas, se valora a su coste, que tampoco se mueve en la moneda objetivo.

    Para un préstamo mantenido a su valor nominal —una inversión típica de crowdfunding—, eso es la verdad. Para una posición cuyo valor realmente se mueve, aplana todas las cifras que se leen en el TWRR, como lo hace un precio arrastrado.

    Ningún estado lo señala: el informe de la cartera no hace que una valoración a partir de operaciones o a coste cuente en contra de su estado, y para una posición sin fuente de precios trata esa valoración como el estado previsto y permanente.

!!! warning "Ningún umbral de calidad descarta una cifra"

    Salvo por los [recuentos mínimos de observaciones](result-status.md#the-minimum-number-of-observations), nada en el sistema declara una cobertura o una proporción de datos arrastrados a partir de la cual deba descartarse una cifra. Esa ausencia es deliberada —la cifra honesta es la que viene con su propia procedencia—, pero el juicio final es tuyo.

---

## 🔗 Relacionado {: #related }

- 📅 **[Anualización observada](../observed-annualization.md)** — el factor de anualización calculado a partir de las mismas observaciones, y por qué una serie con pocos datos no es necesariamente una serie defectuosa
- 🔗 **[Correlación](../correlation.md)** — informa del recuento de observaciones que hay detrás de cada celda
- 📊 **[Volatilidad](../volatility.md)** — la cifra más directamente aplanada por los precios arrastrados
