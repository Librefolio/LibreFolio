# 🧩 Contribución al riesgo

La contribución al riesgo atribuye el riesgo total de la cartera a las posiciones individuales, y lo que aporta cada posición generalmente no coincide con la proporción de la cartera que representa.

Los pesos son visibles en la propia cartera. De dónde viene el **riesgo**, en cambio, no: la contribución de una posición depende de su volatilidad y de cómo se mueve junto con todo lo demás que se mantiene a su lado.

---

## 🔢 Fórmula {: #formula }

La descomposición parte de la varianza de la cartera expresada mediante la matriz de covarianzas $\Sigma$ de los rendimientos de los activos y el vector de pesos $w$:

$$
\sigma_p = \sqrt{w^{\top} \Sigma\, w}
$$

A partir de ella se derivan tres cantidades, en este orden:

$$
MCTR_i = \frac{(\Sigma w)_i}{\sigma_p}, \qquad
CCTR_i = w_i \cdot MCTR_i, \qquad
PCTR_i = \frac{CCTR_i}{\sigma_p}
$$

| Cantidad | Se lee como | Responde |
|---|---|---|
| $MCTR_i$ — marginal | Sensibilidad de la volatilidad de la cartera al peso de $i$ | *Si añado un poco de esta posición, ¿cuánto se mueve el riesgo total?* |
| $CCTR_i$ — componente | Esa sensibilidad multiplicada por el peso realmente mantenido | *¿Cuánto del riesgo total aporta esta posición, en unidades de volatilidad?* |
| $PCTR_i$ — porcentaje | El componente como proporción de la volatilidad total | *¿Qué fracción del riesgo de la cartera representa esta posición?* |

La cifra marginal es la derivada $\partial \sigma_p / \partial w_i$: describe la **siguiente** unidad de la posición, no la que ya se mantiene. La cifra de componente describe la posición tal como está.

!!! example "Dos posiciones a partes iguales"

    Un activo oscila un 20% al año, el otro un 10%, con una correlación de 0,5, cada uno con un peso del 50%. Entonces $(\Sigma w) = (0.025,\ 0.010)$ y $\sigma_p = \sqrt{0.0175} \approx 13.2\%$:

    | Posición | Peso | $MCTR$ | $CCTR$ | $PCTR$ |
    |---|---|---|---|---|
    | El activo del 20% | 50% | 18,9% | 9,4% | **71%** |
    | El activo del 10% | 50% | 7,6% | 3,8% | **29%** |

    La mitad del dinero, casi tres cuartas partes del riesgo. Los dos componentes suman el 13,2% de la cartera.

!!! info "La anualización se aplica a la matriz de covarianzas"

    Cada entrada de $\Sigma$ se multiplica por el factor de anualización observado $f$ antes de ejecutar la descomposición, de modo que la volatilidad de la cartera y las tres cifras de contribución resultan en base anual.

    Escalar una covarianza por $f$ es la forma matricial de multiplicar una desviación estándar por $\sqrt{f}$: la misma operación, y el mismo factor medido, que utiliza [Volatilidad](volatility.md). Consulte [Anualización observada](observed-annualization.md) para saber de dónde proviene $f$.

---

## ➗ Por qué las partes suman {: #why-the-parts-add-up }

Las contribuciones por componente suman la volatilidad de la cartera **exactamente**, y las contribuciones porcentuales, por tanto, suman $1$:

$$
\sum_i CCTR_i = \sum_i w_i \frac{(\Sigma w)_i}{\sigma_p} = \frac{w^{\top} \Sigma\, w}{\sigma_p} = \frac{\sigma_p^{2}}{\sigma_p} = \sigma_p
\qquad\Longrightarrow\qquad
\sum_i PCTR_i = 1
$$

