# 💼 Asset

Gli asset sono gli strumenti che detieni o segui: azioni, ETF, obbligazioni, criptovalute o un conto di risparmio con interessi programmati. La pagina **Asset** li elenca tutti, ciascuno con un piccolo grafico dei prezzi, e consente di aprire la pagina di dettaglio di ognuno.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-list" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="list" data-title="🔲 Vista a griglia di schede" alt="Pagina elenco asset (griglia)">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="list-table" data-title="📋 Vista tabella dati" alt="Pagina elenco asset (tabella)">
</div>

## 📌 Che cos'è un asset?

Ogni asset ha:

- **un nome e identificativi** — ISIN, ticker o altri codici;
- **un tipo** — azione, ETF, obbligazione, criptovaluta, materia prima… ([tipi di asset](../../financial-theory/instruments/asset-types/index.md));
- **una valuta** — quella in cui sono quotati i suoi prezzi;
- **un provider di prezzi**, facoltativo — scarica per te il prezzo corrente e lo storico ([Provider](providers/index.md));
- **una ripartizione per settore e paese**, facoltativa;
- **eventi** — dividendi, split, interessi… ([Eventi degli asset](detail/events.md)).

Gli asset sono condivisi da tutti su questo LibreFolio: sono le tue transazioni a stabilire quali sono tuoi.

## 📋 Sfoglia l'elenco

Apri **Asset** nella barra laterale, poi:

- **Scegli un layout** — i due pulsanti accanto a **Aggiungi asset** alternano la visualizzazione tra schede con un piccolo grafico (**Mostra come schede**) e una tabella ordinabile (**Mostra come tabella**). La tua scelta viene memorizzata in questo browser.
- **Scegli il periodo** — l'intervallo di date imposta il periodo dei grafici delle schede e della variazione che mostrano. Quando il grafico di una scheda raggruppa i giorni in settimane o mesi perché il tracciato è troppo stretto per così tanti giorni, un piccolo badge **Settimanale** o **Mensile** in alto a sinistra lo indica, come sul [grafico della pagina di dettaglio](detail/chart.md). Nella tabella, le colonne **Δ** indicano la variazione su un giorno, sull'intero intervallo — **Δ Ass** nella valuta dell'asset e **Δ %**, la stessa variazione delle schede — e su ciascuno dei periodi compresi nell'intervallo, da 1W a 5Y. Un asset senza variazione mostra **—** e viene ordinato per ultimo.
- **Il giorno da cui parte una variazione** — passa il mouse sulla variazione di una scheda per vederlo.
- **Vedi il rischio di ciascun asset** — nella tabella, la colonna **Drawdown massimo** indica la caduta più profonda di ogni asset nel periodo, nella valuta della pagina. **Volatilità**, **Rendimento annuo**, **Sharpe**, **Sortino**, **Peggior giornata**, **Miglior giornata** e **Maggiore rialzo** sono disponibili nel menu delle colonne. Ogni riga è misurata sul solo asset a cui si riferisce, al tuo tasso privo di rischio: lo stesso valore della [scheda Rischio](detail/index.md#risk-scenarios) di quell'asset, con lo stesso periodo, la stessa valuta e lo stesso tasso. Una riga ancora in fase di misurazione mostra **…**; un valore che non può essere misurato mostra **—**, e il suo tooltip spiega perché (ad esempio, storico insufficiente nel periodo). Entrambi vengono ordinati per ultimi.
- **Filtra** — digita in **Cerca asset...** per filtrare per nome e scegli una o più valute e tipi nei due menu; la ✕ cancella la ricerca e entrambi i menu.
- **Mostra gli asset archiviati** — l'elenco parte con i soli asset **Attivi**: attiva **Inattivi** per aggiungere quelli archiviati, oppure disattiva **Attivi** per vedere solo questi.

Fai clic su una scheda o una riga per aprire la **[pagina di dettaglio](detail/index.md)** dell'asset. Qui, le frecce **‹ ›** passano da un asset all'altro nell'ordine in cui li mostra questo elenco, filtri e ordinamento inclusi.

??? note "📉 Abs, % o Rolling Return sulle schede — solo vista griglia"

    Il selettore nella barra degli strumenti ha tre opzioni: l'icona del grafico a linee, la stessa che compare sulle schede, per i prezzi assoluti (il suo tooltip dice **Mostra valori assoluti**), **%** (la variazione nel periodo) e l'icona del calendario per **Rolling Return**. La tua scelta si applica a ogni scheda, al suo grafico e alla sua variazione, ed è memorizzata in questo browser, per il tuo utente, insieme alle impostazioni grafico.

    Il pulsante di visualizzazione su una scheda passa alla vista successiva, **%** → **Rolling Return** → **Abs** → **%**, e mostra la vista verso cui passerà. Una scheda mantiene la propria scelta, anche dopo un ricaricamento, finché non modifichi di nuovo la barra degli strumenti: questo reimposta ogni scheda sulla vista della barra degli strumenti.

    In **Rolling Return**, una scheda disegna il rendimento rolling dell'asset, lo stesso rendimento a finestra di calendario della modalità **Rolling Return** della [pagina di dettaglio dell'asset](detail/index.md), e sopra di esso i rendimenti rolling dei confronti tra asset salvati su quella scheda. Gli altri indicatori restano salvati, solo nascosti in questa vista. Il prezzo e la variazione in cima alla scheda non cambiano. Se l'asset ha uno storico inferiore alla finestra, la scheda mostra un breve messaggio al posto del grafico.

    La finestra si sceglie in [Impostazioni grafico](../fx/chart-settings.md): 1W, 1M, 3M, 1Y o una finestra personalizzata. Finché non ne scegli una, è automatica: la preimpostazione più ampia che rientra nel periodo mostrato nell'elenco, quindi un intervallo di 3 mesi usa 3M e un intervallo di un anno o più usa 1Y.

    La [pagina di dettaglio](detail/index.md) dell'asset si apre nella vista della sua scheda e con la finestra Rolling Return della scheda. Una vista scelta in quella pagina diventa quella della scheda.

