# 🎲 Modos de simulación

La simulación proyecta una cartera hacia el futuro generando un gran número de futuros posibles y leyendo la distribución de dónde llegan. Es el único lugar de esta sección donde **nada de lo que aparece en la salida ocurrió**: cada trayectoria se fabrica, y la forma en que se fabrica decide lo que los resultados pueden contener y lo que no.

Hay cinco formas de fabricarlos. El resultado nombra el que utilizó, con su configuración, en un bloque breve —*Lo que supuso esta simulación*—, pero no lo que implica esa configuración. Esta página lo expone.

---

## 🧭 Los cinco modos {: #the-five-modes }

En la pestaña **Riesgo** del panel y de la página de un bróker, la simulación es la tercera herramienta de **¿Y si…?**, después de la repetición histórica y el choque hipotético. Ofrece cinco modos, cada uno con su supuesto escrito bajo su nombre:

| Modo | Cómo se generan las trayectorias | Supuesto añadido al historial |
|---|---|---|
| **Historial remezclado** — *Recomendado*, el predeterminado | [Bootstrap de bloques conjuntos](bootstrap.md#block-bootstrap) | Ninguno: sus propias rentabilidades, remezcladas en bloques |
| **Mercado tranquilo** | Bootstrap de bloques conjuntos con un [régimen](regimes.md#prescribed-regimes) | Oscilaciones reducidas un 30% durante todo el horizonte |
| **Crisis prolongada** | Bootstrap de bloques conjuntos con un régimen | Oscilaciones ×2,5 y un nivel que cae un 20% al año, durante 14 meses |
| **Shock y recuperación** | Bootstrap de bloques conjuntos con un régimen | Una caída del 35% durante los dos primeros meses y, después, el historial tal como era |
| **Curva normal (MBG)** — *Avanzado* | [Movimiento browniano geométrico](normal-curve.md#the-process) | Rentabilidades gaussianas con deriva, volatilidad y correlación constantes |

Las cuatro primeras extraen rentabilidades reales de la [ventana propia](#why-beta) de la simulación y solo difieren en el régimen que declaran sobre ellas; la última extrae de un modelo ajustado a esa ventana. Un régimen no puede combinarse con la curva normal, y la lista no ofrece tal pareja.

Junto al modo, el paso solicita un **Horizonte (días)** —365 de forma predeterminada, como máximo 3 650; escriba un número de días, o años, meses y días (`2y3m5d`: 2 años, 3 meses y 5 días), donde un año cuenta 365 días y un mes 30, de modo que `2y3m5d` son 825 días; el campo muestra los días resultantes— y un número de **Trayectorias de simulación** —8 192 de forma predeterminada, de 256 a 100 000, ejecutadas tal como se solicitan salvo que la solicitud supere los [presupuestos de tamaño](limits.md#limits), en cuyo caso el recuento baja a la mayor potencia de dos que encaje— y, solo para la curva normal, una **Estrategia de muestreo**. Una **Semilla aleatoria** fija las extracciones —cuasi-Monte Carlo no necesita ninguna— para que las mismas entradas den siempre el mismo resultado. **Simular** lo ejecuta. La respuesta ofrece la **Rentabilidad media terminal**, la **Probabilidad de pérdida** —la proporción de trayectorias que terminan por debajo de su punto de partida— y el rango del percentil 5 al 95 en el último día, sobre un cono que dibuja los percentiles 5, 50 y 95 día a día.

La pestaña **Riesgo y escenarios** de la página de detalle de un activo muestra, para ese único activo, el mismo panel que en el panel: su paso **¿Y si…?** ofrece los mismos cinco modos, con *Historial remezclado* como predeterminado. La **Estrategia de muestreo** aparece allí, como en el panel, solo para la curva normal.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="El cuadro de simulación ¿Y si…? del panel: la advertencia del modelo, los cinco modos con Historial remezclado recomendado, horizonte, trayectorias y semilla, y tras Simular las cifras terminales, el cono y Lo que supuso esta simulación" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧪 Cuánta historia lee la simulación {: #why-beta }

La simulación no lee el periodo elegido en la página. Como la [repetición histórica](../historical-replay/index.md), prepara una ventana propia: de forma predeterminada, toda la historia que comparten las posiciones, desde el día siguiente al primer precio más reciente entre ellas —el primer día en que todas las posiciones tienen un precio detrás— hasta hoy. Cambiar el periodo de la página deja esa ventana sin cambios. El paso tiene su propia opción, **Días extraídos de**: *Toda la historia común* (la opción predeterminada) o *Un periodo que elijo*, con un selector de fechas. Un periodo elegido reduce la ventana a ese periodo dentro de la historia común; un inicio anterior a la historia común se desplaza a ella, con una advertencia, y un periodo que termina antes de que empiece la historia común o que empieza después de que termine se rechaza. Qué posiciones participan se decide todavía sobre toda la historia disponible, y el cono sigue comenzando donde termina la historia disponible, no donde lo hace el periodo elegido. Su inicio tampoco se adelanta más de lo que permite el presupuesto de precios de una preparación, 1 000 000 de días de precios entre todas las posiciones: unos 27 años de días naturales con 100 posiciones, más con menos.

Cuánto de esa ventana usa cada modo depende de lo que lleva al cálculo:

- **Los modos de historial remezclado** —el bootstrap y sus regímenes— llevan el historial en sí y conservan sus observaciones **más recientes** que encajan: como máximo 5 000, y como máximo 250 000 dividido por el número de posiciones. El primer límite gobierna hasta 50 posiciones; el segundo, por encima de ellas, desciende hasta 2 500 observaciones, unos diez años de días bursátiles, con 100 posiciones. Una historia más larga nunca se rechaza: se dejan fuera sus observaciones más antiguas.
- **La curva normal** solo lleva sus estimaciones —deriva, volatilidad, correlación— y las ajusta sobre toda la ventana.

En el paso **¿Y si…?**, el resultado indica la historia en la que se basa: *Estimado sobre … de historia, de … a … (… observaciones), sea cual sea el periodo elegido arriba.* Cuando se dejaron fuera observaciones más antiguas, añade: *Existe una historia común más larga: estas son sus … observaciones más recientes, tantas como puede soportar el cálculo.* Cuando se eligió un periodo, el resultado añade *(periodo elegido)*. El cono comienza donde termina esa historia. En la parte superior del paso de simulación, una advertencia sigue ahí de forma permanente, porque un modelo sigue siendo un modelo: *Este es el único peldaño que es un modelo en lugar de una medición. Léalo como un rango de posibilidades, no como una previsión.*

Lo que sigue actuando es la relación entre el horizonte $H$, contado en pasos, y las $n$ observaciones que lee la simulación. Una trayectoria remuestreada de $H$ pasos reutiliza cada observación $H/n$ veces en promedio: a partir de una cuarta parte de la historia, un horizonte de un año es esa cuarta parte, remezclada y repetida unas cuatro veces, y lo que hiciera esa cuarta parte —una subida, un periodo de calma, un descenso— se convierte en el año. La curva normal no escapa a ello, porque su deriva y su volatilidad son las de la ventana, arrastradas sin cambios por largo que sea el horizonte. La historia compartida es corta cuando lo es una posición: una posición cotizada recientemente la acortaría para todas ellas (véase [Calidad de datos](../data-quality/alignment.md#alignment-what-missing-data-actually-costs)). Así que una posición cuya propia historia —desde su primer precio, o desde su primer tipo de cambio a la divisa de la página cuando este llega más tarde— es más corta que el horizonte queda fuera de la simulación: su ponderación cuenta como efectivo que no renta nada, y el resultado la nombra, junto con su historia y el horizonte; un horizonte más corto la devuelve. Cuando ninguna posición alcanza el horizonte, participan todas, y la historia compartida solo crece con el tiempo. Cuando esa historia, contada en días naturales hasta hoy, es más corta que el horizonte, una línea ámbar lo indica —*La simulación proyecta … días a partir de … días de historia: la banda solo es tan ancha como esa historia.*— sin rechazar la simulación y sin marcar el resultado como parcial. La [incertidumbre de la deriva](drift.md#the-drift-is-an-estimate), mostrada junto a cada resultado, es esa relación en acción.

---

## 💡 Interpretación {: #interpretation }

Lea el resultado como lo que implica el modo, nunca como lo que se espera que ocurra:

- **Nada de ello es evidencia.** Una trayectoria remuestreada remezcla lo que contenía la ventana; una trayectoria de modelo es una consecuencia de la deriva, la volatilidad y las correlaciones introducidas. Ninguna aporta información que la ventana no contuviera ya, y un régimen solo añade la hipótesis que declara.
- **Más trayectorias reducen el error de muestreo, no el error de modelo.** Aumentar el número de trayectorias hace que el resultado converja, hacia la respuesta que da *este modo*. Ningún número de trayectorias añade una caída que la ventana no contuviera, engrosa una cola gaussiana ni hace que se mueva una correlación fija.
- **El centro de la distribución es una extrapolación.** Es el crecimiento medio de la ventana arrastrado sin cambios, desplazado, bajo una crisis o un choque, en la cuantía que declara el régimen. Una ventana que subió produce futuros que suben, mientras dure el horizonte, y la precisión con que se conoce esa media es la [incertidumbre de la deriva](drift.md#the-drift-is-an-estimate).
- **La dispersión es tan amplia como lo fue la ventana, y no más**, salvo por el factor que declara un régimen. Un periodo de estimación tranquilo proporciona oscilaciones tranquilas y un comovimiento cómodo, y la simulación produce entonces un futuro tranquilo con toda buena fe.

Las cifras que leen lo que realmente ocurrió —[Valor en riesgo](../value-at-risk/index.md), [Peor realización](../worst-realization.md), [Caída máxima](../max-drawdown.md)— están al menos acotadas por una historia que ocurrió. Una simulación solo está acotada por sus propias suposiciones. La curva normal puede mostrar una pérdida peor que cualquier cosa registrada, cuya forma es la del modelo y no la del mercado; una trayectoria remuestreada larga puede encadenar bloques malos hasta formar una caída que el mercado nunca entregó de una sola vez.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "La ventana es la única fuente"

    Todos los modos leen una sola ventana —la [propia](#why-beta) de la simulación, toda la historia que comparten las posiciones o el periodo elegido dentro de ella, no el periodo de la página: el bootstrap reutiliza sus filas más recientes que encajan, la curva normal ajusta sus medias y ambos ponderan por igual todas las observaciones, sin dar más peso a las recientes. Una ventana sin una caída no contiene ninguna que extraer, y una ventana que subió se proyecta hacia delante subiendo, por largo que sea el horizonte. La ventana con la que se calculó cada resultado se publica con él, con sus fechas y su recuento de observaciones indicados junto al cono en el paso **¿Y si…?**; véase [Calidad de datos](../data-quality/index.md).

!!! warning "La curva normal subestima las colas"

    Las rentabilidades reales del mercado producen movimientos extremos con más frecuencia, y de mayor magnitud, de lo que permite una distribución normal. El modo *Curva normal (MBG)*, construido sobre incrementos gaussianos, informa por tanto de resultados raros como más raros y más suaves de lo que han sido históricamente, y lo hace con mayor confianza en el extremo lejano de la distribución, la parte que una simulación de riesgo tiene precisamente la finalidad de describir. [Valor en riesgo](../value-at-risk/index.md) cubre el mismo fallo en su forma paramétrica. El bootstrap conserva las colas de la propia ventana: ni más finas ni más gruesas.

!!! warning "La volatilidad solo se agrupa hasta un bloque"

    En la curva normal, la volatilidad es un único número para todo el horizonte, de modo que un día malo no hace que el día siguiente tenga más probabilidades de ser malo. El bootstrap conserva el agrupamiento de la ventana dentro de cada bloque, de unos pocos días, y lo pierde en las uniones: un periodo turbulento remuestreado dura aproximadamente lo que un bloque, no lo que el episodio del que procede, a menos que una *Crisis prolongada* declare uno. Los mercados reales se comportan de otro modo: los periodos turbulentos llegan en rachas y las crisis persisten. El peor tramo simulado no es el mismo objeto que una crisis histórica y no debe compararse con ella.

!!! warning "Las correlaciones nunca se rompen"

    La curva normal aplica una matriz de correlación a todos los futuros; el bootstrap conserva el comovimiento de la propia ventana, y los regímenes lo dejan sin cambios por diseño. Ninguno puede producir, salvo que la ventana lo contenga, el acontecimiento que más daña a una cartera diversificada: correlaciones que se acercan a uno justo cuando los mercados caen, dejando que posiciones que se habían estado compensando caigan juntas en su lugar. [Correlación](../correlation.md) cubre la versión medida y cuánto depende de la ventana de la que se tomó.

!!! warning "El efectivo se queda quieto y no ocurre nada más"

    La parte en efectivo de la cartera ni crece ni varía a lo largo del horizonte, sea lo que sea que pudiera rentar en la realidad, y la composición se mantiene sin reequilibrar. Los costes, los flujos de efectivo y la inflación también quedan fuera: el resultado los enumera en *Fuera del cono*. Cuanto más largo es el horizonte, más importan estas simplificaciones.

---

## 🔗 Relacionados {: #related }

- 📊 **[Volatilidad](../volatility.md)** — la medida de dispersión que la curva normal toma como uno de sus dos parámetros
- 🔗 **[Correlación](../correlation.md)** — la estructura de comovimiento que la simulación mantiene fija en todas las trayectorias
- 📅 **[Anualización observada](../observed-annualization.md)** — la frecuencia medida que convierte días naturales en pasos, y las estadísticas de la ventana en anuales
- 📉 **[Valor en riesgo](../value-at-risk/index.md)** — la misma pregunta sobre las colas respondida a partir de rentabilidades observadas en lugar de generadas
- ⏮️ **[Repetición histórica](../historical-replay/index.md)** — un episodio real aplicado a la cartera actual, donde no se genera nada
- 🧪 **[Calidad de datos](../data-quality/index.md)** — la ventana y el recuento de observaciones a partir de los que se estimaron los parámetros
