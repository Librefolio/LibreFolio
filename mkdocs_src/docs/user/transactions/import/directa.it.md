# <img src="https://www.directa.it/favicon.ico" alt=""> Directa SIM

## 📥 Come Esportare

LibreFolio supporta sia il formato **CSV** sia **XLSX** (Excel) esportati da Directa SIM. Gli screenshot qui sotto sono da desktop, ma i passaggi sono simili anche da mobile.

### Step 1 — Apri la lista movimenti

Accedi a [Directa](https://www.directatrading.com) e clicca sulla scheda **CONTO** (❶). Poi clicca sull'icona filtro/movimenti a sinistra (❷) e seleziona il periodo di tempo desiderato — es. **6M** (❸).

![Directa SIM — scheda CONTO, lista movimenti, selettore periodo](../../../static/broker-guides/directa/Directa_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Step 2 — Esporta in CSV o Excel

Clicca sull'icona di esportazione (l'icona del foglio di calcolo con la **X** verde) in cima alla tabella. Nella finestra che si apre, seleziona **File separato da virgole (csv)** (oppure l'opzione Excel) e clicca su **ESTRAI**.

![Directa SIM — finestra di esportazione, opzione CSV selezionata](../../../static/broker-guides/directa/Directa_2.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Salva il file e importalo in LibreFolio. Se scegli il CSV, non aprirlo né risalvarlo in Excel prima, perché potrebbe alterare la formattazione dei numeri.

## 📝 Note

- Supporta operazioni su azioni, obbligazioni ed ETF, dividendi, imposte (ritenute fiscali) e commissioni di transazione.
- Importa anche le cedole obbligazionarie (*Cedola*) come **Interesse**, le righe *Coupon* come **Dividendo**, i versamenti (*Conferimento*, *Bonifico*) come **Deposito** e i prelievi (*Prelievo*) come **Prelievo**.
- **Addebiti collegati alla loro operazione.** Ogni addebito è [collegato](../form.md#linked-charges) all'unica riga per cui è stato pagato:
    - una commissione (*Commissioni*) o una Tobin tax, all'acquisto o alla vendita con lo stesso riferimento ordine (*Riferimento ordine*);
    - una ritenuta con etichetta «Rit.…» e un riferimento ordine, come «Rit. etf», alla vendita di quell'ordine;
    - una ritenuta con etichetta «Rit.…» senza riferimento ordine, come «Rit.cedola obb.» o «Rit.provento etf», al dividendo o alla cedola della stessa data e dello stesso titolo.

    Senza una riga di questo tipo, o con più di una, l'addebito resta una **Commissione** o un'**Imposta** a sé, come l'imposta di bollo (*Bollo*) e le altre imposte. Addebiti già salvati senza collegamento: [Spese da un'importazione](../linked-charges/index.md#import).
- **«Rit.provento etf» è un'Imposta**, collegata al suo dividendo come sopra.
- Sono supportati sia il formato **CSV** sia **XLSX** (Excel) — non ods.
- Le operazioni del conto sono denominate in EUR.
- Le righe che LibreFolio non riesce a leggere (troppe poche colonne, una data che non capisce, un tipo di operazione mancante o sconosciuto) non vengono importate: sono elencate in un avviso ambra durante l'importazione, con un link per aprire una issue su GitHub.
- L'esportazione copre fino a 3.000 righe per file. Per storici più lunghi, esporta più periodi e importali in sequenza.

??? info "Dati di una versione precedente"

    Una riga «Rit.provento etf» importata da una versione precedente è un dividendo con importo positivo. Elimina una volta quei dividendi e importa di nuovo il file: l'**Imposta** arriva come riga a sé, perché il suo dividendo è già salvato, e puoi collegarla dalla barra di selezione.

## 🚧 Limitazioni note

- **Altre ritenute senza riferimento ordine.** Il collegamento di una ritenuta al suo dividendo o alla sua cedola per data e titolo è stato verificato su estratti reali solo per «Rit.cedola obb.» e «Rit.provento etf». Un'altra etichetta «Rit.…» senza riferimento ordine segue la stessa regola, ma non è ancora stata vista in un'esportazione reale: controllala nell'anteprima dell'importazione.
- **Qualcosa non va?** [Apri una issue](https://github.com/Librefolio/LibreFolio/issues) con un file di esempio anonimizzato.

