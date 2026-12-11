# 📈 Gráfico de crecimiento de la cartera {: #portfolio-growth-chart }

El gráfico de crecimiento muestra cómo evolucionó tu cartera durante el periodo seleccionado: el interruptor **Abs / % / P&L** de su esquina superior derecha alterna entre valores absolutos, tasas de rentabilidad y el dinero realmente ganado.

En un periodo largo, el gráfico agrupa los días para seguir siendo legible: en semanas, luego en meses y, para un historial de muchas décadas, en años. Una insignia **Semanal**, **Mensual** o **Anual** en la esquina superior izquierda del gráfico indica cuál. Cuando no se agrupa nada, no hay insignia.

El gráfico recuerda tu última vista, incluida la subvista de P&L, en este navegador y para cada usuario, y la comparte con las páginas de bróker. Empieza en **Abs**. Sin datos de rentabilidad, **%** aparece en gris y el gráfico muestra **Abs**, pero conserva tu elección: **%** vuelve en cuanto hay datos que dibujar —después de que cambies el periodo o el bróker, o la próxima vez que abras el gráfico— a menos que elijas otra vista mientras tanto.

<div class="lf-screenshot-carousel" data-carousel="carousel-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Modo absoluto" alt="Gráfico de crecimiento — Modo absoluto">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Gráfico de crecimiento — Modo absoluto">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Modo porcentual" alt="Gráfico de crecimiento — Modo porcentual">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Gráfico de crecimiento — Modo porcentual">
  </div>
</div>

**Ocultar importes** (el botón del ojo en la barra superior) convierte todos los importes del eje y de la información emergente en `•••`; los signos, las divisas, las líneas y los colores se mantienen. Consulta [Modo privacidad](../../settings/preferences.md#privacy-mode).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="El panel con Ocultar importes activado: el botón del ojo tachado en la cabecera, los importes de las tarjetas de KPI y de los saldos de efectivo mostrados como ••• con su signo y divisa, los porcentajes aún legibles y el eje de Crecimiento de la cartera enmascarado" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💶 Abs — valores absolutos

| Elemento | Color | Significado |
|---------|-------|---------|
| Área — **Coste de compra** | Azul | Lo que te costaron las posiciones que mantienes (coste medio × cantidad) |
| Área — **Rendimientos** | Esmeralda | Rendimientos mantenidos como efectivo (dividendos, intereses, ganancias realizadas aún no reinvertidas, ganancias por tipo de cambio en el efectivo que mantienes en otra divisa) |
| Área — **Capital** | Verde grisáceo | Depósitos aún no invertidos, mantenidos como efectivo |
| Línea — **[Valor neto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)** | Verde oscuro sólido | Valor total de la cartera a los precios de mercado actuales |
| Línea — **[Capital depositado](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)** | Gris discontinua | Capital externo neto aportado a lo largo del tiempo |

**La brecha entre las dos líneas es tu P&L total**: todas las ganancias obtenidas (no realizadas, realizadas, intereses, dividendos y ganancias o pérdidas por tipo de cambio en el efectivo mantenido en otra divisa) menos las comisiones e impuestos. La información emergente muestra ambas líneas, el P&L total en verde o en rojo, y el desglose: **Activos a coste** (el área azul, incluidos los activos que se mueven entre tus brókeres), **Rendimientos** y **Capital**.

**Los activos valorados a su precio de compra**, como los préstamos P2P sin precio de mercado en vivo, mantienen el NAV cerca del Coste de compra, así que la brecha puede ser fina: lee el **P&L total** en la información emergente.

**Dinero de un bróker fuera de la vista.** En la página de un bróker, o con el filtro de bróker activado, el dinero recibido de un bróker fuera de la vista es **Capital**, como lo sería un depósito —o **Rendimientos** de nuevo, si devuelve rendimientos que retiraste antes. El dinero enviado a un bróker fuera de la vista sale primero de **Capital** y luego de **Rendimientos**, como lo haría un retiro. Lo mismo ocurre con la mitad de una transferencia cuya otra mitad se eliminó o se desvinculó, en todas las vistas.

🔗 **Teoría**: [Capital depositado y P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) · [Descomposición del efectivo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)

## 📉 % — rentabilidad

Cada línea es la rentabilidad acumulada desde el inicio del periodo seleccionado:

| Serie | Qué muestra |
|--------|--------------|
| **[MWRR acumulada](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** | Tu rentabilidad personal ponderada por el dinero, incluido el momento de los depósitos |
| **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** | Rentabilidad pura de la estrategia de activos, sin tener en cuenta cuándo hiciste los depósitos |
| **[ROI](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md)** | Rentabilidad bruta sobre el capital neto invertido |

La brecha entre MWRR y TWRR es el [Efecto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md). La línea de MWRR tiene un hueco en los días que no tienen MWRR —un valor de cero o menos, o retiros netos que no dejan capital invertido—, según la misma regla que las tarjetas de MWRR ([MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)). La línea de TWRR tiene un hueco en los días en que tu cartera vale cero o menos, por ejemplo después de venderlo todo y retirar el efectivo, según la misma regla que la tarjeta de TWRR; tras nuevos depósitos, retoma desde donde estaba. Un periodo sin depósitos ni retiros no tiene TWRR en ningún día, así que la línea está vacía ([Cuándo no se muestra TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)). La línea de ROI no tiene huecos. Cuando el último día del periodo no tiene MWRR, el [banner de calidad de datos](../index.md#data-quality-banner) indica *No se puede calcular el MWRR para este periodo*.

---

## 〰️ Cómo se dibujan las líneas {: #line-shape }

Todos los gráficos unen sus puntos con una de tres formas: **Segmentos** (la predeterminada, una línea recta entre dos puntos), **Escalones** (cada valor se mantiene hasta el siguiente) o **Curva suave** (una línea suave que nunca sube por encima ni baja por debajo de los dos puntos vecinos, así que no dibuja ningún valor que nunca existiera). Eliges la forma en la primera página del recorrido de bienvenida y más tarde en **Configuración → Preferencias**; se guarda con tu cuenta y se aplica a todos los gráficos, en todos los navegadores desde los que inicies sesión, hasta que le des a un gráfico su propia forma. Hasta que elijas una, sigue la predeterminada del administrador. En las páginas de detalle de activo y de FX, los ajustes del gráfico también tienen una fila **Forma de línea**, para darle a ese gráfico su propia forma. La forma solo cambia cómo se unen los puntos: el valor de un día en la información emergente es siempre el que el informe tiene para ese día. Cuando un gráfico muestra semanas o meses, los puntos no son escalones, así que **Escalones** dibuja segmentos allí.

---

## 🔗 Relacionado

- 💰 **[Tarjetas de KPI](../kpi-cards.md)** — Patrimonio neto, P&L período, Rentabilidades
- 💼 **[NAV / Patrimonio neto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital depositado y P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Efecto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Funcionamiento interno de los gráficos](../../../developer/frontend/components/charts/index.md)** — para desarrolladores: cómo se construyen estos gráficos

---

*[⬅️ Volver al resumen del panel](../index.md)*
