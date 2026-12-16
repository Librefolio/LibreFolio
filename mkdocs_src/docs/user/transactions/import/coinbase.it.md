# <img src="https://www.coinbase.com/favicon.ico" alt=""> Coinbase

!!! info "Beta"

    Questo plugin è in **Beta** — testato con file di esempio, ma potrebbero esserci casi limite.

## 📥 Come Esportare

Per esportare l'estratto conto delle tue transazioni da Coinbase:

1. Accedi al tuo [account Coinbase](https://www.coinbase.com).
2. Clicca sulla tua immagine del profilo nell'angolo in alto a destra, quindi seleziona **Taxes** o **Statements**.
3. Nella sezione **Reports**, individua **Transaction History**.
4. Clicca su **Generate Report**, seleziona **CSV** come tipo di file e scegli l'intervallo di date desiderato.
5. Una volta che il report è pronto, scarica il file CSV sul tuo computer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Coinbase Taxes/Reports - Generate Transaction History CSV report] -->
</div>

## ⚠️ Errori Comuni

!!! warning "Tipo di Report Errato"

    Assicurati di scaricare il report **Transaction History**. Altri report (come Tax Statements, Balance Summaries o report specifici dell'Asset Ledger) hanno una struttura diversa e non verranno analizzati correttamente.

!!! warning "Conversioni USD/EUR"

    Il parser di Coinbase elabora operazioni di trading di criptovalute, acquisti, vendite e commissioni. Assicurati che la valuta di visualizzazione del tuo account coincida con la valuta principale del tuo portafoglio LibreFolio per evitare discrepanze FX.

## 📝 Note

- Importa acquisti, vendite e premi. Le righe **Send** e **Receive** vengono saltate: sono trasferimenti tra wallet, non operazioni.
  Le righe **Convert** (una moneta scambiata con un'altra) vengono escluse, con un avviso: inseriscile a mano.
- Una commissione nella colonna `Fees and/or Spread` è una riga **Commissione** [collegata all'acquisto, alla vendita o al premio della sua riga](../form.md#linked-charges).
  L'importo di un'operazione è senza la commissione: insieme alla commissione dà il `Total (inclusive of fees and/or spread)` del file.
- Il **reddito da staking, il reddito da ricompense e le ricompense per l'apprendimento** vengono importati come transazioni **Premio**: le unità che hai ricevuto,
  senza denaro, al valore che Coinbase indica nella colonna `Subtotal` (il valore di una unità è `Subtotal` ÷ quantità).
  Quel valore è sia il loro costo di acquisto sia il tuo reddito.
- La valuta di ogni riga è quella della colonna `Price Currency`; una riga con un importo e senza valuta viene lasciata fuori, con un avviso. I simboli €, $ e £ vengono
  tolti dagli importi.

??? info "Dati da una versione precedente"

    I premi importati con una versione precedente sono transazioni **Rettifica**. Reimportando il loro file, ogni
    premio viene segnato come probabile duplicato di quella riga e lasciato non selezionato: nulla viene conteggiato due volte.

    Un acquisto o una vendita può includere la commissione nell'importo e avere anche una riga **Commissione** per la
    stessa commissione, che così viene contata due volte. Elimina quelle transazioni e importa di nuovo il file.

## 🔗 Riferimento per Sviluppatori

→ [Coinbase Provider — Dettagli di Implementazione](../../../developer/backend/brim/providers_list.md)
