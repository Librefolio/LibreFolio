# 📅 Eventi dell'asset

Gli eventi dell'asset sono cose che accadono all'asset stesso, per tutti coloro che lo detengono: un dividendo, uno split, il pagamento di un interesse. Non sono le tue [transazioni](../../../financial-theory/instruments/transaction-types/index.md), che registrano ciò che accade nel tuo portafoglio.

---

## 📊 Tipi di evento

Ogni tipo, con ciò che fa al prezzo e la sua pagina di teoria:

- 💰 **Dividendo** (`DIVIDEND`) — denaro distribuito da un'azione o da un ETF; il prezzo scende di circa quell'importo alla data di stacco → [📖](../../../financial-theory/instruments/asset-events/dividend.md)
- 📈 **Interesse** (`INTEREST`) — interesse pagato da un'obbligazione, un prestito o un deposito; il valore scende dell'importo pagato → [📖](../../../financial-theory/instruments/asset-events/interest.md)
- ✂️ **Split** (`SPLIT`) — le unità vengono frazionate; cambia il loro numero, non il valore totale → [📖](../../../financial-theory/instruments/asset-events/split.md)
- 📊 **Rettifica prezzo** (`PRICE_ADJUSTMENT`) — variazione di valore senza movimenti di cassa, in aumento o in diminuzione: una svalutazione, un haircut, una rivalutazione → [📖](../../../financial-theory/instruments/asset-events/price-adjustment.md)
- 🏁 **Liquidazione a Scadenza** (`MATURITY_SETTLEMENT`) — l'asset raggiunge la scadenza e rimborsa il suo capitale; il suo valore smette di cambiare → [📖](../../../financial-theory/instruments/asset-events/maturity-settlement.md)

I codici tra parentesi sono quelli previsti da un'[importazione CSV](data-editor.md#import-from-csv).

---

## 📈 Eventi sul grafico

In modalità **Prezzi**, gli eventi appaiono come marcatori sul [grafico dei prezzi](chart.md), ciascun tipo con la propria forma: un triangolo per un dividendo, un rombo per l'interesse, un quadrato per una rettifica prezzo, un quadrato arrotondato per la scadenza, una freccia per uno split. Passa il puntatore su un marcatore per vederne data, tipo, importo e note. L'importo dice per quante unità è quotato il prezzo e, se più eventi cadono nello stesso giorno, un solo suggerimento li elenca tutti.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-events" alt="Grafico dell'asset con un marcatore di evento sotto il puntatore">
</div>

- **In un'altra valuta**, l'importo viene convertito, con l'importo originale riportato sotto; un evento che non può essere convertito viene nascosto.
- **Gli asset confrontati** mostrano anch'essi i loro eventi, nel colore della loro linea.

---

## ⚙️ Da dove provengono gli eventi

- **Da un provider**, a ogni sincronizzazione: dividendi e split da [Yahoo Finance](../providers/yahoo-finance.md), dividendi da [justETF](../providers/justetf.md), e dall'[Investimento programmato](../providers/scheduled-investment.md) i pagamenti di interessi e il regolamento finale a scadenza di **Genera Cedola**, più gli eventi elencati nel suo piano interessi (**Aggiungi Evento** nel modulo dell'asset).
- **Da te**: nella scheda **Eventi** dell'[Editor dati](data-editor.md), uno alla volta o da un file CSV, oppure con **+ Nuovo evento** nel campo **Evento Collegato** di una transazione ([sotto](#new-event)).

Una sincronizzazione aggiorna gli eventi del provider e non tocca mai i tuoi. Un evento di un provider è di sola lettura nell'editor, e la sua eliminazione dura solo finché il provider non lo invia di nuovo: per modificare gli eventi di un investimento programmato, modifica il suo piano interessi. Rimuovere il provider (**Nessun Provider** nel [modulo dell'asset](../create-edit/edit.md)) elimina i suoi eventi e scollega le transazioni che erano collegate ad essi (le transazioni restano). L'unico caso rifiutato: uno split generato dal provider a cui sono collegate rettifiche prive di valore di acquisto, che diventerebbero acquisizioni di costo sconosciuto; assegna loro prima un valore di acquisto.

