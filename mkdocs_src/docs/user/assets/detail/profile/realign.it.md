# 🔄 Riallinea {: #refresh }

Nella scheda **Profilo**, la barra degli strumenti mostra **Riallinea** dove le altre schede mostrano **Sincronizza**: esegue gli arricchitori dell'asset quando lo richiedi e salva ciò che è cambiato. Il suo tooltip indica quando hanno letto l'ultima volta (*ultima lettura: …*, oppure *mai letto finora*). Su un telefono viene mostrato solo come icona, una freccia circolare con un punto, così non lo confondi con **Sincronizza**. **Ricarica**, accanto, rilegge ciò che LibreFolio ha memorizzato, incluso il profilo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="realign-window" alt="La finestra Riallinea di un asset, con la sua sezione Arricchitori"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Riallinea** apre una piccola finestra con la sezione **Arricchitori**, la stessa della [finestra **Sincronizza tutto**](#refresh-all), solo per questo asset. Elenca gli arricchitori dell'asset, contrassegnando quello *non attivo su questa istanza* o ancora *da configurare*, e ha il campo **Timeout** delle finestre di sincronizzazione: quanto tempo il browser attende la risposta. Non viene letto nulla finché non premi **Avvia**; **Annulla** chiude la finestra e non legge nulla. Mentre legge, la sezione lo indica, e **Riallinea** nella barra degli strumenti gira. Puoi chiudere la finestra: la lettura continua e la scheda mostra i nuovi valori quando termina. Se la risposta richiede più tempo dell'attesa, la finestra indica che il server continua a leggere da solo.

Al termine l'asset ha la sua riga e un avviso ti dice com'è andata:

| Riga | Cosa significa |
|---|---|
| *3 elementi dati aggiornati* | Le fonti hanno fornito nuovi valori; la scheda li mostra. |
| *nulla è cambiato* | Ogni fonte ha risposto, con i valori che avevi già. |
| *letto* | Una fonte è stata letta pochi istanti fa da un'altra lettura (un salvataggio o un altro **Riallinea**) e LibreFolio ha usato quella lettura: il profilo è aggiornato, ma senza conteggio, perché quella lettura potrebbe aver salvato prima i nuovi valori. |
| *nessuna risposta da …* | Alcune fonti hanno fallito; le altre sono state salvate. La lettura settimanale riproverà. |
| *nessun arricchitore attivo* | Ogni arricchitore dell'asset è disattivato o non configurato su questa istanza. |
| *non letto* | Non è stato possibile leggere nulla: riprova più tardi. |

Senza arricchitori, **Riallinea** è in grigio e barrato: il suo tooltip dice di sceglierne uno con **Configura**.

## 🔁 Tutti i profili insieme {: #refresh-all }

Nella [pagina Asset](../../index.md), una sincronizzazione legge insieme i prezzi e gli arricchitori:

- la finestra **Sincronizza tutto** e la finestra **Sincronizza** delle righe selezionate hanno una sezione **Arricchitori** sotto i prezzi. L'unico **Avvia** della finestra sincronizza i prezzi e legge gli arricchitori di ogni asset che ne ha, anche di un asset senza un provider di prezzi (in tal caso **Avvia** è attivo solo per gli arricchitori). Se nessun asset ha arricchitori, la sezione non viene mostrata;
- la funzione **Sincronizza** di una scheda o di una riga sincronizza i prezzi di quell'asset e, quando ha arricchitori, li legge anch'essa, con un avviso dedicato. La scheda gira finché entrambe non sono terminate.

Gli arricchitori vengono comunque scelti asset per asset. Nella sezione **Arricchitori**:

- Ogni fonte viene letta lentamente, quindi può richiedere qualche minuto. Non c'è una percentuale da mostrare: mentre legge, la sezione lo indica. Puoi chiudere la finestra: la lettura continua e un avviso ti dice quando termina.
- Al termine ogni asset ha la sua riga: quanti elementi dati sono stati aggiornati, *nulla è cambiato* oppure quale fonte non ha dato risposta. Un asset le cui fonti sono state lette pochi istanti fa da un'altra lettura (un salvataggio o un altro **Riallinea**) indica *letto*: quella lettura potrebbe aver salvato prima i nuovi valori, quindi non c'è un conteggio. Anche l'avviso finale, quindi, non conteggia alcun dato.

## 🧭 Nessun arricchitore configurato {: #no-enricher }

Un asset senza arricchitori mostra, in cima alla scheda, il riquadro **Nessun arricchitore configurato**: i dati nella scheda sono stati scritti a mano o sono arrivati alla creazione dell'asset, e nulla li mantiene aggiornati. Il suo pulsante **Configura** apre il modulo dell'asset con la finestra **Arricchitori dell'asset** già in primo piano ([Scegli gli arricchitori](enrichers.md#choose-enrichers)).

## 🔗 Controlla un valore sulla sua fonte {: #enricher-sources }

In fondo alla scheda, il riquadro **Arricchitori dell'asset** elenca gli arricchitori dell'asset nel loro ordine, **#1**, **#2**…, ciascuno con la sua icona e il suo nome. L'ordine è la loro [priorità](enrichers.md): per ogni elemento, vince il primo arricchitore che lo fornisce.

Accanto a ogni arricchitore:

- **Apri** apre la pagina propria di quella fonte per questo asset, in una nuova scheda, così puoi controllare a occhio un valore del profilo rispetto alla fonte. Ad esempio, Borsa Italiana per IT0005634800 apre `https://www.borsaitaliana.it/borsa/search/scheda.html?code=IT0005634800&lang=it`.
- **Nessuna pagina per questo asset** significa che non c'è nessuna pagina da aprire. ESMA (FIRDS), un registro pubblico, non ne ha per un singolo strumento. Un arricchitore non più installato o disattivato dall'amministratore (**I provider attivi** in [Configurazione: Account e ricerca asset](../../../../admin/configuration_accounts/index.md)) mantiene il suo posto nell'elenco ma non ha link e mostra il suo codice invece del nome.

Un asset senza arricchitori non ha un riquadro simile: vedi [Nessun arricchitore configurato](#no-enricher).

---

## 🔗 Correlati

- 🗂️ **[Classificazione](../classification.md)** — La distribuzione settoriale e geografica in dettaglio
- ➕ **[Crea e modifica](../../create-edit/index.md)** — Il modulo dell'asset, dove si scelgono gli arricchitori
- 🔌 **[Provider](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko e le altre fonti
- 🕐 **[Scheduler dei dati di mercato](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Per gli amministratori: il giorno e l'ora della lettura settimanale