No se trata de una aproximación, ni de una normalización aplicada a posteriori para forzar un total redondo. Es la descomposición de Euler, y se cumple porque $\sigma_p$ es **homogénea de grado 1** en los pesos: duplicar todos los pesos duplica la volatilidad de la cartera. Cualquier función de este tipo se recupera exactamente mediante la suma de sus argumentos multiplicados por sus propias derivadas parciales.

Dado que las proporciones son exactas y suman uno, **una contribución porcentual puede compararse directamente con un peso**. Una posición que representa el 10% de la cartera y concentra el 30% del riesgo es una afirmación sin ningún escalado oculto.

---

## ⚖️ Contribución no es peso {: #contribution-is-not-weight }

Los dos números responden a preguntas distintas, y se separan por dos razones que se combinan:

- **Volatilidad.** Una posición que se mueve el doble que el resto aporta más riesgo por unidad de capital.
- **Correlación.** Una posición que se mueve *con* las demás añade su volatilidad a la de ellas; una que se mueve en contra cancela en parte lo que hacen las demás. La misma posición, con el mismo peso, contribuye de forma distinta según las posiciones que la acompañen.

Esa segunda razón explica por qué la contribución no puede leerse de una sola posición de forma aislada: $(\Sigma w)_i$ contiene todas las covarianzas entre el activo $i$ y el resto de la cartera, de modo que cambiar una posición *no relacionada* cambia la contribución de esta.

!!! tip "Dónde se justifica esta métrica"

    Una posición pequeña en algo volátil y estrechamente ligado al resto de la cartera puede concentrar una proporción de riesgo varias veces superior a su proporción de capital, y la vista de cartera, que muestra pesos, nunca lo mostrará. A la inversa, una posición grande que se mueve a destiempo con todo lo demás puede aportar mucho menos riesgo de lo que su tamaño sugiere.

    La [correlación](correlation.md) dice qué pares se mueven juntos; esto dice cuánto cuesta eso una vez contabilizadas las cantidades mantenidas.

