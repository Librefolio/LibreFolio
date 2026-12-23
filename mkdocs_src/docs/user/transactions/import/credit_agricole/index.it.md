# 📥 <img src="https://www.credit-agricole.it/favicon.ico" alt=""> Crédit Agricole

Crédit Agricole è sia **la tua banca che il tuo broker**, e mostra le stesse operazioni in due elenchi: una cedola, un acquisto, un rimborso di fondo o un'obbligazione a scadenza compare nell'elenco dei tuoi **titoli** e in quello del tuo **conto**.

Per importarli senza contare nulla due volte, scarica **entrambi gli elenchi e caricali insieme**: LibreFolio riconosce che due righe sono la stessa operazione e la importa una sola volta, con la liquidità che si è realmente mossa sul tuo conto.

!!! warning "Il file del conto non può andare da solo"

    Il file dei titoli è quello necessario: con quello solo, ogni riga con denaro viene importata con la propria liquidità ([come](before-your-account-export.md)). Un file del conto caricato da solo non viene importato: la procedura guidata chiede l'esportazione dei titoli.

## 📤 Esportare dalla banca

Scarichi due elenchi dall'home banking: i movimenti del conto, per quanto indietro la banca lo consente, e i movimenti dei titoli, dal giorno in cui è stato aperto il tuo dossier.

