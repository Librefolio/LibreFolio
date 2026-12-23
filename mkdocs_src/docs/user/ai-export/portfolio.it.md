# 🧠 AI Export del portafoglio

Esporta l'intero portafoglio, così come lo mostra la Dashboard, per chiedere a un'AI informazioni sulla sua struttura, sulla sua performance, su un piano di investimento ricorrente, sulle tue minusvalenze fiscali o su come gestirne il rischio. Le opzioni e le modalità di incollaggio sono nella [panoramica di AI Export](index.md).

---

## 📍 Dove trovarlo

Nella **Dashboard**, seleziona **AI Export** nella barra degli strumenti, accanto a **Aggiorna**. Si apre inizialmente sul **Piano di investimento ricorrente**.

L'esportazione segue la [Dashboard](../dashboard/index.md):

- i broker che **possiedi** con una quota superiore allo 0%, ristretti dal filtro broker quando è attivo; i broker condivisi con te come editor o visualizzatore sono esclusi. Con un filtro attivo, il prompt nomina comunque ogni broker che possiedi, inclusi quelli esclusi (vedi [Privacy](index.md#privacy));
- **la tua quota** di ciascun broker, nelle posizioni, nella liquidità e nei lotti FIFO: su un broker di cui sei comproprietario al 50%, l'esportazione ne conta la metà. Il pannello [Analisi dei lotti FIFO](../dashboard/positions/lots.md) dell'app mostra invece gli importi complessivi del broker, quindi i suoi lotti e quelli dell'esportazione possono differire;
- la valuta della Dashboard, con l'ultimo giorno del suo intervallo di date come data di esportazione.

Il pulsante si attiva quando la Dashboard ha caricato i tuoi broker e resta disattivato se non ne possiedi nessuno con una quota superiore allo 0%.

---

## 📤 Esportazione dei dati

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="dialog-dataset" alt="Il pannello AI Export aperto sulla Dashboard: Esporta dati selezionato, Panoramica e storico del portafoglio come dataset, il livello di dettaglio Standard, il periodo AI di 3 mesi e il pulsante Copia AI Export" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Scelta | Cosa ottieni |
| :--- | :--- |
| **Panoramica e storico del portafoglio** | Posizioni, liquidità, allocazioni, performance, flussi, redditi, costi registrati, un riepilogo FIFO economico, un contesto di mercato compatto per asset e drawdown |
| **Storico degli asset del portafoglio** | Prezzi dettagliati, rendimenti, indicatori, stati ed eventi per ciascun asset che possiedi, con copertura |

---

## 🎯 Analisi

Ogni analisi in questa pagina risponde nella forma breve descritta nella [panoramica](index.md#short-answers): prima la risposta, in circa una pagina, poi alcune domande di approfondimento che vale la pena porre.

| Analisi | Cosa fa l'AI |
| :--- | :--- |
| **Piano di investimento ricorrente** | Pianifica investimenti ricorrenti a partire dai tuoi dati: dove il nuovo denaro è più utile, tutto in una volta o a tappe, e il piano che ne consegue |
| **Ribilanciamento del portafoglio** | Misura quanto il tuo portafoglio dista dai target che indichi, se valga la pena muoversi ora, considerati i costi, e in che modo |
| **Performance del portafoglio e fattori di mercato** | Spiega cosa ha determinato il tuo risultato nel periodo, con notizie datate che verifica sul web per i movimenti che contano: usa un'AI in grado di cercare sul web |
| **Strategie di compensazione delle minusvalenze** | Mostra cosa rappresentano i tuoi lotti FIFO rispetto alle tue minusvalenze fiscali, chiede ciò che le serve, poi confronta le strade da seguire |
| **Strategie di protezione** | Dice se proteggere il portafoglio abbia senso ora e, solo se ha senso, con quale protezione, su quale parte e in che misura |
| **Regime di mercato e gestione del rischio** | Dice in quale fase si trova la parte più esposta del portafoglio e quale percorso di gestione del rischio abbia più senso ora |

??? note "📅 Piano di investimento ricorrente — cosa ti chiederà l'AI"

    L'AI parte dai tuoi dati e da ciò che le comunichi, e le viene detto di non dedurre il tuo budget, obiettivo, orizzonte, target o tolleranza al rischio dalle tue cifre.

    Quando manca qualcosa, le viene chiesto di fornire comunque un piano di base costruito sulle ipotesi più caute e di dichiarare ciò che ha assunto. Poi pone fino a cinque domande che cambierebbero il piano: l'importo disponibile ora, il tuo obiettivo e il tuo orizzonte, la tua riserva di emergenza, la maggiore caduta che puoi sopportare e se le vendite sono consentite.

    Confronta l'investire subito con l'investire a tappe. Il numero di quote e gli ordini sono lasciati all'allocatore PAC di LibreFolio (vedi [sotto](#calculate-it-in-librefolio)).

??? note "🧾 Strategie di compensazione delle minusvalenze — chiede prima, poi confronta"

    Le tue minusvalenze fiscali provengono da te, mai dai dati: una minusvalenza realizzata in LibreFolio potrebbe essere già stata utilizzata, essere scaduta o non essere fiscalmente rilevante. All'AI viene detto di non dedurre il tuo Paese o regime fiscale dalla tua valuta, dai tuoi broker o dalla tua lingua.

    - **Senza le tue minusvalenze**, la prima risposta è breve: cosa indicano i tuoi lotti, una mappa delle posizioni che contano (in plusvalenza, che potrebbero assorbire una minusvalenza; in minusvalenza). Poi fino a cinque domande: il tuo Paese di residenza fiscale e il tuo regime; ciascuna minusvalenza ancora utilizzabile, con il suo importo, la sua scadenza e il suo broker; cosa vuoi ottenere da esse; le posizioni che non devono essere vendute; le vendite già pianificate quest'anno.
    - **Con esse**, cerca sul web le regole del tuo Paese che determinano la risposta, ciascuna con la sua fonte e data.
    - **Poi confronta le strade da seguire**: lasciar scadere le minusvalenze, realizzare plusvalenze per utilizzarle o realizzare minusvalenze di proposito quando è il tuo obiettivo. Per ciascuna, dice cosa utilizza o crea, entro quale data, quanto costa e cosa cambia nel tuo portafoglio.

    I lotti FIFO sono un calcolo economico di LibreFolio, non la tua posizione fiscale legale: l'AI indica una posizione come candidata, mai come deducibile, e ti dice di confermare le regole con il tuo broker o un consulente. Un risparmio fiscale è una ragione tra le altre, e lasciar scadere una minusvalenza può essere la scelta ragionevole.

??? note "🛡️ Strategie di protezione — i fatti sul rischio che riporta"

    L'AI risponde prima sì o no: proteggere il portafoglio ha senso ora? Lo giudica da quanto il portafoglio e ciascuna posizione sono scesi dai rispettivi massimi, dalla loro tendenza, da quanto del portafoglio è realmente esposto, dalla tua liquidità libera e dalla volatilità attuale del mercato più vicino alle tue posizioni esposte, che cerca sul web.

    Solo se la risposta è sì dice quale protezione, su quale parte, quanto ampia e a quale costo rispetto alla tua liquidità libera, soppesando mosse semplici (ridurre le posizioni, costruire un cuscinetto di liquidità, bande di ribilanciamento) prima di qualsiasi strumento di copertura e considerando, tra gli strumenti di copertura, solo quelli offerti dai tuoi broker.

    L'esportazione contiene le misure di rischio proprie di LibreFolio:

    - la **quota del rischio del portafoglio** di ciascuna posizione accanto al suo peso;
    - la **perdita di un mese negativo** (livello di confidenza del 95%, orizzonte di 30 giorni);
    - le **posizioni che si muovono insieme**: le coppie più correlate e quelle meno correlate.

    Tutte coprono i 12 mesi fino alla data di esportazione, qualunque periodo AI tu scelga. Il mese negativo compare due volte:

    - **sulle posizioni di oggi**, come se le avessi sempre avute: quanto potrebbe costarti un mese negativo adesso;
    - **sulla storia del portafoglio**, con le posizioni e la liquidità che avevi davvero ogni giorno: quello che hai già attraversato.

    L'AI decide in base alla prima. Una posizione senza una serie di prezzi utilizzabile è esclusa dalle misure sulle posizioni di oggi, e i dati indicano quale.

    !!! example "Azioni comprate due mesi fa"

        Avevi quasi solo liquidità, poi 60 giorni fa ne hai messa la maggior parte in azioni. Sulla tua storia il mese negativo è una perdita dello 0,7%; sulle posizioni di oggi è del 5,8%.

    La [scheda Rischio](../dashboard/risk/index.md) mostra quella sulla storia del portafoglio, nel periodo della Dashboard, quindi la sua cifra può essere diversa.

??? note "🧭 Regime di mercato e gestione del rischio — la fase e il percorso"

    L'AI individua il gruppo di posizioni che porta la maggior parte del rischio del portafoglio e dice in quale fase si trova: compiacenza o euforia, tendenza rialzista sana, correzione iniziale, fase avanzata di vendite, rimbalzo o fase mista.

    Fornisce i due fatti che meglio supportano la fase e quello che la contraddice. Poi sceglie uno di quattro percorsi e i livelli che cambierebbero la risposta:

    - **non fare nulla** (nessuna azione tattica, l'impostazione predefinita);
    - **ribilanciare o impostare bande di peso**;
    - **mantenere liquidità a tappe**, investendola in tranche a livelli fissati in anticipo;
    - **coprire** il gruppo esposto (la scelta di quale copertura e in che misura spetta alle Strategie di protezione).

    L'esportazione contiene le stesse misure di rischio delle Strategie di protezione e la **volatilità recente degli ultimi 60 giorni** accanto a quella su un periodo fino a un anno: per ciascuna posizione, e per il portafoglio sia sulle posizioni di oggi sia sulla sua storia. L'AI legge la fase dalle posizioni di oggi, perché la storia si muove anche quando compri, vendi o versi.

    I livelli di mercato come il VIX **non** sono forniti da LibreFolio: l'AI li cerca sul web, quindi usa un assistente in grado di cercare. In caso contrario, all'AI viene chiesto di dichiararlo nella prima riga e di considerare la fase provvisoria.

    Questa analisi chiede all'AI suggerimenti finanziari: prima che sia preparata, LibreFolio mostra l'[avviso di accettazione](index.md#acceptance-notice).

---

## 🧮 Calcolalo in LibreFolio {: #calculate-it-in-librefolio }

Alcune analisi includono una sezione dopo i dati, **Calcolalo in LibreFolio**, che indirizza l'AI, e quindi te, agli strumenti propri di LibreFolio. È scritta nella lingua della tua interfaccia, con le etichette che vedi nell'app.

| Analisi | Rimanda a |
| :--- | :--- |
| **Piano di investimento ricorrente** | L'[allocatore PAC](../tools/pac-allocator/index.md), con i valori da inserire passo dopo passo. All'AI viene chiesto di non calcolare da sola quote e ordini |
| **Ribilanciamento del portafoglio** | Il [ribilanciatore del portafoglio](../tools/portfolio-rebalancer/index.md), con i valori da inserire passo dopo passo e l'impostazione di fedeltà ai target adatta al piano |
| **Regime di mercato e gestione del rischio** | In breve, il ribilanciatore del portafoglio, l'allocatore PAC e l'analisi delle Strategie di protezione: i loro nomi e dove trovarli. L'AI ti indirizza solo a quello richiesto dal suo percorso |

Le altre analisi non contengono alcun rimando.

---

## 🔗 Correlati

- 🧠 **[Panoramica di AI Export](index.md)** — opzioni, incollaggio e privacy
- 📊 **[Dashboard](../dashboard/index.md)** — l'ambito che questa esportazione segue
- 🛠️ **[Strumenti](../tools/index.md)** — l'allocatore PAC e il ribilanciatore del portafoglio
