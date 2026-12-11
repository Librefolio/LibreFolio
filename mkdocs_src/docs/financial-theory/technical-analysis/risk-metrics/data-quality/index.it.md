# 🧪 Qualità dei dati

Un valore di rischio non è più affidabile delle osservazioni che lo sostengono. Perciò ogni risultato di rischio è accompagnato da un report sui dati di origine, da uno stato derivato da esso e — quando qualcosa mancava — dall'elenco di ciò che mancava.

| Pagina | La domanda a cui risponde |
|---|---|
| ⏳ **[Prezzi aggiornati e mantenuti](freshness.md)** | Quando un prezzo mantenuto da una data precedente incide su un valore? |
| 🧮 **[Calendario condiviso e copertura](alignment.md)** | Quanto costa agli altri una posizione che inizia in ritardo, e cosa misurano i rapporti di copertura? |
| 🚫 **[Esclusioni](exclusions.md)** | Quando un asset esce da un'analisi, quali risultati se ne accorgono e quale peso lascia dietro di sé? |
| 💡 **[Stato del risultato](result-status.md)** | Cosa dicono `ok`, `partial`, `unavailable` e `failed` di un singolo risultato? |

---

## 🚦 Stato dei dati di origine {: #source-data-status }

I dati di origine sono classificati su tre livelli:

| Stato | Cosa significa |
|---|---|
| `ok` | Nulla manca e nulla è mantenuto per un periodo superiore alla [soglia di obsolescenza](freshness.md#staleness-threshold). La serie è ciò che dichiara di essere. |
| `carried_forward` | Nulla manca del tutto, ma alcuni prezzi o tassi di cambio sono stati mantenuti da una data precedente per un periodo superiore alla soglia di obsolescenza — quotazioni obsolete, punti di prezzo mantenuti, punti FX mantenuti. |
| `partial` | Qualcosa manca del tutto: prezzi, coppie FX, date all'interno della finestra analizzata in cui non è stato possibile valutare ogni posizione, coppie di valute non risolte o asset che non hanno potuto partecipare affatto. |

**È derivato, non dichiarato.** Lo stato viene ricalcolato da ciò che il report contiene, quindi un produttore non può dichiarare `ok` mentre segnala prezzi mancanti. `partial` ha precedenza su `carried_forward`:

```mermaid
flowchart LR
    A{"Anything missing<br/>outright?"} -->|yes| P["partial"]
    A -->|no| B{"Anything held over<br/>past 7 days?"}
    B -->|yes| C["carried_forward"]
    B -->|no| O["ok"]
```

**È categorico, non numerico.** Lo stato dice *che tipo* di imperfezione è presente, mai *quanto* sia tollerabile. Nessun livello di completezza induce il sistema a dichiarare inaffidabile un valore: quel giudizio è lasciato al lettore, di proposito.

---

## 📋 Cosa registra il report {: #what-the-report-records }

Il report è un inventario, non un punteggio:

| Segnale | Cosa rileva |
|---|---|
| Asset con prezzi mancanti | Posizioni per cui non è stato possibile ottenere un prezzo utilizzabile |
| Coppie FX mancanti / irrisolte | Conversioni di valuta che non è stato possibile risolvere |
| Prezzi obsoleti | Posizioni il cui prezzo più recente è più vecchio della [soglia di obsolescenza](freshness.md#staleness-threshold) |
| Punti di prezzo mantenuti | Quanti punti di prezzo sono stati mantenuti oltre la soglia di obsolescenza e per quali asset |
| Punti FX mantenuti | Quanti punti di conversione sono stati mantenuti oltre la soglia di obsolescenza e per quali coppie |
| Date incomplete | Date in cui non è stato possibile completare la valutazione, il NAV, il valore contabile o l'allocazione per ogni posizione |
| Asset inutilizzabili | Asset esclusi prima di tentare qualsiasi metrica, ciascuno con una motivazione |
| Avvisi | Note in forma libera aggiunte dalla fase di produzione |

Ogni voce nomina l'oggetto a cui si riferisce — l'asset, la coppia di valute, la data. Così un lettore può chiedere *quale* ha degradato il valore, non solo *se* qualcosa lo ha fatto.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Uno stato descrive gli input, non il modello"

    `ok` dice che la serie era completa. Non dice che la metrica sia appropriata, che la finestra sia abbastanza lunga o che il passato assomigli al futuro: ogni avvertenza nelle pagine delle metriche vale ancora.

!!! warning "I dati mantenuti lusingano un valore di rischio"

    Un prezzo mantenuto produce un rendimento di periodo esattamente pari a zero nella valuta dello strumento; dopo la conversione nella valuta di destinazione, solo il tasso di cambio lo muove. Ogni prezzo mantenuto fa questo, per quanto recente, e quei rendimenti entrano nel campione come qualsiasi altro.

    Entro la [soglia di obsolescenza](freshness.md#staleness-threshold) è normale: lo strumento non ha avuto una nuova quotazione e la quotazione successiva recupera.

    Un prezzo mantenuto per un periodo più lungo fa le veci di giorni in cui lo strumento potrebbe benissimo essersi mosso, quindi una serie ricca di tali punti riporta **meno** movimento di quanto lo strumento abbia avuto. Lo stato `carried_forward` è l'avvertimento che un valore dall'aria calma può essere calmo per la ragione sbagliata.

!!! warning "Una posizione valutata dalle sue operazioni resta ferma"

    Sul TWRR di un portafoglio, una posizione per cui nessun mercato fa prezzo è valutata [al prezzo del suo ultimo acquisto o della sua ultima vendita](../../performance-metrics/portfolio-engine/price-resolution.md) — oppure, se ricevuta solo tramite trasferimento, al costo di quel trasferimento.

    Nella sua valuta resta ferma da un'operazione all'altra; quando mancano sia il prezzo di mercato sia l'operazione, è valutata al suo costo, che resta fermo anche nella valuta di destinazione.

    Per un prestito detenuto al suo valore nominale — un tipico investimento di crowdfunding — questa è la verità. Per una posizione il cui valore si muove davvero, appiattisce ogni valore letto sul TWRR, come fa un prezzo mantenuto.

    Nessuno stato lo segnala: il report del portafoglio non considera una valutazione da operazioni o al costo nel determinare il proprio stato e, per una posizione senza fonte di prezzo, tratta quella valutazione come lo stato intenzionale e permanente.

!!! warning "Nessuna soglia di qualità scarta un valore"

    A parte i [conteggi minimi delle osservazioni](result-status.md#the-minimum-number-of-observations), nulla nel sistema dichiara una copertura o una quota di dati mantenuti oltre la quale un valore debba essere scartato. Tale assenza è deliberata — il numero onesto è quello che arriva con la propria provenienza — ma il giudizio finale è tuo.

---

## 🔗 Correlati {: #related }

- 📅 **[Annualizzazione osservata](../observed-annualization.md)** — il fattore di annualizzazione conteggiato dalle stesse osservazioni, e perché una serie rada non è necessariamente guasta
- 🔗 **[Correlazione](../correlation.md)** — riporta il conteggio delle osservazioni dietro ogni singola cella
- 📊 **[Volatilità](../volatility.md)** — il valore più direttamente appiattito dai prezzi mantenuti