![Crédit Agricole — esportazione dei movimenti del conto con avviso sul periodo](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/03C_CA_ExportMovimentiContiConWarning.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Passo per passo: **[Esportare dalla banca](export-from-the-bank.md)**. L'elenco dei titoli può iniziare prima dell'elenco del conto: vedi **[Prima dell'estratto conto](before-your-account-export.md)**.

## 🧺 Carica il set {: #upload-the-set }

Carica il/i file del conto e il/i file dei titoli nello stesso caricamento. La procedura guidata di importazione li mostra come un unico **set** con le due esportazioni, quante righe ha ciascuna e il periodo coperto. Se ne manca uno lo segnala (**Manca un file**) e offre **Carica il file mancante**.

Dopo **Analizza**, il dettaglio del set mostra il pannello **Abbinamento titoli ↔ cassa**: cosa ha fatto LibreFolio con ogni riga.

- **coppie** — un'operazione presente in entrambi gli elenchi, importata una sola volta;
- **righe autonome** — righe importate da sole: tutto ciò che nel conto non ha una contropartita nell'elenco titoli (stipendio, bollette, commissioni…), i titoli trasferiti da un altro dossier e le righe titoli con denaro in giorni che [nessun file del conto copre](before-your-account-export.md), con la loro liquidità;
- **escluse** — righe che *non* vengono importate, ciascuna con il suo motivo (sotto).

### 🔄 Come viene importata una coppia

LibreFolio cerca lo stesso tipo di operazione, lo stesso importo (al centesimo) e la stessa **data valuta** nei due elenchi. Per esempio, con numeri inventati:

| Elenco titoli | Elenco conto | Importato |
|:----------------|:-------------|:---------|
| `CEDOLA`, BTP Demo 2033, 87,50, data valuta 22/03 | Cedola di BTP Demo 2033, 87,50 accreditati, ritenuta (`RITENUTA`) 12,50, data valuta 22/03 | **Interesse** 100,00, più una **Imposta** di −12,50 |
| `ACQ.CONT.SU MERC.`, BTP Demo 2033, 5.010,00, data valuta 10/03 | Addebito di 5.010,00, data valuta 10/03 | **Acquisto**, con un importo di liquidità di −5.010,00 |

La data della transazione è sempre la **data operazione** (il giorno in cui è stato impartito l'ordine o è stata registrata la cedola), mai la data valuta; le due possono differire di giorni. La liquidità è quella del tuo conto, quindi non viene aggiunto alcun Deposito o Prelievo automatico.

LibreFolio non tira mai a indovinare: quando due righe potrebbero essere la stessa operazione e non c'è modo di distinguerle, lascia fuori la riga titoli e lo segnala; la riga del conto è liquidità reale, quindi viene comunque importata da sola.

## 🚫 Righe escluse

Le righe escluse sono elencate negli avvisi dell'importatore con il dettaglio delle righe, così puoi aggiungerle manualmente se sono movimenti reali. *Non ancora regolate* e *Sostituite da un altro file che copre gli stessi giorni* sono solo informative; le altre sono avvisi di attenzione.

| Motivo | Cosa significa | Cosa fare |
|:-------|:--------------|:-----------|
| Senza controparte | L'esportazione del conto copre quel giorno, ma non ha una riga con lo stesso tipo, lo stesso importo al centesimo e la stessa data valuta | Confronta le due righe, oppure inserisci l'operazione manualmente |
| Ambigue | Più righe potrebbero essere la stessa operazione (viene esclusa solo la riga titoli; la riga del conto è importata come liquidità) | Inserisci manualmente i movimenti reali |
| Non ancora regolate | La liquidità arriva dopo l'ultimo giorno dell'esportazione del conto | Nulla: la riga arriverà con la prossima importazione |
| Regolate prima dell'inizio dell'estratto | Un giorno dell'operazione è coperto da un file del conto e l'altro no (al bordo di un file, o accanto a un buco) | Scarica l'elenco del conto per quel periodo, oppure inserisci l'operazione manualmente |
| Sostituite da un altro file che copre gli stessi giorni | Un altro file per gli stessi giorni ha più righe | Nulla |
| Tipo sconosciuto | Un'operazione sui titoli che LibreFolio non conosce | Apri una segnalazione con il link sotto l'avviso |

Una riga del conto non viene mai esclusa per mancanza di una controparte: è liquidità reale che si è mossa, quindi viene sempre importata. Solo una riga il cui importo non può essere letto viene saltata, con un avviso, e una riga di importo zero viene lasciata fuori.

## 🕳️ Un mese senza file del conto {: #month-without-account-file }

Immagina che il file del conto termini il 30 giugno con un saldo di 1.000,00 e che il successivo inizi il 1° agosto con un saldo iniziale di 900,00. Nulla dice cosa è successo in luglio: luglio è un **buco**.

LibreFolio nota che i saldi differiscono di −100,00 su un periodo che nessun file copre, te lo segnala (**Nessun export del conto copre 01/07 – 31/07**) e, nel passaggio **[Allinea con la banca](../how-to/align-with-the-bank.md)**, propone una correzione di liquidità di −100,00 al 31/07 (**Dopo il buco**).

Cosa fare:

- Se la banca ha ancora luglio, **scarica l'elenco del conto per quel mese e caricalo insieme agli altri**: i saldi tornano a quadrare e la correzione scompare da sola.
- Se non puoi, mantieni la correzione: la tua liquidità corrisponderà così a quella della banca.

Lo stesso passaggio mostra un **Punto di partenza** — la liquidità all'inizio dell'esportazione del conto e le posizioni che i tuoi file dimostrano — e una **Verifica a fine periodo** con il saldo della banca alla fine di ciascun file.

Una verifica che **non corrisponde** non viene mai corretta automaticamente: se le righe ci sono tutte, di solito significa che manca un movimento o che è stato escluso sopra.

!!! note "Saldi che non quadrano"

    Quando i saldi di due file differiscono anche se tra essi sono presenti dei movimenti, LibreFolio non corregge nulla: ti avverte che i saldi non quadrano e li confronta soltanto. Anche un buco dopo quel punto viene solo confrontato. Verifica che nessuna esportazione salti un giorno o sia stata tagliata a metà.

!!! info "File del conto senza saldi"

    Con solo il **CSV** del conto (o un Excel senza saldi) LibreFolio non può verificare la tua liquidità rispetto alla banca, e un CSV che inizia prima del primo saldo di un Excel parte da un [saldo calcolato da LibreFolio](before-your-account-export.md#a-starting-balance-worked-out-for-you). Se non c'è alcun saldo, aggiungi tu il saldo iniziale: leggi **Saldo Iniziale** e **Data dal** nell'esportazione Excel della banca e aggiungi un **Deposito** di quell'importo a quella data con il [modulo transazione](../../form.md).

## 🔄 Cosa viene importato

| Nelle esportazioni | Importato come |
|:---------------|:------------|
| Cedola trovata in entrambi gli elenchi | **Interesse**, con una ritenuta indicata (`RITENUTA`) come **Imposta** separata |
| Acquisto trovato in entrambi gli elenchi (`ACQ.CONT.SU MERC.`, `SICAV: SOTTOSCR`) | **Acquisto** |
| Rimborso di fondo trovato in entrambi gli elenchi (`FONDI: RIMBORSO`) | **Vendita** |
| Obbligazione a scadenza trovata in entrambi gli elenchi (`TITOLI SCADUTI`) | **Vendita** alla pari (100), più **Interesse** per qualsiasi importo pagato sopra la pari |
| `GIRO ALTRO DOSSIER`, `VERS.TITOLI` | **Rettifica**: titoli trasferiti da un altro dossier, come un'eredità, al loro prezzo di carico e senza liquidità |
| Stipendio o pensione, pagamenti con carta, bollette, prelievi di contante, bonifici | **Deposito** o **Prelievo**, in base al segno dell'importo |
| Cedole e dividendi senza una riga titoli | **Interesse** o **Dividendo**, collegati al titolo quando la riga riporta l'ISIN |
| Interessi del conto e canone mensile (`INTERESSI/COMPETENZE`) | **Interesse** in caso di accredito, **Commissione** in caso di addebito |
| Commissioni e oneri | **Commissione**, oppure **Imposta** per imposta sulle plusvalenze, imposta di bollo e ritenute |
| Acquisti e vendite di titoli senza una riga titoli | **Acquisto** o **Vendita** quando le cedole della stessa obbligazione forniscono la quantità; altrimenti una riga di liquidità da completare |
| Un rimborso di fondo pagato tramite bonifico senza una riga titoli | Un **Deposito** da completare: la banca indica il denaro, non le quote vendute |
| Qualsiasi altra operazione | **Deposito** o **Prelievo** in base al segno, elencata in un avviso così puoi verificarla |

**Addebiti collegati alla loro operazione.** Tre addebiti indicano la riga per cui sono stati pagati e sono [collegati](../../form.md#linked-charges) ad essa:

- la ritenuta (`RITENUTA`) di una cedola, a quella cedola;
- la spesa di stacco cedola (`SPESE STACCO CEDOLA DEL <date>`), all'unica cedola di quel titolo in quella data;
- l'imposta sulle plusvalenze (`ADDEBITO CAPITAL GAIN … DATA:<date>`), all'unica vendita di quella data: collegata, prende il titolo della vendita e non ti chiede più di assegnarne uno.

Quando nessuna riga corrisponde, o più di una potrebbe (un incasso di quel giorno non ancora risolto ne conta come una), l'addebito resta una **Commissione** o un'**Imposta** a sé, come le altre commissioni e oneri. Addebiti già salvati senza collegamento: [Spese da un'importazione](../../linked-charges/index.md#import).

## ⚠️ Da sapere

- **Alcune righe richiedono il tuo aiuto** nel passaggio **Correzioni** della procedura guidata ([come funziona](../how-to/extra-steps.md)):
    - operazioni senza quantità e rimborsi di fondi: scegli il tipo, il titolo e la quantità;
    - operazioni il cui importo può includere interessi maturati e commissioni: aggiungili sotto **Vuoi separare il prezzo dagli oneri?**, dalla tua nota di contratto (*nota informativa*). Ognuno diventa una **Commissione** o un'**Imposta** (gli interessi maturati sono una **Commissione**) [collegata all'operazione](../../form.md#linked-charges), che resta in attesa sotto di essa nell'editor, dietro il chip **N spese**;
    - oneri che non indicano alcun titolo: assegnali a un titolo, oppure lasciali sul conto.
- **I titoli vengono abbinati per nome.** L'esportazione dei titoli non fornisce l'ISIN. Una coppia prende l'ISIN della sua riga cedola nell'elenco del conto, quando c'è; abbina gli altri titoli nel pannello **Risolvi Asset** di [Revisione](../how-to/review.md).
- **Importi così come scritti**, nella valuta di ciascuna riga, senza conversione. Le date sono le date operazione.
- **Messaggi in italiano.** La maggior parte degli avvisi dell'importatore relativi a questi file è in italiano, come il report.

## 🚧 Limitazioni note

- **L'imposta sulle plusvalenze e la sua vendita.** Il collegamento dell'imposta sulle plusvalenze alla vendita della sua data non è ancora stato verificato su estratti reali: controllalo nell'anteprima dell'importazione e, se finisce sulla vendita sbagliata, [apri una issue](https://github.com/Librefolio/LibreFolio/issues).

## 🔗 Riferimento per sviluppatori

→ [Importatore Crédit Agricole — Dettagli di implementazione](../../../../developer/backend/brim/credit_agricole/index.md)
