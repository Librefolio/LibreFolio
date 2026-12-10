# 📉 Grafico interattivo

Il cuore della pagina di dettaglio della coppia: lo storico del cambio della coppia nel periodo selezionato.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-chart" alt="Grafico di dettaglio della coppia FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔀 Vista Abs o %

Cambia con **Abs** / **%** nell'angolo in alto a sinistra del grafico; la pagina si apre in vista %.

- 📊 **%** — la variazione dal primo giorno del periodo. Anche le sovrapposizioni partono da 0 %, così i loro movimenti si confrontano a colpo d'occhio.
- 📈 **Abs** — il cambio stesso, ad es. 1 EUR = 1.0845 USD.

---

## 🔍 Zoom, pan e periodo

| Azione | Desktop | Mobile |
|--------|---------|--------|
| **Zoom** | Rotella del mouse | Pinch |
| **Pan** | Clic e trascina | Trascina con due dita (un dito scorre la pagina) |

- **Periodo**: i preset da **1W** a **2Y**, **YTD** e **Tutto**, oppure **Personalizzato** (un numero di giorni,
  settimane, mesi o anni a ritroso da oggi); fai clic sulle date per sceglierle su un calendario. I due estremi
  devono essere giorni diversi: il giorno su cui fai clic per primo non può essere selezionato di nuovo, e una data digitata uguale
  all'altro estremo diventa rossa. Compaiono altri preset quando la barra degli strumenti ha spazio. Le pagine della stessa
  scheda del browser condividono il periodo.
- Su un periodo lungo il grafico raggruppa i cambi per settimana o mese e mostra un badge **Settimanale** o
  **Mensile**: ingrandisci per i cambi giornalieri.
- Su uno schermo stretto l'asse mostra meno date e più corte; la prima e l'ultima restano sempre.

??? info "📅 Storico più corto del periodo — quando il grafico inizia più tardi"

    Un banner mostra la data a partire dalla quale i dati sono disponibili. **Sincronizza** può recuperare cambi più vecchi, se il
    provider li pubblica; altrimenti inseriscili nell'[editor dati](data-editor.md).

---

## 💬 Tooltip

Passa il mouse sul grafico, o toccalo su mobile, per vedere:

- 📅 la **data** (o la settimana o il mese, quando il grafico raggruppa i cambi);
- 💱 il **cambio** e il valore di ogni sovrapposizione;
- 📊 la **variazione dall'inizio del periodo**: Δ e % in vista Abs, % in vista %;
- ⚠️ **Obsoleto: N giorno/i** nei giorni senza un nuovo cambio, come weekend e festivi.

---

## 🔁 Rolling Return {: #rolling-return }

Due pulsanti sopra il grafico scelgono cosa disegna: **Prices** (lo storico dei cambi, come sopra) e
**Rolling Return**.

In **Rolling Return** ogni punto risponde a *di quanto si è mosso il cambio negli ultimi N giorni?* Confronta
il cambio di quel giorno con quello registrato N giorni di calendario prima. Esempio: su EUR → USD con la finestra **3M**
(90 giorni), se oggi il cambio è 1.0845 e novanta giorni fa era 1.0500, il punto indica
**+3.3 %**. Sopra lo zero, la prima valuta permette di acquistare più della seconda rispetto a N giorni prima; sotto lo zero, meno.

- 🗓️ **Finestra** — accanto ai due pulsanti: **1W**, **1M**, **3M**, **1Y**, oppure **Personalizzato** (un numero
  intero di settimane, mesi o anni). Finché non ne scegli una, la finestra è automatica: il preset più ampio
  che rientra nel periodo visualizzato, oppure **1W** se nessuno rientra. La finestra può essere più lunga del periodo: LibreFolio legge i cambi
  più vecchi di cui ha bisogno. Il pulsante **?** apre la [stessa spiegazione](../../assets/detail/chart.md#rolling-return)
  fornita per gli asset, e l'anteprima di [Impostazioni grafico](../chart-settings.md#rolling-return-view) disegna
  anch'essa questa vista.
- 💱 **Confronta con un'altra coppia o un asset** — aggiungi una **Coppia FX** o un **Confronto asset** nel
  pannello [Segnali](signals.md#data-comparison): ogni coppia o asset confrontato disegna il proprio rendimento rolling,
  con la stessa finestra. In questa modalità il pannello offre solo questi due confronti; gli altri tuoi segnali
  restano salvati e tornano con **Prices**.
- 🔄 **Direzione** — il rendimento segue la direzione mostrata dalla pagina, EUR → USD o USD → EUR.
- 📏 ✏️ **Misura** e **Modifica cambi** sono nascoste: agiscono sui cambi, quindi appartengono a **Prices**.
- 💾 **Memorizzato** — la modalità e la finestra vengono salvate con le impostazioni grafico di questa coppia, in questo
  browser. La scheda della coppia nell'elenco FX le condivide: una scheda in **Rolling Return** apre la pagina in
  quella modalità, e la pagina si riapre nella modalità in cui l'hai lasciata. Tornare a **Prices** è immediato.

Cambiando il periodo, la finestra, la direzione o le coppie o gli asset confrontati, oppure facendo clic su **Aggiorna**,
il rendimento viene ricalcolato, e viene mostrato uno spinner finché non arriva la risposta. Se non è possibile
calcolare alcun rendimento, il grafico mostra il motivo invece di una curva.

---

## 🧰 Pulsanti del grafico

- 📏 **Misura** — vedi [Misure](measures.md). Solo in **Prices**.
- ✏️ **Modifica cambi** — vedi [editor dati](data-editor.md). Solo in **Prices**.
- ⚙️ **Aspetto** — colori, riempimento, griglia e intervalli degli assi, come in [Impostazioni grafico](../chart-settings.md).
- 📊 Il pannello **Segnali** sopra il grafico — vedi [Segnali](signals.md).

---

## 🔗 Correlati

- ⚙️ **[Impostazioni grafico](../chart-settings.md)** — Aspetto del grafico e segnali in sovrapposizione
- 📈 **[Segnali](signals.md)** — Indicatori tecnici sul grafico
