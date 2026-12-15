# 📎 Spese collegate

Una **spesa collegata** è una **Commissione** o un'**Imposta** che indica per quale transazione è stata pagata: la commissione su un
acquisto, l'imposta trattenuta su un dividendo. Resta una transazione a sé stante, con la propria data, importo e valuta;
il collegamento dice solo a cosa appartiene.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="list-charges-open" alt="L'elenco delle transazioni con le spese di un acquisto aperti sotto: il badge delle 2 spese dopo il suo tipo, e la commissione e l'imposta sotto, ciascuna contrassegnata con ↳" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🎯 Perché collegare una spesa {: #why }

LibreFolio colloca una spesa collegata dove deve stare, qualunque sia la data della spesa:

- collegato a un **acquisto** o a una **vendita**, sui lotti che l'operazione ha aperto o chiuso;
- collegato a un **dividendo** o a un **interesse**, sui lotti che lo hanno generato.

Lo vedi nelle **Commissioni**, nelle **Imposte** e nel **P&L netto** del lotto ([Posizioni](../../dashboard/positions/index.md)). Su un
**Deposito** o un **Prelievo**, che non hanno un asset, il collegamento mantiene la spesa con la sua transazione e la aggiunge
al totale del modulo ([Leggi il totale](form.md#total)).

Una spesa senza collegamento viene collocata in base alla sua data: sulle operazioni di quel giorno o del giorno prima,
oppure distribuita sui lotti di quell'asset che possiedi presso quel broker.

!!! example "Una commissione addebitata due giorni dopo"

    Acquisti 10 azioni il 3 marzo per 1.000,00 EUR. Il broker addebita la commissione di 2,00 EUR il 5 marzo.

    - **Collegata** all'acquisto: i 2,00 EUR vanno sul lotto del 3 marzo. Il suo P&L netto è il guadagno meno 2,00 EUR.
    - **Non collegata**: nessuna operazione il 4 o il 5 marzo, quindi i 2,00 EUR vengono distribuiti su ogni lotto di quell'asset
      che possiedi presso quel broker.

---

## 🧩 Cosa può essere collegato a cosa {: #what-fits }

| | |
|---|---|
| **Spese** | **Commissione** e **Imposta** |
| **Transazioni che possono avere spese** | **Acquisto**, **Vendita**, **Dividendo**, **Interesse**, **Deposito**, **Prelievo**, **Premio** |
| **Devono corrispondere** | Il broker e l'asset (o nessun asset, quando la transazione non ne ha) |
| **Liberi** | La data, la valuta, l'importo e la nota |

Una transazione può avere un numero qualsiasi di spese, di entrambi i tipi. Una spesa appartiene a una sola transazione.

??? info "Righe che non possono essere collegate"

    - **Un lato di un trasferimento o di uno scambio** non può né avere spese né essere una spesa. Separa prima la coppia
      ([Collega o scollega una coppia](../index.md#link-pairs)).
    - **Una spesa senza asset** non può essere collegata a una transazione che ha un asset. Clona la spesa con quell'asset, poi
      collega la copia.

---

## 📥 Spese da un'importazione {: #import }

La maggior parte degli importatori collega da sé ogni commissione e imposta alla rispettiva operazione, al rispettivo dividendo o all'interesse. Nella
revisione dell'importazione una spesa mostra **↳** prima del suo tipo, e la sua transazione mostra **N spese**
([Come importare](../import/how-to/index.md)).

Quando il file del broker non indica a quale transazione appartiene una spesa, la spesa arriva da sola. Collegalo
dall'elenco ([Nell'elenco e nel workspace](list.md#link)). La pagina di ciascun broker indica cosa collega il suo importatore.

Importando di nuovo un file, le sue righe salvate risultano già importate e non viene aggiunto alcun collegamento ad esse:
collega quelle spese dall'elenco allo stesso modo. Quando una coppia non può essere collegata, il pulsante **Collega** in grigio
spiega il perché.

---

## 📚 In questa sezione

- 📝 **[Nel modulo](form.md)** — aggiungi, collega e scollega le spese di una transazione, e leggi il suo totale.
- 📋 **[Nell'elenco e nel workspace](list.md)** — vedi le spese sotto la loro transazione, collega, scollega, elimina.
- ⚠️ **[Quando una modifica rompe un collegamento](changes.md)** — le finestre che chiedono conferma prima che una modifica
  lasci una spesa senza la sua transazione.
