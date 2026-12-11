# 💱 Tassi FX (Cambio valuta)

LibreFolio converte i tuoi importi tra valute con i tassi conservati qui. Ogni coppia FX
scarica i propri tassi da una banca centrale (l'ECB, la FED e [molte altre](providers/index.md)), oppure conserva i tassi che inserisci tu.

---

## 📋 La pagina dell'elenco FX

Apri **Tassi FX** dalla barra laterale per vedere le tue coppie FX:

<div class="lf-screenshot-carousel" data-carousel="carousel-fx-list" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="fx" data-name="list" data-title="🔲 Vista a schede (griglia)" alt="Pagina elenco FX (griglia)">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="fx" data-name="list-table" data-title="📋 Vista tabella dati" alt="Pagina elenco FX (tabella)">
</div>

Ogni coppia mostra le proprie bandiere (es. 🇪🇺 EUR → 🇺🇸 USD), il suo **tasso più recente**, la variazione nel
periodo selezionato e un mini grafico. Quando il grafico raggruppa i tassi per settimana o per mese perché l'area
del grafico è troppo stretta per così tanti giorni, un badge **Settimanale** o **Mensile** in alto a sinistra
lo indica, come nella [pagina di dettaglio](detail/chart.md). Un badge ✏️ **Manuale** contrassegna le coppie
senza provider. Fai clic su una coppia per aprirne la [pagina di dettaglio](detail/index.md).

### 🔀 Schede o tabella

- L'interruttore di visualizzazione accanto ad **Aggiungi coppia** alterna tra schede e tabella; LibreFolio
  ricorda la tua scelta.
- Nella tabella, le colonne **Δ** mostrano la variazione nell'ultimo giorno, nel periodo e, sui periodi
  lunghi, da 1 settimana a 5 anni. La voce **Colonne** aggiunge quelle nascoste, come i **Provider** di ciascuna coppia.
- Seleziona le righe per agire su più coppie contemporaneamente, dalla barra sopra la tabella (si sposta in
  basso quando scorri), oppure fai clic con il tasto destro su una riga (su un telefono, tieni premuto). Ogni
  azione mostra su quante coppie agisce: **Sincronizza** agisce solo sulle coppie con un provider.

### 🔍 Filtra per valuta

Scegli una valuta in **Filtra valuta** per elencare solo le sue coppie, e una **Seconda valuta** per restringere
l'elenco a una sola coppia; ✕ cancella entrambe.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="list-filtered" alt="Elenco FX filtrato" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧰 Azioni di pagina e di coppia

- Il selettore del **periodo** in alto imposta l'intervallo di ogni grafico e di ogni variazione; nella vista
  a schede, l'icona della linea del grafico (tooltip **Mostra valori assoluti**), **%** e l'icona del calendario
  (**Rendimento mobile**) mostrano tutte le schede come tassi, come variazione % o come rendimento mobile.
  L'elenco si apre su **Abs**; una volta scelta una visualizzazione, viene ricordata per te in questo browser.
- Il pulsante di visualizzazione di una scheda cicla **%** → **Rendimento mobile** → **Abs** e mostra la
  visualizzazione verso cui passa. La scheda mantiene la propria scelta tra un ricaricamento e l'altro finché non
  modifichi la barra degli strumenti, che azzera ogni scheda. Su **Rendimento mobile** una scheda traccia il
  rendimento mobile del tasso nel modo in cui la scheda mostra la coppia (invertito con ⇄: il rendimento del
  tasso invertito), e sopra di esso i rendimenti mobili delle coppie FX confrontate in quella scheda. Il tasso
  e la sua variazione in alto restano come sono, e con una cronologia troppo ridotta la scheda mostra un breve
  messaggio al posto del grafico. La finestra è quella impostata in [Impostazioni grafico](chart-settings.md).
- Una scheda traccia i confronti salvati nelle sue [Impostazioni grafico](chart-settings.md), con un'altra
  coppia FX o con un asset. La linea di un asset è il suo prezzo nella valuta dell'asset stesso, quindi
  confrontala nella vista **%**; i prezzi si caricano una sola volta per tutte le schede che confrontano un asset.
- **Sincronizza tutto** scarica i nuovi tassi ([Sincronizzazione](sync.md)); **Ricarica tutto** rilegge quelli
  memorizzati. La voce **Impostazioni** definisce l'aspetto di ogni scheda ([Impostazioni grafico](chart-settings.md)).
  Passa il mouse su uno dei tre per mezzo secondo per leggere cosa fa.
- Su una scheda, ⇄ inverte la direzione mostrata (USD → EUR invece di EUR → USD); i pulsanti in basso
  aprono le sue impostazioni grafico e consentono di **Sincronizzarla**, **Ricaricarla** o eliminarla.

!!! warning "Eliminare una coppia elimina i suoi tassi"

    Eliminare una coppia rimuove le impostazioni del suo provider **e tutti i tassi memorizzati**, una volta confermato.

---

## 🔮 E adesso?

### ➕ [Aggiungere una coppia](add-pair.md)

Crea una coppia con un percorso diretto o a catena.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="add-pair-routes" alt="Aggiungi coppia — percorsi diretti" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔄 [Sincronizzazione](sync.md)

Scarica i tassi, manualmente o con una pianificazione.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="sync-progress" alt="Avanzamento della sincronizzazione" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 [Pagina di dettaglio della coppia](detail/index.md)

Grafico, segnali, misure, editor dei tassi e provider.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="detail-chart" alt="Grafico di dettaglio FX" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⚙️ [Impostazioni grafico](chart-settings.md)

Aspetto del grafico e segnali sovrapposti.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="chart-settings" alt="Finestra Impostazioni grafico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔌 [Provider](providers/index.md)

Le banche centrali da cui LibreFolio legge, una pagina ciascuna.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="provider-config" alt="Configurazione del provider" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>
