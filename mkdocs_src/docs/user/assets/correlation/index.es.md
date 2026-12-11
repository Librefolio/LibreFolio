# 🧪 Pestaña Correlación

La pestaña **Correlación** de la [página de Activos](../index.md) plantea las mismas preguntas sobre una **selección de activos** que hayas reunido —activos que posees, activos que solo sigues o las posiciones de un bróker. Ábrela desde **Activos** en la barra lateral y, después, desde la pestaña **Correlación** en la barra de herramientas. Una selección no tiene ponderaciones, así que la pestaña muestra porcentajes y ratios, nunca importes de dinero: para tu propio dinero, consulta la [pestaña Riesgo](../../dashboard/risk/index.md) del panel.

Cada bloque siguiente sigue el mismo patrón: qué pregunta responde, una captura de pantalla, sus herramientas y cómo leerlas.

- 🧺 **[Crear la selección](#building-the-selection)** — qué activos se comparan
- 🕸️ **[Correlación](matrix.md){: #correlation }** — cuáles se mueven juntos
- 📉 **[¿Cuánto dañó cada uno de estos?](hurt.md){: #how-much-did-each-hurt }** — las pérdidas de cada uno
- 📈 **[¿Cómo se movió cada uno?](move.md){: #how-did-each-move }** — los mejores momentos de cada uno y cómo fueron sus días
- ⚖️ **[¿Qué pagó cada uno de estos por su riesgo?](paid.md){: #what-did-each-pay }**<span id="choosing-the-benchmark"></span> — riesgo frente a rentabilidad
- ⏮️ **[¿Y si…?](what-if.md){: #what-if }** — un episodio pasado, repetido
- 🚩 **[Avisos y datos faltantes](#each-section-speaks-for-itself)** — qué le faltó a los datos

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

## 🚩 Avisos y datos faltantes {: #each-section-speaks-for-itself }

Cuando algo va mal con los datos, la pestaña lo indica una sola vez, justo debajo de la tarjeta de selección, y nombra los resultados afectados.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Parte superior de la pestaña Correlación: el banner de calidad de datos plegado, el aviso Algunos resultados son parciales con sus insignias de Mediciones afectadas, y el banner ámbar de la sección Correlación No disponible para los datos seleccionados" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Calidad de datos** — precios y tipos de cambio faltantes o desactualizados, y los resultados que dejan parciales → [Calidad de datos](../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md)

**Cómo leerla**

- **El banner de calidad de datos** enumera lo que hay que corregir, cada problema con su acción, como **Sincronizar precios** o **Sincronizar tipos**. Haz clic en él para abrir la lista.
- **Un par de divisas sin ruta de tipo de cambio** recibe su propio botón en ese banner, uno por par (información emergente **Añadir par FX**): abre ahí mismo la ventana **Añadir nuevo par de divisas**, ya rellenada con ese par, y el análisis se recalcula solo una vez guardado el par y descargados sus tipos de cambio → [Añadir un par de divisas](../../fx/add-pair.md)
- **El aviso** que hay debajo nombra los resultados **parciales** y su causa. Un resultado parcial sigue mostrando sus cifras: léelas teniendo en cuenta esa causa.
- **El banner ámbar propio de una sección** significa que un resultado no se obtuvo en absoluto, a menudo porque el periodo es demasiado corto: elige uno más largo o sincroniza los precios.
- **¿Y si…?** informa de sus propios problemas dentro de su sección.

---

## 🔎 Conviene saber {: #reading-the-numbers }

- **Un periodo para todos los activos.** Cada cifra abarca los mismos días para cada activo seleccionado, de modo que las filas se pueden comparar. Un activo con menos historial acorta ese periodo para todos, y sus cifras cambian: es lo esperado → [Calidad de datos](../../../financial-theory/technical-analysis/risk-metrics/data-quality/alignment.md#alignment-what-missing-data-actually-costs)
- **Una sola divisa.** Las rentabilidades se miden en tu **Divisa predeterminada**, configurada en [Preferencias](../../settings/preferences.md) (la predeterminada de la instancia si nunca elegiste una), incluidos los movimientos de los tipos de cambio.
- **Un guion no es un cero.** La cifra no se pudo medir para ese activo en este periodo; pasa el cursor o tócala para leer el motivo.
- **La tasa libre de riesgo**, junto a **Comparar con**, es lo que podrías ganar sin asumir riesgo: 0 % hasta que la establezcas; se aplica al pulsar Intro o al salir del campo. Los ratios de Sharpe y de Sortino cuentan la rentabilidad por encima de ella; **Ganancias / pérdidas** y la semidesviación cuentan a partir de ella, y sus frases nombran la tasa utilizada. Es un único valor para todas las páginas de riesgo. El ⓘ que hay al lado sugiere dónde consultar una: la última rentabilidad de una letra del Tesoro a corto plazo → [Ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Otra página, otra cifra.** Otra página u otra selección miden en días distintos: compara cifras solo cuando abarquen el mismo periodo.

---

## 🔗 Relacionado {: #related }

- 📋 **[Lista de activos](../index.md)** — la pestaña Activos, su barra de herramientas y su rango de fechas
- 🛡️ **[Pestaña Riesgo del panel](../../dashboard/risk/index.md)** — las mismas preguntas, para tu propia cartera
- 📊 **[Métricas de riesgo](../../../financial-theory/technical-analysis/risk-metrics/index.md)** — la teoría que hay detrás de cada sección de esta pestaña
- 🛠️ **[Detalles técnicos](../../../developer/frontend/components/features/risk-lab/index.md)** — para desarrolladores: cómo funciona esta pestaña por dentro
