# 💰 P&L — il denaro che hai guadagnato {: #pnl-mode }

**P&L** traccia il tuo **P&L totale** (NAV meno capitale versato): quanto denaro ha effettivamente guadagnato il portafoglio dall'inizio. Lo zoom non riavvia il conteggio da zero.

Un secondo interruttore, in alto a sinistra nel grafico, sceglie come disegnarlo (solo icone su un grafico stretto):

| Vista | Cosa disegna | La domanda a cui risponde |
|------|---------------|------------------------|
| **Linea** | P&L accumulato come un'unica linea | Come si è mosso il mio risultato nel tempo? |
| **Candele** | Una candela per periodo, da un giorno a un anno | Quanto ampia è stata l'oscillazione all'interno di ciascun periodo? |
| **Entrate** | Barre del denaro che si è effettivamente mosso | Da dove è arrivato il denaro e quanto mi è costato? |

## Linea — P&L accumulato {: #pnl-line }

- La linea è **verde sopra zero e rossa sotto**.
- Una **linea grigia tratteggiata** segna il P&L del primo giorno visibile: il divario rispetto a essa è quanto hai guadagnato o perso dal bordo sinistro.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Linea: la linea del P&L totale in verde, la linea grigia tratteggiata al P&L del primo giorno visibile e una linea tratteggiata per ciascun broker">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Linea: la linea del P&L totale in verde, la linea grigia tratteggiata al P&L del primo giorno visibile e una linea tratteggiata per ciascun broker">
  </div>
</div>

**Linee dei broker.** Con due o più broker nell'ambito, ogni broker riceve una linea tratteggiata e una riga nel tooltip con la sua quota del totale; le quote si sommano al totale ogni giorno. La linea di un broker è il P&L prodotto mentre il valore era presso quel broker: spostare denaro o titoli tra due tuoi broker non è né un guadagno né una perdita, quindi nessuna linea salta quando arriva un trasferimento.

- **In transito** — finché il trasferimento non arriva, il valore e le sue variazioni di prezzo o di cambio restano con il broker da cui è partito.
- **Quote di proprietà diverse** — quando i due broker hanno [quote di proprietà](../../brokers/sharing.md) diverse, la linea ricevente mantiene un gradino il giorno di arrivo: lo stesso gradino mostrato dal totale.
- **Nessun valore il giorno di arrivo** — se manca un tasso di cambio, oppure il titolo non ha ancora un prezzo e nessun costo è stato registrato al suo arrivo, il salto resta: non si ipotizza nulla. Un titolo senza alcun prezzo si sposta al costo che il broker ricevente registra per esso, il valore che LibreFolio gli attribuisce lì; se parte di ciò che quel broker ha pagato per l'asset era già sconosciuta, è la sua linea a farsi carico del divario.
- **Broker fuori dalla vista** — nella pagina di un broker, o con il filtro broker attivo, i titoli inviati a o ricevuti da un broker fuori dalla vista contano come capitale al loro valore di mercato in quel giorno — al loro costo se non hanno alcun prezzo — non come guadagno o perdita; il denaro conta come deposito o prelievo. Quando l'altro broker di un trasferimento viene eliminato, la metà rimasta non è più un trasferimento: i titoli diventano una rettifica, conteggiata come capitale al loro costo anziché al loro valore di mercato, e il denaro un deposito o un prelievo (vedi [Modifica o elimina un broker](../../brokers/index.md)). Solo i titoli inviati il cui costo medio richiede un tasso di cambio mancante restano un trasferimento, conteggiato al valore di mercato.

Con un solo broker, o nella pagina di un broker, viene disegnato solo il totale.

