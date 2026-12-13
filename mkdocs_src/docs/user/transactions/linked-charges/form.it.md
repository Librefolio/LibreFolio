# 📝 Spese collegate nel modulo

Il [modulo della transazione](../form.md) mostra i collegamenti di una transazione e di una spesa. Li modifichi
nel [workspace bulk](../bulk-workspace.md); **Salva tutto** li scrive insieme al resto. Una transazione aperta
dall'elenco è in sola lettura: ne vedi i collegamenti e ti sposti tra essi.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-charges" alt="Il modulo di un Acquisto con la sua Commissione e la sua Imposta elencate sotto Spese collegate, e la riga Addebito totale che le somma all'importo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💳 Aggiungere le spese di una transazione {: #add }

Il modulo di una transazione di tipo **Acquisto**, **Vendita**, **Dividendo**, **Interesse**, **Deposito** o
**Prelievo** ha una sezione **Spese collegate**.

1. Fai clic su **+ Commissione** o **+ Imposta**.
2. Digita l'importo. È nella valuta della transazione, a meno che tu non ne scelga un'altra.
3. Aggiungi una nota se vuoi, ad esempio *Tobin tax*.
4. Fai clic su **Applica**, poi su **Salva tutto**.

La nuova spesa eredita broker, asset e data dalla transazione. Una spesa senza importo mostra *Inserisci l'importo
di questa spesa*, e **Applica** resta in attesa.

Per collegare una spesa che hai già, fai clic su **Collega una spesa esistente…**. Elenca le Commissioni e le Imposte
dello stesso broker e dello stesso asset che non sono ancora collegate. Nel workspace elenca anche le righe non ancora
salvate, indicate con il numero di riga, e le spese che hai scollegato lì; esclude una riga contrassegnata per
l'eliminazione o collegata a un'altra transazione. Scegliere una riga la sposta sotto questa transazione: non viene mai
copiata.

!!! example "Un acquisto con una commissione e un'imposta"

    Compri azioni per 1.000,00 EUR. Il broker applica una commissione di 2,00 EUR e un'imposta di transazione di 1,00 EUR.

    Aggiungi **+ Commissione** con *2,00* e **+ Imposta** con *1,00*. Sotto l'elenco il modulo mostra **Addebito totale 1.003,00 EUR**.

---

## 🧮 Leggere il totale {: #total }

Sotto le spese, una riga in sola lettura li somma:

| Transazione | Riga | Somma |
|---|---|---|
| **Acquisto**, **Prelievo** | **Addebito totale** | l'importo più le sue spese |
| **Vendita**, **Dividendo**, **Interesse**, **Deposito** | **Netto incassato** | l'importo meno le sue spese |

C'è una cifra per valuta: una spesa in un'altra valuta non viene mai convertita. Nell'esempio sopra, un'imposta di
1,00 USD mostrerebbe **1.002,00 EUR** e **1,00 USD**.

---

## 🔗 Collegare una spesa alla sua transazione {: #link }

Il modulo di una **Commissione** o di un'**Imposta** ha una sezione **Collegamento**: la transazione a cui appartiene,
con il suo tipo, numero, data e importo.

- **Collega a una transazione…** compare su una spesa senza collegamento. Scegli una transazione dello stesso broker e
  dello stesso asset. La sezione mostra *Sarà collegata al salvataggio*; **Annulla** rimuove la scelta.
- Nel workspace l'elenco contiene anche le righe non ancora salvate, indicate con il numero di riga, ad esempio
  *riga 3*. Esclude le transazioni che hai contrassegnato per l'eliminazione o modificato lì. Una volta collegate,
  la spesa e quella nuova transazione mantengono lo stesso broker e lo stesso asset.

---

## ✂️ Scollegare o eliminare una spesa {: #unlink }

- **Scollega** toglie una spesa dalla sua transazione. Resta una transazione a sé stante.
- **Elimina** lo elimina. Una spesa che stai ancora digitando ha solo **Elimina**.

Entrambi si trovano in **Spese collegate** sulla transazione, mentre **Scollega** è anche in **Collegamento**,
sulla spesa. Nulla viene salvato prima di **Salva tutto**.

---

## 👁️ Spostarsi tra una transazione e le sue spese {: #open }

Il comando **Apri** (l'occhio), su una spesa o sulla sua transazione in **Collegamento**, mostra l'elemento nella stessa
finestra. Passando da una spesa alla sua transazione, la spesa viene evidenziato nell'elenco. Se hai modificato
qualcosa, il modulo chiede prima se scartare le modifiche.

Dall'elenco delle Transazioni, la finestra resta in sola lettura. Nel workspace, **Apri** inoltre:

- inserisce quella transazione come riga, pronta per la modifica. Inserirla non è una modifica: chiudere il
  workspace in seguito non chiede nulla;
- chiede prima se ripristinare una transazione contrassegnata per l'eliminazione;
- consente di spostarsi tra le righe non ancora salvate.

---

## 🔗 Correlati

- 📎 **[Spese collegate](index.md)** — cosa sono e perché collegarli
- 📋 **[Nell'elenco e nel workspace](list.md)** — collegare e scollegare più righe contemporaneamente
- ⚠️ **[Quando una modifica rompe un collegamento](changes.md)** — cambiare il tipo, il broker o l'asset di una riga
  collegata
