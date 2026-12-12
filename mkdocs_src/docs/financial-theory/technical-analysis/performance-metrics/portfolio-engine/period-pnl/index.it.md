# 📊 P&L periodo (Profitti e perdite)

## 💡 Che cos'è il P&L periodo?

Il guadagno o la perdita monetaria assoluta generati dal tuo portafoglio nell'intervallo $[t_0, t_1]$, rettificati per i flussi di cassa esterni. La Dashboard lo mostra nella scheda **P&L Periodo**.

<div class="kpi-card-crop-container card-period-pnl">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Scheda P&L Periodo">
</div>

---

## 🧮 Formula

$$
\boxed{\mathrm{PnL}_{\text{period}} = \mathrm{NAV}(t_1)-\mathrm{NAV}(t_0)-\Delta \mathrm{CapitalBaseline}_{[t_0,t_1]}}
$$

Il delta della baseline proviene da `cumulative_external_cash_flow`, quindi include i flussi di cassa e il capitale in natura da rettifiche/trasferimenti valorizzato. Una rettifica in uscita non ha valore e non preleva nulla ([Capitale versato — Rettifiche in uscita](../deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).

---

## 🧮 Scomposizione {: #decomposition }

$$
\mathrm{PnL}_{\text{period}} = \Delta\mathrm{UGL} + \mathrm{Realized} + \mathrm{Income} - \mathrm{FeesTaxes} + \mathrm{Other}
$$

| Componente | Definizione |
|-----------|-----------|
| $\Delta\mathrm{UGL}$ | Variazione della plusvalenza/minusvalenza non realizzata nel periodo: valore di mercato − costo di carico aperto delle posizioni detenute a ciascun confine, con i titoli in transito esclusi ([la variazione non realizzata del periodo](../portfolio-aggregation.md#two-unrealized-figures)) — per gli asset valorizzati in un'altra valuta, incluso l'effetto del cambio sul loro costo storico |
| P&L realizzato | Somma di (proventi − costo storico delle unità cedute) per le vendite del periodo e le rettifiche in uscita non collegate a uno split, i cui proventi sono zero; i proventi sono convertiti alla data della transazione ([Portfolio Engine — §8](../period-contribution.md#8-realized-gain-loss)) |
| Reddito | DIVIDENDO + INTERESSE + REWARD nel periodo. Un REWARD è un reddito ricevuto in unità, senza cassa: è valorizzato a `cost_basis_override` × quantità; un REWARD senza valore è reddito sconosciuto, non zero |
| Commissioni e imposte | COMMISSIONE + IMPOSTA nel periodo |
| Altro | Ciò che chiude l'identità: il risultato di cambio sulla liquidità detenuta in un'altra valuta (effetto cambio sulla liquidità), il guadagno maturato dai titoli fuori dalla vista prima di attraversarne il confine (trasferimenti a valore di mercato), più un residuo |

```mermaid
flowchart LR
    P["P&L periodo"] --> U["ΔUGL"]
    P --> RZ["Realizzato"]
    P --> I["Reddito"]
    P --> F["− Commissioni e imposte"]
    P --> O["Altro"]
    O --> FX["Effetto cambio sulla liquidità,<br>per broker"]
    O --> T["Trasferimenti a valore di mercato,<br>per broker"]
    O --> RS["Residuo"]
```

Altro è calcolato come:

$$
\mathrm{Other} = \mathrm{PnL}_{\text{period}} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

Poiché il costo di carico mantiene i suoi tassi di cambio storici (vedi [Valore contabile](../book-value.md)), l'effetto dei tassi di cambio sugli asset esteri fa parte di $\Delta\mathrm{UGL}$, non della componente Altro.

La liquidità detenuta in un'altra valuta è diversa: NAV e valore contabile la valorizzano entrambi al tasso di ciascun giorno, quindi il suo effetto cambio si annulla nella plusvalenza/minusvalenza non realizzata. È la prima parte della componente Altro, l'[effetto cambio sulla liquidità](other-effects.md#fx-on-cash) di ciascun broker. La seconda parte è costituita dai [trasferimenti a valore di mercato](other-effects.md#transfers-at-market-value), anch'essi per broker:

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \sum_{b \in S} \mathrm{TMV}_b + \mathrm{Residual}
$$

Il residuo contiene ciò che né le quattro componenti, né il risultato di cambio sulla liquidità, né i trasferimenti a valore di mercato riescono a vedere:

- la variazione di cambio della liquidità mentre viaggia tra due broker: in transito, non appartiene al saldo di alcun broker;
- il costo di un cambio valuta, presso un broker o tra due: −1.000 USD che al tasso del giorno valgono €920, cambiati in +€900, danno −€20, che non è né una commissione né una vendita;
- il valore degli asset che viaggiano tra due broker in un giorno di confine;
- una vendita esclusa dal P&L realizzato perché non è stato possibile convertire i suoi proventi, oppure una vendita o una rettifica in uscita escluse perché il costo della relativa posizione è incompleto;
- il costo del dust: una vendita che lascia in una posizione $10^{-5}$ unità o meno porta ciò che resta fuori dal costo di carico aperto senza venderlo, quindi il suo costo non è né in $\Delta\mathrm{UGL}$ né nel P&L realizzato ([un esempio](../period-contribution.md#7-period-contribution)).

## 📝 Esempio

- NAV a $t_0$: €27.000
- Aumento della baseline di capitale nel periodo: €1.000
- NAV a $t_1$: €33.000

$$
\mathrm{PnL} = 33\,000 - 27\,000 - 1\,000 = +5\,000 \text{ EUR}
$$

---

## 🔗 Correlati

- 🧩 [Altri effetti del periodo](other-effects.md) — effetto cambio sulla liquidità e trasferimenti a valore di mercato, per broker
- 💱 [Variazione non realizzata per valuta](by-currency.md) — effetto dell'asset ed effetto del cambio
- 🎯 [Contributo per posizione](per-position.md) — le righe della vista Periodo
- 💼 [NAV](../nav.md) — punto di arrivo di ogni formula P&L
- 📖 [Valore contabile](../book-value.md) — costo di carico storico alla base della plusvalenza/minusvalenza non realizzata
- 💸 [Capitale versato](../deposited-capital/index.md) — P&L totale dall'inizio a oggi
- ⚙️ [Portfolio Engine](../index.md) — modello matematico completo
- 📈 [Panoramica delle metriche di performance](../../index.md) — tutte le metriche di performance in sintesi
