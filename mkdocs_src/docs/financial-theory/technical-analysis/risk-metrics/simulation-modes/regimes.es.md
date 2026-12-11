# 🌦️ Regímenes prescritos {: #prescribed-regimes }

*Mercado tranquilo*, *Crisis prolongada* y *Shock y recuperación* remuestrean exactamente como arriba y después transforman cada rentabilidad logarítmica extraída durante el intervalo del régimen:

$$
\tilde{x}_{s,i} = \bar{x}_i + k_s \, (x_{s,i} - \bar{x}_i) + \delta_s
$$

donde $\bar{x}_i$ es la rentabilidad logarítmica media de la posición $i$ sobre la ventana, $k_s$ escala las oscilaciones en torno a ella y $\delta_s$ desplaza su nivel. Fuera del intervalo, $k_s = 1$ y $\delta_s = 0$: el historial se extrae tal como era.

| Modo | Intervalo | $k_s$ | $\delta_s$, por paso |
|---|---|---|---|
| Mercado tranquilo | todo el horizonte | $0.7$ | $0$ |
| Crisis prolongada | los primeros 426 días naturales (14 meses) | $2.5$ | $\ln(0.8)/f$ |
| Shock y recuperación | los primeros 61 días naturales (2 meses) | $1$ | $\ln(0.65)/m$ |

donde $f$ es la frecuencia observada de la ventana y $m$ el número de pasos que cubre el choque. A lo largo de un año de pasos, el desplazamiento de la crisis se compone hasta un factor de $0.8$ —un nivel un 20% inferior cada año al que daría el historial por sí solo— sobre unas oscilaciones dos veces y media más amplias. El choque se compone hasta $0.65$, una caída del 35% sobre el historial, a lo largo de su intervalo, y siempre en su totalidad: en un horizonte más corto que dos meses, toda la caída queda dentro del horizonte. Los intervalos se convierten en pasos del mismo modo que el horizonte.

Un régimen es **declarado, nunca estimado**: estos números son la hipótesis, escrita, no algo medido a partir de sus datos. Cada paso aplica el mismo $k_s$ y el mismo $\delta_s$ a cada posición, lo que deja las correlaciones entre ellas como las del historial.

Cuando el horizonte es más corto que el intervalo de un régimen, el régimen cubre solo el horizonte y el resultado lo indica; para una crisis sobre un horizonte de un año: *Declarado para 426 días, aplicado durante 365: el cono responde a la pregunta más corta.*
