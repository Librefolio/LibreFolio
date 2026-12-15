# 📥 <img src="https://danskebank.fi/favicon.ico" alt=""> Danske Bank

!!! warning "Alpha — sviluppata con il contributo di un utente, in fase di rifinitura"

    Questo plugin è una **prima versione**, creata a partire dagli export di un singolo conto, condivisi nella
    [issue #26](https://github.com/Librefolio/LibreFolio/issues/26). Controlla ogni riga importata. Se i tuoi file
    hanno un aspetto diverso, o una riga viene importata in un modo che sembra sbagliato, apri una nuova issue e
    menziona la #26.

LibreFolio importa il **conto di risparmio azionario** (*osakesäästötili*) di **Danske Bank Finland**. La banca lo suddivide in **due export**, e nessuno dei due è sufficiente da solo:

- i **movimenti titoli** (XLSX): operazioni, dividendi e scissioni, con quantità e prezzi — ma nessun deposito, prelievo o saldo;
- l'**estratto del conto** (CSV): ogni movimento di cassa e il saldo — ma nessuna quantità.

Quindi li carichi **insieme**: LibreFolio li legge come un unico **set di report**, abbina ogni operazione al suo pagamento e verifica i relativi saldi con quelli della banca.

---

## 📤 Cosa esportare {: #what-to-export }

| Export (nome in LibreFolio) | Dove in eBanking | Formato | Quanto indietro |
|:--|:--|:--|:--|
| **Movimenti titoli** (`Transactions.xlsx`) | **Sijoitukset → Tapahtumat** | XLSX | al massimo **un anno** per export |
| **Estratto del conto** | le transazioni del conto di cassa del tuo conto di risparmio azionario | CSV | fino a **cinque anni** |

- Movimenti titoli: l'**intero anno** che la banca consente.
- Estratto del conto: lo stesso periodo, a partire dal giorno precedente, e idealmente **qualche giorno oltre** la sua fine — le operazioni vengono pagate alcuni giorni lavorativi dopo essere state effettuate.
- L'estratto del conto deve essere il **CSV** dei movimenti del conto, con le colonne `Pvm`, `Saaja/Maksaja`, `Määrä`, `Saldo` e `Tila` (e `Tarkastus`), separate da `;`. Mantieni `Saldo`: LibreFolio lo confronta con la propria cassa.
- Importa i file **così come scaricati**, senza salvarli di nuovo in Excel.

---

## 🧺 Carica entrambi i file insieme

1. Apri la **[Procedura guidata di importazione](../how-to/index.md)**, trascina **entrambi** i file in **Carica**, assegnali al tuo broker Danske Bank e fai clic su **Avanti: Seleziona file**.
2. In **Seleziona file**, i due file formano **una sola scheda**, già spuntata: verifica che indichi **Completo**.
3. Fai clic su **Analizza**: LibreFolio unisce i due file in un unico **file combinato**. Il suo dettaglio, **Abbinamento titoli ↔ cassa**, mostra come le operazioni sono state abbinate ai loro pagamenti e perché qualche riga è stata esclusa.
4. Prosegui come al solito fino a **Importa N transazioni**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-card" alt="Scheda del set Danske Bank in Seleziona file" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-pairing" alt="Abbinamento titoli ↔ cassa, nel dettaglio Analizza del set" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Anche i file caricati insieme dalla pagina [File](../../../files/index.md#broker-reports) o dai **Report caricati** di un broker formano un set.

### 🧩 Se manca un file

- **Hai trascinato un solo file?** **Avanti: Seleziona file** ti mantiene su **Carica**, indicando l'export mancante e il suo periodo. Trascinalo lì: si unisce allo **stesso set**.
- **Vuoi proseguire senza?** La scheda mostra **Manca un file** e offre **Carica il file mancante**. Nel frattempo il set spuntato blocca **Analizza**: togli la spunta al set per importare prima gli altri file.
- **I file caricati in momenti diversi non si uniscono mai.** Carica di nuovo quello mancante con **Carica il file mancante** sulla scheda giusta, poi elimina la copia solitaria precedente.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-missing" alt="Scheda del set con Manca un file e Carica il file mancante" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔀 Come viene letto il set {: #how-the-set-is-read }

Normalmente non c'è nulla da cambiare: **Letto come**, nell'intestazione della scheda, mostra **Danske Bank (rilevato)**.

- **Un file che non appartiene al set**, come un estratto di un altro conto: scegli **Rimuovi dal set** nel suo menu **⋮**. Si sposta sotto **Altri file di questo broker**; per rimetterlo a posto, scegli *Danske Bank* nella sua colonna **Plugin** lì.
- **Un set spuntato solo in parte** (la sua casella mostra un trattino) blocca **Analizza**: fai clic sulla casella per spuntarlo per intero o toglierne la spunta.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-read-as" alt="Scheda del set con l'elenco Letto come aperto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-file-menu" alt="Scheda del set con il menu ⋮ di un file aperto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗓️ Importa almeno una volta all'anno

L'export dei movimenti titoli risale solo a un anno indietro, quindi importa **almeno una volta all'anno**, con ogni nuovo export dei movimenti titoli che arriva fino a dove terminava il precedente. Hai saltato più di un anno? Quel periodo è un [buco](../how-to/align-with-the-bank.md#gaps): i suoi depositi, prelievi, imposte, commissioni e interessi vengono comunque importati con la loro data dall'estratto del conto, mentre le sue operazioni sono riassunte nella correzione **Dopo il buco**.

Le sovrapposizioni non sono un problema: ciò che LibreFolio già possiede è nascosto nella **Revisione** (*N già in LibreFolio (nascosti)*) o arriva deselezionato come [duplicato](../index.md#duplicate-detection).

??? info "Dati di una versione precedente"

    - **Export in nessun set.** Un export caricato con una versione di LibreFolio precedente alla 1.2 non può essere letto da solo: la procedura guidata mantiene **Analizza** disabilitato finché è selezionato. Carica di nuovo tutti gli export del set insieme, poi seleziona quel set; le copie vecchie possono essere eliminate.
    - **Le operazioni importate con LibreFolio 1.2** riportano il giorno in cui si è mosso il denaro, non quello in cui hai operato, e reimportate verrebbero contate due volte. Una volta sola, elimina le transazioni Danske Bank create da quelle importazioni, anche le correzioni `gap_fix`, e importa di nuovo l'intero set. Oppure importa solo dal giorno successivo all'ultimo giorno importato.
    - **Le operazioni importate prima che le commissioni venissero separate** arrivano ora con un importo diverso e verrebbero contate due volte. Una volta sola, elimina le transazioni Danske Bank importate da quei file, poi importa di nuovo i file. Depositi, prelievi, dividendi e imposte sono riconosciuti come prima.

---

## 📝 Cosa viene importato

| Nei tuoi file | Importato come |
|:--|:--|
| Un acquisto (`Määrä` positivo) e il suo pagamento `Osto …` | **Acquisto** |
| Una vendita (`Määrä` negativo) e il suo pagamento `Myynti …` | **Vendita** |
| `Tuotto` e il suo accredito | **Dividendo** |
| Un'etichetta la cui prima parola è `Nosto` (es. `Nosto osakesäästötililtä`) | **Prelievo** |
| Un'etichetta la cui prima parola è `Vero` (es. `Vero osakesäästötililtä`) | **Imposta**, [collegata](../../linked-charges/index.md) al prelievo del suo giorno quando ce n'è esattamente uno |
| `Palvelumaksu…` (commissioni di servizio) | **Commissione** |
| Un'etichetta la cui prima parola è `Korko` o `Hyvityskorko` | **Interesse** |
| Qualsiasi altro accredito (solo il tuo denaro può essere depositato) | **Deposito**, elencato in un avviso |
| Qualsiasi altro addebito, o un'etichetta nota con il segno opposto | **Non importato**, escluso come *tipo sconosciuto* con un avviso |
| `Jakautuminen, vanha` / `uusi` (una scissione) | **Rettifiche** senza cassa: vedi [Scissioni](#demergers) |

- Ogni operazione è registrata nel **giorno in cui l'hai effettuata** (`Kauppapäivä`), non nel giorno in cui la banca muove il denaro. I movimenti di cassa mantengono la loro data nell'estratto del conto.
- Gli importi sono in **euro**, come li ha scritti la banca.
- Un'**Imposta** collegata al suo prelievo impedisce a quel prelievo di fondersi in un trasferimento nel workspace bulk: scollega prima l'imposta, poi fondi ([Spese collegate nel workspace](../../bulk-workspace.md#bulk-linked-charges)).
- I file non forniscono ISIN né ticker: conferma ogni titolo nella [mappatura degli asset](../index.md#asset-mapping) della procedura guidata.
- Controlla le operazioni abbinate che un avviso segnala perché i loro nomi differiscono.

### 🧾 Righe escluse e avvisi

**Ogni riga è rendicontata.** Una riga esclusa, come un'operazione pagata dopo la fine dell'estratto, è conteggiata nel dettaglio del set con il suo motivo. Gli avvisi dell'importatore la elencano.

Una riga con uno stato che LibreFolio non conosce arriva con un **avviso** e un link per aprire una issue su GitHub: aprine una. Se la riga è un movimento reale, aggiungila a mano nel frattempo. Il [riferimento per sviluppatori](../../../../developer/backend/brim/danske_bank/index.md) elenca ogni motivo e avviso.

### 💶 Le commissioni sono incluse negli importi delle operazioni

I file forniscono **un totale per operazione**, commissione inclusa. LibreFolio confronta quel totale con quantità × prezzo dell'operazione:

- **La differenza può essere una commissione** (non negativa, e al massimo 15 € o l'1 % dell'operazione, il valore più grande): l'operazione è registrata a quantità × prezzo, e la differenza diventa una **Commissione** [collegata all'operazione](../../linked-charges/index.md). Una nota blu elenca queste operazioni.
- **Nessuna differenza**: l'operazione è registrata così com'è.
- **Quantità × prezzo non spiega il totale** (il prezzo è in un'altra valuta, oppure è 0): il passo **Correzioni** chiede conto di quell'operazione.

Quando il prezzo è in una valuta vicina all'euro, quantità × prezzo può sembrare un importo in euro e l'operazione viene divisa con una commissione sbagliata: controlla la commissione di queste operazioni.

!!! example "Un acquisto con la sua commissione"

    10 azioni a 50,00 € pagate 509,00 € diventano un **Acquisto** di −500,00 e una **Commissione** di −9,00. Insieme sono il totale mosso dalla banca, quindi la tua cassa non cambia.

Nel passo **Correzioni**, scegli **Separare il prezzo dalle spese?**, poi **Applica correzione**, con le cifre della conferma dell'operazione in eBanking. Oppure **Mantieni come registrato**: l'operazione mantiene il suo intero importo, e la tua cassa è corretta in entrambi i casi. **Mantieni le restanti N righe come lette** sistema le restanti con un clic.

### ✂️ Scissioni {: #demergers }

Una scissione (`Jakautuminen`) arriva come **rettifiche senza cassa**: la riga vecchia (`vanha`) rimuove le tue vecchie azioni, ogni riga nuova (`uusi`) ne aggiunge di nuove. Nell'editor, ogni riga nuova richiede il suo **costo per azione**; **Salva tutto** lo attende.

!!! example "Il costo di una riga nuova"

    Le tue vecchie azioni sono costate 1.000 €. L'Amministrazione fiscale finlandese ([vero.fi](https://www.vero.fi/)) assegna il 20 % di quel costo alla nuova società, e ricevi 50 nuove azioni: ciascuna costa 1.000 × 20 % ÷ 50 = 4,00 €.

---

## 🏦 Allinearsi con la banca {: #align-with-the-bank }

Dopo la **Revisione**, il passo [Allinearsi con la banca](../how-to/align-with-the-bank.md) confronta la cassa e le azioni che LibreFolio conterrà con ciò che dichiara la banca e propone le correzioni. Per un set Danske Bank il [punto di partenza](../how-to/align-with-the-bank.md#per-bank) cade il giorno precedente all'export dei movimenti titoli.

### 📅 Se il tuo estratto del conto inizia più tardi {: #cash-statement-starts-later }

Quando l'estratto del conto inizia dopo l'export dei movimenti titoli, il punto di partenza cade comunque il giorno precedente all'export dei movimenti titoli e prende il saldo da cui inizia il tuo estratto del conto.

- Un'operazione effettuata prima dell'inizio dell'estratto del conto e pagata al suo interno viene importata come di consueto, nel giorno in cui l'hai effettuata.
- Un'operazione già pagata prima dell'inizio dell'estratto del conto non può essere importata una per una: un avviso la elenca, e il suo denaro è già nel saldo iniziale. Anche le sue azioni, quando i tuoi file provano la posizione; altrimenti verifica quel titolo sul sito della banca.

Per avere ogni operazione importata nel suo giorno, esporta l'estratto del conto dal giorno precedente all'export dei movimenti titoli.

---

## 🔗 Riferimento per sviluppatori

→ [Importatore Danske Bank (riferimento per sviluppatori)](../../../../developer/backend/brim/danske_bank/index.md)
