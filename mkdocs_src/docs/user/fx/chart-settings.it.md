# ⚙️ Impostazioni grafico

La finestra **Impostazioni grafico** modifica l'aspetto dei grafici e quali overlay disegnano. Serve sia
l'[elenco FX](index.md) sia l'[elenco degli asset](../assets/index.md), e ogni elenco mantiene le proprie
impostazioni: modificare i grafici FX non tocca mai i grafici degli asset.

---

## 🔓 Aprire le impostazioni grafico

- 🌐 **Per tutti i grafici** — fai clic su **Impostazioni** (⚙️) nella barra degli strumenti dell'elenco. La finestra si intitola
  **Impostazioni grafico**. Applicare le impostazioni sostituisce quelle personalizzate di ogni grafico dell'elenco, comprese le pagine di dettaglio,
  e la finestra te lo segnala.
- 🎯 **Per un singolo grafico** — fai clic su ⚙️ in una scheda. La finestra si intitola **Impostazioni grafico (locali)** e
  le sue impostazioni si applicano solo a quel grafico.

!!! note "Le pagine di dettaglio usano pannelli inline"

    In una [pagina di dettaglio della coppia](detail/index.md) (e in una pagina di dettaglio di un asset), ⚙️ sul grafico apre
    le stesse impostazioni di aspetto in un pannello, e il pannello **Segnali** sopra il grafico contiene gli
    overlay. Sono le stesse impostazioni di quelle locali della scheda.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="chart-settings" alt="Modale Impostazioni grafico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 👀 Anteprima prima di applicare

La finestra mostra un grafico di anteprima con un selettore di vista. È la vista salvata del grafico, e **Applica**
la salva: **Assoluto**, **%** o **Rendimento rolling**. È lo stesso grafico delle
[pagine di dettaglio della coppia](detail/index.md) e [dell'asset](../assets/detail/chart.md), solo più alto del
grafico di una scheda: una linea (niente candele), senza la barra degli strumenti, i marcatori degli eventi o lo strumento di misura, e
puoi ingrandirlo con la rotellina del mouse come nella pagina di dettaglio. Viene disegnato con l'aspetto e gli intervalli degli assi
che stai modificando, e un segnale di confronto mostra l'icona e il tipo del suo asset nel tooltip. I tuoi grafici
cambiano solo quando fai clic su **Applica**; **Annulla** chiede conferma prima di scartare le modifiche.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="chart-settings" alt="Modale impostazioni grafico con l'anteprima in tempo reale">
</div>

- 🌐 **Per tutti i grafici**, l'anteprima disegna una curva demo. Il server calcola gli indicatori su di essa,
  così appaiono esattamente come appariranno sui tuoi grafici reali.
- 🎯 **Per un singolo grafico**, l'anteprima usa i dati reali di quel grafico. Gli indicatori mostrano le ultime impostazioni applicate
  finché non fai clic su **Applica**, e un banner te lo ricorda.

Un segnale appare nell'anteprima come sulla scheda, quindi ciò che vedi qui è ciò che la scheda disegna
dopo **Applica**.

### 🔁 Vista Rendimento rolling {: #rolling-return-view }

Nella vista **Rendimento rolling** l'anteprima disegna il rendimento rolling del tasso o dell'asset, con i
rendimenti rolling dei suoi confronti. Per un singolo grafico usa i dati reali della scheda e, su un grafico FX,
le coppie FX confrontate su quel grafico; per tutti i grafici disegna una curva demo. Altri due controlli scelgono la finestra: **1W**, **1M**, **3M**, **1Y** o un valore
personalizzato. Finché non ne scegli uno, la finestra è automatica: il preset più ampio che si adatta al periodo
mostrato nell'elenco, oppure **1W** se nessuno si adatta. L'elenco Segnali mostra solo i confronti che questa vista disegna, con un'altra coppia FX su
un grafico FX e con un altro asset su un grafico di asset; gli indicatori tecnici e i benchmark restano salvati
ma sono nascosti finché non riporti l'anteprima a **Assoluto** o **%**.

---

## 🎨 Aspetto

| Impostazione | Cosa fa | Predefinito |
|---------|--------------|---------|
| **Colori della linea di base** | Verde sopra, rosso sotto l'inizio del periodo, con una linea di base tratteggiata. Si applica alle schede negli elenchi, alle pagine di dettaglio e all'anteprima | Attivo |
| **Riempimento area** | Gradiente sotto la linea | Attivo |
| **Linee della griglia** | Griglia orizzontale tratteggiata | Attivo |
| **Gradiente dati obsoleti** | Sfuma i giorni senza un nuovo valore, che ripetono un valore precedente | Attivo |
| **Forma linea** | Come il grafico unisce i suoi punti: **Segmenti**, **A gradini** o **Curva morbida**. Questa riga è nel pannello inline dell'aspetto delle pagine di dettaglio, solo per quel grafico; la forma di ogni grafico è una preferenza nelle tue impostazioni utente | **Segmenti** |

### 📏 Intervalli degli assi

La voce **Scala asse Y** presenta una riga per ogni asse del grafico: l'asse principale (il tasso, o la percentuale
nella vista %) e una per ogni scala degli indicatori, come l'**asse RSI**. Gli indicatori che condividono una
scala condividono una riga.

