# 📊 Dashboard

La Dashboard è il **centro di comando del tuo portafoglio** — una singola schermata che ti dice quanto vale il tuo portafoglio, come sta andando e dove sono allocati i tuoi soldi.

<div class="lf-screenshot-carousel" data-carousel="carousel-dashboard-main" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="main" data-title="📈 Vista principale (assoluta)" alt="Dashboard — Modalità assoluta">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="main-pct" data-title="📈 Vista principale (percentuale)" alt="Dashboard — Modalità percentuale">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="allocation-type-now" data-title="📊 Allocazione" alt="Dashboard — Allocazione">
</div>

## 🗂️ Layout a schede

L'interfaccia della Dashboard è organizzata in cinque schede principali, che ti permettono di passare da un livello di dettaglio all'altro:

1. **Panoramica** (predefinita): metriche chiave, saldi di cassa e grafici visivi del tuo portafoglio.
2. **[Posizioni e analisi](positions.md)**: posizioni aperte, pesi e analisi dettagliata dei lotti fiscali (FIFO).
3. **[Allocazione](allocation.md)**: dove sei esposto, guardando solo una parte del tuo portafoglio: filtri per classe, asset e bucket, un grafico o una mappa, una tabella e una matrice classe-per-dimensione.
4. **[Rischio](#risk-tab)**: il pannello **Rischio di portafoglio**, che risponde a quattro domande sul rischio del tuo portafoglio.
5. **Transazioni**: le operazioni nell'intervallo di date selezionato e nell'ambito broker scelto, come elenco paginato che funziona come la scheda Transazioni di un broker: **Report caricati**, **Vedi nelle transazioni**, le colonne, **Importa** e **Aggiungi transazione** sopra l'elenco, le azioni di riga e la barra di selezione, e la matita nel visualizzatore di una transazione (fai doppio clic su una riga; su un telefono, tieni premuto e scegli **Visualizza**). Con un solo broker nel filtro, **Importa** e **Aggiungi transazione** partono da quello; con più broker, scegli il broker nel modulo. **Report caricati** mostra una sezione per ogni broker del filtro. Un trasferimento abbinato a un broker che puoi solo visualizzare non ha casella di controllo. Vedi [Transazioni](../transactions/index.md) per la guida completa.

---

## 📈 Scheda Panoramica

La scheda Panoramica è la pagina iniziale predefinita. È strutturata nelle seguenti sezioni:

| Sezione | Descrizione |
|---------|-------------|
| **[Schede KPI](kpi-cards.md)** | Riepilogo del patrimonio netto, del P&L periodo e delle metriche di rendimento. |
| **Saldi di cassa** | Saldi liquidi raggruppati per valuta nell'ambito broker attivo. |
| **[Grafico di crescita](charts.md#portfolio-growth-chart)** | Valore del portafoglio nel tempo in tre viste: valori assoluti (Abs), tassi di rendimento (%) e il denaro effettivamente guadagnato (P&L). |
| **[Pannello Allocazione](charts.md#allocation-panel)** | Grafici a ciambella e a barre sovrapposte storiche raggruppati per Tipo, Settore e Area geografica. |

### 🪙 Saldi di cassa

Subito sotto le schede KPI, il pannello **Saldi di cassa** mostra il tuo denaro liquido totale aggregato per valuta. Per esempio, se detieni USD presso il broker A ed EUR presso il broker B, entrambi i saldi saranno mostrati fianco a fianco.

Quando applichi un filtro broker, i saldi di cassa si aggiornano automaticamente per riflettere solo la liquidità detenuta presso i broker selezionati.

---

## 🛡️ Scheda Rischio {: #risk-tab }

La scheda Rischio contiene il pannello **Rischio di portafoglio**, che risponde a quattro domande sul rischio del tuo portafoglio: **Quanto può farmi male?**, **Sono diversificato quanto penso?**, **Sono pagato per questo rischio?** e **E se…?** Copre ogni broker che possiedi con una quota superiore allo 0%, oppure solo i broker che il filtro broker mantiene, e segue l'intervallo di date e la valuta di destinazione della dashboard: quando un filtro è attivo, un sottotitolo indica che il rischio è quello di quel sottoinsieme di broker. Vedi [Scheda Rischio](risk.md) per i blocchi e gli strumenti che la scheda presenta.

---

## 🎛️ Intervallo di date, filtri e AI Export

In alto a destra nella dashboard hai diversi controlli per personalizzare la tua vista:

- **Intervallo temporale** — preimpostazioni da **1W** a **All**, oppure un intervallo personalizzato tramite il selettore di date.
- **Filtro broker** — filtra le metriche su uno o più broker specifici, in ogni scheda, Rischio incluso.
- **Valuta di destinazione** — converte dinamicamente tutti gli asset e i saldi di cassa in un'unica valuta selezionata per una vista aggregata. L'elenco propone la tua valuta predefinita e le valute delle coppie FX configurate — entrambi gli estremi di ogni coppia. Una valuta che una [rotta a catena](../fx/add-pair.md) attraversa soltanto non viene proposta: sincronizzare una catena memorizza solo il tasso della sua coppia, quindi LibreFolio non ha tassi per convertire in quella valuta. Per rendere disponibile una valuta, assegnale una coppia propria: scegli **Crea forex…** in fondo all'elenco, oppure seleziona **Crea anche le coppie intermedie** quando aggiungi una coppia tramite una rotta a catena.
- **AI Export** (:material-brain:) — apre un'esportazione negli appunti. Scegli **Esporta
  dati** per i soli fatti selezionati, oppure **Richiedi analisi** per i fatti più
  una domanda mirata e una struttura di risposta, poi seleziona il **livello di
  dettaglio** (Compatto, Standard o Completo). L'istantanea del backend segue il
  filtro broker attivo, l'intervallo di date e la valuta di destinazione; LibreFolio non contatta
  alcun servizio AI. Vedi [AI Export del portafoglio](../ai-export/portfolio.md) o la
  [panoramica di AI Export](../ai-export/index.md).

L'intervallo temporale, il filtro broker e la valuta di destinazione restano come li hai impostati per il resto della tua sessione in questa scheda del browser — anche una ricarica della pagina li mantiene — e si azzerano quando esci. L'intervallo temporale è condiviso con le altre pagine che ne hanno uno (le pagine Asset e FX, le loro pagine di dettaglio e la pagina di ogni broker), quindi una modifica fatta lì compare anche qui. Accanto a **AI Export**, il pulsante **Aggiorna** (:material-refresh:) ricalcola tutto su richiesta: vedi [Tornare e aggiornare](#coming-back-and-refreshing).

!!! tip "L'ambito conta"

    Quando filtri su un singolo broker, i giroconti *verso altri broker* diventano flussi esterni per quell'ambito. Questo influisce sui calcoli del [Capitale versato](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md) e del [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md).

!!! note "La condivisione influisce su questi numeri"

    La dashboard conta solo i broker che **possedi** con una quota superiore allo 0%, e ogni importo da essi derivante è **scalato in base alla tua quota di proprietà**: un Proprietario con una quota del 50% vede conteggiata nei totali la metà del valore, del reddito e del P&L di quel broker. I broker in cui sei **Editor** o **Visualizzatore** — ruoli che per regola comportano sempre una quota dello 0% — sono esclusi, come quelli che possiedi con una quota dello 0%: mancano dai totali, dal filtro broker, dalla scheda Posizioni (vista Periodo e pannello dei lotti inclusi), dalla scheda Rischio e dalla scheda Transazioni. Li vedi nella loro pagina broker, che conta il broker **per intero** per ogni ruolo. Vedi [Condivisione dei broker](../brokers/sharing.md) per i dettagli.

La pagina di un broker è questa stessa Dashboard su un solo broker, con la scheda **Info** di quel broker: vedi [La pagina del broker è la Dashboard su un solo broker](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Tornare e aggiornare {: #coming-back-and-refreshing }

Torna alla Dashboard — dalla barra laterale, o con il pulsante **←** indietro di una pagina asset — e mostra subito ciò che mostrava quando l'hai lasciata: le schede KPI, i grafici, la scheda Posizioni con la sua vista Periodo e il pannello [Analisi dei lotti FIFO](positions.md#fifo-lots-analysis), e la scheda Rischio. Non ci sono segnaposto di caricamento, e le cifre dei KPI compaiono al loro valore invece di contare da zero. Se nel frattempo hai cambiato l'intervallo temporale su un'altra pagina, la Dashboard si apre su quell'intervallo.

- **Se nel frattempo non è cambiato nulla**, è tutto: LibreFolio non ricalcola niente.
- **Se qualcosa è cambiato** — per esempio una transazione; prezzi, tassi o eventi inseriti a mano o arrivati con una sincronizzazione; un asset modificato o unito; una modifica a uno dei tuoi broker o al tuo accesso a esso; oppure il prezzo live che una pagina asset verifica mentre è aperta — le vecchie cifre restano sullo schermo mentre LibreFolio ricalcola in background, poi i numeri passano ai nuovi valori. Una sincronizzazione di prezzi o tassi che non ha portato nulla di nuovo non è un cambiamento.

Il pulsante **Aggiorna** ricalcola tutto, anche quando non è cambiato nulla: le cifre, la vista Periodo, il pannello dei lotti e la scheda Rischio. Nel frattempo ciò che vedi resta sullo schermo.

Se un ricalcolo fallisce, le cifre già sullo schermo restano e un messaggio te lo segnala. Nella scheda Rischio, questo vale solo per le cifre del periodo e della valuta che stai visualizzando: se passi a un periodo o a una valuta per cui la scheda non ha ancora cifre e il calcolo fallisce, mostra *Impossibile caricare i dati di rischio.* al posto dei suoi livelli, anziché le cifre della tua scelta precedente.

---

## 🌡️ Banner di qualità dei dati {: #data-quality-banner }

Se alla data finale mancano prezzi o tassi FX, in alto compare un banner che spiega quali asset non è stato possibile valutare.
<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Banner di qualità dei dati della Dashboard con link per singolo asset">
</div>
 Gli asset privi di un provider dei prezzi (inseriti manualmente, come i progetti di crowdfunding immobiliare) sono valutati al prezzo del loro ultimo acquisto o della loro ultima vendita, a meno che tu non inserisca un prezzo più recente — questo è intenzionale e non genera un avviso. Un asset che ha un provider dei prezzi ma alla data finale è ancora privo di un prezzo di mercato, a più di due settimane dal tuo primo acquisto, viene anch'esso valutato nel frattempo al prezzo del suo ultimo acquisto o della sua ultima vendita, e il banner lo elenca: per esempio un'obbligazione acquistata all'emissione, prima della sua prima quotazione.

Una rettifica registra quanto sono costate le unità, mai un prezzo. Lo stesso fa un trasferimento, con un'eccezione: per un asset che non ha ancora nient'altro — nessun prezzo di mercato, nessun acquisto o vendita, nessuna rettifica, nessun trasferimento in uscita precedente — il costo che hai dato a un trasferimento in entrata vale come suo prezzo, una stima, finché un prezzo reale o un'operazione non lo sostituisce. Un tale asset è valutato a quel costo convertito al tasso di cambio di ogni giorno, quindi il suo valore si muove con il tasso, e il banner lo tratta come un asset valutato al suo ultimo acquisto o alla sua ultima vendita: per un asset dotato di provider dei prezzi, viene elencato a più di due settimane dall'arrivo del trasferimento, se è ancora privo di un prezzo di mercato. Un asset quotato spostato tra i tuoi broker mantiene il suo prezzo di mercato. Un asset che detieni senza alcun prezzo — nessun prezzo di mercato, nessun acquisto o vendita e nessun trasferimento di quel tipo, come uno ricevuto tramite una rettifica — è valutato a quanto ti è costato, quando quel costo è noto, senza plusvalenze o minusvalenze non realizzate. Per un asset manuale questo è intenzionale e non genera alcun avviso; per un asset dotato di provider dei prezzi, da più di due settimane dal tuo primo acquisto, il banner lo elenca come *valutato al costo* finché non ottiene un prezzo.

Il banner ti avvisa anche quando un asset che detieni ha un provider dei prezzi ma il suo prezzo più recente è **più vecchio di una settimana** alla data finale: fai clic su **Sincronizza prezzi** per recuperare i prezzi mancanti, e l'avviso scompare una volta che sono aggiornati. Gli asset manuali non vengono mai segnalati in questo modo, dato che non c'è nulla da sincronizzare.

Lo stesso vale per i **tassi di cambio obsoleti**. Quando il portafoglio è valutato alla data finale con un tasso di cambio il cui tasso memorizzato più recente è **più vecchio di una settimana**, una riga di avviso elenca le coppie di valute interessate, con un unico pulsante **Sincronizza tassi** per tutte. Se la sincronizzazione riesce ma il provider non ha ancora un tasso più recente, un avviso lo dice — *Il provider non ha ancora tassi più recenti per USD → EUR: riprova più tardi* — invece di un semplice messaggio di successo; riprova più tardi, e la riga scompare una volta che viene memorizzato un tasso più recente.

Elenca anche gli asset con un **valore di acquisto mancante**: un trasferimento o una rettifica che ha portato unità senza un costo di carico. LibreFolio non può sapere quanto sono costate quelle unità, quindi le conta a zero nel tuo valore di acquisto e mostra il costo medio e il P&L latente di quella posizione come non disponibili (`—`). Per risolvere, trova quel trasferimento o quella rettifica tra le tue [transazioni](../transactions/index.md) e assegnagli il suo costo di carico.

Ti avvisa anche dei **codici valuta che non sono codici ISO**: un numero o un nome, come `978` o `EURO`, che una versione precedente di LibreFolio ha salvato così come l'hai digitato. Ora LibreFolio salva solo codici come `EUR`, quindi gli importi in un tale valore non possono essere convertiti, e una riga che lo contiene non può essere salvata di nuovo dopo una modifica finché il suo codice non viene corretto. L'avviso indica il valore e il codice che rappresenta (`978` è `EUR`), e non elenca alcun tasso di cambio da aggiungere per esso, dato che nessuno sarebbe d'aiuto. Quando il valore è la tua valuta predefinita, ti dice di sceglierla di nuovo in **Impostazioni › Preferenze**. Il tuo amministratore può elencare ogni valore di questo tipo con `./dev.py db currencies` ([Strumenti di amministrazione CLI](../../admin/cli_tools.md), «Codici valuta che non sono codici ISO»).

Segnala anche, senza chiederti di correggere nulla, i **trasferimenti tra broker che possiedi con quote diverse**: ogni lato conta alla quota del proprio broker, quindi ciò che esce da un broker e ciò che arriva all'altro differiscono, e LibreFolio conta quella differenza come guadagno o perdita.

I tassi di cambio vengono verificati per ogni transazione fino alla data finale — ogni acquisto, vendita e movimento di cassa è convertito al tasso della propria data — e, per valutare ciò che detieni, in ogni giorno del periodo visualizzato: i tuoi titoli, e anche la liquidità che tieni in un'altra valuta, valutata ogni giorno al tasso di quel giorno. Quando una coppia FX configurata con un provider non ha **alcun tasso** per alcune di quelle date, il banner la elenca con l'intervallo delle date mancanti. LibreFolio converte un importo con il tasso più recente alla data o a una data precedente, per quanto vecchio, quindi queste date cadono *prima* del primo tasso memorizzato della coppia — spesso ben prima del periodo visualizzato, perché ogni transazione passata contribuisce a totali quali il P&L totale e il valore di acquisto. Fai clic su **Sincronizza tassi** per riempirle:

- LibreFolio scarica quell'intervallo di date con **una settimana extra su ciascun lato** (mai oltre oggi), qualunque periodo stia mostrando la dashboard. La settimana extra copre i fine settimana e i giorni festivi, quando i provider non pubblicano nulla: un tale giorno al bordo dell'intervallo prende quindi il tasso del giorno lavorativo precedente.
- Una volta terminato il download, la dashboard si aggiorna e un messaggio riporta il risultato per ogni coppia.
- Se il download va a buon fine ma le stesse coppie sono ancora segnalate, il provider non ha tassi per le date ancora mancanti — tipicamente perché precedono l'inizio della sua cronologia. Il messaggio diventa allora un avviso che lo dice: inserisci quei tassi a mano nell'[editor dati](../fx/detail/data-editor.md) della coppia.

Le coppie con soli tassi manuali (senza provider) ricevono un avviso proprio: il suo pulsante **Visualizza FX** apre la pagina della prima coppia elencata, dove aggiungi tu stesso i tassi.

!!! tip "Compila in una volta l'intera storia di una coppia"

    Apri la [pagina FX](../fx/index.md), scegli l'intervallo **All** e fai clic su [Sincronizza tutto](../fx/sync.md): LibreFolio scarica tutto ciò che i provider pubblicano per le tue coppie, fino a oggi. Una coppia che aggiungi con un provider lo fa da sola — vedi [Aggiungere una coppia di valute](../fx/add-pair.md).

---

## 🔗 In questa sezione

- 💰 **[Schede KPI](kpi-cards.md)** — Patrimonio netto, P&L periodo e rendimenti spiegati
- 📊 **[Grafici](charts.md)** — Grafico di crescita e Pannello Allocazione spiegati
- 🔍 **[Posizioni e analisi](positions.md)** — Posizioni aperte, viste tabella vs. mappa e analisi dettagliata dei lotti fiscali FIFO.
- 🥧 **[Allocazione](allocation.md)** — Filtra il tuo portafoglio e vedi dove è esposta quella parte, per settore, area, tipo o asset.

## 🔗 Teoria correlata

- **[NAV / Patrimonio netto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Valore contabile](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[P&L periodo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl.md)**
- **[Capitale versato e P&L totale](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital.md)**
- **[Panoramica delle metriche di performance](../../financial-theory/technical-analysis/performance-metrics/index.md)**
