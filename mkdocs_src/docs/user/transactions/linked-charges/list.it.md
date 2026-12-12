# 📋 Spese collegate nella lista e nel workspace

La [Lista Transazioni](../index.md), la scheda **Transazioni** di un broker e il
[workspace bulk](../bulk-workspace.md) mostrano le spese sotto la loro transazione e permettono di collegarle, scollegarle ed eliminarle
dalla barra di selezione. I gesti sono gli stessi; ciò che cambia è quando vengono salvati:

| Gesto | Lista Transazioni, scheda **Transazioni** del broker | Workspace bulk |
|---|---|---|
| **Collega**, **Scollega** | Subito, dopo una finestra di conferma | Con **Salva Tutto** |
| **Elimina** | Apre il workspace; si salva con **Salva Tutto** | Con **Salva Tutto** |

---

## 👁️ Vedere le spese {: #see }

Clicca il badge **N spese** di una transazione per aprire o chiudere le sue spese. Il workspace le raggruppa allo stesso modo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open" alt="La lista Transazioni con le spese di un Acquisto aperte sotto: il badge 2 spese dopo il suo tipo, e sotto la Commissione e l'Imposta, ciascuno contrassegnato con ↳" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Nella lista:

- il 🔗 di una spesa ti porta alla sua transazione;
- il pulsante nell'intestazione della colonna **Tipo** apre o chiude le spese di ogni transazione della pagina;
- le spese aperte non occupano spazio nella pagina: una pagina da 10 righe mostra sempre 10 transazioni;
- ordina la tabella, o filtrala per tipo, e ogni spesa diventa una riga a sé, sempre contrassegnata con **↳**.

---

## 🔗 Collegare spese a una transazione {: #link }

1. Seleziona **una** transazione e le spese che le appartengono.
2. Clicca **Collega** nella barra di selezione.
3. Controlla cosa diventano le righe e clicca **Collega**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="charges-link-modal" alt="La finestra Collega: l'Acquisto e la Commissione non collegata così come sono e, più in basso, l'Acquisto con la Commissione sotto di esso, come saranno dopo il collegamento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Quando la selezione non può essere collegata, il pulsante è in grigio. Toccalo, o raggiungilo con la tastiera, per leggere
il motivo: una spesa su un altro broker o con un altro asset, metà di una coppia, una spesa già collegata altrove, due transazioni.

Nel workspace puoi collegare anche righe non ancora salvate; la finestra le indica per riga, ad esempio *riga 3*.

---

## ✂️ Scollegare le spese {: #unlink }

1. Seleziona le spese da separare. Selezionare una transazione non seleziona le sue spese.
2. Clicca **Scollega** nella barra di selezione. Il suo numero indica quante delle righe selezionate sono spese collegate.
3. Nella lista, una finestra mostra ogni spesa e la sua transazione: clicca **Scollega**. Nel workspace le spese vengono
   scollegate subito, nella bozza.

Ogni spesa resta una transazione a sé stante.

Nel workspace una spesa salvata che scolleghi mostra **era sotto #id**: cliccalo per saltare alla sua vecchia transazione. La
riga di quella transazione mostra **perde N spese**.

---

## 🗑️ Eliminare una transazione con spese {: #delete }

Quando elimini una transazione le cui spese non sono tutte nella tua selezione, prima compare una finestra:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="charges-delete-modal" alt="La finestra che compare prima di eliminare un Acquisto con due spese: l'Acquisto con la sua Commissione e la sua Imposta, con Annulla, Tieni le spese ed Elimina tutto (3)" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Tieni le spese** — restano, come transazioni a sé stanti;
- **Elimina tutto (N)** — le spese vengono eliminate con essa; N comprende la transazione e le sue spese.

Dalla lista entrambe le scelte aprono il workspace con le righe contrassegnate, e nulla cambia prima di **Salva Tutto**.
**Annulla** non apre nulla. Nel workspace, **Ripristina** sulla transazione riporta indietro anche le sue spese.

!!! example "Eliminare un acquisto inserito due volte"

    Hai registrato lo stesso Acquisto di 1.000,00 EUR due volte, ogni registrazione con una Commissione di 2,00 EUR. Elimina la copia e scegli
    **Elimina tutto (2)**: la copia e la sua Commissione vengono eliminate, l'originale e la sua Commissione restano.

---

## 🧬 Clonare una transazione con spese {: #clone }

**Clona** copia anche le spese di una transazione, collegate alla copia. Clonare una spesa da sola dà una copia non collegata, senza alcun collegamento. Finché la copia e le sue spese sono tutte nuove, condividono broker e asset: se ne modifichi uno, gli altri si aggiornano.

---

## 🔗 Correlati

- 📎 **[Spese collegate](index.md)** — cosa sono e perché collegarli
- 📝 **[Nel modulo](form.md)** — le spese di una singola transazione
- ⚠️ **[Quando una modifica rompe un collegamento](changes.md)** — cosa chiede il workspace prima che un collegamento vada perso
