# 📊 Dashboard

La Dashboard è il **centro di controllo del tuo portafoglio**: una sola schermata che ti dice quanto vale il tuo portafoglio, come sta andando e dove sono allocati i tuoi soldi.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="La parte superiore della Dashboard: i preset dell'intervallo temporale e le date, i filtri valuta e broker, AI Export e Aggiorna, le schede, poi le schede P&L periodo, Rendimenti e Patrimonio netto e i Saldi di cassa" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗂️ Layout a schede

1. **Panoramica** (predefinita) — le cifre e i grafici dell'intero portafoglio, qui sotto.
2. **[Posizioni](positions/index.md)** — posizioni aperte, pesi e i lotti (FIFO) dietro ciascuna.
3. **[Allocazione](allocation.md)** — dove è esposta una parte del tuo portafoglio: filtri per classe, asset e bucket, un
   grafico o una mappa, una tabella e una matrice classe-per-dimensione.
4. **[Rischio](#risk-tab)** — il pannello **Rischio portafoglio**.
5. **[Transazioni](#transactions-tab)** — le operazioni dell'intervallo e dei broker selezionati.

---

## 📈 Scheda Panoramica

| Sezione | Descrizione |
|---------|-------------|
| **[Schede KPI](kpi-cards.md)** | Patrimonio netto, P&L periodo e metriche di rendimento. |
| **Saldi di cassa** | Saldi liquidi per valuta tra i broker nell'ambito. |
| **[Grafico di crescita](charts/growth.md)** | Valore del portafoglio nel tempo in tre viste: valori assoluti (Abs), tassi di rendimento (%) e denaro effettivamente guadagnato (P&L). |
| **[Pannello di allocazione](charts/allocation-panel.md)** | Da cosa è composto il portafoglio, per Tipo, Settore, Area o Asset, oggi e nel tempo. |
| **[Calendario delle cedole](coupon-calendar.md)** | Quando pagano le tue obbligazioni, quanto, e cosa hai incassato. Solo quando hai obbligazioni. |

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="La Panoramica della Dashboard: le schede KPI e i Saldi di cassa in alto, poi il grafico Crescita del portafoglio nella vista Abs accanto al grafico a ciambella Allocazione degli asset per tipo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🪙 Saldi di cassa

Il pannello **Saldi di cassa** somma la tua liquidità per valuta: USD presso un broker ed EUR presso un altro vengono mostrati affiancati.
Con il filtro broker attivo, conta solo la liquidità dei broker selezionati.

---

## 🛡️ Scheda Rischio {: #risk-tab }

Il pannello **Rischio portafoglio** risponde a cinque domande: **Quanto può fare male?**, **Come si muove?**, **Sono
diversificato come credo?**, **Sto venendo pagato per questo rischio?** e **Cosa succede se…?** Vedi [Scheda Rischio](risk/index.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="Il blocco Quanto può fare male?: le schede Un brutto giorno, Trenta brutti giorni e La peggiore caduta, ciascuna con il proprio importo, e le relative righe di dettaglio (il giorno peggiore e quando, i 30 giorni peggiori e quando, le date della peggiore caduta e quanto è durata, recupero necessario, drawdown a rischio, Media oltre la soglia, indice di Ulcer); poi Tempo trascorso sotto il picco e la Distribuzione dei rendimenti giornalieri con la soglia VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Segue l'intervallo di date e la valuta obiettivo della dashboard e copre ogni broker che possiedi con una quota superiore allo 0%, oppure
solo quelli mantenuti dal filtro broker: in quel caso un sottotitolo indica che il rischio è quello di quel sottoinsieme.

---

## 💸 Scheda Transazioni {: #transactions-tab }

Le operazioni dell'intervallo e dei broker selezionati, in un elenco che funziona come la scheda Transazioni di un broker, con gli stessi
pulsanti, colonne, azioni di riga e barra di selezione. Vedi [Transazioni](../transactions/index.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="transactions-tab" alt="La scheda Transazioni della Dashboard: le operazioni dell'intervallo e dei broker selezionati, nello stesso elenco della scheda Transazioni di un broker" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Con un solo broker nel filtro, **Importa** e **Aggiungi Transazione** partono da quello; con più broker, scegli il broker nel
  modulo.
- **Report Caricati** mostra una sezione per ogni broker del filtro.
- Un trasferimento abbinato a un broker che puoi solo visualizzare non ha una casella di controllo.

---

## 🎛️ Intervallo di date, filtri e AI Export

- **Intervallo temporale** — preset da **1W** a **All**, oppure un intervallo personalizzato tramite il selettore di date.
- **Filtro broker** — i broker conteggiati, in ogni scheda, Rischio incluso.
- **Valuta obiettivo** — l'unica valuta in cui viene convertito ogni importo. L'elenco offre la tua valuta predefinita ed
  entrambe le valute di ciascuna delle tue coppie FX.
- **AI Export** (:material-brain:) — un'esportazione negli appunti dei dati nell'ambito (**Esporta dati**), oppure dei dati con
  una domanda mirata (**Richiedi analisi**), al livello di dettaglio **Compatto**, **Standard** o **Completo**. LibreFolio non
  contatta alcun servizio AI. Vedi [AI Export del portafoglio](../ai-export/portfolio.md) o la
  [Panoramica di AI Export](../ai-export/index.md).
- **Aggiorna** (:material-refresh:) — ricalcola tutto: vedi [Tornare e aggiornare](#coming-back-and-refreshing).

Le tue scelte durano per la sessione in questa scheda del browser, ricaricamento incluso, e si azzerano quando esci. L'intervallo temporale è
condiviso con le altre pagine che ne hanno uno (Asset, FX, le loro pagine di dettaglio e la pagina di ciascun broker).

??? info "💱 Una valuta mancante dall'elenco"

    Una valuta che un [percorso a catena](../fx/add-pair.md) attraversa soltanto non viene offerta: sincronizzare una catena memorizza solo
    il tasso della sua coppia, quindi LibreFolio non ha tassi per convertire in quella valuta. Assegnale una coppia propria: scegli
    **Crea forex…** in fondo all'elenco, oppure spunta **Crea anche coppie intermedie** quando aggiungi una coppia tramite
    un percorso a catena.

!!! tip "L'ambito conta"

    Quando filtri su un singolo broker, i giroconti *verso altri broker* diventano flussi esterni per quell'ambito. Ciò influisce sui calcoli del [Capitale versato](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md) e del [P&L](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md).

!!! note "La condivisione influisce su questi numeri"

    La dashboard conta solo i broker che **possedi** con una quota superiore allo 0%, ciascuno **proporzionato alla tua quota di proprietà**:
    con una quota del 50% vedi metà del valore, del reddito e del P&L di quel broker nei totali.

    I broker in cui sei un **editor** o un **visualizzatore** (sempre con una quota dello 0%) sono esclusi dai totali, dal filtro broker e da ogni scheda, come quelli che possiedi allo 0%. La loro pagina broker li conta **per intero**, per ogni ruolo. Vedi
    [Condivisione broker](../brokers/sharing.md).

La pagina del broker è questa stessa Dashboard su un solo broker, con la scheda **Info** propria di quel broker: vedi [La pagina del broker è la Dashboard su un solo broker](../brokers/index.md#broker-page-is-dashboard).

---

## 🔄 Tornare e aggiornare {: #coming-back-and-refreshing }

Torna alla Dashboard, dalla barra laterale o con la **←** di una pagina asset, e mostra subito ciò che mostrava
quando l'hai lasciata, ogni scheda inclusa: nessun segnaposto di caricamento e le cifre dei KPI non partono da zero. Se nel frattempo hai
cambiato l'intervallo temporale in un'altra pagina, si apre su quell'intervallo.

- **Se nel frattempo non è cambiato nulla**, LibreFolio non ricalcola nulla.
- **Se qualcosa è cambiato** (una transazione; prezzi, tassi o eventi inseriti manualmente o sincronizzati; un asset modificato o
  unito; uno dei tuoi broker o il tuo accesso a esso; il prezzo live che una pagina asset aperta controlla), le vecchie cifre restano
  sullo schermo mentre LibreFolio ricalcola, poi i numeri passano ai nuovi valori. Una sincronizzazione che non ha portato nulla di nuovo non è
  un cambiamento.

**Aggiorna** ricalcola tutto, anche quando non è cambiato nulla: le cifre, la vista Periodo, il pannello dei lotti e la
scheda Rischio. Nel frattempo ciò che vedi resta sullo schermo.

Se un ricalcolo fallisce, le cifre già sullo schermo restano e un messaggio te lo indica. Nella scheda Rischio questo vale
solo per il periodo e la valuta che stai visualizzando: una nuova scelta il cui calcolo fallisce mostra *Impossibile caricare i dati di
rischio.* anziché le cifre della scelta precedente.

---

## 🌡️ Banner di qualità dei dati {: #data-quality-banner }

Quando un prezzo o un tasso di cambio è mancante o obsoleto alla data finale, un banner sopra le schede KPI indica quali asset o
coppie sono interessati e come risolverli: [Banner di qualità dei dati](data-quality.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="data-quality-banner" alt="Banner di qualità dei dati della Dashboard con link per singolo asset: due asset con prezzi obsoleti e una coppia con tassi di cambio mancanti" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 In questa sezione

- 💰 **[Schede KPI](kpi-cards.md)** — Patrimonio netto, P&L periodo e Rendimenti spiegati
- 📊 **[Grafici](charts/index.md)** — Grafico di crescita e Pannello di allocazione spiegati
- 🗓️ **[Calendario delle cedole](coupon-calendar.md)**: le cedole delle tue obbligazioni, incassate e attese
- 🌡️ **[Banner di qualità dei dati](data-quality.md)** — prezzi e tassi mancanti o obsoleti, e cosa fare
- 🔍 **[Posizioni e analisi](positions/index.md)** — Posizioni aperte, viste tabella vs. mappa e analisi dettagliata dei lotti fiscali FIFO.
- 🥧 **[Allocazione](allocation.md)** — Filtra il tuo portafoglio e vedi dove è esposta quella parte, per settore, area, tipo o asset.

## 🔗 Teoria correlata

- **[NAV / Patrimonio netto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- **[Valore contabile](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)**
- **[P&L periodo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)**
- **[Capitale versato e P&L totale](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- **[Panoramica delle metriche di rendimento](../../financial-theory/technical-analysis/performance-metrics/index.md)**
