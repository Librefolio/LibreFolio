# 🎯 Selección del índice de referencia

Cada cifra relativa lleva un pasajero invisible: aquello contra lo que se midió. «La cartera superó al mercado en tres puntos» es una afirmación sobre la cartera **y** sobre lo que sea que se llamara «el mercado». Cambia el segundo término y el veredicto cambia con él, sin que se haya movido ni una sola posición.

Esta página trata de ese segundo término. La elección de la comparación no es una preferencia de visualización aplicada después del análisis: es parte del resultado.

---

## 🔢 Qué significa «relativo» {: #what-relative-means }

Dada una serie de rendimientos principal $r_p$ y una serie de comparación $r_b$ observadas en las mismas fechas, LibreFolio deriva las cifras relativas a partir del par.

**El rendimiento activo** es la diferencia entre los dos rendimientos del periodo de tenencia, cada uno capitalizado a lo largo de la ventana compartida:

$$\text{Active} = \left[ \prod_{t=1}^{N} (1 + r_{p,t}) - 1 \right] - \left[ \prod_{t=1}^{N} (1 + r_{b,t}) - 1 \right]$$

Es una diferencia de rendimientos capitalizados a lo largo de la ventana realmente compartida por las dos series, no una cifra anualizada ni un cociente.

**Beta** mide con qué fuerza respondió la serie principal a la de comparación:

$$\beta = \frac{\mathrm{Cov}(r_p, r_b)}{\mathrm{Var}(r_b)}$$

El denominador es la clave de toda la página: la beta es la covarianza **dividida por la varianza del índice de referencia**. Todo lo que hace el índice de referencia —o lo que deja de hacer— se propaga a la cifra.

**La correlación** se calcula con el mismo estimador que la [matriz de correlación](correlation.md), y responde a si la comparación es siquiera relevante: una beta medida contra algo que la cartera no sigue describe una relación que no existe.

---

## 💡 Interpretación {: #interpretation }

Las tres cifras responden a preguntas distintas y están pensadas para leerse juntas.

| Cifra | Pregunta que responde |
|---|---|
| Rendimiento activo | ¿Terminó la cartera la ventana compartida por delante o por detrás de la comparación? |
| Beta | ¿Cuánto se amplificó la respuesta de la cartera a los movimientos de la comparación? |
| Correlación | ¿Tenía la comparación algún sentido como referencia? |

En la práctica, la correlación va primero. El rendimiento activo y la beta siguen estando aritméticamente bien definidos frente a una comparación que la cartera ignora por completo, y allí carecen de sentido: una correlación baja dice que el índice de referencia era la pregunta equivocada, no de que la cartera fuera la respuesta equivocada.

### 🧭 Por qué la elección ya es la mitad del veredicto {: #why-the-choice-is-already-half-the-verdict }

Una misma cartera de renta variable global comparada con un índice mundial amplio, con un índice nacional y con un fondo de bonos producirá tres rendimientos activos distintos, tres betas distintas y tres impresiones distintas, a partir de las mismas posiciones y en las mismas fechas. Ninguna de las tres es un error de medición: la pregunta se eligió cuando se eligió el índice de referencia.

La consecuencia práctica es una regla de comparabilidad: **dos cifras relativas solo pueden compararse entre sí si se midieron contra el mismo índice de referencia**. Una beta es una propiedad de una cartera *y* de una referencia, así que LibreFolio registra el activo de comparación en los propios metadatos del resultado.

---

## 🧮 Qué puede servir como índice de referencia {: #what-can-serve-as-a-benchmark }

La comparación no es arbitraria. El análisis toma como referencia un **activo real que existe en tus datos**, identificado de forma explícita, y de ello se derivan tres cosas.

**Debe existir.** Una comparación contra un activo desconocido no se descarta en silencio ni se sustituye por un valor predeterminado: el análisis no devuelve ningún valor, informa de parámetros no válidos y nombra el activo solicitado.

**Debe tener un historial de precios utilizable.** La serie del índice de referencia se prepara exactamente igual que las posiciones en análisis, con el mismo calendario compartido y en la misma moneda objetivo. Si no puede construirse una serie utilizable para él, el resultado queda no disponible en lugar de ser aproximado.

- El selector de índice de referencia enumera los activos que tienen un historial de precios propio utilizable a lo largo del periodo de análisis y en la moneda objetivo; enumera los demás por separado, en solo lectura, cada uno con sus motivos.
- Un índice de referencia elegido anteriormente que no supere esta comprobación sigue elegido y visible, pero no se mide nada contra él.
- Si la comprobación no puede realizarse, no se bloquea nada.

**Debe moverse.** La beta divide por la varianza de la serie de comparación, así que una referencia que nunca se mueve no tiene varianza por la que dividir: la beta y la correlación se devuelven sin definir, cada una con una advertencia explícita en lugar de un número.