??? note "⚙️ L'aspetto dei grafici delle schede"

    Le **Impostazioni** nella barra degli strumenti impostano contemporaneamente l'aspetto e le sovrapposizioni di ogni grafico degli asset, e applicarle sostituisce le impostazioni proprie di ciascun asset, comprese quelle delle pagine di dettaglio. Il ⚙️ su una scheda modifica solo quella scheda. Vedi [Impostazioni grafico](../fx/chart-settings.md).

### 🗂️ I tuoi asset, gli asset di altri utenti, osservati

Entrambi i layout dividono l'elenco in un massimo di tre pannelli, ciascuno con il proprio conteggio; un pannello vuoto non viene mostrato.

| Pannello | Cosa contiene |
|---|---|
| **I tuoi asset** | Asset detenuti attualmente in un broker che possiedi |
| **Asset di altri utenti** | Asset detenuti attualmente solo da altri utenti — in broker che non possiedi |
| **Osservati** | Asset attualmente non detenuti da nessuno — mai acquistati o già venduti, tenuti sotto osservazione |

Ciò che conta è la posizione **oggi**: quando vendi l'intera posizione, l'asset passa a *Asset di altri utenti* se qualcun altro lo detiene ancora, e a *Osservati* in caso contrario. I broker condivisi con te come **Editor** o **Visualizzatore** contano come broker di altri utenti, e una posizione ridotta a un residuo trascurabile conta come non detenuta.

Nella vista tabella ogni pannello è una tabella con le proprie pagine; ridimensionare, spostare o nascondere una colonna si applica a tutte e tre.

## 🔄 Tieni aggiornati i prezzi

