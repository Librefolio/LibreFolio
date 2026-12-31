# 📈 Gráfico de crecimiento de la cartera {: #portfolio-growth-chart }

¿Cómo ha crecido la cartera? El interruptor **Abs / % / P&L** responde en dinero, como tasa de rentabilidad o como el dinero realmente ganado ([vista P&L](pnl.md)).

<div class="lf-screenshot-carousel" data-carousel="carousel-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Modo absoluto" alt="Gráfico de crecimiento — Modo absoluto">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Gráfico de crecimiento — Modo absoluto: las áreas Coste de compra, Rendimientos y Capital, la línea del Valor neto y la línea discontinua del Capital depositado">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Modo porcentual" alt="Gráfico de crecimiento — Modo porcentual">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Gráfico de crecimiento — Modo porcentual: las líneas MWRR, TWRR y ROI desde 0 % al inicio del periodo">
  </div>
</div>

- **Tu vista se recuerda** — con la subvista de P&L, en este navegador y para cada usuario, y las páginas de bróker la comparten. El gráfico empieza en **Abs**.
- **Sin datos de rentabilidad** — **%** aparece en gris y el gráfico muestra **Abs**, pero conserva tu elección: **%** vuelve en cuanto hay datos que dibujar (otro periodo o bróker, o la próxima vez que abras el gráfico), a menos que elijas otra vista mientras tanto.
- **Un periodo largo** se agrupa en semanas, luego en meses y, para un historial de muchas décadas, en años; una insignia **Semanal**, **Mensual** o **Anual** indica cuál.
- **Ocultar importes** (el botón del ojo en la barra superior) convierte todos los importes del eje y de la información emergente en `•••`; los signos, las divisas, las líneas y los colores se mantienen. Consulta [Modo privacidad](../../settings/preferences.md#privacy-mode).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="El panel con Ocultar importes activado: el botón del ojo tachado en la cabecera, los importes de las tarjetas de KPI y de los saldos de efectivo mostrados como ••• con su signo y divisa, los porcentajes aún legibles y el eje de Crecimiento de la cartera enmascarado" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💶 Abs — valores absolutos

| Serie | Significado |
|--------|---------|
| **Coste de compra** (área) | Lo que te costaron las posiciones que mantienes (coste medio × cantidad) |
| **Rendimientos** (área) | Rendimientos mantenidos como efectivo (dividendos, intereses, ganancias realizadas aún no reinvertidas, ganancias por tipo de cambio en el efectivo que mantienes en otra divisa) |
| **Capital** (área) | Depósitos aún no invertidos, mantenidos como efectivo |
| **[Valor neto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)** (línea) | Valor total de la cartera a los precios de mercado actuales |
| **[Capital depositado](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)** (línea discontinua) | Capital externo neto aportado a lo largo del tiempo |

**La brecha entre las dos líneas es tu P&L total**: todas las ganancias obtenidas (no realizadas, realizadas, intereses, dividendos y ganancias o pérdidas por tipo de cambio en el efectivo mantenido en otra divisa) menos las comisiones e impuestos. La información emergente lo muestra en verde o en rojo, con las tres áreas como **Activos a coste** (incluidos los activos que se mueven entre tus brókeres), **Rendimientos** y **Capital**.

- **Los activos valorados a su precio de compra**, como los préstamos P2P sin precio de mercado en vivo, mantienen el NAV cerca del Coste de compra, así que la brecha puede ser fina: lee el **P&L total** en la información emergente.
- **El dinero de un bróker fuera de la vista** (la página de un bróker, o el filtro de bróker activado) es **Capital**, como lo sería un depósito —o **Rendimientos** de nuevo, si devuelve rendimientos que retiraste antes.
- **El dinero enviado a un bróker fuera de la vista** sale primero de **Capital** y luego de **Rendimientos**, como lo haría un retiro. Lo mismo ocurre, en todas las vistas, con la mitad de una transferencia cuya otra mitad se eliminó o se desvinculó.

🔗 **Teoría**: [Capital depositado y P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) · [Descomposición del efectivo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)

---

## 📉 % — rentabilidad

Cada línea es la rentabilidad acumulada desde el inicio del periodo seleccionado:

| Serie | Qué muestra |
|--------|--------------|
| **[MWRR acumulada](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** | Tu rentabilidad personal ponderada por el dinero, incluido el momento de los depósitos |
| **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** | Rentabilidad pura de la estrategia de activos, sin tener en cuenta cuándo hiciste los depósitos |
| **[ROI](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md)** | Rentabilidad bruta sobre el capital neto invertido |

La brecha entre MWRR y TWRR es el [Efecto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md): lo que el momento de tus depósitos añadió o quitó.

??? info "📉 Días sin línea"

    - **MWRR** tiene un hueco en los días que no tienen MWRR, según la misma regla que las tarjetas de MWRR ([MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)): un valor de cero o menos, retiros netos que no dejan capital invertido, o un valor desconocido. Después de venderlo todo y retirar el efectivo, en cambio, se queda plano.
      Cuando el último día del periodo no lo tiene, el [banner de calidad de datos](../index.md#data-quality-banner) indica *No se puede calcular el MWRR para este periodo*.
    - **TWRR** tiene un hueco en los días en que tus deudas superan lo que posees, según la misma regla que la tarjeta de TWRR. Después de venderlo todo y retirar el efectivo se queda plano, y los nuevos depósitos retoman desde ahí. Un periodo sin depósitos ni retiros no tiene TWRR en ningún día, así que la línea está vacía ([Cuándo no se muestra TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).
    - **ROI** no tiene huecos.

---

## 🔎 Tus transacciones en el gráfico {: #operations }

Pequeñas marcas sobre la línea muestran los días en que compraste, vendiste o cobraste algo: así ves cómo iba la cartera en ese momento. Aparecen en **Abs**, en **%** y en la **Línea** y las **Velas** de P&L.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Línea: las marcas redondas de compras, dividendos e intereses sobre la línea, una entrada de leyenda por tipo y la lista abierta de las compras bajo una marca">
     <img class="gallery-img" data-category="dashboard" data-name="growth-operations" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Línea: las marcas redondas de compras, dividendos e intereses sobre la línea, una entrada de leyenda por tipo y la lista abierta de las compras bajo una marca">
  </div>
</div>

1. Deja el ratón sobre una marca, o tócala: se abre la lista de esas transacciones, cinco como máximo y luego *y N más*.
2. Amplía para separar las marcas unidas porque sus días están demasiado cerca.
3. Haz clic en un tipo de la leyenda para ocultar o mostrar solo sus marcas. El botón de las dos flechas junto a **Abs**, *Transacciones en el gráfico*, las oculta o las muestra todas.

| Marca | Transacción | Al principio |
|------|-------------|----------|
| Triángulo hacia arriba | Compra | Visible |
| Triángulo hacia abajo | Venta | Visible |
| Monedas | Dividendo | Visible |
| Signo de porcentaje | Intereses | Visible |
| Regalo | Recompensa en especie | Visible |
| Flecha que entra | Depósito | Oculta |
| Flecha que sale | Retiro | Oculta |

- **Una marca por tipo y día** — dos compras del mismo día comparten una; una compra y un dividendo se colocan una encima de otra.
- **Cada fila es la transacción tal como la registraste**, en su divisa; la lista no tiene total.
- **Tus elecciones se recuerdan** en este navegador, para cada usuario.
- **Sin marca** para comisiones, impuestos, cambios de divisa, transferencias y ajustes.
- **En Ingresos** el botón está desactivado: las barras ya muestran el mismo dinero.

---

## 〰️ Cómo se dibujan las líneas {: #line-shape }

Todos los gráficos unen sus puntos con una de tres formas:

- **Segmentos** (la predeterminada) — una línea recta entre dos puntos;
- **Escalones** — cada valor se mantiene hasta el siguiente;
- **Curva suave** — una línea suave que nunca sube por encima ni baja por debajo de los dos puntos vecinos, así que no dibuja ningún valor que nunca existiera.

Eliges la forma en la primera página del recorrido de bienvenida y más tarde en **Configuración → Preferencias**. Se guarda con tu cuenta y se aplica a todos los gráficos, en todos los navegadores desde los que inicies sesión; hasta que elijas una, sigue la predeterminada del administrador. En las páginas de detalle de activo y de FX, la fila **Forma de línea** de los ajustes del gráfico le da a ese gráfico su propia forma.

La forma solo cambia cómo se unen los puntos: el valor de un día en la información emergente es siempre el que el informe tiene para ese día. Cuando un gráfico muestra semanas o meses, los puntos no son escalones, así que **Escalones** dibuja segmentos allí.

---

## 🔗 Relacionado

- 💰 **[Tarjetas de KPI](../kpi-cards.md)** — Patrimonio neto, P&L período, Rentabilidades
- 💼 **[NAV / Patrimonio neto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital depositado y P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Efecto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Funcionamiento interno de los gráficos](../../../developer/frontend/components/charts/index.md)** — para desarrolladores: cómo se construyen estos gráficos

---

*[⬅️ Volver al resumen del panel](../index.md)*
