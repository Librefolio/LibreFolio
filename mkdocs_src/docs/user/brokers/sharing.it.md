# 🤝 Condivisione del broker

Condividi un broker con le persone che ne hanno bisogno — un partner, un familiare, un consulente o un commercialista. Ogni persona riceve un **ruolo**, che stabilisce cosa può fare, e ogni Proprietario una **quota di proprietà**, che stabilisce quanta parte del conto è sua.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="sharing-modal" alt="Modale di condivisione del broker" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Condividere un broker

Apri il pannello di condivisione con il pulsante di condivisione sulla scheda del broker, oppure con **Condividi broker** nella barra degli strumenti del broker (si apre la scheda **Info**). Solo un Proprietario può modificarlo; tutti gli altri lo vedono in sola lettura.

1. Fai clic su **+** (**Aggiungi utente**) e trova la persona **tramite username**.
2. Scegli il **Ruolo** e, per un Proprietario, la **% di proprietà**. Poi fai clic su **Aggiungi utente**.
3. Fai clic su **Salva configurazione**. Nulla cambia finché non lo fai: fino a quel momento, l'icona **Annulla modifiche** (una freccia in senso antiorario, mostrata quando c'è qualcosa da annullare) riporta l'elenco com'era.

??? note "✏️ Modificare o rimuovere qualcuno — e quando un salvataggio viene rifiutato"

    Fai clic sul chip di una persona per modificarne il **Ruolo** o la **% di proprietà**, oppure per **Rimuovi accesso**; fai clic su **Conferma**, poi su **Salva configurazione**.

    Un salvataggio viene rifiutato se lascia il broker **senza un Proprietario** — quindi l'ultimo Proprietario non può essere né rimosso né retrocesso — oppure se le quote superano il **100%** (il pannello avvisa *Il totale delle quote di proprietà supera il 100%*).

    Modifiche non salvate: la finestra di dialogo aperta dall'elenco dei broker chiede conferma prima di chiudersi, ma nella scheda **Info** il passaggio a un'altra scheda le elimina.

---

## 🛡️ Cosa può fare ciascun ruolo

| Cosa puoi fare | Visualizzatore | Editor | Proprietario |
|:--|:--:|:--:|:--:|
| Vedere il broker, le sue transazioni, i report e i grafici | ✅ | ✅ | ✅ |
| Aggiungere, modificare e importare transazioni; caricare ed eliminare i file dei report | ❌ | ✅ | ✅ |
| Modificare le impostazioni del broker | ❌ | ✅ | ✅ |
| Gestire chi ha accesso | ❌ | ❌ | ✅ |
| Eliminare il broker | ❌ | ❌ | ✅ |

- 👁️ **Visualizzatore** — sola lettura, per un commercialista o per i familiari che devono solo dare un'occhiata.
- ✏️ **Editor** — si occupa del lavoro quotidiano, ma non può condividere o eliminare il broker.
- 👑 **Proprietario** — controllo completo; un broker può avere più Proprietari.

---

## 📊 Quota di proprietà

Ogni Proprietario ha una **quota** da 0% a 100%: la parte del conto che è sua. I Visualizzatori e gli Editor hanno sempre lo 0%. Il totale delle quote può essere inferiore al 100% — per esempio quando un comproprietario non usa LibreFolio — ma mai superiore; il pannello mostra i totali **Assegnato** e **Disponibile** mentre modifichi.

La quota stabilisce cosa conta nei tuoi numeri:

- La **Dashboard** conta solo i broker di cui sei **proprietario** con una quota superiore allo 0%, e ridimensiona i loro importi in base alla tua quota: con il 50%, vedi la metà del valore, dei redditi e del P&L del broker.
- La scheda **Rischio** della Dashboard copre gli stessi broker: quelli di cui sei proprietario con una quota superiore allo 0% (vedi [Scheda Rischio](../dashboard/index.md#risk-tab)).
- I broker in cui sei un Visualizzatore o un Editor, o di cui sei proprietario con lo 0%, non compaiono nella tua Dashboard. La pagina dedicata li mostra, e mostra l'**intero** broker (100%) a ogni ruolo, compreso anche un Proprietario con una quota inferiore.

---

## 💡 Configurazioni comuni

| Chi | Configurazione | Cosa vede |
|:--|:--|:--|
| Coniuge o partner | Due Proprietari, 50% ciascuno | Ognuno di voi vede metà del conto nella propria Dashboard |
| Comproprietario senza un account LibreFolio | Tu come Proprietario, 50% | La tua metà; l'altro 50% resta non assegnato |
| Consulente finanziario o commercialista | Visualizzatore | L'intero broker nella sua pagina, nulla nella sua Dashboard |
| Familiare che registra le operazioni | Editor | Aggiunge e importa transazioni, ma non può condividere o eliminare il broker |

---

## 🚪 Lasciare un broker o rinunciare al ruolo

Non hai mai bisogno di un Proprietario per andartene. Nel pannello di condivisione, alla voce **Il tuo accesso**, dopo aver confermato:

- **Lascia il broker** rimuove subito il tuo accesso e il broker scompare dai tuoi elenchi;
- **Passa a visualizzatore** (solo per gli Editor) comporta la rinuncia ai permessi di modifica; un Proprietario può renderti di nuovo Editor.

!!! danger "Ultimo Proprietario: andarsene elimina il broker"

    Se sei l'**unico Proprietario** rimasto, il pulsante diventa **Lascia ed elimina il broker**: andarsene *elimina definitivamente il broker insieme a tutte le sue transazioni e ai file dei report importati*. Questo non può essere annullato. Per mantenere il broker, rendi prima Proprietario un altro utente, poi lascia il broker.

L'eliminazione del tuo account segue la stessa regola — vedi [Profilo](../settings/profile/index.md).

Per ottenere l'accesso al broker di qualcun altro, chiedi a uno dei suoi Proprietari. I broker che non puoi aprire sono elencati alla voce **Altri broker esistenti** nella pagina [Broker](index.md), e il loro pulsante di condivisione mostra chi ha accesso. Ogni utente autenticato di questa istanza LibreFolio può vedere chi ha accesso a qualsiasi broker, così le persone che condividono un'istanza possono trovarsi a vicenda.
