# ⚙️ Motore del Portafoglio — Modello Matematico

## 💡 Panoramica

Questa pagina definisce formalmente il modello matematico alla base del motore di calcolo del portafoglio di LibreFolio. Tutte le altre pagine delle metriche ([NAV](nav.md), [Valore contabile](book-value.md), [P&L periodo](period-pnl/index.md), [Rendimento sul costo](yield-on-cost.md), [PMC](../weighted-average-cost.md), [Capitale versato](deposited-capital/index.md)) fanno riferimento a questa pagina per le loro regole di calcolo precise.

---

## 📐 1. Notazione e Insiemi {: #1-notation-and-sets }

<span id="1-notazione-e-insiemi"></span>

| Simbolo | Significato |
|--------|---------|
| $V(u)$ | Tutti i broker visibili all'utente $u$ |
| $S \subseteq V(u)$ | Ambito dei broker selezionati (filtrati) |
| $A$ | Insieme degli asset con posizioni |
| $C^*$ | Valuta obiettivo |
| $[t_0, t_1]$ | Intervallo di valutazione richiesto |
| $q(a,b,t)$ | Quantità dell'asset $a$ presso il broker $b$ alla data $t$ |
| $p(a,t)$ | Prezzo di valorizzazione dell'asset $a$ alla data $t$ |
| $\mathrm{fx}(c_1, c_2, t)$ | Tasso di cambio dalla valuta $c_1$ alla $c_2$ alla data $t$ |

---

## 📐 10. Metriche di Performance (Livello 2) {: #10-performance-metrics-layer-2 }

<span id="10-metriche-di-performance-livello-2"></span>

Calcolate **dopo** gli stati giornalieri, come passaggio separato:

| Metrica | Formula | Riferimento |
|--------|---------|-----------|
| P&L totale | $\mathrm{NAV}(t) - \text{CapitalBaseline}(t)$ | [Capitale versato](deposited-capital/index.md) |
| P&L periodo | $\mathrm{NAV}(t_1) - \mathrm{NAV}(t_0) - \text{ECF}_{[t_0,t_1]}$ | [P&L periodo](period-pnl/index.md) |
| TWRR | $\prod_i (1 + r_i) - 1$ (catena di sotto-periodi) | [TWRR](twrr.md) |
| MWRR | XIRR che risolve $\sum \frac{CF_i}{(1+r)^{d_i/365}} = 0$ | [MWRR](mwrr.md) |
| ROI semplice | $(\mathrm{NAV} - \text{NetInvested}) / \text{NetInvested}$ | [ROI](roi.md) |
| Rendimento annualizzato netto | $(1+r_{\mathrm{net}})^{365/d}-1$, non mostrato al di sotto dei 30 giorni | [Rendimento annualizzato netto](net-annualized-return.md) |
| Rendimento sul costo | Reddito lordo da transazioni degli ultimi 365 giorni per unità storica ammissibile, diviso per il PMC unitario residuo a $t_1$ | [Rendimento sul costo](yield-on-cost.md) |
| Effetto timing | $\text{MWRR}_{\text{cum}} - \text{TWRR}_{\text{cum}}$ | [Effetto timing](timing-effect.md) |

---

## 🔗 Correlati

- 💼 [NAV](nav.md) — valorizzazione dello snapshot
- 🧭 [Risoluzione dei prezzi](price-resolution.md) — resolver di valorizzazione unificato
- 📈 [Rendimento annualizzato netto](net-annualized-return.md) — definizioni di CAGR per posizioni, periodo e FIFO
- 💸 [Rendimento sul costo](yield-on-cost.md) — reddito lordo registrato degli ultimi 365 giorni rispetto al PMC unitario residuo
- 📖 [Valore contabile](book-value.md) — aggregato del costo di carico
- 📊 [P&L periodo](period-pnl/index.md) — guadagno/perdita su finestra con contributo
- 💸 [Capitale versato](deposited-capital/index.md) — dettagli sui 3 pool ed esempi svolti
- 📈 [PMC](../weighted-average-cost.md) — metodo del costo iterativo
- 📈 [Panoramica delle metriche di performance](../index.md) — tutte le metriche di performance a colpo d'occhio
