# 🧪 Pestaña Correlación

La pestaña **Correlación** de la [página de Activos](../index.md) plantea las preguntas de la pestaña Riesgo sobre una **selección de activos** que hayas reunido —activos que posees, activos que solo sigues o las posiciones de un bróker.

Ábrela desde **Activos** en la barra lateral y, después, desde la pestaña **Correlación** en la barra de herramientas. Una selección no tiene ponderaciones, así que la pestaña muestra porcentajes y ratios, nunca importes de dinero: para tu propio dinero, consulta la [pestaña Riesgo](../../dashboard/risk/index.md) del panel.

Cada pregunta siguiente tiene su propia página, con sus herramientas y cómo leerlas.

---

## 🧺 Crear la selección {: #building-the-selection }

La tarjeta superior responde a *¿qué activos se comparan?* Cada chip es un activo seleccionado, y la pestaña recuerda tu selección en este navegador.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-asset-picker" alt="El panel + abierto sobre la tarjeta de selección: búsqueda, filtros de Tipo y Divisa, dos activos marcados con Añadir 2 y, en solo lectura, los activos que no se pueden analizar en el periodo, cada uno con su motivo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Comprobación de elegibilidad** — si un activo tiene suficientes precios en el periodo para poder analizarse → [Calidad de datos](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Cómo leerla**

- **Añade activos con el +**, elimina uno con su **×**, o cambia varios a la vez con **Seleccionar todo**, **Deseleccionar todo**, **Invertir** y **Mis activos** — hasta **100 activos**.
- **Mis activos** abre un menú: **Todas mis posiciones**, o un bróker concreto en **Por bróker**. Tu elección reemplaza la selección por los activos que se poseen el último día del periodo.
- **El contador** — *3 en el análisis, de 42 que se pueden analizar* — cuenta los activos seleccionados que se están analizando, de entre todos los que podrían estarlo en el periodo definido en la barra de herramientas.
- **Un chip discontinuo** no se puede analizar en este periodo: sigue seleccionado, pero queda fuera de los resultados. **Un chip ámbar** se analiza, con una advertencia. Pasa el cursor o toca un chip para leer el motivo.
- **Si el periodo deja algunos activos sin precios**, una franja ámbar ofrece **Usar el periodo en el que todos tienen precios**, que desplaza las fechas de la página para abarcarlos a todos.

---

## 🕸️ Correlación {: #correlation }

Cuáles de los activos seleccionados se mueven juntos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La sección Correlación con cinco activos: la matriz triangular con su leyenda, los cinco botones de orden y las insignias de tipo, sector y región; Los más parecidos emparejan RE Loan Roma con RE Loan Milano en 0,94, casi idénticos, y la lista Los que se compensan está vacía" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La matriz, sus botones de orden y las dos listas de pares: [Correlación](matrix.md)

---

## 📉 ¿Cuánto dañó cada uno de estos? {: #how-much-did-each-hurt }

Las pérdidas de cada activo, una junto a otra.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="La tabla ¿Cuánto dañó cada uno de estos?: una fila por activo con Mal día, Mal mes, Peor caída y cuánto duró, Por debajo del máximo ahora y Subida hasta el máximo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Las columnas y cómo leerlas: [¿Cuánto dañó cada uno de estos?](hurt.md)

---

## 📈 ¿Cómo se movió cada uno? {: #how-did-each-move }

Los mejores momentos de cada activo y cómo fueron sus días.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="La tabla ¿Cómo se movió cada uno?: una fila por activo con Mejor día, Mejores 30 días y Mayor repunte con sus fechas, Ganancias / pérdidas, Días positivos y Semidesv." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Las columnas y cómo leerlas: [¿Cómo se movió cada uno?](move.md)

---

## ⚖️ ¿Qué pagó cada uno de estos por su riesgo? {: #what-did-each-pay }

Riesgo frente a rentabilidad, activo por activo y frente a un índice de referencia.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="¿Qué pagó cada uno de estos por su riesgo? con el S&P 500 como índice de referencia: su fila coloreada que abre la tabla, la línea del periodo y el gráfico con los círculos de los activos, el rombo del índice de referencia y la línea discontinua" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La tabla, el gráfico y la [elección del índice de referencia](paid.md#choosing-the-benchmark){: #choosing-the-benchmark }: [¿Qué pagó cada uno de estos por su riesgo?](paid.md)

---

## ⏮️ ¿Y si…? {: #what-if }

Un episodio pasado, repetido sobre cada activo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="¿Y si…? después de Ejecutar repetición: el cuadro de activos excluidos, agrupados por motivo, con el botón que repite el periodo más corto, encima de la tabla con Rentabilidad y Efecto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Elegir el episodio y leer el resultado: [¿Y si…?](what-if.md)

---

## 🚩 Avisos y datos faltantes {: #each-section-speaks-for-itself }

Cuando algo va mal con los datos, la pestaña lo indica una sola vez, justo debajo de la tarjeta de selección, y nombra los resultados afectados.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Parte superior de la pestaña Correlación: el banner de calidad de datos plegado, el aviso Algunos resultados son parciales con sus insignias de Mediciones afectadas, y el banner ámbar de la sección Correlación No disponible para los datos seleccionados" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Calidad de datos** — precios y tipos de cambio faltantes o desactualizados, y los resultados que dejan parciales → [Calidad de datos](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Cómo leerla**

- **El banner de calidad de datos** enumera lo que hay que corregir, cada problema con su acción, como **Sincronizar precios** o **Sincronizar tipos**. Haz clic en él para abrir la lista.
- **Un par de divisas sin ruta de tipo de cambio** recibe su propio botón **Añadir par FX** en ese banner, como en la [pestaña Riesgo](../../dashboard/risk/index.md#notices); el análisis se recalcula solo una vez descargados los tipos del par.
- **El aviso** que hay debajo nombra los resultados **parciales** y su causa. Un resultado parcial sigue mostrando sus cifras: léelas teniendo en cuenta esa causa.
- **El banner ámbar propio de una sección** significa que un resultado no se obtuvo en absoluto, a menudo porque el periodo es demasiado corto: elige uno más largo o sincroniza los precios.
- **¿Y si…?** informa de sus propios problemas dentro de su sección.

---

## 🔎 Conviene saber {: #reading-the-numbers }

- **Un periodo para todos los activos.** Cada cifra abarca los mismos días para cada activo seleccionado, de modo que las filas se pueden comparar. Un activo con menos historial acorta ese periodo para todos, y sus cifras cambian: es lo esperado → [Calidad de datos](../../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **Una sola divisa.** Las rentabilidades se miden en tu **Divisa predeterminada**, configurada en [Preferencias](../../settings/preferences.md) (la predeterminada de la instancia si nunca elegiste una), incluidos los movimientos de los tipos de cambio.
- **Un guion no es un cero.** La cifra no se pudo medir para ese activo en este periodo; pasa el cursor o tócala para leer el motivo.
- **La tasa libre de riesgo**, junto a **Comparar con**, es la misma que en todas las páginas de riesgo: qué es y qué cambia → [Tasa libre de riesgo](../../dashboard/risk/index.md#risk-free-rate)
- **Otra página, otra cifra.** Otra página u otra selección miden en días distintos: compara cifras solo cuando abarquen el mismo periodo.

---

## 🔗 Relacionado {: #related }

- 📋 **[Lista de activos](../index.md)** — la pestaña Activos, su barra de herramientas y su rango de fechas
- 🛡️ **[Pestaña Riesgo del panel](../../dashboard/risk/index.md)** — las mismas preguntas, para tu propia cartera
- 📊 **[Métricas de riesgo](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoría que hay detrás de cada sección de esta pestaña
- 🛠️ **[Detalles técnicos](../../../developer/frontend/components/features/risk-lab/index.md)** — para desarrolladores: cómo funciona esta pestaña por dentro