- **Sincronizza tutto** apre una finestra in cui **Avvia** scarica i prezzi più recenti di ogni asset che ha un provider e, nello stesso momento, legge gli [arricchitori](detail/profile/realign.md#refresh-all) di ogni asset che ne ha; **Ricarica tutto** ricarica l'elenco da ciò che LibreFolio ha memorizzato. Passa il mouse sopra **Impostazioni**, **Sincronizza tutto** o **Ricarica tutto** per mezzo secondo per leggere cosa fa il pulsante. Quando il periodo contiene già prezzi memorizzati per alcuni degli asset, la finestra lo segnala prima che tu inizi: la sincronizzazione li sostituisce con i valori del provider, comprese le tue modifiche manuali. Nella scheda **[Correlazione](correlation/index.md)** diventano **Sincronizza selezione**, che scarica anche i tassi di cambio usati per convertire gli asset selezionati, e **Ricarica tutto**, che ricalcola ogni analisi.
- **Prezzi live** — finché l'intervallo di date termina oggi, i prezzi si aggiornano da soli: ogni minuto in questa pagina, ogni 30 secondi nella pagina di un asset. Un prezzo diventa verde quando è salito rispetto all'aggiornamento precedente, rosso quando è sceso; quando il mercato è chiuso vedi l'ultima chiusura, senza colore. Per non sovraccaricare il server e i provider di prezzi, l'aggiornamento si mette in pausa mentre la scheda del browser è in background e dopo due minuti di inutilizzo della pagina: allora in cima alla pagina compare una piccola etichetta **Aggiornamenti in pausa**. Non c'è nulla su cui fare clic: appena torni alla scheda, muovi il mouse o premi un tasto, i prezzi si aggiornano di nuovo da soli.
- **In background**, il server aggiorna i prezzi secondo la pianificazione impostata dal tuo amministratore ([Scheduler dei dati di mercato](../../admin/settings/scheduler.md#market-data-scheduler)). La Dashboard mostra i prezzi memorizzati.

## 🖱️ Agisci su un singolo asset

Ogni scheda ha i propri pulsanti; nella tabella, il **⋮** alla fine di una riga, oppure un clic con il tasto destro (su un telefono, una pressione prolungata sulla riga), apre le stesse azioni:

- **Modifica** — nella tabella, apre l'editor dell'asset direttamente lì, con tutto ciò che mostra **Modifica** nella pagina di dettaglio, senza uscire dall'elenco ([Crea e modifica](create-edit/index.md)).
- **Sincronizza** — scarica i prezzi dell'asset per il periodo selezionato e, quando l'asset ha [arricchitori](detail/profile/realign.md#refresh-all), legge anche quelli. Richiede un provider e nella tabella è bloccato anche per un asset archiviato.
- **Ricarica** — ricarica i suoi prezzi da ciò che LibreFolio ha memorizzato.
- **Unisci con…** — incorpora un duplicato in un altro asset, che conserva tutto ([Crea e modifica](create-edit/index.md)).
- **Elimina** — rimuove un asset che nessuna transazione utilizza, insieme al suo provider, ai prezzi e agli eventi (dividendi, split…).

Nella tabella, seleziona più righe per eseguire **Modifica** ([più asset contemporaneamente](create-edit/bulk-edit.md)), **Sincronizza**, **Ricarica** o **Elimina** insieme, nella barra in fondo allo schermo. Ogni azione mostra su quanti asset interviene: **Sincronizza** considera solo gli asset con un provider e non compare quando nessuno ne ha uno; **Ricarica** ricarica solo i prezzi degli asset selezionati.

??? warning "🗑️ Quando un asset non può essere eliminato"

    Un asset non viene eliminato finché **qualsiasi** transazione lo utilizza, anche una relativa a un broker che non puoi vedere. Il risultato mostra quante transazioni lo utilizzano, con un link **Transazioni** filtrato su quell'asset. Quella pagina mostra solo i broker a cui hai accesso, quindi può elencare meno transazioni rispetto al conteggio.

    Quando l'elenco conta già delle transazioni per l'asset, la relativa conferma si apre direttamente su quel risultato, senza il pulsante **Elimina**: non c'è nulla da confermare. Altrimenti il risultato compare dopo la conferma, e LibreFolio esegue comunque un controllo prima di eliminare.

## 🧭 Funzionalità

### ➕ [Crea e modifica](create-edit/index.md)

Crea un asset, collegalo a un provider di prezzi e mantieni corretti i suoi dettagli.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-wizard-modal" alt="Crea asset dalla procedura guidata" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧪 [Scheda Correlazione](correlation/index.md)

Confronta una selezione di asset fianco a fianco — matrice di correlazione, perdite, rischio rispetto al rendimento e replay storico, solo in percentuale.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La sezione Correlazione con cinque asset: la matrice triangolare con la sua legenda, i cinque pulsanti di ordinamento e i badge di tipo, settore e regione; La lista Le più simili accosta RE Loan Roma a RE Loan Milano a 0,94, quasi identici, e la lista Quelle che compensano è vuota" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 [Pagina di dettaglio dell'asset](detail/index.md)

Il grafico dei prezzi con i suoi segnali, misure ed eventi, l'editor dati e la classificazione.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-chart" alt="Pagina di dettaglio dell'asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔌 [Provider](providers/index.md)

Prezzi automatici da Yahoo Finance, justETF, Borsa Italiana, CoinGecko, CSS Scraper o dal motore di investimento programmato.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="search-premium" alt="La finestra Aggiungi Asset: Cerca Online per «sample world equity» con i chip dei provider che hanno risposto, due risultati di Borsa Italiana tra le fonti Premium, le fonti non premium ripiegate sotto, poi i dettagli dell'asset e l'Assegnazione Provider" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔗 Vedi anche

- 📚 **[Teoria finanziaria — Tipi di asset](../../financial-theory/instruments/asset-types/index.md)** — Azioni, ETF, obbligazioni, criptovalute, ecc.
- 💱 **[Tassi FX](../fx/index.md)** — Tassi di cambio usati per la conversione di valuta
- 🛠️ **[Prezzi live](../../developer/frontend/components/features/live-ticker.md)** — Per gli sviluppatori: come le pagine recuperano periodicamente i prezzi live
