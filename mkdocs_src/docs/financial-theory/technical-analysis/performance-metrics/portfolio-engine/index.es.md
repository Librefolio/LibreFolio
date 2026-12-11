# ⚙️ Motor de cartera — Modelo matemático

## 💡 Resumen

Esta página define formalmente el modelo matemático que subyace al motor de cálculo de carteras de LibreFolio. Todas las demás páginas de métricas ([NAV](nav.md), [Valor contable](book-value.md), [P&L período](period-pnl/index.md), [Rendimiento sobre coste](yield-on-cost.md), [PMC](../weighted-average-cost.md), [Capital depositado](deposited-capital/index.md)) remiten a esta página para sus reglas precisas de cálculo.

---

## 📐 1. Notación y conjuntos {: #1-notation-and-sets }

<span id="1-notacion-y-conjuntos"></span>

| Símbolo | Significado |
|--------|---------|
| $V(u)$ | Todos los brókers visibles para el usuario $u$ |
| $S \subseteq V(u)$ | Ámbito de brókers seleccionados (filtrados) |
| $A$ | Conjunto de activos con posiciones |
| $C^*$ | Moneda objetivo |
| $[t_0, t_1]$ | Marco de evaluación solicitado |
| $q(a,b,t)$ | Cantidad del activo $a$ en el bróker $b$ en la fecha $t$ |
| $p(a,t)$ | Precio de valoración del activo $a$ en la fecha $t$ |
| $\mathrm{fx}(c_1, c_2, t)$ | Tipo de cambio de la moneda $c_1$ a $c_2$ en la fecha $t$ |

---

## 📐 10. Métricas de rendimiento (capa 2) {: #10-performance-metrics-layer-2 }

<span id="10-metricas-de-rendimiento-capa-2"></span>

Se calculan **después** de los estados diarios, como una pasada separada:

| Métrica | Fórmula | Referencia |
|--------|---------|-----------|
| P&L total | $\mathrm{NAV}(t) - \text{CapitalBaseline}(t)$ | [Capital depositado](deposited-capital/index.md) |
| P&L período | $\mathrm{NAV}(t_1) - \mathrm{NAV}(t_0) - \text{ECF}_{[t_0,t_1]}$ | [P&L período](period-pnl/index.md) |
| TWRR | $\prod_i (1 + r_i) - 1$ (cadena de subperiodos) | [TWRR](twrr.md) |
| MWRR | XIRR resolviendo $\sum \frac{CF_i}{(1+r)^{d_i/365}} = 0$ | [MWRR](mwrr.md) |
| ROI simple | $(\mathrm{NAV} - \text{NetInvested}) / \text{NetInvested}$ | [ROI](roi.md) |
| Rentabilidad anualizada neta | $(1+r_{\mathrm{net}})^{365/d}-1$, suprimida por debajo de 30 días | [Rentabilidad anualizada neta](net-annualized-return.md) |
| Rendimiento sobre coste | Ingresos brutos por transacciones de los últimos 365 días por unidad histórica elegible, divididos por el PMC unitario residual en $t_1$ | [Rendimiento sobre coste](yield-on-cost.md) |
| Efecto timing | $\text{MWRR}_{\text{cum}} - \text{TWRR}_{\text{cum}}$ | [Efecto timing](timing-effect.md) |

---

## 🔗 Relacionado

- 💼 [NAV](nav.md) — valoración instantánea
- 🧭 [Resolución de precios](price-resolution.md) — resolutor de valoración unificado
- 📈 [Rentabilidad anualizada neta](net-annualized-return.md) — definiciones de CAGR de posiciones, periodo y FIFO
- 💸 [Rendimiento sobre coste](yield-on-cost.md) — ingresos brutos registrados de los últimos 365 días en relación con el PMC unitario residual
- 📖 [Valor contable](book-value.md) — agregado del coste base
- 📊 [P&L período](period-pnl/index.md) — ganancia/pérdida por ventana con contribución
- 💸 [Capital depositado](deposited-capital/index.md) — detalles de los tres fondos y ejemplos resueltos
- 📈 [PMC](../weighted-average-cost.md) — método de coste iterativo
- 📈 [Resumen de métricas de rendimiento](../index.md) — todas las métricas de rendimiento de un vistazo
