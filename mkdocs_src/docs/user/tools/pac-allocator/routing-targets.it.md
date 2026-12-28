# 🔀 2. Route e obiettivi

Questi due passaggi indicano quale broker può acquistare quale asset e come ripartire il denaro tra gli asset.

## 🔀 Route {: #routing }
1. Per ogni broker, scegli quali asset può acquistare: **Consenti tutti**, **Escludi tutti**, oppure fai clic su ciascuno.
2. Solo dove servono, imposta dei limiti su una route. Sono misurati come gli ordini di quel broker, in unità o come
   importo. I campi vuoti non impongono alcuna restrizione.

| Impostazione | Cosa fa |
|---|---|
| **Acquisto minimo** $q_{\min}$ | Se il piano acquista lì, ne acquista almeno questa quantità: $q = 0$ o $q \ge q_{\min}$ |
| **Acquisto massimo** $q_{\max}$ | Il massimo che il piano può acquistare lì: $q \le q_{\max}$ |
| **Priorità** | Solo un criterio di spareggio ($0$ = preferito), tra piani ugualmente validi e con lo stesso numero di operazioni |
| **Margine sul prezzo** $m$ | Ogni acquisto è conteggiato a $p\,(1 + m)$ invece che al prezzo unitario $p$, per coprire un rialzo del prezzo prima dell'ordine |

Una route non obbliga mai a un acquisto. Per fare in modo che il piano acquisti almeno un dato valore di un asset, assegna all'asset un minimo
nel passaggio **Obiettivi**.

Il margine sul prezzo è una riserva, non investita, e il piano lo conteggia come un costo: la parte **Costo del margine** di **Costi
e commissioni**.

!!! example "Un margine sul prezzo dello 0,5 %"

    Un asset prezzato a 100,00 viene conteggiato a 100,50. In base all'importo, un ordine di 1.005,00 acquista 10 unità, mentre 5,00 restano
    da parte come margine.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-routing" alt="Il passaggio Route: per ogni broker, le sue impostazioni degli ordini, Consenti tutti, Escludi tutti e quanti asset può acquistare; sul primo broker, gli asset esclusi e uno consentito con Acquisto minimo, Acquisto massimo, Margine sul prezzo e Priorità">
</div>

## ⚖️ Obiettivi {: #targets }

Ripartisci i soldi che il piano può investire, la **Base degli obiettivi**, tra gli asset, le eventuali
[casse con un obiettivo](cash-targets.md#cash-as-a-target) e [**Tutta la cassa**](cash-targets.md#all-the-cash): un obiettivo $w_i$ per riga nella
colonna **Obiettivo %**, decimali consentiti. Per il calcolo, gli obiettivi devono sommare esattamente al 100 %.

Tre azioni ti aiutano a raggiungerlo:

- **Bilancia tutto** ridimensiona ogni obiettivo e mantiene le proporzioni. Se sono tutti 0, ogni riga riceve una parte uguale.
  L'arrotondamento mantiene il totale esattamente al 100 %.
- **Bilancia al 100%**, su una riga, assegna a quella riga ciò che manca o rimuove l'eccesso. **Bilancia le
  righe selezionate al 100%** ridimensiona solo le righe che spunti.
- **Copia la distribuzione attuale** assegna a ogni asset il suo peso attuale sui broker che spunti, contando solo questi
  asset e non la liquidità. Un asset inserito manualmente riceve 0.

!!! example "Bilancia tutto"

    Obiettivi del 30 %, 30 % e 20 % sommano all'80 %. **Bilancia tutto** li porta a 37,5 %, 37,5 % e 25 %.

**Copia la distribuzione attuale** fornisce solo dei pesi, una base da modificare e non un consiglio. Un obiettivo che hai modificato non viene
sovrascritto senza la tua conferma. Un asset privo di prezzo pesa quanto ti è costato.
Una voce di cassa tiene il proprio obiettivo: se il totale supera il 100 %, bilancia di nuovo.

### 📏 Limiti

La colonna **Limiti** contiene un **min** e un **max** del valore di ogni asset alla fine del piano:

- un importo nella valuta di valutazione, ad esempio `500`;
- oppure una percentuale dei soldi che il piano può investire, ad esempio `35%`;
- un campo vuoto non imposta alcun limite.

A differenza di un obiettivo, un limite è un vincolo rigido: il piano non termina mai sotto un minimo o sopra un massimo.

### 🚫 Non comprare mai un Asset {: #never-buy }

Un obiettivo dello 0 %, o una casella vuota, non tiene un Asset fuori dal piano: i soldi che avanzano contano come
fuori obiettivo, quindi il piano può spenderne una parte lì. **Per non comprarlo mai, metti un massimo di `0`.**

!!! example "Soldi che avanzano"

    Versi 500,00 EUR. L’ETF A ha un obiettivo del 100 % e costa 300,00 a quota; l’ETF B ha un obiettivo dello 0 % e
    costa 1,00. Con quote intere e senza costi, il piano compra 300,00 di A e anche 100,00 di B, e lascia 100,00 in
    cassa.

    Con un massimo di `0` su B, compra solo A e lascia 200,00.

### 💶 La cassa negli obiettivi {: #cash-as-a-target }

Una riga degli obiettivi può anche essere cassa, di un broker o ovunque si trovi:
vedi [La cassa negli obiettivi](cash-targets.md).

### 🔍 Controlla i limiti

La riga **Totale** somma gli obiettivi, i minimi e i massimi. Sotto la tabella, **Controlla i limiti** elenca
i problemi mentre digiti.

- Questi bloccano il calcolo: un limite che non è un importo o una percentuale, una percentuale superiore al 100 %, un minimo
  superiore al suo massimo, minimi in percentuale la cui somma supera il 100 %.
- Questi producono solo un avviso: un minimo, o la somma di tutti i minimi, supera i soldi che il piano può investire.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="Il passaggio Obiettivi dell'allocatore PAC: la nota su cosa scrivere nella colonna Limiti; per ogni asset la sua barra di distribuzione, la sua percentuale obiettivo e i suoi campi min e max; la riga Totale al 100%; Bilancia tutto, disattivato perché gli obiettivi sono già bilanciati, Copia la distribuzione attuale e Aggiungi una cassa">
</div>

??? info "Quando Bilancia non è disponibile"

    **Bilancia al 100%** non è disponibile quando il totale è già al 100 %. È disattivato, con la relativa motivazione, quando un obiettivo non è
    un numero o quando le righe che non hai spuntato sommano già al 100 % o più.

---

<nav class="lf-step-nav" markdown>
[← 1. Scenario, liquidità, broker e asset](scenario.md){ .lf-step-nav__prev }
[3. FX (solo quando necessario) →](fx.md){ .lf-step-nav__next }
</nav>