🔗 **Teoria**: [Trasferimenti interni nelle linee dei broker](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/broker-lines.md#internal-transfers-broker-lines)

## Candele — l'oscillazione all'interno del periodo {: #pnl-candles }

Ogni periodo della [larghezza scelta](#pnl-width) diventa una **candela** composta da valori di P&L, non da prezzi. La sua **chiusura** è esattamente il P&L totale che la **Linea** mostra per quel giorno.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Candele a 3D: le candele sintetiche di P&L, i pulsanti di larghezza da 3D a 6M nell'angolo in alto a destra del grafico, le etichette dei periodi sull'asse e la didascalia Sintetico sotto il grafico">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-candles" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Candele a 3D: le candele sintetiche di P&L, i pulsanti di larghezza da 3D a 6M nell'angolo in alto a destra del grafico, le etichette dei periodi sull'asse e la didascalia Sintetico sotto il grafico">
  </div>
</div>

!!! warning "Massimi e minimi sono ipotetici"

    Il massimo e il minimo di una candela sommano il massimo e il minimo giornalieri di ciascun asset, che non sono stati raggiunti nello stesso momento: quello stato del portafoglio potrebbe non essere mai esistito, come dice la didascalia sotto il grafico (*Sintetico — i massimi/minimi inter-asset sono ipotetici e non simultanei*). Leggili come l'ampiezza entro cui il portafoglio *avrebbe potuto* oscillare.

Attenditi anche:

- **Nessun volume** — il P&L di un portafoglio non ha volume scambiato.
- **Corpi sottili, ombre lunghe** — apertura e chiusura sono di solito vicine mentre l'intervallo sommato è ampio.
- **Interruzioni** — un giorno in cui un asset detenuto non ha potuto essere valorizzato non ha una candela, anziché una candela ipotizzata.

Il tooltip mostra il periodo, **Apertura**, **Chiusura**, **Massimo** e **Minimo**, più una riga per broker quando ce ne sono due o più nell'ambito.

## Entrate — il denaro che si è effettivamente mosso {: #pnl-income }

**Entrate** lascia da parte le valutazioni e traccia i tuoi flussi di cassa reali. Ogni barra è la **somma** dei flussi del suo periodo, in un massimo di tre colonne:

| Colonna | Barre | Cosa rappresenta |
|--------|------|--------------------|
| Entrate e costi | **Dividendo** · **Interessi** sopra zero, **Commissioni e imposte** sotto | Quanto ti ha pagato il portafoglio e quanto ti è costata l'attività |
| Depositi | **Deposito** | Denaro nuovo che hai versato (i prelievi non sono disegnati) |
| Acquisti | **Valore di acquisto**, in due zone: **Nuovo capitale** in basso, **Reinvestito** in alto | Quanto hai speso per gli acquisti, suddiviso per provenienza del denaro |

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Entrate a 1M: gruppi mensili di barre per Interessi, Commissioni e imposte sotto zero, Deposito e Valore di acquisto">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-income" alt="Il grafico Crescita del portafoglio in modalità P&L, vista Entrate a 1M: gruppi mensili di barre per Interessi, Commissioni e imposte sotto zero, Deposito e Valore di acquisto">
  </div>
</div>

Come leggerlo:

- **Nuovo capitale o reinvestito.** Un acquisto utilizza prima i rendimenti già detenuti come liquidità presso quel broker (**Reinvestito**, verde come in **Abs**); il resto è **Nuovo capitale** (blu). Il denaro spostato da o verso un broker fuori dalla vista modifica quella liquidità come farebbe un deposito o un prelievo, come in **Abs** sopra. Le vendite non sono mai disegnate.
- **I segni sono mantenuti.** Una correzione negativa su un dividendo passato riduce la barra del dividendo; commissioni e imposte restano sotto zero.
- **Coincide con i KPI.** Per le stesse date e gli stessi broker, **Dividendo**, **Interessi** e **Premio** si sommano esattamente nella riga **Entrate** della [scheda P&L periodo](../kpi-cards.md#card-1-period-pl).
- **Una sola voce di legenda.** Entrambe le zone di acquisto si chiamano **Valore di acquisto**: un clic nasconde entrambe, e anche l'area **Abs** con lo stesso nome.
- **Tassi di cambio mancanti.** Un importo che non può essere convertito alla sua data viene escluso, non conteggiato come zero; il [banner di qualità dei dati](../index.md#data-quality-banner) lo segnala.

!!! warning "Le barre degli acquisti non sono il KPI Valore di acquisto"

    Le barre sono un **flusso**: quanto hai speso per gli acquisti in ciascun periodo. La riga **Valore di acquisto** della [scheda Patrimonio netto](../kpi-cards.md#card-3-net-worth) è un **livello**: quanto ti costano alla data finale le posizioni che detieni ancora. Le vendite e gli acquisti precedenti contano nel KPI ma non hanno una barra.

## Larghezza delle candele — da 1D a 1Y {: #pnl-width }

In **Candele** e **Entrate**, i pulsanti nell'angolo in alto a destra del grafico, da **1D** a **1Y**, impostano quanto tempo copre una candela, o un gruppo di barre. Il grafico mostra comunque l'intero intervallo e lo zoom non cambia mai la larghezza.

- **Periodi di calendario.** **1W** va dal lunedì alla domenica, **1M** è un mese di calendario, **3M** un trimestre, **6M** un semestre, **1Y** un anno; **3D** e **2W** sono blocchi fissi di giorni.
- **Etichette dell'asse.** Ogni etichetta indica l'inizio del suo periodo, anche uno che l'intervallo copre solo in parte; mesi e anni compaiono solo dove cambiano, e le etichette affollate si inclinano o si diradano.
- Vengono offerte **solo le larghezze compatibili con il grafico e con l'intervallo**; **Entrate** parte da **1W**.
- **Da dove parte.** **Candele** usa la larghezza più granulare disponibile; **Entrate** si apre su **1M**, o sulla larghezza più vicina disponibile, ogni volta che vi accedi. Ricaricare la pagina reimposta la larghezza.
- **I periodi parziali sono sbiaditi.** Un periodo in cui l'intervallo inizia a metà, o un ultimo periodo tagliato da un intervallo che termina nel passato, viene disegnato sbiadito, e il suo tooltip dice *Parziale: N di M giorni*. Altrimenti, il periodo in corso viene disegnato per intero, con *In corso: N di M giorni*.

---

## 🔗 Correlati

- 💰 **[Schede KPI](../kpi-cards.md)** — Patrimonio netto, P&L periodo, Rendimenti
- 💼 **[NAV / Patrimonio netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capitale versato e P&L totale](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[effetto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Dettagli interni dei grafici](../../../developer/frontend/components/charts/index.md)** — per gli sviluppatori: come sono costruiti questi grafici

---

*[⬅️ Torna alla panoramica della dashboard](../index.md)*
