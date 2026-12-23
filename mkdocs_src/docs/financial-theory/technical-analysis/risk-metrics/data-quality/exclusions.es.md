# 🚫 Exclusiones {: #exclusions }

Un activo puede salir del análisis en dos momentos diferentes, y la distinción queda registrada:

- **Antes de intentar calcular ninguna métrica**, cuando sus datos de origen no permiten calcularla: ningún precio utilizable, ninguna conversión de divisa utilizable, una divisa no válida. Se notifican como activos no utilizables, cada uno con su motivo.
- **Cuando se resuelve el ámbito**, si el activo no tiene en absoluto ninguna serie de rendimientos preparada y utilizable. El ámbito se reduce a los activos que sobreviven, cada exclusión conserva su motivo y una advertencia por cada motivo nombra los activos descartados.

En ninguno de los dos casos el análisis se niega a ejecutarse: se ejecuta sobre lo que queda y lo indica. Un activo excluido cambia *lo que se midió*, por lo que saca del estado limpio a todos los resultados cuya medición modificó —y solo a esos.

---

## 🎯 Qué resultados llevan una exclusión {: #which-results-carry-an-exclusion }

Una exclusión es un hueco en las series por activo del ámbito: las series de rendimientos de cada posición, alineadas en el [calendario compartido](alignment.md#alignment-what-missing-data-actually-costs). Todo resultado construido a partir de esas series la hereda: el activo aparece como excluido, la advertencia que lo nombra acompaña al resultado y el resultado es `partial`.

Esto abarca:

- la correlación, la contribución al riesgo, riesgo/rendimiento y la simulación;
- los KPI, el valor en riesgo y la comparación reproducida sobre la composición actual —los pesos actuales se aplican a esas series—;
- los análisis de un conjunto de activos elegidos directamente.

### 📜 El modo histórico de una cartera {: #the-historical-mode-of-a-whole-portfolio }

La excepción es el modo histórico de una cartera: todos sus brókeres, una selección de ellos o una *porción*, es decir, una selección de sus activos. Ahí, cuatro análisis leen el [rendimiento ponderado por tiempo](../../performance-metrics/portfolio-engine/twrr.md) (TWRR) propio de la cartera en sus [días de observación](alignment.md#coverage), en lugar de las series por activo:

- los KPI (volatilidad, Sharpe, Sortino, …);
- el [valor en riesgo](../value-at-risk/index.md) histórico y el [VaR condicional](../conditional-value-at-risk.md);
- la caída;
- la comparación con un índice de referencia, que solo añade la propia serie del índice de referencia.

Para una porción, ese historial contiene solo los activos seleccionados, día a día, incluidos los vendidos durante el periodo. Cuando algún día no se conoce el valor de la porción, por ejemplo porque falta un tipo de cambio, estos cuatro análisis no se calculan.

Ese historial ya valora cada posición —una sin cotizaciones de mercado, al precio de su última compra o venta, o a su coste cuando no tiene ninguna de las dos—.

Así que un activo ausente de las series por activo no les resta valor a estos cuatro: como mucho, los días en los que solo se cotizaba ese activo dejan de ser días de observación, y sus rendimientos se encadenan al siguiente.

Estos cuatro no heredan ni la exclusión ni la advertencia que la nombra. Tampoco llevan la advertencia de que la parte de la composición actual contabilizada a rendimiento cero incluye valor en tránsito: una afirmación sobre una composición que nunca utilizan. La misma solicitud sigue notificando la exclusión en todos los resultados que leen las series por activo.

Lo que aún puede hacer que estos cuatro sean `partial` son los datos que respaldan el propio historial de la cartera y, para la comparación, la preparación de su índice de referencia —véase [Estado del resultado](result-status.md#interpretation).

### ⚡ Las pruebas de estrés {: #the-stress-tests }

Las pruebas de estrés aplican sus propias reglas:

- Una [repetición histórica](../historical-replay/index.md) prepara sus propias series durante la ventana de su episodio. Deja fuera los activos que no puede valorar en ambos extremos de esa ventana, por motivos propios, indicados en sus propias advertencias.
- Un [choque hipotético](../hypothetical-shock.md) no lee ninguna serie de rendimientos en absoluto: aplica un choque a cada posición a través de su clasificación. Una exclusión de las series por activo no le cuesta nada, y no hereda ni la exclusión ni su advertencia.

---

## 🏷️ Motivos de exclusión {: #exclusion-reasons }

Todo activo excluido lleva un motivo, y cada motivo tiene su propia frase en la advertencia:

| Motivo | Por qué se dejó fuera el activo |
|---|---|
| `no_price_source` | No se le ha asignado ninguna fuente de precios y nunca se ha registrado ningún precio para él. Es un estado permanente más que un hueco en los datos —típicamente, una inversión privada, como un préstamo de crowdfunding, que no cotiza en ningún mercado. |
| `missing_price` | Tiene una fuente de precios, o precios registrados, pero ningún precio utilizable para el periodo: la fuente no devolvió nada para él, o todos los precios registrados son posteriores al periodo. |
| `missing_fx` | Sus precios no se pudieron convertir a la divisa de destino. |
| `invalid_currency` | Sus precios no tienen una divisa válida. |
| `zero_price` | Tiene un precio a cero en un día que el cálculo lee, o parte de un cero: a partir de él no se puede calcular un rendimiento. La serie de la cartera sigue contando ese día. En el gráfico de riesgo/rentabilidad en el tiempo solo quedan sin punto las ventanas que contienen ese día. |
| `insufficient_history` | No hay suficiente historial en el periodo para darle una serie de rendimientos utilizable. |

Los precios registrados solo *antes* del periodo nunca causan una exclusión: el último de ellos se arrastra al periodo, como se describe en [Alineación](alignment.md#alignment-what-missing-data-actually-costs).

Solo el resultado distingue los dos primeros motivos: en su informe de datos de origen, un activo que no tiene ningún precio sigue apareciendo entre los activos no utilizables como `missing_price`.

---

## ⚖️ El peso excluido {: #excluded-weight }

Los análisis de la composición actual que indican pesos —contribución al riesgo y riesgo/rendimiento— mantienen una posición excluida en su peso y la contabilizan a rendimiento cero. Las cifras que calculan son exactamente las que daría el mismo dinero mantenido en efectivo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="El bloque ¿Estoy tan diversificado como creo? de la pestaña Riesgo del panel: tres tarjetas —el número efectivo de posiciones, el ratio de diversificación y la proporción no medida, dividida entre efectivo y posiciones sin precios— sobre las barras de peso frente a la contribución al riesgo por posición y la matriz de correlación" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

El resultado nombra esa parte por separado, como hace la tercera tarjeta de arriba:

- `excluded_weight` es la suma de los pesos de las posiciones del ámbito que quedan sin serie —la parte *sin precios* de la tarjeta;
- `cash_weight` es el residuo de rendimiento cero: la parte del valor del ámbito mantenida fuera de las posiciones que tienen una serie —efectivo, cualquier valor en tránsito y las posiciones excluidas.

En todos los resultados que producen estos dos análisis, el peso excluido forma parte de ese residual. Los dos solo podrían no anidarse si las posiciones valieran más que el patrimonio neto —un saldo de efectivo negativo no compensado por valor en tránsito—, y entonces ninguno de los dos análisis produce un resultado: se devuelve `unavailable`.

Las selecciones sin pesos, como un conjunto de activos elegidos directamente, no llevan ninguno de los dos.
