# 📤 Esportare dalla banca {: #export-from-the-bank }

Crédit Agricole mostra le tue operazioni in due elenchi, e a LibreFolio servono entrambi: i **movimenti del conto**, per quanto indietro la banca lo consente, e i **movimenti dei titoli**, dal giorno in cui è stato aperto il tuo dossier. Scaricali come indicato qui sotto, poi [caricali insieme](index.md#upload-the-set).

## 💳 Esporta i movimenti del conto

Questo è l'elenco della tua liquidità reale — stipendio o pensione, bonifici, bollette, imposte, commissioni, cedole e dividendi — degli ultimi **due anni**.

!!! tip "Preferisci il file Excel"

    **SCARICA EXCEL** aggiunge, sopra la tabella, il tuo **Saldo Iniziale** e **Saldo Finale** (il saldo all'inizio e alla fine del periodo). LibreFolio li usa per far partire la tua liquidità dall'importo corretto e per verificarla rispetto alla banca. Il CSV non contiene saldi.

### 📄 Passaggio 1 — Apri l'elenco dei movimenti

Nell'home banking, apri **Conti** nel menu in alto e scegli **Lista movimenti**. Se hai più conti, seleziona il tuo in **Seleziona rapporto**.

![Crédit Agricole — pagina iniziale, sezione movimenti del conto corrente](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/01C_CA_HomeContiMovimenti.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Passaggio 2 — Scegli il periodo

Fai clic su **Ricerca avanzata**, imposta **Data contabile (Dal)** e **Data contabile (Al)** sull'intervallo più ampio consentito dalla banca (due anni), quindi fai clic su **CERCA**.

![Crédit Agricole — elenco movimenti del conto](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/02C_CA_ListaMovimentiConti.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 💾 Passaggio 3 — Scarica il file

Sotto l'elenco, fai clic su **SCARICA EXCEL** (meglio) o **SCARICA CSV**, e importa il file senza aprirlo né modificarlo.

![Crédit Agricole — esportazione dei movimenti del conto con avviso sul periodo](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/03C_CA_ExportMovimentiContiConWarning.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

??? warning "✂️ Esporta a blocchi — quando la banca mostra solo i primi risultati"

    Quando l'elenco dice **Stai visualizzando i primi … risultati**, è stato tagliato e mancano i movimenti più vecchi. Esporta il periodo a blocchi:

    1. Scarica il blocco così com'è.
    2. Annota la data del suo movimento **più vecchio**.
    3. Imposta **Data contabile (Al)** su quella data, fai clic su **CERCA** e scarica di nuovo.
    4. Ripeti finché un blocco non raggiunge l'inizio del tuo periodo.

    Carica tutti i blocchi insieme al file dei titoli. Puoi scaricare lo stesso periodo più di una volta e i blocchi possono sovrapporsi: una riga presente in due file viene contata una sola volta e, quando due file coprono lo stesso giorno, viene usato quello con più righe.

## 📂 Esporta i movimenti dei titoli

L'elenco di ciò che è accaduto nel tuo conto titoli: cedole, acquisti, rimborsi di fondi, obbligazioni a scadenza e titoli trasferiti da un altro dossier.

### 📂 Passaggio 1 — Apri i movimenti dei titoli

Apri **Portafoglio** nel menu in alto e scegli **Lista Movimenti**.

![Crédit Agricole — pagina iniziale, selezione della sezione Conto Titoli](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/01_CA_HOME_selezionePagina.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Passaggio 2 — Scegli il periodo

Imposta **Data Operazione (Dal)** all'**inizio del tuo dossier** e **Data Operazione (Al)** a oggi: così le tue posizioni e le tue cedole sono complete.

Le operazioni precedenti all'inizio dell'esportazione del conto vengono importate con [la propria liquidità](before-your-account-export.md), perché la liquidità di quel periodo non è nell'elenco del conto.

![Crédit Agricole — elenco movimenti titoli con selettore del periodo](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/02_CA_ListaMobimentiPeriodo.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 💾 Passaggio 3 — Scarica il file

Fai clic su **CERCA**, poi su **SCARICA EXCEL** o **SCARICA CSV**, e importa il file così com'è.

![Crédit Agricole — area di esportazione dei movimenti titoli](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/03_CA_ExportZone.jpeg){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

<nav class="lf-step-nav" markdown>
[← Crédit Agricole](index.md){ .lf-step-nav__prev }
[Prima dell'estratto conto →](before-your-account-export.md){ .lf-step-nav__next }
</nav>
