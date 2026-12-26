# 🧮 Calendario condiviso e copertura

Un'analisi che copre più posizioni — una matrice di correlazione, una scomposizione del contributo al rischio — viene calcolata su un
**unico calendario condiviso**. È nella costruzione di quel calendario che i dati mancanti diventano un costo visibile; i rapporti di copertura
poi indicano quanto di ciò che si sarebbe potuto osservare è stato effettivamente osservato.

---

## 🧮 Allineamento: quanto costano davvero i dati mancanti {: #alignment-what-missing-data-actually-costs }

1. **Date candidate.** Una data è candidata se almeno una posizione aveva una quotazione aggiornata in quella data; un
   [riporto memorizzato](freshness.md#stored-carries) non conta. Le date candidate sono l'unione dei calendari di quotazione
   delle posizioni nella finestra richiesta.
2. **Ogni posizione valorizzata.** Una data candidata entra nell'analisi solo se **ogni** posizione poteva essere valorizzata
   in quella data. Un prezzo o un tasso di cambio mantenuto da una data precedente conta, senza limite di età, quindi in pratica
   il test fallisce solo prima del primo prezzo utilizzabile di una posizione, oppure quando non è stato possibile risolvere
   la sua conversione nella valuta di destinazione.
3. **La data di riferimento.** La data di riferimento è l'ultima data precedente all'inizio richiesto in cui tutte le posizioni
   potevano essere valorizzate. Se non esiste, l'analisi inizia all'interno della finestra, nella prima data in cui ogni posizione
   può essere valorizzata, e vengono indicate le posizioni responsabili dell'avvio tardivo.

```mermaid
flowchart LR
    Q{"Almeno una posizione<br/>quotata quel giorno?"} -->|no| X["non è candidata"]
    Q -->|sì| V{"Ogni posizione<br/>valorizzata?"}
    V -->|sì| K["un'osservazione"]
    V -->|no, prima dell'inizio del calendario| S["avvio tardivo:<br/>finestra più corta"]
    V -->|no, dopo l'inizio| I["data incompleta:<br/>risultato parziale"]
```

Vale la pena enunciare chiaramente la conseguenza: **una posizione che parte tardi accorcia la finestra per tutte**. Una lacuna
all'interno di una serie storica non accorcia nulla, perché il prezzo o il tasso di cambio mancante viene mantenuto. Non viene
interpolato nulla: un valore mantenuto è l'ultimo conosciuto.

!!! example "Una posizione quotata a marzo"

    Analizzi un fondo quotato da gennaio insieme a un'azione quotata il 1° marzo. Ogni data precedente al 1° marzo fallisce
    il passaggio 2, quindi il calendario condiviso parte da lì per entrambi: due mesi della storia del fondo non vengono usati.

Una posizione non viene mai inclusa parzialmente: o la data va bene per tutte oppure non è un'osservazione. I due
modi di perdere una data sono riportati in modo diverso:

- **Un avvio tardivo** non rende il risultato `partial`. Le date perse a causa dell'avvio tardivo non vengono elencate come incomplete; il report
  indica le posizioni responsabili nelle sue voci `short_history`, e la perdita si vede nel conteggio delle osservazioni e nella
  copertura del calendario condiviso di seguito.
- **Una data persa dopo l'avvio del calendario** viene elencata come incompleta e rende il risultato `partial`.

Un valore mantenuto oltre la [soglia di obsolescenza](freshness.md#staleness-threshold) riguarda lo stato `carried_forward`, non la
lunghezza della finestra. Uno più recente non peggiora lo stato, ma ogni prezzo mantenuto, qualunque sia la sua età, incide
negativamente sulla misura di freschezza di seguito.

---

## 📏 Copertura {: #coverage }

Rapporti diversi vanno sotto il nome di *copertura*. Non condividono alcun denominatore e non misurano tutti lo stesso
tipo di cosa: due contano le osservazioni, il terzo conta le posizioni e non contiene alcuna osservazione.

| Domanda | Il rapporto | A cosa fa pensare un valore basso |
|---|---|---|
| **Quanto è costato il calendario condiviso?** | Delle date candidate, la quota su cui ogni posizione poteva essere valorizzata | Una posizione la cui storia inizia molto dopo l'inizio richiesto, oppure conversioni non risolvibili — raramente lacune, poiché al posto delle lacune viene mantenuto l'ultimo valore |
| **Quanta parte dei dati è davvero aggiornata?** | Su posizioni × osservazioni, la quota di punti il cui prezzo è stato quotato in quella data anziché mantenuto | Prezzi mantenuti di qualsiasi età |
| **Quanta parte del portafoglio è stato possibile classificare?** | Delle posizioni nell'ambito, la quota di posizioni con settore o area geografica noti, anziché classificate come `Other` | Metadati dell'asset mancanti: non entrano né prezzi né date. Un [shock ipotetico](../hypothetical-shock.md) riporta questo rapporto |

Il rapporto di freschezza usa un criterio più severo dello stato `carried_forward`: ogni prezzo mantenuto incide negativamente
sul rapporto di freschezza, per quanto recente, mentre lo stato conta solo quelli oltre la soglia di obsolescenza. Inoltre conta solo i prezzi:
una quotazione aggiornata convertita con un tasso di cambio mantenuto è comunque considerata aggiornata, perché le conversioni
mantenute sono un segnale a sé.

Quindi una freschezza inferiore al 100% non significa di per sé `carried_forward`, e una freschezza del 100% non lo esclude
di per sé — né, di conseguenza, esclude un risultato `partial`.

### 🗓️ Il denominatore dipende dal percorso {: #the-denominator-depends-on-the-path }

Per un'analisi costruita dalle quotazioni degli strumenti, il denominatore della densità è costituito dalle date di quotazione
candidate. Un valore più basso in quel caso indica date che il calendario condiviso ha effettivamente perso — un avvio tardivo
o una conversione non risolvibile — mai a un mercato chiuso:

- una data in cui non è stato quotato nulla, o in cui gli unici prezzi memorizzati erano riporti, non è candidata;
- in una data in cui solo alcune posizioni sono state quotate, le altre vengono mantenute e comunque valorizzate, quindi la chiusura si riflette invece nella misura di freschezza.

Per una serie di portafoglio, il denominatore è costituito dai **giorni di osservazione** del portafoglio. L'analisi legge il
[rendimento ponderato per il tempo](../../performance-metrics/portfolio-engine/twrr.md) del portafoglio solo nei giorni in cui almeno un
asset detenuto quel giorno aveva una propria quotazione, e concatena il rendimento di ogni altro giorno in quello successivo.
Ciò che muove il valore dopo l'ultimo di questi giorni, come una vendita o un tasso di cambio, conta nel giorno dell'ultimo movimento.

Il denominatore conta quei giorni nell'intero arco — o ogni giorno di calendario coperto, se nessun asset detenuto aveva una
quotazione propria. In un tratto con sola liquidità, o con soli asset non ancora quotati o senza quotazioni da più di una
settimana, contano i giorni
in cui era quotato un asset che hai detenuto nel periodo: il portafoglio era fermo a mercato aperto.

Su una serie di portafoglio quel valore è alto per costruzione. La storia del portafoglio ha un punto per ogni giorno di calendario,
mantenendo l'ultimo valore noto dove non è stato quotato nulla, quindi il valore non certifica nulla sui prezzi sottostanti.

Alla domanda *questi prezzi sono stati quotati o mantenuti?* risponde la misura di freschezza, non il valore che un
risultato porta sotto il nome di *copertura*.

!!! warning "Una copertura senza osservazioni è un rapporto di classificazione"

    Quando un risultato riporta `n_observations = 0` e `calendar_days = 0` accanto a una copertura diversa da zero, quella copertura
    non riguarda la densità dei dati: non è stato osservato nulla. Sta riportando quanta parte del portafoglio è stata classificata.

    Le due cose richiedono azioni diverse. Una copertura dell'80% letta come densità dice *manca un quinto dei prezzi*;
    letta come classificazione dice *manca un quinto delle etichette di settore o area geografica* — una lacuna nei metadati
    dell'asset, non nei dati di mercato.

Vedi [Annualizzazione osservata](../observed-annualization.md) per come l'arco e il conteggio delle osservazioni producano anche
il fattore di annualizzazione.