- **Auto** adatta i dati su quell'asse. **Predefinito** sull'asse principale nella vista **Abs**.
- **Includi 0** adatta i dati e mostra anche lo zero. **Predefinito** sull'asse principale nella vista **%**.
- **Personalizzato** usa i valori **Min** e **Max** che digiti.

Le viste **Assoluto** e **%** mantengono intervalli separati: passa l'anteprima a **%** per impostare
quello percentuale.

---

## 📈 Segnali overlay

Aggiungi overlay da tre menu a tendina, gli stessi del [pannello Segnali](detail/signals.md) della pagina di dettaglio:

- 🧮 **Indicatori tecnici** — 10 indicatori funzionano sui tassi FX (i grafici degli asset ne offrono di più), raggruppati per
  famiglia con una casella di ricerca. La matematica è in
  [Indicatori tecnici — Teoria finanziaria](../../financial-theory/technical-analysis/indicators/index.md).
- ↔️ **Confronto dati** — un'altra coppia FX o un asset sullo stesso grafico. Su una scheda FX la linea di
  un asset è il suo prezzo nella valuta dell'asset stesso, senza conversione, esattamente come la disegna la
  [pagina di dettaglio della coppia](detail/index.md): leggila nella vista **%**, dove parte dal proprio primo
  valore come il tasso. In **Assoluto** si colloca sull'asse del tasso. L'elenco carica i prezzi giornalieri degli
  asset confrontati una volta sola per tutte le schede, e non effettua alcuna richiesta quando nessuna scheda confronta un asset. Nella
  finestra aperta per **tutti i grafici**, un confronto con un asset non viene disegnato, perché la curva demo
  non ha un asset reale con cui confrontarsi (come nell'[elenco degli asset](../assets/index.md)).
  Un asset si sceglie nello stesso pannello del confronto del rischio: una casella di ricerca, i filtri **Tipo** e
  **Valuta**, con ogni riga che mostra l'icona, il nome, il tipo e la valuta dell'asset e i benchmark
  elencati per primi; un clic seleziona e chiude il pannello. L'asset del grafico stesso è mostrato in grigio, e uno già
  usato da un altro confronto riporta un segno di avviso ma può comunque essere scelto.
- 📐 **Benchmark sintetici** — curve di riferimento costruite solo da parametri, non da dati di mercato:
  [Lineare](../../financial-theory/technical-analysis/synthetic-benchmarks/linear.md),
  [Composto](../../financial-theory/technical-analysis/synthetic-benchmarks/compound.md) e
  [Onda sinusoidale](../../financial-theory/technical-analysis/synthetic-benchmarks/sine-wave.md).

Ogni segnale diventa una scheda con i suoi parametri, un link 📖 alla sua pagina teorica e, una volta calcolato, un'icona
diagnostica.

---

## 💾 Dove vengono salvate le impostazioni

- Le impostazioni grafico vengono salvate in **questo browser**, per il tuo utente, separatamente per gli elenchi FX e asset.
  Le impostazioni proprie di un grafico prevalgono su quelle del suo elenco.
- Non sono memorizzate sul server: un altro browser o dispositivo parte dai valori predefiniti, e
  la cancellazione dei dati del browser per questo sito le azzera. L'eccezione è la **Forma linea** di ogni grafico:
  è una preferenza utente conservata dal server, con il valore predefinito dell'amministratore, quindi ti segue sugli
  altri browser. Solo la forma propria di un grafico resta in questo browser.
- Il periodo selezionato non rientra nelle impostazioni grafico: le pagine della stessa scheda del browser lo condividono.
