# 🚫 Exclusiones {: #exclusions }

Un activo puede salir del análisis en dos momentos distintos, y la distinción se registra.

**Antes de intentar cualquier métrica**, cuando sus datos de origen no pueden sustentar ninguna: ningún precio utilizable, ninguna conversión de divisa utilizable, una divisa inválida. Se informan como activos no utilizables, cada uno con su motivo.

**Cuando se resuelve el ámbito**, si el activo no tiene ninguna serie de rentabilidad preparada utilizable. El ámbito solicitado se reduce entonces a los activos que sobreviven, cada exclusión conserva su motivo, y una advertencia por cada motivo nombra exactamente qué activos se descartaron.

En ninguno de los dos casos el análisis se niega a ejecutarse: se ejecuta sobre lo que queda y lo dice. Un activo excluido es un cambio en *qué se midió*, y por eso saca del estado limpio a todo resultado cuya medición cambió —y solo a esos—.

---

## 🎯 Qué resultados arrastran una exclusión {: #which-results-carry-an-exclusion }

Una exclusión es un agujero en las series por activo del ámbito: la serie de rentabilidad de cada posición, alineada en el [calendario compartido](alignment.md#alignment-what-missing-data-actually-costs). Todo resultado construido a partir de esas series la hereda: el activo se lista como excluido, la advertencia que lo nombra viaja con el resultado, y el resultado es `partial`. Eso abarca la correlación, la contribución al riesgo, riesgo/rentabilidad y la simulación; los KPIs, el valor en riesgo y la comparación repetida sobre la composición actual, que son los pesos de hoy ejecutados sobre esas series; los análisis de un conjunto de activos elegido directamente; y los análisis de una *porción* de una cartera, una selección de sus posiciones. Una porción no puede recortarse del historial propio de la cartera, así que incluso en el modo histórico se repite a partir de las series de las posiciones seleccionadas.

La excepción es el modo histórico de una cartera en su conjunto —todos sus brókeres o una selección de ellos, pero no una porción de sus posiciones—. Ahí, cuatro analíticas leen el historial de rentabilidad propio de la cartera, su [rentabilidad ponderada por tiempo](../../performance-metrics/portfolio-engine/twrr.md) (TWRR), en sus [días de observación](alignment.md#coverage), en lugar de las series por activo: los KPIs (volatilidad, Sharpe, Sortino, …), el [valor en riesgo](../value-at-risk/index.md) histórico y el [VaR condicional](../conditional-value-at-risk.md), la caída, y la comparación con un índice de referencia, que solo añade la propia serie del índice de referencia. Ese historial ya valora cada posición —una sin cotizaciones de mercado al precio de su última compra o venta, o a su coste cuando no tiene ninguna—, así que un activo ausente de las series por activo no cuesta nada en valor a estas cuatro: como mucho, los días en los que solo se cotizaba ese activo dejan de ser días de observación, y sus rentabilidades se encadenan en el siguiente. No heredan ni la exclusión ni la advertencia que la nombra, ni la advertencia de que la parte de la composición actual contada a rentabilidad cero incluye valor en tránsito, una afirmación sobre una composición que nunca usan. La misma petición sigue informando de la exclusión en cada resultado que lee las series por activo. Lo que todavía puede hacer que estas cuatro sean `partial` son los datos que hay detrás del propio historial de la cartera y, para la comparación, la preparación de su índice de referencia —véase [Interpretación](result-status.md#interpretation)—.

Las pruebas de estrés aplican reglas propias. Una [repetición histórica](../historical-replay/index.md) prepara sus propias series sobre la ventana de su episodio, y deja fuera —por motivos propios, nombrados en sus propias advertencias— los activos que no puede valorar en ambos extremos de esa ventana. Un [choque hipotético](../hypothetical-shock.md) no lee ninguna serie de rentabilidad: aplica sus choques a cada posición a través de la clasificación de la posición, así que una exclusión de las series por activo no le cuesta nada, y no hereda ni la exclusión ni su advertencia.

---

## 🏷️ Motivos de exclusión {: #exclusion-reasons }

Cada activo excluido lleva un motivo, y cada motivo tiene su propia frase en la advertencia:

| Motivo | Por qué se dejó fuera el activo |
|---|---|
| `no_price_source` | No tiene asignada ninguna fuente de precios y nunca se ha registrado un precio para él. No hay nada configurado para ponerle precio, así que es un estado permanente y no un hueco en los datos: típicamente una inversión privada, como un préstamo de crowdfunding, que ningún mercado cotiza. |
| `missing_price` | Tiene una fuente de precios, o precios registrados, pero ningún precio utilizable para el periodo: la fuente no devolvió nada para él, o todos los precios registrados caen después del periodo. |
| `missing_fx` | Sus precios no pudieron convertirse a la divisa objetivo. |
| `invalid_currency` | Sus precios no llevan una divisa válida. |
| `insufficient_history` | No hay suficiente historial en el periodo para darle una serie de rentabilidad utilizable. |

Los precios registrados solo *antes* del periodo nunca causan una exclusión: el último de ellos se arrastra al periodo, como se describe en [Alineación](alignment.md#alignment-what-missing-data-actually-costs). Solo el resultado distingue los dos primeros motivos: en su informe de datos de origen, un activo al que nada pone precio sigue listado entre los activos no utilizables como `missing_price`.

---

## ⚖️ El peso excluido {: #excluded-weight }

Los análisis de la composición actual que declaran pesos —contribución al riesgo y riesgo/rentabilidad— mantienen una posición excluida con su peso y la cuentan a rentabilidad cero: las cifras que calculan son exactamente las que daría el mismo dinero mantenido en efectivo. El resultado nombra esa parte por separado. `excluded_weight` es la suma de los pesos de las posiciones del ámbito que quedaron sin serie, y se declara junto a `cash_weight`, el residual de rentabilidad cero: la parte del valor del ámbito mantenida fuera de las posiciones que tienen serie —efectivo, cualquier valor en tránsito y las posiciones excluidas—. En todos los resultados que producen estos dos análisis, el peso excluido forma parte de ese residual. Solo podrían no encajar si las posiciones valieran más que el patrimonio neto —un saldo de efectivo negativo no compensado por valor en tránsito—, y en ese caso ninguno de los dos análisis produce resultado: vuelve como `unavailable`. Las selecciones sin pesos, como un conjunto de activos elegido directamente, no llevan ninguno de los dos.