### ✨ Nuovo evento da una transazione {: #new-event }

**+ Nuovo evento**, nel campo **Evento Collegato** di un dividendo, di un interesse o di una rettifica, crea un evento per l'asset della transazione e lo collega alla transazione. Per un dividendo o un interesse l'**Importo** viene proposto per unità, come lo conserva un evento: l'incasso diviso per la quantità che possedevi all'inizio di quel giorno, moltiplicato per la base della quotazione (12,50 incassati su 2.000 di nominale quotato per 100: 12,50 ÷ 2.000 × 100 = 0,625). Se quel giorno non possedevi nulla, o se l'incasso è in una valuta diversa da quella dell'asset, resta vuoto; nel workspace bulk resta vuoto anche quando una bozza modifica quell'asset presso quel broker. Controllalo, è solo una proposta. Non sovrascrive mai un evento: se l'asset ha già un evento di quel tipo in quella data, inserito a mano o da un provider di dati, non viene salvato nulla e la finestra mostra quello che c'è sotto *Questo evento esiste già*. Per ogni evento: il suo tipo, la data, l'importo e le note, da dove proviene e quante transazioni sono collegate ad esso. Poi scegli:

La finestra propone solo gli eventi che quel tipo di transazione può collegare: un dividendo accetta un dividendo, un interesse accetta un interesse o una scadenza, una rettifica accetta un frazionamento o una rettifica prezzo.

- **Usa questo** — collega quell'evento alla transazione e non cambia nient'altro.
- **Modifica questo** — solo per un evento inserito a mano: la finestra diventa *Modifica evento per …*, compilata con i valori di quell'evento. Modifica ciò che ti serve e clicca **Salva**: quello stesso evento viene aggiornato, anche per le transazioni già collegate ad esso, e questa transazione viene collegata ad esso.
- **Annulla** — torna al modulo, con quanto hai digitato (il **Annulla** in basso chiude la finestra).

Un evento proveniente da un provider di dati offre solo **Usa questo**, con una nota: il provider aggiorna i propri eventi. Non c'è modo di aggiungere da qui un secondo evento dello stesso tipo nella stessa data. Nell'[Editor dati](data-editor.md), invece, una nuova riga o una riga CSV con la data e il tipo di uno dei tuoi eventi aggiorna quell'evento.

Dopo **Modifica questo**, il campo **Evento Collegato** mostra l'evento con i suoi nuovi valori.

---

## 🧮 Eventi in un investimento programmato

Per un [investimento programmato](../providers/scheduled-investment.md#how-value-is-calculated), gli eventi fanno parte del prezzo stesso:

$$
P(d) = V_0 + I(d) - \sum \text{Interest} + \sum \text{Price adjustments}
$$

con $V_0$ il valore iniziale e $I(d)$ l'interesse maturato finora. Per un asset prezzato dal mercato, gli eventi spiegano solo i movimenti del prezzo, come il calo alla data di stacco del dividendo; non cambiano i prezzi inviati dal provider.

---

## 🔗 Correlati

- 📈 **[Grafico interattivo](chart.md)** — Marcatori di evento sul grafico
- ✏️ **[Editor dati](data-editor.md)** — Gestione manuale degli eventi con importazione CSV
- 🧮 **[Investimento programmato](../providers/scheduled-investment.md)** — Provider che genera eventi dai piani interessi
- 📚 **[Eventi dell'asset (Teoria finanziaria)](../../../financial-theory/instruments/asset-events/index.md)** — Analisi dettagliata di ogni tipo di evento
- 💸 **[Tipi di transazione (Teoria finanziaria)](../../../financial-theory/instruments/transaction-types/index.md)** — Transazioni vs eventi
- 🛠️ **[Eventi dell'asset (sviluppatore)](../../../developer/backend/assets/events/index.md)** — Per gli sviluppatori: come vengono memorizzati e aggiornati gli eventi
