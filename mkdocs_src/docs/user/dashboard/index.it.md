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
2. **[Posizioni](positions/index.md)**: posizioni aperte, pesi e analisi dettagliata dei lotti fiscali (FIFO).
3. **[Allocazione](allocation.md)**: dove sei esposto, guardando solo una parte del tuo portafoglio: filtri per classe, asset e bucket, un grafico o una mappa, una tabella e una matrice classe-per-dimensione.
4. **[Rischio](#risk-tab)**: il pannello **Rischio di portafoglio**, che risponde a cinque domande sul rischio del tuo portafoglio.
5. **Transazioni**: le operazioni nell'intervallo di date selezionato e nell'ambito broker scelto, come elenco paginato che funziona come la scheda Transazioni di un broker: **Report caricati**, **Vedi nelle transazioni**, le colonne, **Importa** e **Aggiungi transazione** sopra l'elenco, le azioni di riga e la barra di selezione, e la matita nel visualizzatore di una transazione (fai doppio clic su una riga; su un telefono, tieni premuto e scegli **Visualizza**). Con un solo broker nel filtro, **Importa** e **Aggiungi transazione** partono da quello; con più broker, scegli il broker nel modulo. **Report caricati** mostra una sezione per ogni broker del filtro. Un trasferimento abbinato a un broker che puoi solo visualizzare non ha casella di controllo. Vedi [Transazioni](../transactions/index.md) per la guida completa.

---

## 📈 Scheda Panoramica

La scheda Panoramica è la pagina iniziale predefinita. È strutturata nelle seguenti sezioni:

| Sezione | Descrizione |
|---------|-------------|
| **[Schede KPI](kpi-cards.md)** | Riepilogo del patrimonio netto, del P&L periodo e delle metriche di rendimento. |
| **Saldi di cassa** | Saldi liquidi raggruppati per valuta nell'ambito broker attivo. |
| **[Grafico di crescita](charts/growth.md)** | Valore del portafoglio nel tempo in tre viste: valori assoluti (Abs), tassi di rendimento (%) e il denaro effettivamente guadagnato (P&L). |
| **[Pannello Allocazione](charts/allocation-panel.md)** | Grafici a ciambella e a barre sovrapposte storiche raggruppati per Tipo, Settore, Area o Asset. |

### 🪙 Saldi di cassa

Subito sotto le schede KPI, il pannello **Saldi di cassa** mostra il tuo denaro liquido totale aggregato per valuta. Per esempio, se detieni USD presso il broker A ed EUR presso il broker B, entrambi i saldi saranno mostrati fianco a fianco.

Quando applichi un filtro broker, i saldi di cassa si aggiornano automaticamente per riflettere solo la liquidità detenuta presso i broker selezionati.

---

## 🛡️ Scheda Rischio {: #risk-tab }

La scheda Rischio contiene il pannello **Rischio di portafoglio**, che risponde a cinque domande sul rischio del tuo portafoglio: **Quanto può farmi male?**, **Come si muove?**, **Sono diversificato quanto penso?**, **Sono pagato per questo rischio?** e **E se…?** Copre ogni broker che possiedi con una quota superiore allo 0%, oppure solo i broker che il filtro broker mantiene, e segue l'intervallo di date e la valuta di destinazione della dashboard: quando un filtro è attivo, un sottotitolo indica che il rischio è quello di quel sottoinsieme di broker. Vedi [Scheda Rischio](risk/index.md) per i blocchi e gli strumenti che la scheda presenta.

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

    Quando filtri su un singolo broker, i giroconti *verso altri broker* diventano flussi esterni per quell'ambito. Questo influisce sui calcoli del [Capitale versato](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) e del [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md).

!!! note "La condivisione influisce su questi numeri"

    La dashboard conta solo i broker che **possedi** con una quota superiore allo 0%, e ogni importo da essi derivante è **scalato in base alla tua quota di proprietà**: un Proprietario con una quota del 50% vede conteggiata nei totali la metà del valore, del reddito e del P&L di quel broker. I broker in cui sei **Editor** o **Visualizzatore** — ruoli che per regola comportano sempre una quota dello 0% — sono esclusi, come quelli che possiedi con una quota dello 0%: mancano dai totali, dal filtro broker, dalla scheda Posizioni (vista Periodo e pannello dei lotti inclusi), dalla scheda Rischio e dalla scheda Transazioni. Li vedi nella loro pagina broker, che conta il broker **per intero** per ogni ruolo. Vedi [Condivisione dei broker](../brokers/sharing.md) per i dettagli.

La pagina di un broker è questa stessa Dashboard su un solo broker, con la scheda **Info** di quel broker: vedi [La pagina del broker è la Dashboard su un solo broker](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Tornare e aggiornare {: #coming-back-and-refreshing }

Torna alla Dashboard — dalla barra laterale, o con il pulsante **←** indietro di una pagina asset — e mostra subito ciò che mostrava quando l'hai lasciata: le schede KPI, i grafici, la scheda Posizioni con la sua vista Periodo e il pannello [Analisi dei lotti FIFO](positions/lots.md), e la scheda Rischio. Non ci sono segnaposto di caricamento, e le cifre dei KPI compaiono al loro valore invece di contare da zero. Se nel frattempo hai cambiato l'intervallo temporale su un'altra pagina, la Dashboard si apre su quell'intervallo.

- **Se nel frattempo non è cambiato nulla**, è tutto: LibreFolio non ricalcola niente.
- **Se qualcosa è cambiato** — per esempio una transazione; prezzi, tassi o eventi inseriti a mano o arrivati con una sincronizzazione; un asset modificato o unito; una modifica a uno dei tuoi broker o al tuo accesso a esso; oppure il prezzo live che una pagina asset verifica mentre è aperta — le vecchie cifre restano sullo schermo mentre LibreFolio ricalcola in background, poi i numeri passano ai nuovi valori. Una sincronizzazione di prezzi o tassi che non ha portato nulla di nuovo non è un cambiamento.

Il pulsante **Aggiorna** ricalcola tutto, anche quando non è cambiato nulla: le cifre, la vista Periodo, il pannello dei lotti e la scheda Rischio. Nel frattempo ciò che vedi resta sullo schermo.

Se un ricalcolo fallisce, le cifre già sullo schermo restano e un messaggio te lo segnala. Nella scheda Rischio, questo vale solo per le cifre del periodo e della valuta che stai visualizzando: se passi a un periodo o a una valuta per cui la scheda non ha ancora cifre e il calcolo fallisce, mostra *Impossibile caricare i dati di rischio.* al posto dei suoi livelli, anziché le cifre della tua scelta precedente.

---

## 🌡️ Banner di qualità dei dati {: #data-quality-banner }

Quando un prezzo o un tasso di cambio manca o è vecchio alla data finale, un banner sopra le schede KPI dice quali asset o coppie riguarda e come sistemarli: [Banner di qualità dei dati](data-quality.md).

---

## 🔗 In questa sezione

- 💰 **[Schede KPI](kpi-cards.md)** — Patrimonio netto, P&L periodo e rendimenti spiegati
- 📊 **[Grafici](charts/index.md)** — Grafico di crescita e Pannello Allocazione spiegati
- 🌡️ **[Banner di qualità dei dati](data-quality.md)** — prezzi e tassi mancanti o vecchi, e cosa fare
- 🔍 **[Posizioni e analisi](positions/index.md)** — Posizioni aperte, viste tabella vs. mappa e analisi dettagliata dei lotti fiscali FIFO.
- 🥧 **[Allocazione](allocation.md)** — Filtra il tuo portafoglio e vedi dove è esposta quella parte, per settore, area, tipo o asset.

## 🔗 Teoria correlata

- **[NAV / Patrimonio netto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Valore contabile](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[P&L periodo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)**
- **[Capitale versato e P&L totale](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- **[Panoramica delle metriche di performance](../../financial-theory/technical-analysis/performance-metrics/index.md)**
