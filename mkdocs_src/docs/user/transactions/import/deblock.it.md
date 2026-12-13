# <img src="https://www.deblock.com/favicon.ico" alt=""> Deblock

!!! warning "Alpha — costruito con un utente, in fase di rifinitura"

    Questo plugin è una **prima versione**, costruita insieme a un utente che ci ha condiviso la struttura del vero export e ci sta aiutando a rifinirla. Controlla ogni riga importata; qualsiasi segnalazione ci aiuta a migliorare il plugin o la guida su come ottenere l'export.

Deblock ti offre un conto con un IBAN e, accanto, un wallet crypto in self-custody. In LibreFolio i due sono **un unico broker**: crea un solo broker Deblock e importa lì i suoi file.

## 📥 Come esportare {: #export }

LibreFolio legge l'export delle **transazioni crypto** di Deblock: un file **CSV** che copre un mese, disponibile una volta chiuso quel mese. Scarica il file di ogni mese che ti interessa e caricalo in LibreFolio. Per il flusso di importazione passo passo, vedi la **[Guida all'importazione](how-to/index.md)**.

LibreFolio riconosce il file dalle sue colonne (`External ID`, `Transaction Timestamp`, `Timezone`, `Transaction Type`, `Transaction Description`, `Amount Sent`, `Currency Sent`, `Amount Received`, `Currency Received`, `Processing Fee Amount`…), non dal suo nome.

## 📝 Cosa viene importato {: #imported }

| Riga nel file (`Transaction Type` / `Transaction Description`) | In LibreFolio |
|---|---|
| `Deposit` / `crypto transfer in` — monete ricevute da un altro wallet | Una **rettifica** in entrata della moneta: la quantità ricevuta, senza liquidità. |
| `Trade` / `onramp` — euro (o un'altra valuta) inviati, una moneta ricevuta | Un **acquisto** della moneta: la quantità è `Amount Received`, la liquidità è `Amount Sent`, entrambe come indicate nel file. |
| La `Processing Fee` e la `Gas Fee` di un `onramp`, nella valuta pagata | Una **commissione** ciascuna, collegata all'acquisto della stessa riga. |

La descrizione di ogni transazione termina con l'`External ID` della riga, così puoi ritrovarla nel file.

Le righe indicano la moneta solo con il suo ticker (`BTC`, `ETH`, `SOL`…): LibreFolio la abbina a un asset della tua libreria quando ce n'è esattamente uno compatibile; altrimenti scegli tu l'asset nel pannello **Risolvi Asset** (vedi [Mappatura asset](index.md#asset-mapping)).

## 🚧 Non ancora importato {: #not-yet }

Il plugin legge solo ciò che è stato visto finora in un vero export Deblock. Queste righe sono **escluse**:

- i prelievi (per esempio `Withdrawal` / `crypto transfer out`: monete inviate a un altro wallet);
- le vendite di una moneta per tornare a euro;
- lo staking tramite Kamino;
- i metalli preziosi, o una valuta ricevuta al posto di una moneta;
- una commissione pagata in una valuta diversa da quella dell'acquisto (in una moneta, per esempio), o una commissione su un deposito: qui viene esclusa l'**intera riga**, acquisto compreso;
- qualsiasi altro tipo di riga.

Sono elencate negli avvisi di importazione, in un avviso di colore ambra con le righe del file e un link per aprire una issue su GitHub. Ti chiediamo di farlo: con un file reale (anonimizzato) possiamo aggiungerle. Nel frattempo, aggiungile a mano.

## 🕛 Date {: #dates }

Il file scrive ogni istante in UTC (per esempio `2026-10-01T22:05:00Z`), e la sua colonna `Timezone` indica il fuso orario dell'export. LibreFolio registra la riga nel **giorno di quell'istante in quel fuso orario**: con `Europe/Paris`, l'esempio sopra è il 2 ottobre; con `UTC`, è il 1° ottobre.

Una riga con `Timezone` vuoto o sconosciuto a LibreFolio (non ne indovina mai uno), oppure il cui giorno è successivo a oggi, non viene importata: è elencata nel secondo avviso di colore ambra, quello per le righe che non possono essere lette.

## 🔢 Numeri {: #numbers }

Il separatore decimale del file non è ancora stato confermato: LibreFolio presuppone un **punto** (`100.00`). Un importo con una virgola, uno spazio o un simbolo di valuta non viene interpretato automaticamente: la riga è elencata tra quelle che non possono essere lette, con lo stesso link per aprire una issue. Se il tuo file scrive `100,00`, segnalacelo.

## 📝 Note {: #notes }

- Il plugin è stato costruito dalle colonne e dai tipi di riga di un vero export mensile, senza i suoi numeri: il primo file reale potrebbe mostrare qualcosa di nuovo, e le righe insolite potrebbero non essere ancora coperte.
- Qualcosa non va? Per favore [apri una issue](https://github.com/Librefolio/LibreFolio/issues) con un file di esempio anonimizzato.

## 🔗 Riferimenti per sviluppatori {: #developer-reference }

→ [Deblock Provider — Dettagli di implementazione](../../../developer/backend/brim/providers_list.md)
