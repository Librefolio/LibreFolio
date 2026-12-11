# 🧪 Calidad de datos

Una cifra de riesgo es tan fiable como las observaciones que la sustentan, por lo que la cantidad y la frescura de los datos subyacentes forman parte de la lectura del resultado. LibreFolio no mantiene esa capa oculta: cada resultado de riesgo viaja con un informe de datos de origen, un estado derivado de él y —cuando faltaba algo— la lista de lo que faltaba.

---

## 🚦 Estado de los datos de origen {: #source-data-status }

Los datos de origen se clasifican en tres niveles:

| Estado | Qué significa |
|---|---|
| `ok` | No falta nada y nada se ha arrastrado durante más tiempo que el [umbral de antigüedad](freshness.md#staleness-threshold). La serie es lo que dice ser. |
| `carried_forward` | No falta nada de forma absoluta, pero algunos precios o tipos de cambio se arrastraron desde una fecha anterior durante más tiempo que el umbral de antigüedad: cotizaciones obsoletas, puntos de precio arrastrados, puntos FX arrastrados. |
| `partial` | Falta algo de forma absoluta: precios, pares FX, fechas dentro de la ventana analizada en las que no todas las posiciones pudieron valorarse, pares de divisas sin resolver o activos que no pudieron participar en absoluto. |

Dos propiedades de esta escala importan más que las etiquetas.

**Es derivado, no declarado.** El estado es una propiedad calculada del propio contenido del informe: un productor no puede declarar `ok` mientras informa de precios faltantes, porque el estado se recalcula a partir de lo que contiene el informe. Cualquier cosa que falte de forma absoluta produce `partial`; si no falta nada pero algo se arrastró más allá del umbral de antigüedad, `carried_forward`; de lo contrario, `ok`. `partial` tiene precedencia sobre `carried_forward`.

**Es categórico, no numérico.** El estado responde a *qué tipo de imperfección está presente*, nunca a *cuánta es tolerable*. No hay ningún nivel de completitud por debajo del cual el sistema declare que una cifra no es fiable: ese juicio se deja al lector, de forma deliberada y explícita.

---

## 📋 Qué registra el informe {: #what-the-report-records }

El informe es un inventario, no una puntuación:

| Señal | Qué recoge |
|---|---|
| Activos con precios faltantes | Posiciones para las que no se pudo obtener ningún precio utilizable |
| Pares FX faltantes / sin resolver | Conversiones de divisa que no pudieron resolverse |
| Precios obsoletos | Posiciones cuyo precio más reciente es más antiguo que el [umbral de antigüedad](freshness.md#staleness-threshold) |
| Puntos de precio arrastrados | Cuántos puntos de precio se arrastraron más allá del umbral de antigüedad, y para qué activos |
| Puntos FX arrastrados | Cuántos puntos de conversión se arrastraron más allá del umbral de antigüedad, y para qué pares |
| Fechas incompletas | Fechas en las que la valoración, el NAV, el valor contable o la asignación no pudieron completarse para todas las posiciones |
| Activos no utilizables | Activos excluidos antes de intentar cualquier métrica, cada uno con su motivo |
| Advertencias | Notas de formato libre adjuntadas por la etapa productora |

Cada entrada nombra el objeto al que se refiere —el activo, el par de divisas, la fecha—. El lector puede preguntar *qué* activo, par de divisas o fecha degradó la cifra, no solo *si* algo lo hizo.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Un estado describe las entradas, no el modelo"

    `ok` dice que la serie estaba completa, no que la métrica sea apropiada, que la ventana sea suficientemente larga o que el pasado se parezca al futuro. Toda advertencia de las páginas de métricas sigue aplicándose a una cifra construida sobre datos impecables.

!!! warning "Los datos arrastrados halagan una cifra de riesgo"

    Un precio arrastrado desde una fecha anterior produce una rentabilidad del periodo de exactamente cero en la divisa propia del instrumento; tras la conversión a la divisa objetivo, solo el tipo de cambio lo mueve. Todo precio arrastrado hace esto, por reciente que sea, y esas rentabilidades entran en la muestra como cualquier otra observación. Dentro del [umbral de antigüedad](freshness.md#staleness-threshold) eso es normal: durante un fin de semana, un festivo o un día en el que solo cotizó otro mercado, el instrumento no tuvo ninguna cotización nueva, y su siguiente cotización se pone al día. Un precio arrastrado durante más tiempo representa días en los que el instrumento bien pudo haberse movido, así que una serie rica en tales puntos informa de **menos** movimiento del que realmente tuvo el instrumento. Esos son los puntos que cuenta el estado `carried_forward`, y el estado es la advertencia de que una cifra que parece calmada puede estarlo por el motivo equivocado.

!!! warning "Una posición valorada a partir de sus operaciones se queda quieta"

    En el TWRR de una cartera, una posición a la que ningún mercado pone precio se valora al [precio de su última compra o venta](../../performance-metrics/portfolio-engine/price-resolution.md) —o, recibida solo por transferencia, al coste de esa transferencia—, así que en su propia divisa se queda quieta de una operación a la siguiente; sin ninguna de las dos, se valora a su coste, que también se queda quieto en la divisa objetivo. Para un préstamo mantenido a su valor nominal —una inversión típica de crowdfunding— eso es la verdad. Para una posición cuyo valor realmente se mueve, aplana todas las cifras leídas sobre el TWRR, igual que hace un precio arrastrado. Ningún estado lo señala: el informe de la cartera no cuenta en contra de su estado una valoración a partir de operaciones o al coste, y para una posición sin fuente de precios trata esa valoración como el estado previsto y permanente.

!!! warning "Ningún umbral de calidad descarta una cifra"

    Aparte de los recuentos mínimos de observaciones descritos arriba, por debajo de los cuales una analítica no se calcula en absoluto o cada celda de correlación vuelve como `insufficient`, nada en el sistema declara una cobertura o una proporción de arrastrados más allá de la cual deba descartarse una cifra. Esa ausencia es deliberada —el número honesto es el que viene con su propia procedencia—, pero significa que el juicio final es tuyo, y no puede delegarse en la etiqueta de estado.

---

## 🔗 Relacionado {: #related }

- 📅 **[Anualización observada](../observed-annualization.md)** — el factor de anualización contado a partir de las mismas observaciones, y por qué una serie dispersa no es necesariamente una serie rota
- 🔗 **[Correlación](../correlation.md)** — informa del recuento de observaciones que hay detrás de cada celda
- 📊 **[Volatilidad](../volatility.md)** — la cifra que más directamente aplanan los precios arrastrados
