# 🧪 Pestaña Correlación

La pestaña **Correlación** de la [página de Activos](index.md) plantea las mismas preguntas sobre una **selección de activos** que hayas reunido —activos que posees, activos que solo sigues o las posiciones de un bróker. Ábrela desde **Activos** en la barra lateral y, después, desde la pestaña **Correlación** en la barra de herramientas. Una selección no tiene ponderaciones, así que la pestaña muestra porcentajes y ratios, nunca importes de dinero: para tu propio dinero, consulta la [pestaña Riesgo](../dashboard/risk.md) del panel.

Cada bloque siguiente sigue el mismo patrón: qué pregunta responde, una captura de pantalla, sus herramientas y cómo leerlas.

- 🧺 **[Crear la selección](#building-the-selection)** — qué activos se comparan
- 🕸️ **[Correlación](#correlation)** — cuáles se mueven juntos
- 📉 **[¿Cuánto dañó cada uno de estos?](#how-much-did-each-hurt)** — las pérdidas de cada uno
- 📈 **[¿Cómo se movió cada uno?](#how-did-each-move)** — los mejores momentos de cada uno y cómo fueron sus días
- ⚖️ **[¿Qué pagó cada uno de estos por su riesgo?](#what-did-each-pay)** — riesgo frente a rentabilidad
- ⏮️ **[¿Y si…?](#what-if)** — un episodio pasado, repetido
- 🚩 **[Avisos y datos faltantes](#each-section-speaks-for-itself)** — qué le faltó a los datos

---

## 🧺 Crear la selección {: #building-the-selection }

La tarjeta superior responde a *¿qué activos se comparan?* Cada chip es un activo seleccionado, y la pestaña recuerda tu selección en este navegador.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-asset-picker" alt="El panel + abierto sobre la tarjeta de selección: búsqueda, filtros de Tipo y Divisa, dos activos marcados con Añadir 2 y, en solo lectura, los activos que no se pueden analizar en el periodo, cada uno con su motivo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Comprobación de elegibilidad** — si un activo tiene suficientes precios en el periodo para poder analizarse → [Calidad de datos](../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Cómo leerla**

- **Añade activos con el +**, elimina uno con su **×**, o cambia varios a la vez con **Seleccionar todo**, **Deseleccionar todo**, **Invertir** y **Mis activos** — hasta **100 activos**.
- **Mis activos** abre un menú: **Todas mis posiciones**, o un bróker concreto en **Por bróker**. Tu elección reemplaza la selección por los activos que se poseen el último día del periodo.
- **El contador** — *3 en el análisis, de 42 que se pueden analizar* — cuenta los activos seleccionados que se están analizando, de entre todos los que podrían estarlo en el periodo definido en la barra de herramientas.
- **Un chip discontinuo** no se puede analizar en este periodo: sigue seleccionado, pero queda fuera de los resultados. **Un chip ámbar** se analiza, con una advertencia. Pasa el cursor o toca un chip para leer el motivo.
- **Si el periodo deja algunos activos sin precios**, una franja ámbar ofrece **Usar el periodo en el que todos tienen precios**, que desplaza las fechas de la página para abarcarlos a todos.

---

## 🕸️ Correlación {: #correlation }

Esta sección responde a *¿cuáles se mueven juntos?* — para detectar los activos que en realidad son la misma apuesta y los que amortiguan a los demás.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La sección Correlación con cinco activos: la matriz triangular con su leyenda, los cinco botones de orden y las insignias de tipo, sector y región; Los más parecidos emparejan RE Loan Roma con RE Loan Milano en 0,94, casi idénticos, y la lista Los que se compensan está vacía" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Coeficiente de correlación (ρ)** — con qué fuerza se movieron juntos dos activos, de −1 (siempre en sentido opuesto) a +1 (siempre juntos) → [Correlación](../../financial-theory/technical-analysis/risk-metrics/correlation.md#interpretation)
- **Ordenar por similitud** — el orden predeterminado: los activos muy vinculados quedan uno al lado del otro, de modo que los grupos redundantes aparecen como bloques → [Correlación](../../financial-theory/technical-analysis/risk-metrics/correlation.md#why-the-matrix-answers-am-i-diversified)

**Cómo leerla**

- **Un cuadrado por cada par**: azul cuando los dos activos se mueven juntos, rojo cuando se mueven en sentidos opuestos, gris cuando se mueven de forma independiente. Pasa el cursor o tócalo para ver el valor en palabras.
- **Empieza por las dos listas**: **Los más parecidos** nombran los pares que son casi la misma exposición; **Los que se compensan** nombran los pares que se amortiguan entre sí. Una lista vacía es un hallazgo. Haz clic en un par para encontrarlo en la matriz.
- **Un guion no es un cero**: el par no se pudo medir — por falta de historial o por un precio que nunca se movió.
- **Los botones de orden** reorganizan la matriz; nunca cambian un valor. Los cinco están siempre ahí —por similitud, tipo, sector, región y nombre—; el que no tiene datos para la selección aparece atenuado y, al tocarlo, indica por qué: no se conoce el tipo, el sector o la región de estos activos, o sus detalles aún se están cargando o no se han cargado —recarga la página para intentarlo de nuevo.
- **Encima de la matriz**, una fila de insignias por tipo, sector y región indica qué contiene la selección, y cada grupo, cuántos activos abarca.

---

## 📉 ¿Cuánto dañó cada uno de estos? {: #how-much-did-each-hurt }

Esta sección pone todos los activos en la misma escala de daño: sus peores pérdidas en el periodo y cuánto sigue por debajo de su máximo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="La tabla ¿Cuánto dañó cada uno de estos?: una fila por activo con Mal día, Mal mes, Peor caída y cuánto duró, Por debajo del máximo ahora y Subida hasta el máximo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Mal día** — la pérdida media en el 5 % de los días peores (CVaR al 95 %) → [VaR condicional](../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Mal mes** — lo mismo en tramos reales de un mes → [VaR condicional](../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Peor caída** — la caída más profunda desde un máximo; *duró N d* cuenta los días hasta que el activo volvió a ese nivel, o hasta el final del periodo → [Caída máxima](../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Por debajo del máximo ahora** — cuánto está por debajo de su nivel más alto en el periodo → [Caída actual](../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Subida hasta el máximo** — la ganancia necesaria para volver a ese nivel: estar un 20 % por debajo exige un +25 % → [Lo que hace falta para recuperarse](../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md#what-it-takes-to-get-back)

**Cómo leerla**

- **Cada columna es su propio horizonte**, desde un día hasta todo el periodo: compara los activos en una columna, nunca sumes las columnas.
- **No es una clasificación**: la tabla se abre en el orden de tu selección. Haz clic en el título de una columna para ordenar la tabla, o pasa el cursor por él (en un teléfono, mantén pulsado) para ver qué mide.
- **En un periodo corto**, **Mal día** y **Mal mes** pueden quedar vacíos mientras las columnas de caída están completas: necesitan más historial.

---

## 📈 ¿Cómo se movió cada uno? {: #how-did-each-move }

Esta sección es la otra cara de la anterior: para cada activo seleccionado, sus mejores momentos del periodo y cómo fueron sus días.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="La tabla ¿Cómo se movió cada uno?: una fila por activo con Mejor día, Mejores 30 días y Mayor repunte con sus fechas, Ganancias / pérdidas, Días positivos y Semidesv." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Mejor día** — el mejor día individual del periodo, con su fecha debajo de la cifra → [Mejor día](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day)
- **Mejores 30 días** — los mejores 30 días que el activo vivió realmente, de un día a otro, con las fechas: el equivalente de **Mal mes**, leído en los mismos tramos superpuestos de un mes. Puede ser negativo: un activo que solo cayó también tiene su mejor tramo → [Mejores 30 días](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **Mayor repunte** — la mayor subida desde un mínimo hasta un máximo posterior, con sus fechas y cuánto duró: el equivalente de **Peor caída** → [Mayor repunte](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally)
- **Ganancias / pérdidas** — por cada euro perdido en los días malos, cuántos se ganaron en los buenos: *1,22×* significa 1,22 ganados por cada 1 perdido. Un mal día es uno por debajo de tu tasa libre de riesgo, del 0 % hasta que establezcas una → [Ganancias frente a pérdidas (Omega)](../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md)
- **Días positivos** — la proporción de días con ganancia; un día exactamente a cero no cuenta → [Días positivos](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
- **Semidesv.** — la semidesviación: cuánto oscila el activo en las bajadas, en términos anuales, en la misma unidad que la volatilidad → [Desviación a la baja](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)

Otras cuatro columnas están ocultas al principio: abre el interruptor de columnas en la cabecera de la sección, junto al icono del manual, para mostrarlas.

- **Día medio ±** — el día medio al alza y el día medio a la baja → [Día medio](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Racha positiva** — la racha más larga de días consecutivos con ganancia, con sus fechas → [Racha positiva](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Bajo el máximo, media** — cuánto por debajo de su nivel más alto estuvo el activo en un día medio del periodo: todo el tiempo pasado bajo un máximo, no solo la peor caída. Un activo que nunca cayó muestra 0,0 % → [Por debajo del máximo, de media](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
- **Días extremos** — cuánto más frecuentes fueron los días muy grandes, al alza o a la baja, de lo que daría una curva de Gauss: *1×* es la curva de Gauss; *2,4×* significa colas más gruesas → [Días extremos](../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Cómo leerla**

- **Compara los activos en una columna**, nunca sumes las columnas: un día, 30 días y todo el periodo son horizontes diferentes.
- **No es una clasificación**: la tabla se abre en el orden de tu selección. Haz clic en el título de una columna para ordenar la tabla, o pasa el cursor por él (en un teléfono, mantén pulsado) para ver qué mide.
- **Un guion dice por qué.** Pasa el cursor o tócalo: un activo que nunca ganó en el periodo no tiene mejor día, ni día medio al alza, ni racha; uno sin ningún día de pérdida no tiene día medio a la baja; uno sin ningún día por debajo de tu tasa libre de riesgo no tiene **Ganancias / pérdidas**; uno cuyo precio nunca se movió no tiene **Días extremos**.
- **Un activo que nunca subió** muestra **0,0 %** en **Mayor repunte**, sin fechas: un cero medido, no una cifra faltante.
- **En un periodo corto**, **Mayor repunte** y **Bajo el máximo, media** pueden ser las únicas cifras completas: las demás columnas necesitan más historial.
- **Los mismos días que la tabla anterior.** Cada cifra se mide en el mismo periodo que *¿Cuánto dañó cada uno de estos?*, y elegir un índice de referencia en *Comparado con* nunca cambia esta tabla.

---

## ⚖️ ¿Qué pagó cada uno de estos por su riesgo? {: #what-did-each-pay }

Esta sección contrapone riesgo y recompensa —cuánto osciló cada activo y qué rentabilidad dio de media al año— en una tabla y un gráfico. Con un índice de referencia elegido en *Comparado con*, también muestra cómo se movió cada activo con él.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="¿Qué pagó cada uno de estos por su riesgo? con el S&P 500 como índice de referencia: su fila coloreada que abre la tabla, la línea del periodo y el gráfico con los círculos de los activos, el rombo del índice de referencia y la línea discontinua" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Volatilidad** — cuánto oscilaron las rentabilidades, en términos anuales → [Volatilidad](../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rent. anual** — la *rentabilidad media anual*: la rentabilidad media del periodo, escalada a un año → [Anualización observada](../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — la rentabilidad obtenida por unidad de oscilación a la baja → [Ratio de Sortino](../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — la rentabilidad obtenida por unidad de volatilidad → [Ratio de Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — con un índice de referencia: cuánto se movió el activo cuando lo hizo el índice de referencia → [Beta y rendimiento activo](../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Correlación** — con un índice de referencia: con qué fuerza se movieron juntos los dos → [Selección del índice de referencia](../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#interpretation)
- **Línea riesgo/rentabilidad** — con un índice de referencia: la línea discontinua trazada a través de él en el gráfico → [La línea riesgo/rentabilidad](../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Cómo leerla**

- **No es una clasificación**: la tabla se abre con la fila del índice de referencia y luego tu selección en su propio orden. Haz clic en el título de una columna para ordenar la tabla.
- **La línea bajo la tabla** indica el periodo exacto que hay detrás de las cifras y avisa cuando es más corto que el tuyo —normalmente por un activo con menos historial.
- **En el gráfico**, más a la derecha significa más oscilación y más arriba, mayor rentabilidad media; el índice de referencia es el rombo. Un círculo por encima de la línea discontinua estuvo mejor remunerado por su riesgo que el índice de referencia. Haz clic en una fila o en un círculo para resaltar ese activo tanto en la tabla como en el gráfico.

!!! warning "La rentabilidad media anual no es la rentabilidad que viviste"

    En un activo muy volátil, la rentabilidad que realmente se vivió es menor: no interpretes la altura de un punto como lo que ganó el activo. Además, procede solo de los precios: los cupones y dividendos aún no están incluidos.

### 🎯 Elegir el índice de referencia {: #choosing-the-benchmark }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-benchmark-picker" alt="El selector Comparado con abierto: búsqueda, filtros de Tipo y Divisa, los activos utilizables y, después, en solo lectura, los no utilizables en este periodo, cada uno con su motivo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Un índice de referencia para todas las páginas de riesgo**: tu elección en *Comparado con* también se aplica a las páginas de riesgo del panel, de los brókers y de los activos, para que sigan siendo comparables.
- **Su fila abre la tabla**, con un guion en **Beta** y **Correlación**: el índice de referencia no se compara consigo mismo. También puede ser uno de tus activos seleccionados.
- **Los activos que no se pueden medir en el periodo** aparecen aparte en el selector, en solo lectura. Un índice de referencia entre ellos sigue elegido, pero no se usa hasta que elijas un periodo que le venga bien.

---

## ⏮️ ¿Y si…? {: #what-if }

Esta sección responde a *¿cómo atravesó cada uno de estos un episodio pasado real?* —una crisis predefinida o un periodo que elijas, repetido con rentabilidades reales. Haz clic en su título para abrirla. Solo se ofrece la repetición histórica: un choque hipotético o una simulación necesitarían ponderaciones.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="¿Y si…? después de Ejecutar repetición: el cuadro de activos excluidos, agrupados por motivo, con el botón que repite el periodo más corto, encima de la tabla con Rentabilidad y Efecto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Repetición histórica** — la rentabilidad real de cada activo en un periodo pasado → [Repetición histórica](../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)

**Cómo leerla**

- **Elige un preajuste**, como la *Crisis financiera global*, o define el **Periodo** y pulsa **Ejecutar repetición**. Cambiar la selección o las fechas de la página borra el resultado.
- **La tabla** muestra la **Rentabilidad** de cada activo, de peor a mejor, con una barra: roja para una pérdida, verde para una ganancia. No hay total: una selección no tiene ponderaciones que sumar.
- **Los activos sin precios en los extremos del periodo** quedan fuera y se listan encima de la tabla, con el motivo. Cuando sea posible, un botón repite el periodo más corto en el que todos tienen precios.

---

## 🚩 Avisos y datos faltantes {: #each-section-speaks-for-itself }

Cuando algo va mal con los datos, la pestaña lo indica una sola vez, justo debajo de la tarjeta de selección, y nombra los resultados afectados.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Parte superior de la pestaña Correlación: el banner de calidad de datos plegado, el aviso Algunos resultados son parciales con sus insignias de Mediciones afectadas, y el banner ámbar de la sección Correlación No disponible para los datos seleccionados" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Calidad de datos** — precios y tipos de cambio faltantes o desactualizados, y los resultados que dejan parciales → [Calidad de datos](../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Cómo leerla**

- **El banner de calidad de datos** enumera lo que hay que corregir, cada problema con su acción, como **Sincronizar precios** o **Sincronizar tipos**. Haz clic en él para abrir la lista.
- **Un par de divisas sin ruta de tipo de cambio** recibe su propio botón en ese banner, uno por par (información emergente **Añadir par FX**): abre ahí mismo la ventana **Añadir nuevo par de divisas**, ya rellenada con ese par, y el análisis se recalcula solo una vez guardado el par y descargados sus tipos de cambio → [Añadir un par de divisas](../fx/add-pair.md)
- **El aviso** que hay debajo nombra los resultados **parciales** y su causa. Un resultado parcial sigue mostrando sus cifras: léelas teniendo en cuenta esa causa.
- **El banner ámbar propio de una sección** significa que un resultado no se obtuvo en absoluto, a menudo porque el periodo es demasiado corto: elige uno más largo o sincroniza los precios.
- **¿Y si…?** informa de sus propios problemas dentro de su sección.

---

## 🔎 Conviene saber {: #reading-the-numbers }

- **Un periodo para todos los activos.** Cada cifra abarca los mismos días para cada activo seleccionado, de modo que las filas se pueden comparar. Un activo con menos historial acorta ese periodo para todos, y sus cifras cambian: es lo esperado → [Calidad de datos](../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **Una sola divisa.** Las rentabilidades se miden en tu **Divisa predeterminada**, configurada en [Preferencias](../settings/preferences.md) (la predeterminada de la instancia si nunca elegiste una), incluidos los movimientos de los tipos de cambio.
- **Un guion no es un cero.** La cifra no se pudo medir para ese activo en este periodo; pasa el cursor o tócala para leer el motivo.
- **La tasa libre de riesgo**, junto a **Comparar con**, es lo que podrías ganar sin asumir riesgo: 0 % hasta que la establezcas; se aplica al pulsar Intro o al salir del campo. Los ratios de Sharpe y de Sortino cuentan la rentabilidad por encima de ella; **Ganancias / pérdidas** y la semidesviación cuentan a partir de ella, y sus frases nombran la tasa utilizada. Es un único valor para todas las páginas de riesgo. El ⓘ que hay al lado sugiere dónde consultar una: la última rentabilidad de una letra del Tesoro a corto plazo → [Ratio de Sharpe](../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Otra página, otra cifra.** Otra página u otra selección miden en días distintos: compara cifras solo cuando abarquen el mismo periodo.

---

## 🔗 Relacionado {: #related }

- 📋 **[Lista de activos](index.md)** — la pestaña Activos, su barra de herramientas y su rango de fechas
- 🛡️ **[Pestaña Riesgo del panel](../dashboard/risk.md)** — las mismas preguntas, para tu propia cartera
- 📊 **[Métricas de riesgo](../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoría que hay detrás de cada sección de esta pestaña
- 🛠️ **[Detalles técnicos](../../developer/frontend/components/features/risk-lab/index.md)** — para desarrolladores: cómo funciona esta pestaña por dentro
