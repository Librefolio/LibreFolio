# ⚙️ Motor de cartera — Modelo matemático

## 💡 Resumen

Estas páginas definen formalmente el modelo matemático en que se basa el motor de cálculo de cartera de LibreFolio. Las páginas de métricas ([NAV](nav.md), [Valor contable](book-value.md), [P&L del periodo](period-pnl/index.md), [Rendimiento sobre coste](yield-on-cost.md), [PMC](../weighted-average-cost.md), [Capital aportado](deposited-capital/index.md)) toman de aquí sus reglas de cálculo.

```mermaid
flowchart LR
    TX["Transacciones,<br>cotizaciones, tipos FX"] --> RP["§9 Una reproducción diaria"]
    RP --> MK["§2 Precio de valoración"]
    RP --> WAC["§4 Fondo PMC"]
    MK --> PS["§3 Estado de la posición"]
    WAC --> PS
    RP --> CP["§6 Fondos de efectivo K, R, W"]
    PS --> AG["§5 NAV y valor contable"]
    CP --> AG
    PS --> PC["§7–8 Contribución del periodo,<br>realizado"]
    AG --> L2["§10 Métricas de rendimiento"]
```

La reproducción es la única pasada por el tiempo: cada estado que devuelve se lee con las mismas reglas día a día. Las métricas del §10 vienen después y nunca la realimentan.

| Sección | Página |
|---|---|
| §1 | [Notación y conjuntos](#1-notation-and-sets), más abajo |
| §2–§4 | [Valoración y estado de la posición](position-state.md) |
| §5 | [Agregación de la cartera](portfolio-aggregation.md) |
| §6 | [Modelo de efectivo de tres fondos](cash-pools.md) |
| §7–§8 | [Contribución del periodo y ganancia/pérdida realizada](period-contribution.md) |
| §9 | [Una reproducción diaria](daily-replay.md) |
| §10 | [Métricas de rendimiento (capa 2)](#10-performance-metrics-layer-2), más abajo |

---

## 📐 Notación y conjuntos {: #1-notation-and-sets }

*§1 del modelo.*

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

## 📐 Métricas de rendimiento (capa 2) {: #10-performance-metrics-layer-2 }

*§10 del modelo.*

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
