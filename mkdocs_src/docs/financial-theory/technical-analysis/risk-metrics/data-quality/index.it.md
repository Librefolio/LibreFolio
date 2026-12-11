# 🧪 Qualità dei dati

Una misura di rischio è affidabile solo quanto le osservazioni che la sostengono, perciò la quantità e la freschezza dei dati sottostanti fanno parte della lettura del risultato. LibreFolio non tiene nascosto questo livello: ogni risultato di rischio viaggia con un report sui dati di origine, uno stato da esso derivato e — quando mancava qualcosa — l'elenco di ciò che mancava.

---

## 🚦 Stato dei dati di origine {: #source-data-status }

I dati di origine sono classificati su tre livelli:

| Stato | Cosa significa |
|---|---|
| `ok` | Nulla mancante e nulla mantenuto per un periodo superiore alla [soglia di obsolescenza](freshness.md#staleness-threshold). La serie è ciò che dichiara di essere. |
| `carried_forward` | Nulla manca del tutto, ma alcuni prezzi o tassi di cambio sono stati mantenuti da una data precedente per un periodo superiore alla soglia di obsolescenza — quotazioni obsolete, punti di prezzo mantenuti, punti FX mantenuti. |
| `partial` | Qualcosa manca del tutto: prezzi, coppie FX, date all'interno della finestra analizzata in cui non tutte le posizioni potevano essere valorizzate, coppie di valute non risolte o asset che non potevano partecipare affatto. |

Due proprietà di questa scala contano più delle etichette.

**È derivato, non dichiarato.** Lo stato è una proprietà calcolata dal contenuto stesso del report: un produttore non può dichiarare `ok` mentre segnala prezzi mancanti, perché lo stato viene ricalcolato da ciò che il report contiene. Qualsiasi cosa manchi del tutto produce `partial`; se nulla manca ma qualcosa è stato mantenuto oltre la soglia di obsolescenza, `carried_forward`; altrimenti `ok`. `partial` ha la precedenza su `carried_forward`.

**È categorico, non numerico.** Lo stato risponde a *che tipo di imperfezione è presente*, mai a *quanta sia tollerabile*. Non esiste un livello di completezza al di sotto del quale il sistema dichiari un valore inaffidabile: quel giudizio è lasciato a chi legge, deliberatamente ed esplicitamente.

---

## 📋 Cosa registra il report {: #what-the-report-records }

Il report è un inventario, non un punteggio:

| Segnale | Cosa cattura |
|---|---|
| Asset con prezzo mancante | Posizioni per cui non è stato possibile ottenere un prezzo utilizzabile |
| Coppie FX mancanti / non risolte | Conversioni di valuta che non è stato possibile risolvere |
| Prezzi obsoleti | Posizioni il cui prezzo più recente è più vecchio della [soglia di obsolescenza](freshness.md#staleness-threshold) |
| Punti di prezzo mantenuti | Quanti punti di prezzo sono stati mantenuti oltre la soglia di obsolescenza, e per quali asset |
| Punti FX mantenuti | Quanti punti di conversione sono stati mantenuti oltre la soglia di obsolescenza, e per quali coppie |
| Date incomplete | Date in cui la valorizzazione, il NAV, il valore contabile o l'allocazione non hanno potuto essere completati per ogni posizione |
| Asset inutilizzabili | Asset esclusi prima che qualsiasi metrica fosse tentata, ciascuno con una motivazione |
| Avvisi | Note libere allegate dalla fase di produzione |

Ogni voce nomina l'oggetto a cui si riferisce — l'asset, la coppia di valute, la data. Chi legge può chiedere *quale* asset, coppia di valute o data ha degradato il valore, non solo *se* qualcosa lo ha fatto.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Uno stato descrive gli input, non il modello"

    `ok` dice che la serie era completa, non che la metrica sia appropriata, che la finestra sia abbastanza lunga o che il passato somigli al futuro. Ogni avvertenza presente nelle pagine delle metriche vale ancora per un valore costruito su dati impeccabili.

!!! warning "I dati mantenuti abbelliscono una misura di rischio"

    Un prezzo mantenuto da una data precedente produce un rendimento di periodo esattamente pari a zero nella valuta propria dello strumento; dopo la conversione nella valuta di destinazione, solo il tasso di cambio lo muove. Ogni prezzo mantenuto fa questo, per quanto giovane, e quei rendimenti entrano nel campione come qualsiasi altra osservazione. Entro la [soglia di obsolescenza](freshness.md#staleness-threshold) è ordinario: durante un fine settimana, un festivo o un giorno in cui solo un altro mercato ha scambiato, lo strumento non ha avuto una nuova quotazione, e la sua quotazione successiva si riallinea. Un prezzo mantenuto per più tempo sostituisce giorni in cui lo strumento potrebbe benissimo essersi mosso, quindi una serie ricca di tali punti riporta **meno** movimento di quello che lo strumento ha effettivamente avuto. Sono i punti che lo stato `carried_forward` conta, e lo stato è l'avviso che un valore dall'aria calma può essere calmo per la ragione sbagliata.

!!! warning "Una posizione valorizzata dalle sue operazioni resta ferma"

    Sul TWRR di un portafoglio, una posizione che nessun mercato prezza è valorizzata [al prezzo del suo ultimo acquisto o vendita](../../performance-metrics/portfolio-engine/price-resolution.md) — o, ricevuta solo tramite trasferimento, al costo di quel trasferimento —, quindi nella sua valuta propria resta ferma da un'operazione alla successiva; senza né l'uno né l'altro, è valorizzata al suo costo, che resta fermo anche nella valuta di destinazione. Per un prestito tenuto al suo valore nominale — un tipico investimento di crowdfunding — questa è la verità. Per una posizione il cui valore si muove davvero, appiattisce ogni cifra letta sul TWRR, proprio come fa un prezzo mantenuto. Nessuno stato la segnala: il report del portafoglio non conta ai fini del proprio stato una valorizzazione da operazioni o al costo, e per una posizione senza fonte di prezzo tratta quella valorizzazione come lo stato inteso e permanente.

!!! warning "Nessuna soglia di qualità scarta un valore"

    A parte i conteggi minimi di osservazioni descritti sopra, al di sotto dei quali un'analisi non viene calcolata affatto o ogni cella di correlazione torna `insufficient`, nulla nel sistema dichiara una copertura o una quota di dati mantenuti oltre la quale un valore debba essere scartato. Quell'assenza è deliberata — il numero onesto è quello che arriva con la propria provenienza — ma significa che il giudizio finale è tuo, e non può essere delegato all'etichetta dello stato.

---

## 🔗 Correlati {: #related }

- 📅 **[Annualizzazione osservata](../observed-annualization.md)** — il fattore di annualizzazione contato dalle stesse osservazioni, e perché una serie sparsa non è necessariamente una serie rotta
- 🔗 **[Correlazione](../correlation.md)** — riporta il conteggio delle osservazioni dietro ogni singola cella
- 📊 **[Volatilità](../volatility.md)** — la cifra più direttamente appiattita dai prezzi mantenuti