En la pestaña **Riesgo**, el bloque **¿Estoy tan diversificado como creo?** dibuja una barra por posición: la diferencia entre su proporción de riesgo y su peso, roja donde aporta más riesgo que peso, verde donde aporta menos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="El bloque ¿Estoy tan diversificado como creo? del Panel: bajo tres tarjetas de resumen, una fila por posición con una barra desde el centro, roja hacia la derecha para una posición que aporta más riesgo que peso y verde hacia la izquierda para una que aporta menos, con su peso y su contribución al riesgo escritos bajo la barra" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 Qué deben cumplir las entradas {: #what-the-inputs-must-satisfy }

La descomposición rechaza las entradas que no puede descomponer con honestidad. Estos son **límites declarados** del contrato, no lagunas dejadas por omisión:

| Requisito | Comportamiento cuando se incumple |
|---|---|
| Los pesos deben ser no negativos | Se rechaza: las posiciones cortas quedan fuera del contrato |
| La composición no debe estar apalancada | Se rechaza en una etapa anterior: los pesos de los activos que superen el 100% del valor del alcance quedan fuera del contrato |
| La matriz de covarianzas debe ser simétrica | Se rechaza, con una tolerancia numérica para el ruido de coma flotante |
| Las dimensiones de la matriz deben coincidir con los pesos | Se rechaza |
| Todas las series de rendimientos deben compartir un calendario común | Se rechaza: la matriz de covarianzas se construye sobre un único calendario de observación |

Los pesos negativos se rechazan (`risk_contributions_from_covariance` lanza una excepción cuando se le pasan), por lo que toda posición que ve la descomposición es larga. Eso **no** hace que todas las contribuciones sean positivas.

El signo de una contribución por componente es el signo de $(\Sigma w)_i = \sum_j \sigma_{ij} w_j$, la covarianza del activo $i$ con la cartera en su conjunto. Una posición larga que tiende a moverse **en contra** del resto de la cartera —una cobertura— tiene $(\Sigma w)_i < 0$ y, por tanto, una contribución marginal, por componente y porcentual negativa, con un peso positivo.

Esa proporción negativa se publica tal como se calcula: nada la fija a cero. La posición **resta** volatilidad a la cartera, y las proporciones siguen sumando exactamente $1$; las demás suman entonces más de $1$ entre todas.

El efectivo se gestiona sin que aparezca en absoluto en la matriz. Los pesos de los activos suman uno menos la proporción de efectivo, por lo que la volatilidad calculada ya es la de la cartera **completa**, incluido el efectivo. El efectivo nunca aparece como contribuyente, porque una posición que no se mueve tiene una contribución marginal de cero; la proporción de efectivo se publica junto a las contribuciones.

---

## 💡 Interpretación {: #interpretation }

Lea la contribución porcentual **en relación con el peso**, no por sí sola:

- contribución ≈ peso — la posición conlleva su propia proporción, ni más
- contribución > peso — es una fuente concentrada de riesgo en relación con el capital comprometido en ella
- contribución < peso — está diluyendo el riesgo de la cartera, ya sea porque tiene poca volatilidad o porque se mueve de forma distinta al resto
- contribución < 0 — actúa como cobertura: se mueve en contra de la cartera en su conjunto, por lo que mantenerla reduce la volatilidad total, y la proporción de todas las demás posiciones es correspondientemente mayor

La cifra marginal responde a otra pregunta y es la que hay que usar cuando se piensa en un cambio: dice qué le hace a la volatilidad total el **siguiente** euro destinado a esa posición. Una posición puede tener una gran contribución por componente simplemente porque es grande, mientras que su contribución marginal es poco destacable.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Descompone la volatilidad, no la pérdida"

    Cada cifra de esta página es una proporción de la **volatilidad de la cartera**. La volatilidad cuenta movimientos en ambas direcciones, por lo que una posición que contribuye con el 30% del riesgo no por ello se espera que produzca el 30% de ninguna pérdida. Las contribuciones a una medida de pérdidas son otra descomposición. Para saber qué capta la fluctuación y qué no, consulte [Volatilidad](volatility.md).

!!! warning "Es una instantánea de la composición actual"

    Los pesos son los que se mantienen actualmente y la matriz de covarianzas se estima sobre la ventana analizada. El resultado describe la cartera de hoy medida frente a ese historial: no es una afirmación sobre cómo se distribuyó el riesgo en el pasado, cuando la composición era distinta.

!!! warning "La matriz es una estimación, y hereda su ventana"

    Las covarianzas se estiman a partir de una muestra finita sobre un calendario común. Una ventana corta, un tramo turbulento o un activo con un historial de precios escaso producen una estimación que otra ventana no reproduciría, y todas las contribuciones derivan de esa estimación. Las correlaciones en particular se mueven cuando los mercados están bajo tensión.

    Cada resultado publica el recuento de observaciones y la ventana utilizada; consulte [Calidad de datos](data-quality/index.md).

!!! warning "La volatilidad cero devuelve ceros, no un resultado ausente"

    Si la volatilidad de la cartera es indistinguible de cero, las tres cifras de contribución se devuelven como exactamente cero. Esa es la respuesta, no un valor provisional: si no hay riesgo que atribuir, cada proporción de él es nada.

    En [Beta y rendimiento activo](beta-active-return.md), en cambio, un índice de referencia sin varianza no produce **ningún valor**: allí la cantidad sería una división por cero; aquí existe y es igual a cero.

---

## 🔗 Relacionado {: #related }

- 🔗 **[Correlación](correlation.md)** — qué posiciones se mueven juntas, antes de tener en cuenta los importes
- 📊 **[Volatilidad](volatility.md)** — el total que se descompone
- 🎯 **[Concentración](concentration.md)** — cuánto de la cartera está en tan pocas posiciones
- 🗓️ **[Anualización observada](observed-annualization.md)** — el factor aplicado a la matriz de covarianzas
- 🧪 **[Calidad de datos](data-quality/index.md)** — la ventana y las observaciones sobre las que se estimó la matriz
