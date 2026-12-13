# 💡 Estado del resultado

Cada resultado analítico lleva un estado propio, distinto del [estado de los datos de origen](index.md#source-data-status):
indica si esta cifra concreta se calculó y si conlleva una imperfección conocida.

---

## 💡 Interpretación {: #interpretation }

| Estado del resultado | Significado |
|---|---|
| `ok` | Calculado sin que falte nada ni haya datos obsoletos en sus datos de origen, sin nada excluido de lo que lee y sin ninguna advertencia que degrade el resultado |
| `partial` | Calculado, pero con datos de origen faltantes u obsoletos, algo excluido de lo que lee o una advertencia que degrade el resultado |
| `unavailable` | No calculado; un código de motivo estable explica por qué (historial insuficiente, datos no disponibles, parámetros no válidos, un cálculo demasiado grande para ejecutarse, alcance o modo incompatible, …) |
| `failed` | El cálculo se interrumpió por un error que el análisis no declara: un fallo del cálculo, nunca un veredicto sobre los datos. Lleva el código `execution_failed` (*El cálculo del backend falló.*), el servidor lo registra y la pantalla muestra **El cálculo falló** |

Un fallo no es un valor indefinido. Una métrica que genuinamente no tiene valor para datos bien formados — la correlación de una
serie que nunca se movió, un ratio de Sharpe sobre volatilidad cero — no falla.

Ese valor se devuelve vacío, marcado como `undefined` en una celda de correlación o explicado mediante una advertencia como
`sharpe_undefined`, y el resto del resultado sigue siendo utilizable.

A la inversa, un error que el análisis no previó nunca se informa como una métrica indefinida: eso convertiría un fallo
del cálculo en una afirmación sobre tus datos.

### ⚠️ Cuándo un resultado es parcial {: #when-a-result-is-partial }

Un resultado es `partial` cuando se cumple **cualquiera** de estas condiciones:

- hay una advertencia que degrada el resultado;
- un activo del alcance que el resultado lee fue [excluido](exclusions.md#which-results-carry-an-exclusion);
- el propio análisis excluyó algo;
- el estado del informe de datos de origen sobre el que se juzga el resultado no es `ok`. En este caso, también se adjunta una advertencia explícita,
  de modo que la degradación nunca se infiere solo del estado.

Ese informe es el de las series que consumió el resultado:

- **Un resultado construido a partir de las series por activo del alcance** — incluidos los KPIs, las cifras de valor en riesgo, la
  caída y la comparación cuando se reproducen a partir de esas series, sobre la composición actual o sobre un segmento — se
  juzga con el informe de su preparación. Cuando el alcance es una cartera, ese informe se combina con el
  propio de la cartera.
- **Los KPIs, las cifras de valor en riesgo y la caída sobre el TWRR de una cartera** se juzgan con el informe de datos de origen
  de la propia cartera. Una posición que no pudo valorarse, un tipo de cambio faltante o un día en el que el patrimonio neto no pudo
  valorarse en su totalidad los hace `partial`.
- **La comparación frente a un índice de referencia sobre el TWRR** se juzga con el informe de la cartera junto con la preparación de su
  índice de referencia, alineados con el calendario compartido del alcance. Un precio o un tipo de cambio mantenido en él más allá del
  [umbral de obsolescencia](freshness.md#staleness-threshold) — el del índice de referencia o el de una posición — o una fecha perdida de él
  la hace `partial`.

El informe de la cartera registra lo que no pudo valorarse, no la antigüedad de una valoración: un precio mantenido más allá del
umbral de obsolescencia dentro del historial de la cartera no degrada las cifras leídas sobre el TWRR. Y las posiciones
excluidas del alcance nunca entraron en el calendario del índice de referencia, por lo que su exclusión no degrada la comparación.

!!! info "Cómo leer un resultado parcial"

    `partial` no significa *erróneo*. La cifra conlleva una imperfección conocida: puede basarse en precios o tipos de cambio
    mantenidos más allá del umbral de obsolescencia, o responder a una pregunta ligeramente distinta — sobre un calendario con fechas incompletas,
    o sobre menos posiciones.

    La cifra y el motivo van unidos, y están pensados para leerse juntos: una contribución al riesgo calculada
    con dos posiciones excluidas describe una cartera en la que esas dos permanecieron inmóviles, como efectivo — no la cartera tal
    como es.

### 🔢 El número mínimo de observaciones {: #the-minimum-number-of-observations }

Los análisis se niegan a responder antes que responder mal. Cada uno declara el número mínimo de observaciones que necesita;
por debajo de ese mínimo se devuelve `unavailable` con un motivo `insufficient_history`, e incluye tanto las observaciones
disponibles como el número requerido. La contribución al riesgo y la comparación frente a un índice de referencia, por ejemplo, necesitan ambas al
menos 20.

- **Valor en riesgo** cuenta sus ventanas compuestas al horizonte en lugar de sus rendimientos, por lo que un horizonte más largo necesita una ventana
  más larga — véase
  [Valor en riesgo](../value-at-risk/order-statistic.md#the-observation-count-is-not-the-history-length).
- **[Correlación](../correlation.md#how-each-cell-is-computed)** nunca se rechaza por historial corto. Su mínimo — un
  parámetro ajustable, 20 observaciones por defecto — se aplica a la matriz en su conjunto: cada par comparte un calendario,
  así que por debajo del mínimo cada celda se devuelve como `insufficient` sin coeficiente, en un resultado marcado como `partial` en lugar
  de `unavailable`.
