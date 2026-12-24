# 📐 Un Replay Giornaliero {: #9-one-daily-replay }

*§9 del modello del [Motore del Portafoglio](index.md).*

| Intervallo | Intervallo di date | Ruolo |
|-------|-----------|------|
| Replay | $[\min(t_{\mathrm{first}},\ t_0),\ t_1]$ | Ogni giorno, con le stesse regole: liquidità, quantità, PMC, pool, prezzi, FX, stati delle posizioni e del portafoglio |
| Frame | $[t_0,\ t_1]$ | I giorni i cui stati vengono restituiti |

Esiste un solo replay, dal primo movimento $t_{\mathrm{first}}$ (o $t_0$, se precedente) a $t_1$. Gli stati vengono restituiti da $t_0$, quindi lo stato di un giorno non dipende dal frame in cui viene letto.

Un movimento datato prima di $t_0$ segue le stesse regole di qualsiasi altro. Viene convertito al tasso della propria data e muove i pool PMC e i pool di liquidità K/R/W; in ogni giorno in cui il tasso di una valuta estera detenuta cambia, la liquidità viene rivalutata e il risultato di cambio entra nei pool ([§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w)).

```mermaid
flowchart LR
    D["Giorno successivo"] --> Q{"Qualcosa di nuovo?"}
    Q -->|"no"| C["Riporta lo stato precedente"]
    Q -->|"movimento, tasso, quotazione, split,<br>confine di transito, prezzo o tasso che diventa obsoleto"| N["Calcola un nuovo stato"]
```

Un giorno in cui nessun termine del modello cambia porta lo stato del giorno precedente. Il primo giorno del replay e l'inizio del frame vengono sempre calcolati.

**Quando un prezzo diventa obsoleto.** Un prezzo mantenuto è obsoleto quando la sua ultima osservazione $o$ (una quotazione o un'operazione di acquisto/vendita) ha più di $\theta = 7$ giorni. Il flag è calcolato per ogni giorno, ma il motore avvia un nuovo stato il primo giorno obsoleto, $o+\theta+1$, solo quando il prezzo è ancora mantenuto allora:

$$
\text{passaggio a obsoleto il giorno } o+\theta+1 \iff \text{nessuna osservazione dell'asset cade in } (o,\ o+\theta+1]
$$

Un'osservazione più recente all'interno di quel tratto è un cambiamento a sé e rinnova l'età del prezzo: con una quotazione di venerdì seguita da una di lunedì, venerdì + 8 giorni non è un passaggio a obsoleto, perché il prezzo in uso allora è quello di lunedì e non è obsoleto.

**Quando un tasso diventa obsoleto.** Un tasso letto per valorizzare i titoli detenuti (la valuta dell'asset e delle sue quotazioni rispetto a $C^*$) diventa obsoleto allo stesso modo: quando la riga memorizzata da cui proviene, datata $r$, ha più di $\theta$ giorni, il giorno $r+\theta+1$ avvia un nuovo stato, a meno che una riga più recente non la sostituisca prima.

Lo stato porta quindi la coppia `CCY/C*` con la data $r$ della sua riga, e il report la elenca in `data_quality.stale_fx_pairs` come `{pair, last_rate_date, stale_days}` per il giorno di valorizzazione. Il tasso è comunque l'ultimo noto: l'obsolescenza è un flag, non un valore diverso.

## 🪜 Stati Giornalieri come Passi {: #daily-states-as-steps }

Tra due giorni che cambiano lo stato, ogni valore del report è identico. Il report di portafoglio restituisce quindi **un punto per ogni tratto senza novità**, non uno per ogni giorno di calendario: ogni punto vale dalla sua `date` alla sua `through`, entrambe incluse.

La risposta contiene `range {start, end}`, la finestra dopo il ritaglio ai giorni che hanno uno stato.

```json
{
  "range": {"start": "2026-10-23", "end": "2026-10-26"},
  "history": [
    {"date": "2026-10-23", "through": "2026-10-25", "nav_value": {"code": "EUR", "amount": "10450.00"}, "twrr": "0", "roi": "0.045000"},
    {"date": "2026-10-26", "through": "2026-10-26", "nav_value": {"code": "EUR", "amount": "10462.50"}, "twrr": "0.001196", "roi": "0.046250"}
  ],
  "mwrr_line": [
    {"date": "2026-10-23", "annualized": "0", "cumulative": "0"},
    {"date": "2026-10-25", "annualized": "0", "cumulative": "0"},
    {"date": "2026-10-26", "annualized": "0.156557", "cumulative": "0.001196"}
  ]
}
```

Un fondo detenuto venerdì 23, sabato 24, domenica 25 e lunedì 26 ottobre, quotato venerdì e lunedì (le cifre sono illustrative e gli altri campi di un punto sono omessi). Il NAV di sabato è il NAV del passo che lo contiene: $\mathrm{NAV}(t)$ viene letto dal punto con `date` $\le t \le$ `through`, con una ricerca per data e nessun calcolo.

- **Quali serie.** `history`, `allocation_history.*`, `broker_pnl_history[].points` e `pnl_candles.points`. Le serie di eventi (reddito, costo, deposito, finanziamento dell'acquisizione) sono invariate: un punto per evento.
- **Passi massimali.** Due passi adiacenti non portano mai valori identici; i passi di un broker sono massimali per il suo P&L, non per quello del portafoglio.
- **Lacune.** Un giorno che nessun passo copre non ha valore: un broker che inizia a metà finestra, o un giorno senza una candela P&L (un asset detenuto non ha potuto essere valorizzato).
- **TWRR e ROI** restano all'interno dei passi. In un giorno tranquillo il fattore TWRR è esattamente 1 e il ROI non cambia. Il primo punto del TWRR è 0, essendo relativo al periodo, a meno che il periodo si apra su un [giorno che parte da zero](twrr.md#zero-start-day): allora è il rendimento di quel giorno. E il capitale del ROI è quello della scheda ([Il ROI di un periodo](roi.md#dashboard-period-roi)).
- **Nessun TWRR su un passo con NAV sotto 0, o dopo una perdita totale.** Un tale passo porta `null`, secondo la stessa regola della scheda ([Quando non viene mostrato il TWRR](twrr.md#when-no-twrr)). La catena continua a comporre attraverso di esso, così il TWRR ritorna una volta che il NAV è di nuovo sopra zero. Un portafoglio che hai svuotato conserva, a NAV 0, [il TWRR che aveva raggiunto](twrr.md#emptied).
- **MWRR** si muove ogni giorno, perché il tempo passa, e con più flussi non ha una forma chiusa. Non risiede nei passi ma in `mwrr_line`, una serie di **valori effettivi**, ciascuno uguale al [MWRR](mwrr.md) del periodo che termina quel giorno, secondo la stessa regola della scheda (nessun tasso quando il valore del portafoglio o il capitale netto investito non è positivo).
- **Punti di `mwrr_line`.** Uno alla `date` e uno alla `through` di ogni passo, il primo fissato a 0. All'interno di un passo più lungo di 62 giorni aggiunge l'ultimo giorno di ogni mese di calendario strettamente interno a esso, al massimo 24 per passo, distribuiti uniformemente.
- **Qualità dei dati** segue la stessa idea: `incomplete_nav_ranges`, `incomplete_book_value_ranges`, `incomplete_allocation_ranges` e `incomplete_valuation_ranges` sono liste di `{start, end}` con i giorni consecutivi uniti. `missing_fx_pairs[].dates` contiene solo le date dei movimenti, e `missing_fx_pairs[].ranges` i giorni di valorizzazione, uniti.