Una referencia plana —una constante, una hipotética tasa de rendimiento fija— no puede, por tanto, servir aquí como índice de referencia. La restricción es la aritmética del cociente, no una política que pueda eludirse.

!!! info "Un índice de referencia no es un umbral"

    La comparación responde a «¿comparado con qué?», no a «¿es bueno?». Una cartera que se queda por detrás de un índice de referencia que sube y otra que cae menos que un índice de referencia que se desploma producen ambas una cifra; ninguna de las dos cifras sabe si el inversor debería estar satisfecho. Ese juicio necesita el objetivo, que vive fuera de la métrica.

---

## 📏 La ventana compartida {: #the-shared-window }

Dos series rara vez cubren exactamente las mismas fechas, así que la comparación se calcula sobre la **intersección** de los dos calendarios: en cada fecha compartida, cada serie aporta sus rendimientos desde la fecha compartida anterior —para la primera, desde la fecha previa de la principal—, capitalizados en uno solo.

Un índice de referencia que cotiza en días que la principal omite —un criptoactivo durante el fin de semana, junto a una cartera leída en sus [días de observación](data-quality/alignment.md#coverage)— conserva esos movimientos.

En los días de observación de la cartera, un índice de referencia que no cotiza cuenta a su último precio, al tipo de cambio del día. Así, los días comparados no dependen de lo que vendiste después.

Al final puede añadirse un día: el del [último movimiento](data-quality/alignment.md#coverage) del valor de la cartera después de su último día de observación. También ese día el índice de referencia cuenta a su último precio, si este tiene como máximo 7 días.

Con el resultado se publican tres consecuencias.

**Se aplica un mínimo.** Por debajo de 20 observaciones compartidas la comparación no se calcula en absoluto: el resultado vuelve como no disponible con un motivo de historial insuficiente que incluye tanto el número de observaciones compartidas encontradas como el número requerido.

**Se informa de la cobertura.** El resultado registra qué fracción de las fechas propias de la serie principal sobrevivió a la intersección, es decir, en cuántas de tus fechas el índice de referencia elegido tuvo un rendimiento propio.

!!! example "Un índice de referencia lanzado a mitad de camino"

    Tu cartera tiene 250 fechas de rendimiento en la ventana. El índice elegido, lanzado a mitad de camino, tiene un rendimiento propio solo en las últimas 125. La comparación se hace sobre esas 125 fechas e informa de una cobertura de $125/250 = 50\%$: no compara en silencio medio periodo como si fuera el periodo entero.

**El factor de anualización se vuelve a medir sobre la ventana compartida.** Dado que la intersección suele ser más corta y más dispersa que la ventana de análisis completa, cualquier magnitud anualizada de la comparación se escala con un factor medido sobre la muestra común : la lógica de [Anualización observada](observed-annualization.md), aplicada al solapamiento.

---

## 📈 La línea riesgo/rendimiento {: #the-risk-return-line }

En la pestaña **Riesgo** del panel y de la página de un bróker, el nivel **¿Me están pagando por este riesgo?** dibuja un gráfico de riesgo frente a rendimiento: volatilidad anualizada en el eje horizontal y rendimiento anual medio en el vertical. Muestra:

- un punto por cada posición, dimensionado según su peso en la cartera;
- uno para la propia cartera, tal como está compuesta hoy y replicada a lo largo de la ventana;
- uno para el índice de referencia, dibujado como un rombo;
- una línea recta discontinua.

La línea parte del eje vertical en la **tasa libre de riesgo que usa la página** y pasa **por el índice de referencia**. Esa tasa es la de sus cifras de Sharpe y Sortino: la estableces en el campo de tasa junto al selector de índice de referencia, es 0 % hasta que la establezcas, y todas las páginas de riesgo la comparten.

En teoría esta es la Línea del Mercado de Capitales, que pasa por la *cartera de mercado*; aquí el índice de referencia es lo que hace las veces de mercado:

$$R = R_f + \frac{R_b - R_f}{\sigma_b}\,\sigma$$

donde:

- $\sigma$ es una volatilidad anualizada, y $R$ el rendimiento anual medio que alcanza la línea con esa volatilidad;
- $R_f$ es la tasa libre de riesgo que usa la página;
- $R_b$ y $\sigma_b$ son el rendimiento anual medio del índice de referencia —su rendimiento medio por periodo, escalado a un año— y su volatilidad anualizada.

**Cómo leerla.** La pendiente, $(R_b - R_f)/\sigma_b$, es el [ratio de Sharpe](sharpe-ratio.md) del índice de referencia: su rendimiento medio por encima de la tasa libre de riesgo por unidad de volatilidad.

Un punto por encima de la línea estuvo mejor pagado por su riesgo que el índice de referencia —un ratio de Sharpe más alto—; un punto por debajo estuvo peor pagado. Como toda cifra relativa de esta página, se trata de una comparación con la referencia, no de una calificación.

!!! example "Por encima o por debajo de la línea"

    Con una tasa libre de riesgo del 2 % y un índice de referencia con un rendimiento del 8 % y una volatilidad del 16 %, la pendiente es $(8\% - 2\%)/16\% = 0,375$. Con una volatilidad del 12 %, la línea alcanza $2\% + 0,375 \times 12\% = 6,5\%$: una posición con un rendimiento medio del 7 % a esa volatilidad queda por encima, una con el 5 % por debajo.

**Elegir el índice de referencia para ella.** Dado que el índice de referencia representa «el mercado», un **índice global amplio** —un fondo cotizado/ETF que replica un índice de renta variable mundial, por ejemplo— es el sustituto más significativo.

Un índice nacional, un índice sectorial o un fondo de bonos siguen dibujando una línea, pero la convierten en una comparación con esa referencia más estrecha: véase [Por qué la elección ya es la mitad del veredicto](#why-the-choice-is-already-half-the-verdict).

**Sin ningún índice de referencia elegido** —o con uno que no pudo medirse a lo largo de la ventana— la línea pasa en su lugar **por tu propia cartera**. Por encima de ella significa entonces mejor pagado que la cartera en su conjunto, y la pendiente es el ratio de Sharpe de la cartera.

**Un índice de referencia que tienes en cartera** se dibuja una sola vez, no como dos puntos: es el punto de tu propia posición, con su peso, en el estilo del índice de referencia, y la línea pasa por él.

**En la página de Activos.** Su [pestaña Correlación](../../../user/assets/correlation/paid.md) compara una selección de activos que tú compones, y dibuja la misma línea cuando se elige un índice de referencia y se mide a lo largo de la ventana: desde el mismo campo de tasa libre de riesgo, por el rombo del índice de referencia.

Un índice de referencia que es uno de los activos seleccionados se dibuja una sola vez, como el punto propio de ese activo en el estilo del índice de referencia.

Sin índice de referencia, o con uno que no pudo medirse, la página de Activos no dibuja ninguna línea: una selección no tiene pesos y, por tanto, no tiene un todo propio por el que trazar una línea. El gráfico muestra la disyuntiva y deja el juicio en tus manos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="¿Qué pagó cada uno de estos por su riesgo? en la pestaña Correlación, con el S&P 500 como índice de referencia: la tabla abierta por su fila coloreada, y el gráfico con los círculos de los activos, el rombo del índice de referencia y la línea discontinua desde la tasa libre de riesgo pasando por él" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "Solo precios"

    Los rendimientos de este gráfico provienen únicamente de series de precios: los cupones y dividendos no están incluidos. Una posición que reparte una gran parte de su rendimiento como rentas aparece más abajo de donde la situaría su rendimiento total; y cuando lo hace el índice de referencia, la línea se inclina hacia abajo con él.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "El índice de referencia es una elección, y la elección no es neutra"

    Dado que tanto la beta como el signo del rendimiento activo dependen de la referencia, una comparación elegida después de ver los resultados no es una medición: es un relato. Decide qué intenta seguir la cartera *antes* de preguntar cómo se comportó frente a ello.

!!! warning "Las cifras relativas no se pueden combinar entre sí"

    Las betas y los rendimientos activos medidos contra referencias distintas pertenecen a escalas distintas. La beta de un activo contra un índice nacional y la de otro contra un índice mundial son dos números no relacionados que casualmente comparten nombre.

!!! warning "Los dos lados no siempre son el mismo tipo de rendimiento"

    El activo de comparación siempre aporta el rendimiento de su propia serie de precios, mientras que el lado principal conserva la base de rendimiento de lo que se analiza: un activo o una cartera completa. El resultado registra qué base se utilizó en el lado principal: compruébalo antes de interpretar un rendimiento activo pequeño como significativo.

!!! warning "Un calendario compartido oculta lo que descarta"

    Solo se comparan las fechas presentes en ambas series. Si la referencia falta justo durante el tramo turbulento que más importa, la comparación ve ese tramo como un único paso capitalizado —o no lo ve en absoluto, antes de la primera fecha compartida de la referencia—. La cifra de cobertura hace visible esa pérdida: léela antes de leer la beta.

---

## 🔗 Relacionado {: #related }

- 📈 **[Beta y rendimiento activo](beta-active-return.md)** — las dos cifras que determina esta elección
- 🔗 **[Correlación](correlation.md)** — si la referencia elegida tiene alguna relevancia
- 📅 **[Anualización observada](observed-annualization.md)** — por qué el factor se vuelve a medir sobre el solapamiento
- 🧪 **[Calidad de datos](data-quality/index.md)** — qué descarta el calendario compartido y cómo se informa
- 📐 **[Ratio de Sharpe](sharpe-ratio.md)** — la pendiente de la línea riesgo/rendimiento
