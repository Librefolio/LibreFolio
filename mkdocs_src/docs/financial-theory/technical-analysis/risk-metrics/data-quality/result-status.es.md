# 💡 Estado del resultado

## 💡 Interpretación {: #interpretation }

Todo resultado analítico lleva un estado propio, distinto del de los datos de origen:

| Estado del resultado | Significado |
|---|---|
| `ok` | Calculado sin nada faltante ni obsoleto en sus datos de origen, sin nada excluido de lo que lee y sin ninguna advertencia degradante |
| `partial` | Calculado, pero con datos de origen faltantes u obsoletos, algo excluido de lo que lee, o una advertencia degradante |
| `unavailable` | No calculado; un código de motivo estable explica por qué (historial insuficiente, datos no disponibles, parámetros inválidos, un cálculo demasiado grande para ejecutarse, ámbito o modo incompatibles, …) |
| `failed` | El cálculo se interrumpió por un error que la analítica no declara: una falla del cálculo, nunca un veredicto sobre los datos. Lleva el código `execution_failed` (*Ha fallado el cálculo del backend.*), el servidor lo registra, y la pantalla muestra **Cálculo fallido** |

Una falla no es un valor indefinido. Una métrica que genuinamente no tiene valor para datos bien formados —la correlación de una serie que nunca se movió, un ratio de Sharpe sobre volatilidad cero— no falla: ese valor vuelve vacío, marcado como `undefined` en una celda de correlación o explicado por una advertencia como `sharpe_undefined`, y el resto del resultado sigue siendo utilizable. A la inversa, un error que la analítica no previó nunca se informa como una métrica indefinida: eso convertiría una falla del cálculo en una afirmación sobre tus datos.

Un resultado es `partial` cuando se cumple **cualquiera** de estas condiciones: hay presente una advertencia que degrada el resultado; un activo del ámbito que el resultado lee fue [excluido](exclusions.md#which-results-carry-an-exclusion); la propia analítica excluyó algo; o el estado del informe de datos de origen con el que se juzga el resultado es cualquier cosa distinta de `ok`. En el último caso se adjunta además una advertencia explícita, de modo que la degradación nunca se infiere solo del estado.

Ese informe es el de las series que consumió el resultado:

- un resultado construido a partir de las series por activo del ámbito —incluidos los KPIs, las cifras de valor en riesgo, la caída y la comparación cuando se repiten a partir de esas series, sobre la composición actual o sobre una porción— se juzga con el informe de su preparación, fusionado, cuando el ámbito es una cartera, con el informe propio de la cartera;
- sobre el TWRR de una cartera, los KPIs, las cifras de valor en riesgo y la caída se juzgan con el informe de datos de origen propio de la cartera: si el historial de la cartera en sí está incompleto —una posición que no pudo valorarse, un tipo de cambio faltante, un día en que el patrimonio neto no pudo valorarse en su totalidad— siguen siendo `partial`, con la advertencia. Ese informe registra lo que no pudo valorarse, no cuán antigua es una valoración, así que un precio arrastrado más allá del umbral de antigüedad dentro del historial de la cartera no los degrada;
- la comparación con un índice de referencia sobre el TWRR se juzga con el informe de la cartera más la preparación de su índice de referencia, que se alinea en el calendario compartido del ámbito: un precio o un tipo de cambio en ese calendario arrastrado más allá del [umbral de antigüedad](freshness.md#staleness-threshold) —del índice de referencia o de una posición—, o una fecha perdida de él, sigue haciendo que sea `partial`; las posiciones excluidas del ámbito nunca entraron en ese calendario, así que su exclusión no lo hace.

!!! info "Cómo leer un resultado parcial"

    `partial` no significa *erróneo*. Significa que la cifra lleva una imperfección conocida: puede apoyarse en precios o tipos de cambio arrastrados más allá del umbral de antigüedad —misma ventana, mismas posiciones— o responder a una pregunta ligeramente distinta de la planteada, sobre un calendario con fechas incompletas o sobre menos posiciones. La cifra y el motivo viajan juntos en el mismo payload, y están pensados para leerse juntos: una contribución al riesgo calculada con dos posiciones excluidas describe una cartera en la que esas dos se quedaron quietas, como efectivo, no la cartera tal como es.

Las analíticas también prefieren negarse a responder antes que responder mal. Cada una declara el número mínimo de observaciones que necesita, y por debajo de ese mínimo no se calcula en absoluto: el resultado vuelve como `unavailable` con un motivo `insufficient_history` que lleva tanto las observaciones disponibles como el número requerido. La contribución al riesgo y la comparación con un índice de referencia, por ejemplo, necesitan ambas al menos 20. Las cifras de valor en riesgo cuentan sus ventanas compuestas por el horizonte en lugar de sus rentabilidades, así que un horizonte más largo necesita una ventana más larga —véase [valor en riesgo](../value-at-risk/order-statistic.md#the-observation-count-is-not-the-history-length)—. La [Correlación](../correlation.md#how-each-cell-is-computed) es una excepción: nunca se rechaza por historial corto. Su mínimo —un parámetro ajustable del análisis, 20 observaciones por defecto— se aplica a la matriz en su conjunto: todas las series comparten un calendario, así que cada par tiene el mismo número de observaciones, y por debajo del mínimo cada celda vuelve como `insufficient` sin coeficiente, en un resultado marcado como `partial` en lugar de `unavailable`.
