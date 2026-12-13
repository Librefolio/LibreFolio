# 🧺 Modifica più asset contemporaneamente {: #bulk-edit }

Per assegnare lo stesso tipo, stato o link a un intero gruppo di asset, selezionali invece di aprirli uno per uno.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="bulk-edit-modal" alt="La finestra Modifica selezionati aperta sopra la tabella Asset, con diversi asset selezionati"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Nella pagina **Asset**, passa alla vista **tabella** e spunta gli asset. Possono trovarsi in una qualsiasi delle tre tabelle
   (i tuoi, quelli di altri utenti e quelli monitorati); le selezioni nelle diverse tabelle si sommano. La vista a schede non prevede la selezione.
2. Nella barra di selezione in fondo allo schermo, fai clic su **Modifica selezionati (N)** (su uno schermo stretto, solo
   **Modifica**).
3. La finestra **Modifica N asset** si apre sul passaggio **Campi**.

---

## 🧩 Passaggio 1: Campi {: #bulk-edit-fields }

Ogni campo parte da **Lascia com'è** e indica ciò che gli asset selezionati hanno attualmente, con i conteggi: i tipi come badge
(*ETF ×3*, *Equity ETF ×1*…), **Attivo** e **Benchmark** come *Sì ×4* e *No ×1*, quanti hanno un'icona.

| Zona | Campi |
|---|---|
| **Dettagli e classificazione** | **Icona** (fai clic sul cerchio per sceglierne una), **URL Utente** e **Tipo**, lo stesso menu disponibile nel [modulo dell'asset](index.md#choosing-the-asset-type) |
| **Prezzo e stato** | **Unità per singolo prezzo** (un numero intero a partire da 1), **Attivo** e **Benchmark** (**Lascia com'è**, **Sì**, **No**) |

Un campo che modifichi riceve un chip **modificato** e una riga che indica per quanti asset il campo cambia (*Cambia per 4 su 5 · 1
ce l'hanno già*). Il suo **Ripristina** lo riporta a **Lascia com'è**; **Annulla Tutto**, nella barra del titolo, lo fa per ogni
campo.

Il valore scelto è lo stesso per tutti gli asset e **viene inviato solo ciò che cambia**: un asset che lo ha già viene escluso. **Continua al riepilogo** si attiva non appena almeno un asset cambia.

??? info "Rimuovere un'icona o un link"

    Un **URL Utente** vuoto, o nessuna icona scelta, significa **Lascia com'è**. Per togliere un'icona o un link agli asset
    che ne hanno uno, usa **Rimuovi icona** o **Rimuovi URL**. Scegliere un'icona annulla la rimozione di un'icona; per un link,
    premi di nuovo il pulsante o usa **Ripristina**.

??? info "Cosa non è presente in questa finestra"

    Il nome, la valuta, gli identificatori, il provider, la descrizione e le distribuzioni settoriali e geografiche:
    usa [il modulo dell'asset stesso](edit.md).

## ⚡ Verifica ora {: #bulk-edit-validate }

**⚡ Verifica ora** è facoltativo: chiede a LibreFolio cosa succederebbe, senza salvare nulla. La risposta compare in cima alla finestra; quando non c'è nulla da segnalare, non compare nulla.

- 🟥 I **blocchi** fermano il salvataggio. L'unico blocco è **«Indice» non accetta transazioni**, con gli asset che
  le hanno. Il campo riceve un chip **bloccato**.
- 🟧 Gli **avvisi** non fermano mai il salvataggio. L'unico avviso è un **cambio di famiglia**, ad esempio crowdfunding → ETF:
  consentito, ma insolito.

Ogni banner offre **Togli dalla modifica**, che esclude quegli asset da questa modifica. Un avviso offre anche
**Va bene così**, che lo chiude. Modificare qualsiasi campo, o gli asset, annulla la risposta.

## 📋 Passaggio 2: Riepilogo {: #bulk-edit-summary }

**Continua al riepilogo** esegue da solo lo stesso controllo e mostra cosa cambierà: quanti asset, quanti per campo e una tabella con una riga per asset, **prima → dopo**. Un avviso ancora aperto rende la sua riga di colore ambra; un blocco la rende rossa e disattiva **Salva**. Su un telefono ogni asset è una scheda.

1. Leggi il riepilogo. **Indietro** torna ai campi come li hai lasciati.
2. Fai clic su **Salva N asset**: tutto viene inviato in un'unica volta e il salvataggio è **tutto o niente**.

!!! example "Un salvataggio che si interrompe"

    Salvi 5 asset, ma nel frattempo uno è stato eliminato. **Non viene salvato nulla**: un banner rosso dice *nessun asset è stato modificato*
    e indica il nome di quell'asset. Toglilo dalla modifica e salva gli altri 4.

Dopo un salvataggio riuscito, un messaggio indica quanti asset e campi sono stati aggiornati e l'elenco si ricarica. La finestra resta aperta sul riepilogo con un **✓ Salvato** verde, e la selezione rimane, così puoi usare **Indietro** e modificare di nuovo gli stessi asset. Chiudere la finestra senza salvare non cambia nulla e mantiene la selezione.

---

## 🔗 Correlati

- 🛠️ **[Modifica un asset](edit.md)** — i campi che questa finestra non ha
- 🗂️ **[Scegli il tipo di asset](index.md#choosing-the-asset-type)** — il menu del tipo
