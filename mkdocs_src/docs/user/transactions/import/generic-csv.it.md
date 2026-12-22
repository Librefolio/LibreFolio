# <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6m1.8 18H14v-2h1.8v2m0-3H14v-2h1.8v2m0-3H14V9.8h1.8v4.2M13 9V3.5L18.5 9H13M6 20V4h5v7h7v9H6z"/></svg> Generic CSV

L'importatore **Generic CSV** legge un file CSV che hai preparato tu. Assegna alle sue colonne i nomi
indicati nel [riferimento delle colonne](#column-reference) — almeno `date` e `type` — e LibreFolio le
riconosce dai loro nomi: non c'è nulla da mappare a mano.

## 🎯 Quando usarlo

- Il tuo broker non è nell'[elenco dei broker supportati](index.md).
- Il tuo broker ha cambiato il formato di esportazione e il suo importatore non lo legge ancora.
- Tieni un tuo foglio di calcolo, oppure uno script scrive il CSV per te.

## ⚙️ Come importarlo

1. **Prepara il file.** Salvalo come `.csv` (da Excel, salva una copia come CSV). La sua prima riga
   contiene i nomi delle colonne, come nel [riferimento delle colonne](#column-reference); le altre
   colonne vengono ignorate.
2. **Caricalo** nella **[procedura guidata di importazione](how-to/index.md)** e assegnalo al suo broker.
3. **Controlla il plugin** in **Seleziona file**: se **Generic CSV** non è già scelto, sceglilo
   nella colonna **Plugin** del file.
4. **Analizza e controlla.** Ogni riga diventa una transazione.

!!! tip "Un file per broker — non un file per valuta"

    Ogni riga di un file viene importata nel broker che assegni a quel file, quindi non mescolare mai
    due broker in un unico CSV. Righe in valute diverse possono stare nello stesso file, dato che ogni
    riga porta la propria `currency`; puoi anche dividere la cronologia di un broker in più file, uno
    per anno ad esempio, e importarli insieme.

!!! tip "Più colonne data? Usa la data dell'operazione"

    LibreFolio legge **una sola** colonna data per file, mai due. Se l'intestazione contiene più colonne
    con un nome di data accettato (ad esempio `trade_date` e `settlement_date`, vedi il
    [riferimento delle colonne](#column-reference)), prende **la prima, leggendo da sinistra a destra**,
    e ignora le altre. Una colonna con un altro nome, come `order date`, non viene letta affatto.

    Nella colonna data inserisci la **data dell'operazione**: il giorno in cui è stato effettuato lo
    scambio o la transazione, non il giorno di regolamento o di registrazione, che può arrivare giorni
    dopo. Questo è particolarmente importante quando scrivi il CSV a mano o lo fai scrivere a un'altra
    IA: dille di usare la data dell'operazione e di lasciare fuori dal file le altre date.

### 🧯 Se qualcosa va storto

- **"colonna obbligatoria 'date' non trovata"** (o `type`): la prima riga non ha quella colonna, oppure
  la nomina diversamente. Aggiungila, o rinomina la colonna con un nome accettato, e carica di nuovo il
  file.
- **Manca una riga**: le righe che LibreFolio non riesce a leggere — un tipo sconosciuto, una data in un
  formato sconosciuto, una `currency` vuota — vengono saltate ed elencate tra gli avvisi della fase di
  **analisi**; le righe con un segno sbagliato compaiono come problemi di validazione. Correggile nel
  file e caricalo di nuovo.
- **Il workspace bulk richiede un costo su una riga `ADJUSTMENT`**: inserisci il costo di **una**
  unità, non il valore totale della posizione. Solo una riga che aggiunge unità lo richiede: una che
  rimuove unità (quantità negativa) non richiede alcun valore. Scrivilo invece nel file con la
  [colonna `cost_basis`](#cost-basis) e la domanda non compare.
- **Il workspace bulk richiede un valore su una riga `REWARD`**: inserisci il valore di **una** unità nel giorno in cui
  l'hai ricevuta, non il totale. Scrivilo nel file con la colonna `cost_basis` per saltare la domanda.

### 📅 Formato della data {: #day-month-order }

Una data come `03/04/2025` può significare 3 aprile o 4 marzo, e un anno può essere scritto con due cifre
(`03/04/26`). LibreFolio ti permette di scegliere come l'importatore Generic CSV legge le date dei tuoi
file. La scelta è solo tua: gli altri utenti dello stesso LibreFolio mantengono la propria scelta.

Apri **Impostazioni › Plugin**, trova **Importazioni broker** e imposta il **Formato data**. Ogni opzione
mostra la forma della data e un esempio completo:

| Opzione | Esempio |
|--------|---------|
| `dd/mm/yyyy` (predefinito) | `03/04/2025` = **3 aprile 2025** |
| `mm/dd/yyyy` | `03/04/2025` = **4 marzo 2025**, come si scrive negli Stati Uniti |
| `dd/mm/yy` | `03/04/26` = **3 aprile 2026** |
| `mm/dd/yy` | `03/04/26` = **4 marzo 2026** |
| `yy/mm/dd` | `26/04/03` = **3 aprile 2026** |
| `yyyy-mm-dd` | `2026-04-03` = **3 aprile 2026** |

`dd/mm/yyyy` è il formato con cui LibreFolio ha sempre letto le date, quindi non cambia nulla se non apri
mai l'impostazione. Con `dd/mm/yyyy` e `mm/dd/yyyy`, una data che può essere interpretata in un solo
ordinamento viene sempre letta correttamente: `25/12/2025` è il 25 dicembre, perché non esiste il mese 25.
Con le opzioni a due cifre per l'anno l'ordinamento che hai scelto è l'unico applicato, e `yy` segue la
regola abituale: `00`–`68` sono 2000–2068, `69`–`99` sono 1969–1999. Le date scritte come `2025-12-25`,
`20251225` o `25 Dec 2025` hanno un solo significato e non vengono mai interpretate diversamente.

Una riga la cui data non può essere letta nel formato scelto viene esclusa, e l'analisi lo segnala per
ogni riga (*Riga 4: 25/12/26 non è una data valida nel formato mm/dd/yy…*), indicando dove correggerla:
correggi la data nel file, oppure cambia il **Formato data** in **Impostazioni › Plugin** e premi
**Rianalizza tutto**. Dopo la ventesima riga di questo tipo, una sola nota riporta il numero delle righe
restanti.

!!! tip "Analizza di nuovo il file dopo averlo modificato"

    Un file che hai già analizzato conserva le date con cui è stato letto. Dopo che hai cambiato
    l'impostazione, lo stato del file nel wizard diventa **Obsoleto**: premi **Rianalizza** (oppure
    **Rianalizza tutti**), poi controlla le righe.

---

## 💸 Commissioni e imposte {: #fees-and-taxes }

Una commissione o un'imposta può arrivare già [collegata](../form.md#linked-charges) alla sua operazione, in due modi.

### ➕ In due colonne in più

Scrivi il costo nella colonna `fee` o `tax` della riga dell'operazione, e tieni `amount` solo per l'operazione.

```csv
date,type,quantity,amount,currency,asset,fee,tax,description
2025-01-02,BUY,10,-1000.00,EUR,AAPL,2.00,1.00,Buy with its costs
2025-03-15,DIVIDEND,,20.00,EUR,AAPL,,5.20,Dividend with its withholding
```

L'acquisto riceve una **Commissione** di 2,00 EUR e un'**Imposta** di 1,00 EUR, il dividendo un'**Imposta** di 5,20 EUR, ciascuna con la data,
la valuta e lo strumento della riga. Un segno meno in queste due colonne non cambia nulla: sono sempre costi.

!!! warning "Non contare un costo due volte"

    `amount` non deve includere la commissione né l'imposta. Se il tuo totale le include, toglile prima.

### 🔗 In righe a sé

Per un costo con un'altra data o valuta, scrivi una riga `fee` o `tax` a sé. Dai un nome all'operazione nella
colonna `ref`, e scrivi lo stesso nome nella colonna `parent_ref` del costo.

```csv
date,type,quantity,amount,currency,asset,ref,parent_ref,description
2025-01-02,BUY,5,-500.00,USD,MSFT,order-1,,Buy
2025-01-03,FEE,,-1.50,EUR,,,order-1,Order fee billed the next day
```

??? info "Un costo che resta da solo"

    Un costo viene importato scollegato quando il suo `parent_ref` non indica nessuna riga o ne indica due, una riga che non può avere costi, o una
    riga con un altro strumento. La fase **Analisi** ti avvisa con il numero della riga.

    Ti avvisa anche quando una cella `fee` o `tax` non è un numero, e quando una riga `fee` o `tax` compila quelle
    due colonne: lì non vengono lette.

---

## 💱 Cambio di valuta {: #currency-exchange }

Un cambio di valuta sono due righe di tipo `FX_CONVERSION`: il denaro che esce e il denaro che arriva. Dai a
entrambe lo stesso testo nella colonna `link`, quello che preferisci.

```csv
date,type,amount,currency,link,description
2025-01-03,FX_CONVERSION,-1000.00,EUR,fx-1,Euros sold
2025-01-03,FX_CONVERSION,1090.00,USD,fx-1,Dollars bought
```

Le due righe possono stare lontane nel file. Un `link` che indica una sola riga, o tre, non ne importa nessuna e lo dice
nella fase **Analisi**, con le righe che ha trovato.

??? info "Una commissione su un cambio di valuta"

    Una commissione per il cambio è una riga `FEE` a sé, importata scollegata: un costo non può appartenere a una delle due
    righe di una coppia. Un `parent_ref` che indica una di queste righe riceve lo stesso avviso di ogni costo che resta da solo.

---

## 🧩 Altre colonne {: #more-columns }

Ognuna è facoltativa e solo il suo nome viene letto: non ci sono nomi alternativi.

### 🏷️ Tag {: #tags }

Scrivi i tag di una riga in `tags`, separati da `|` (va bene anche la virgola): `growth|us`. Vengono dopo i due che LibreFolio
aggiunge sempre, `import` e `csv`, e li portano anche la commissione o l'imposta scritte nelle colonne `fee` e `tax` della riga.

### 📈 Costo di carico {: #cost-basis }

Per un `ADJUSTMENT` che aggiunge unità, o un `REWARD`, scrivi il costo di **una** unità in `cost_basis`: la domanda nel
workspace bulk non compare. La sua valuta è `cost_basis_currency`, oppure la `currency` della riga quando è vuota.
Un costo di `0` è un costo: un regalo ricevuto a 0.

`cost_basis_mode` è vuoto o `manual` per tenere il costo che hai scritto. Con `auto` o `auto-detail` LibreFolio calcola
il costo da sé quando salva. Qualsiasi altra parola lascia fuori la riga, e lo stesso fa un `cost_basis` che non è un numero.

### 🔎 L'asset in tre colonne {: #asset-columns }

`asset` indovina se il suo testo è un ISIN, un simbolo o un nome. Quando sai quale, dillo:
`asset_isin`, `asset_symbol` e `asset_name` riempiono ciascuno il suo campo come scritto, così `VWCE.DE` resta un simbolo. Le righe con lo stesso
ISIN, o altrimenti lo stesso simbolo, o altrimenti lo stesso nome, sono un solo asset.

!!! example "Un file che usa le nuove colonne"

    ```csv
    date,type,quantity,amount,currency,asset_isin,asset_symbol,asset_name,tags,cost_basis,cost_basis_currency
    2025-01-10,BUY,10,-1500.00,USD,US0378331005,AAPL,Apple Inc.,growth|us,,
    2025-02-01,ADJUSTMENT,5,,EUR,,VWCE.DE,Vanguard FTSE All-World,gift,40.00,EUR
    ```

---

## 🔄 Convertire un report personalizzato

Se i tuoi dati provengono da un altro strumento, un breve script può convertirli in un Generic CSV. La
**[specifica tecnica del Generic CSV](../../../developer/backend/brim/generic_csv.md)** descrive il
formato in dettaglio — segni, quale tipo usare e quando, esempi svolti. Puoi incollarla in un assistente
IA (ChatGPT, Claude, Gemini…) insieme ad alcune righe di esempio del tuo file e chiedere lo script.

---

## 📋 Riferimento delle colonne {: #column-reference }

Queste sono le colonne che LibreFolio riconosce in un file Generic CSV. I nomi delle colonne non
distinguono maiuscole e minuscole, e gli spazi che li circondano vengono ignorati.

| Colonna | Obbligatoria? | Alias accettati | Descrizione |
|--------|-----------|-----------------|-------------|
| **`date`** | ✅ Sempre | `data`, `settlement_date`, `value_date`, `trade_date`, `fecha`, `datum`, `transaction_date`, `exec_date` | Data della transazione |
| **`type`** | ✅ Sempre | `tipo`, `transaction_type`, `operation`, `operazione`, `action`, `azione`, `trans_type`, `op_type` | Tipo di transazione — vedi i valori qui sotto |
| **`quantity`** | Obbligatoria per BUY/SELL/ADJUSTMENT | `quantità`, `qty`, `shares`, `azioni`, `units`, `unità`, `amount_shares`, `num_shares` | Numero di unità. **Negativo per SELL, positivo per BUY.** |
| **`amount`** | Obbligatoria per la maggior parte dei tipi | `importo`, `value`, `cash`, `cash_amount`, `total`, `totale`, `net_amount`, `gross_amount`, `price` | Impatto sulla liquidità. **Negativo quando la liquidità esce, positivo quando entra.** Vuoto per ADJUSTMENT. |
| **`currency`** | Facoltativa (valore predefinito: EUR) | `valuta`, `ccy`, `curr`, `currency_code`, `divisa`, `währung` | Codice valuta ISO 4217. EUR si applica solo quando il file non ha una colonna valuta: se ce l'ha, compilala su ogni riga con un `amount`, altrimenti quella riga viene saltata. |
| **`asset`** | Obbligatoria per BUY/SELL/DIVIDEND/ADJUSTMENT/REWARD | `symbol`, `ticker`, `isin`, `asset_id`, `instrument`, `strumento`, `security`, `titolo`, `name`, `nome` | Ticker, ISIN o una stringa di nome coerente per asset non quotati |
| **`description`** | Facoltativa | `descrizione`, `notes`, `memo`, `note`, `details`, `dettagli`, `comment`, `commento` | Note di testo libero |
| **`fee`** | Facoltativa | — | Una commissione pagata per l'operazione della riga ([Commissioni e imposte](#fees-and-taxes)) |
| **`tax`** | Facoltativa | — | Un'imposta pagata per l'operazione della riga |
| **`ref`** | Facoltativa | — | Un nome che dai a un'operazione |
| **`parent_ref`** | Facoltativa | — | Su una riga `fee` o `tax`: il `ref` della sua operazione |
| **`link`** | Su `FX_CONVERSION` | — | Lo stesso testo sulle due righe di un [cambio di valuta](#currency-exchange) |
| **`tags`** | Facoltativa | — | I [tag](#tags) della riga, separati da `\|` |
| **`cost_basis`** | Facoltativa | — | Il costo di una unità di un `ADJUSTMENT` in entrata o di un `REWARD` ([Costo di carico](#cost-basis)) |
| **`cost_basis_currency`** | Facoltativa | — | La sua valuta; la `currency` della riga quando è vuota |
| **`cost_basis_mode`** | Facoltativa | — | `auto`, `auto-detail` o `manual` |
| **`asset_isin`**, **`asset_symbol`**, **`asset_name`** | Facoltativa | — | Gli identificatori dell'asset, [letti come scritti](#asset-columns) |

??? info "Un testo che comincia con `=`, `+`, `-` o `@`"

    Scrivi un apostrofo davanti, così un foglio di calcolo non lo esegue come formula: `'=note`. L'importazione toglie
    un apostrofo. I file di [Scarica i miei dati](../../settings/profile/index.md#your-data) ce l'hanno già.

### 🏷️ Valori `type` validi

`BUY` · `SELL` · `DIVIDEND` · `INTEREST` · `DEPOSIT` · `WITHDRAWAL` · `FEE` · `TAX` · `ADJUSTMENT` · `REWARD` · `FX_CONVERSION`

Un `REWARD` è un premio ricevuto in unità di un asset (staking, airdrop): una `quantity` positiva, nessun `amount`. Viene
letto anche come `reward`, `rewards`, `staking`, `staking reward`, `airdrop` o `premio`.

!!! warning "Non supportati: TRANSFER e CASH_TRANSFER"

    Ciascuno è una coppia di righe tra due broker, e un file è un solo broker: tali righe vengono lasciate fuori con un avviso.
    Importa i due lati come righe singole, una in ciascun broker (`ADJUSTMENT`, oppure `WITHDRAWAL` e `DEPOSIT`), e collegali
    poi con i suggerimenti del workspace bulk.

---

## 🔗 Correlati

- 🧙 **[Come importare](how-to/index.md)** — la procedura guidata di importazione, passo per passo
- 🏦 **[Broker supportati](index.md)** — verifica prima se il tuo broker ha un proprio importatore
- 🛠️ **[Specifica tecnica del Generic CSV](../../../developer/backend/brim/generic_csv.md)** — il formato completo, per script e sviluppatori
