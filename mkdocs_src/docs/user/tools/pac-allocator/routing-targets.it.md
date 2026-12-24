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

## ⚖️ Obiettivi

Ripartisci i soldi che il piano può investire, la **Base degli obiettivi**, tra gli asset, le eventuali
[casse con un obiettivo](#cash-as-a-target) e [**Tutta la cassa**](#all-the-cash): un obiettivo $w_i$ per riga nella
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

### 💶 La cassa come obiettivo {: #cash-as-a-target }

**Aggiungi una cassa** trasforma la liquidità di un broker in una valuta in una riga, come un asset. Assegnale un obiettivo per
tenere lì una quota dei soldi, un min o un max, oppure entrambi. Senza obiettivo, la riga ha solo i suoi limiti e non conta nel
100 %.

L'obiettivo è una quota dei soldi del piano, non del tuo patrimonio. Per tenere in cassa il 10 % del tuo **patrimonio**, usa il
[Ribilanciatore di portafoglio](../portfolio-rebalancer/index.md).

!!! example "Tenere una quota in cassa"

    Investi 1.000,00 EUR con obiettivi del 60 % sull'ETF A, del 30 % sull'ETF B e del 10 % sulla cassa in EUR di un broker. Con
    prezzi che si dividono esattamente e senza costi, il piano acquista 600,00 di A e 300,00 di B, e lascia 100,00 in quella cassa.

Un **Conto esterno** serve solo a pagare i broker: non riceve versamenti. Per tenere parte di un versamento nella cassa di quel
conto, aggiungilo come **Broker manuale**.

Un obiettivo su una voce di cassa ferma il calcolo in due casi, e il messaggio nomina la cassa:

- i soldi già presenti in quella cassa non hanno una route verso un acquisto: toglili dalla selezione nel passaggio Cassa,
  aggiungi una route o rimuovi l'obiettivo;
- nessuno dei soldi che hai scelto può entrare in quella cassa: scegli lì i soldi che ci sono già, aggiungi una route che la
  raggiunga o rimuovi l'obiettivo.

### 🧺 Tutta la cassa {: #all-the-cash }

**Tutta la cassa** è un'unica riga per la liquidità che non ha un obiettivo proprio, su qualsiasi broker e in qualsiasi
valuta. Vi contano anche i versamenti che il piano non deposita. Ce n'è una sola.

Clicca **Aggiungi una cassa**, scegli **Tutta la cassa** (*qualsiasi broker, qualsiasi valuta*), poi assegnale un
obiettivo, un min o un max. Il suo obiettivo conta nel 100 %, come quello di ogni riga.

- Una voce di cassa allo 0 %, o con un obiettivo vuoto, è al suo interno, limiti compresi: la sua riga dice
  *compresa in «Tutta la cassa»*.
- Una voce di cassa con un obiettivo superiore allo 0 % resta fuori. **Tutta la cassa** si chiama allora
  **Cassa · tutto il resto**.
- Non sposta nulla: il suo obiettivo non richiede cambi valuta né trasferimenti, prende i soldi dove si trovano.

**Con un obiettivo superiore allo 0 %, la Base degli obiettivi comprende tutti i soldi che hai scelto**, anche quelli fermi dove
non puoi comprare e quelli che restano sul conto da cui versi. Con soli limiti, la base non cambia.

I suoi limiti si applicano alla liquidità rimasta alla fine del piano, non a quanto viene speso in costi. Il suo minimo
non si somma ai minimi delle voci al suo interno: conta il maggiore dei due. La somma di quei minimi interni non può
superare il suo massimo.

Con un obiettivo superiore allo 0 %, il calcolo viene rifiutato (*Nessuna cassa può ricevere questo obiettivo…*) solo
quando ogni cassa che potrebbe contenere denaro ha una propria voce con un obiettivo e non aggiungi alcun versamento.
Rimuovi una di quelle voci, oppure **Tutta la cassa**.

!!! example "10 % in cassa, ovunque si trovi"

    Scegli 1.500,00 EUR: 1.000,00 dove il piano può comprare e 500,00 su un broker dove non si può comprare nulla.
    Gli obiettivi sono del 60 % sull'ETF A, del 30 % sull'ETF B e del 10 % su **Tutta la cassa**, quindi la base è 1.500,00.

    I 500,00 rimasti lì sono già più dei 150,00 richiesti per la cassa. Con prezzi che si dividono esattamente e senza
    costi, il piano investe tutti i 1.000,00: 725,00 in A e 275,00 in B, ciascuno 175,00 sotto il suo valore ideale.

### 🔍 Controlla i limiti

La riga **Totale** somma gli obiettivi, i minimi e i massimi. Sotto la tabella, **Controlla i limiti** elenca
i problemi mentre digiti.

- Questi bloccano il calcolo: un limite che non è un importo o una percentuale, una percentuale superiore al 100 %, un minimo
  superiore al suo massimo, minimi in percentuale la cui somma supera il 100 %.
- Questi producono solo un avviso: un minimo, o la somma di tutti i minimi, supera i soldi che il piano può investire.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="Il passaggio Obiettivi dell'allocatore PAC: la nota su cosa scrivere nella colonna Limiti; per ogni asset la sua barra di distribuzione, la sua percentuale obiettivo e i suoi campi min e max; la riga Totale al 100%; Bilancia tutto, disattivato perché gli obiettivi sono già bilanciati, Copia la distribuzione attuale e Aggiungi una cassa">
</div>

??? info "Arrotondamento e una fascia di liquidità stretta"

    L'arrotondamento al centesimo può spingere una voce di liquidità con una fascia molto stretta leggermente oltre il suo limite. Una nota sul risultato
    indica poi di quanto.

??? info "Quando Bilancia non è disponibile"

    **Bilancia al 100%** non è disponibile quando il totale è già al 100 %. È disattivato, con la relativa motivazione, quando un obiettivo non è
    un numero o quando le righe che non hai spuntato sommano già al 100 % o più.

---

<nav class="lf-step-nav" markdown>
[← 1. Scenario, liquidità, broker e asset](scenario.md){ .lf-step-nav__prev }
[3. FX (solo quando necessario) →](fx.md){ .lf-step-nav__next }
</nav>
