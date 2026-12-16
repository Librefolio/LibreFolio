# <img src="https://cdn.prod.website-files.com/66289cd2c30bc8d40bd60733/66f526a076ad61485c78771c_favicon.png" alt=""> Freetrade

!!! info "Beta"

    Questo plugin è in fase **Beta** — testato con file di esempio, ma potrebbero esserci casi limite.

## 📥 Come Esportare

Per esportare l'estratto conto delle transazioni da Freetrade:

1. Apri l'**app Freetrade** sul tuo dispositivo mobile (o accedi al portale web se disponibile).
2. Tocca l'icona del tuo **Account** nell'angolo in alto.
3. Scorri verso il basso e seleziona **Activity**.
4. Tocca il pulsante **Export** (solitamente rappresentato da un'icona di download o condivisione nell'angolo in alto).
5. Seleziona **CSV** come formato, scegli l'intervallo di date ed esporta il file. Trasferisci il file sul tuo computer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Freetrade App - Account Activity Export CSV view] -->
</div>

## ⚠️ Errori Comuni

!!! warning "Formato di Esportazione"

    Assicurati di richiedere l'esportazione **CSV** grezza. I PDF o le copie di schermate delle transazioni non supereranno la validazione.

## 📝 Note

- Broker con sede nel Regno Unito.
- Supporta operazioni su azioni ed ETF, dividendi, interessi sulla liquidità (`INTEREST_FROM_CASH`, importati come transazione Interesse), depositi di liquidità e prelievi.
- In un acquisto o una vendita, lo `Stamp Duty` diventa un'**Imposta** e il `FX Fee Amount` una **Commissione**, ciascuno [collegato all'operazione](../form.md#linked-charges) e indicato nella descrizione. La liquidità dell'operazione è il `Total Amount` del file senza di essi. Vale da questa versione in poi: le transazioni importate prima non vengono modificate.
- Un dividendo nella valuta del tuo conto, con imposta trattenuta, viene importato lordo, con una riga **Imposta**
  [collegata](../form.md#linked-charges), anche quando l'imposta ne assorbe tutto l'importo. Entrambe le cifre sono quelle del file.
- Un dividendo pagato in un'altra valuta è il `Total Amount` che hai ricevuto, al netto dell'imposta, senza riga Imposta.
- Un'**azione gratuita** (`FREESHARE_ORDER`) viene importata come transazione **Premio**: l'azione che hai ricevuto, senza liquidità, al
  `Price per Share in Account Currency` del file. Quel valore è sia il suo costo di acquisto sia il tuo reddito. Se quel
  prezzo è vuoto, il valore resta a te: la riga riceve un todo bloccante che chiede il valore di una singola unità nel giorno in cui
  è stata ricevuta, e non viene importata finché non lo inserisci.
- Una riga con un importo e senza valuta viene lasciata fuori, con un avviso: la valuta non viene mai indovinata.
- Pieno supporto multi-valuta per asset in GBP, EUR e USD.

??? info "Dati di una versione precedente"

    Un dividendo nella valuta del conto può essere l'importo netto, senza riga **Imposta**. La liquidità è corretta. Per avere le righe separate, elimina quelle transazioni e importa di nuovo il file:
    importare lo stesso periodo senza eliminarle aggiunge quelle operazioni una seconda volta.
