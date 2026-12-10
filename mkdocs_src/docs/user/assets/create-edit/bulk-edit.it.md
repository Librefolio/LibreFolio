# 🧺 Modificare più asset insieme {: #bulk-edit }

Per dare lo stesso tipo, stato o collegamento a un intero gruppo di asset, selezionali invece di aprire
ciascuno.

1. Nella pagina **Assets**, passa alla vista **tabella** e spunta gli asset. Possono trovarsi in una qualsiasi delle
   tre tabelle (i tuoi, quelli di altri utenti e quelli osservati); la selezione li comprende tutti. La vista a schede
   non ha selezione.
2. Nella barra di selezione che appare in fondo allo schermo (resta lì finché le righe sono selezionate, anche dopo un salvataggio), clicca **Edit selected (N)** (su uno schermo stretto il pulsante dice solo **Edit**). La finestra **Edit N assets**
   si apre sul passo **Fields**.

## 🧩 Passo 1: Campi {: #bulk-edit-fields }

Ogni campo parte su **Leave as is** e dice cosa contengono ora gli asset selezionati, con conteggi: i
tipi come badge (*ETF ×3*, *Equity ETF ×1*…, i primi tre e **+N** quando ce ne sono più di
quattro), le unità, **Active** e **Benchmark** come *Yes ×4* e *No ×1*, quanti asset hanno un'icona
e quanti hanno collegamenti diversi. I campi sono in due zone:

- **Details and classification**: **Icon** (clicca il cerchio per sceglierne una), **User URL** e **Type**, lo stesso menu del [modulo dell'asset](index.md#choosing-the-asset-type).
- **Price and status**: **Units per single price** (un numero intero da 1), **Active** e
  **Benchmark**, gli ultimi due con tre scelte: **Leave as is**, **Yes**, **No**.

Un campo che tocchi riceve un chip **modified**, una riga che dice per quanti asset cambia
(*Changes for 4 of 5 · 1 already have it*) e il suo **Undo**, che lo riporta su **Leave as
is**; **Undo All**, nella barra del titolo, lo fa per ogni campo. Il valore che scegli è lo stesso per
tutti gli asset, e **viene inviato solo ciò che cambia**: un asset che ce l'ha già viene escluso.

!!! note "Rimuovere un'icona o un collegamento"

    Un **User URL** vuoto, o nessuna icona scelta, significa **Leave as is**. Per togliere un'icona o un collegamento
    dagli asset che ne hanno uno, usa **Remove icon** o **Remove URL**: un asset che non ne ha viene
    lasciato com'è, e il riepilogo elenca solo gli asset che cambiano. Scegliere un'icona annulla una
    rimozione di icona; per un collegamento, premi di nuovo il pulsante (nel frattempo il campo è disattivato) oppure usa
    **Undo**. Il nome, la valuta, gli identificatori e il provider non sono in questa finestra, né
    lo sono la descrizione e le distribuzioni settoriali e geografiche: usa il
    [modulo proprio dell'asset](edit.md).

**Continue to summary** si attiva non appena almeno un asset cambierebbe. Un valore di unità che non è
un numero intero da 1 mostra un errore e tiene disattivato il pulsante.

## ⚡ Validate now {: #bulk-edit-validate }

**⚡ Validate now** è facoltativo: chiede a LibreFolio cosa succederebbe, senza salvare nulla, e
mostra la risposta in cima alla finestra. Quando non trova nulla, non appare nulla.

- 🟥 **Blocks** vengono per primi. Quello che esiste oggi: **"Index" does not accept transactions**,
  con gli asset che le hanno e quante sono. Il campo riceve un chip **blocked**. Finché un blocco
  resta, non si può salvare nulla.
- 🟧 **Warnings** non fermano mai il salvataggio. Quello che esiste oggi è un **family change**, per
  esempio crowdfunding → ETF: è consentito, ma insolito. Un asset bloccato non riceve anche
  un avviso.

Ogni banner offre **Remove from the edit**, che toglie quegli asset da questa modifica (i loro
chip restano nella lista, barrati, e la tabella dietro la finestra non viene toccata); un avviso offre anche **That's fine**, che lo chiude definitivamente. Modificare un campo qualsiasi, o gli asset, scarta
la risposta, perché riguardava qualcos'altro.

## 📋 Passo 2: Riepilogo {: #bulk-edit-summary }

**Continue to summary** esegue da solo lo stesso controllo e mostra cosa cambierà: quanti asset
cambiano, quanti per ciascun campo, e una tabella, una riga per asset, **prima → dopo**, con *already …*
dove l'asset ha già il valore. Un avviso ancora aperto rende ambra la sua riga; un blocco, rossa,
e disattiva **Save**. Su un telefono, ogni asset è una scheda invece di una riga di tabella.

**Back** torna ai campi come li hai lasciati. **Save N assets** invia tutto in una volta, e
il salvataggio è **tutto o niente**:

- Se ogni asset passa, un messaggio dice quanti asset e quali campi sono stati aggiornati e la
  lista si ricarica. La finestra resta aperta sul riepilogo con un **✓ Saved** verde accanto ai pulsanti
  (**Cancel** diventa **Close**) e la tua selezione resta, così puoi andare **Back** e cambiare
  di nuovo gli stessi asset; il controllo sparisce non appena lo fai.
- Se uno non passa (è stato eliminato nel frattempo, per esempio), **non viene salvato nulla**: il riepilogo resta,
  un banner rosso dice *no asset was changed* e nomina quello che l'ha fermato. Toglilo dalla modifica
  e salva il resto, oppure torna indietro.

Chiudere la finestra senza salvare non cambia nulla e mantiene la tua selezione.
