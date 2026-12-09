# 🔀 Route e obiettivi

## 🔀 Route {: #routing }
Per ogni broker, scegli quali asset può acquistare: **Consenti tutti**,
**Escludi tutti**, o fai clic su ciascuno.

Poi, solo dove ti servono, imposta limiti su ciascuna route. Sono misurati come
gli ordini di quel broker, in unità o come importo. Con $q$ l'acquisto
dell'asset su quel broker:

- **Acquisto minimo** $q_{\min}$: se il piano acquista lì, acquista almeno
  questa quantità, quindi $q = 0$ o $q \ge q_{\min}$.
- **Acquisto obbligatorio** $q_{\text{req}}$: viene acquistato in ogni caso,
  $q \ge q_{\text{req}}$. Se le risorse non bastano, il piano diventa
  impossibile.
- **Acquisto massimo** $q_{\max}$: il massimo che il piano può acquistare lì,
  $q \le q_{\max}$.

Altre due impostazioni determinano come il piano acquista lì:

- **Priorità** ($0$ = preferita): rompe solo le parità tra piani ugualmente
  vicini all'obiettivo.
- **Margine sul prezzo** $m$: ogni acquisto viene conteggiato a $p\,(1 + m)$
  invece del prezzo $p$ di una unità, per coprire un prezzo che sale prima
  dell'ordine. Un margine dello $0.5\%$ su un prezzo di $100$ conta $100.50$.
  La differenza è una riserva, non investita. Per importo, un ordine di $A$
  acquista $A / \big(p\,(1 + m)\big)$ unità.

I campi vuoti non limitano nulla.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-routing" alt="Il passo Route: per ogni broker, le sue impostazioni di ordine, Consenti tutti, Escludi tutti e quanti asset può acquistare; sul primo broker, asset esclusi e uno consentito con il suo Acquisto minimo, Acquisto obbligatorio, Acquisto massimo, Margine sul prezzo e Priorità">
</div>

## ⚖️ Obiettivi

Qui ripartisci il denaro che investi ora tra gli asset: un obiettivo $w_i$ per
asset, in percentuale, decimali ammessi. Per calcolare, gli obiettivi devono
sommare esattamente a $100\%$:

$$
\sum_i w_i = 100\%
$$

Due azioni ti aiutano ad arrivarci:

- **Bilancia tutto** ridimensiona ogni obiettivo, mantenendo i loro rapporti:

    $$
    w_i' = \frac{w_i}{\sum_j w_j} \cdot 100\%
    $$

    Se sono tutti $0$, ogni asset riceve una parte uguale. L'arrotondamento
    mantiene il totale esattamente a $100\%$. Per cambiare solo alcune righe,
    **Bilancia al 100%** su una riga dà a quell'asset ciò che manca, o toglie
    l'eccesso, e **Bilancia le righe selezionate al 100%** ridimensiona solo le
    righe che spunti. Non compare quando il totale è già $100\%$, ed è spenta,
    con il motivo, quando un obiettivo non è un numero o quando le righe non
    spuntate fanno già $100\%$ o più.

- **Copia la distribuzione attuale** legge quanto ciascuno di questi asset pesa
  oggi nei broker che spunti, contando solo questi asset e non la liquidità.
  Con $H_i$ il valore di mercato dell'asset $i$ detenuto lì oggi — ciò che ti è
  costato, per un asset senza alcun prezzo, la cui **Valutazione** riporta
  *valutato al costo · nessun prezzo*:

    $$
    w_i = \frac{H_i}{\sum_j H_j} \cdot 100\%
    $$

    I pesi sono arrotondati a $0.01$ punti percentuali e sommano comunque
    esattamente a $100\%$, e un asset inserito a mano riceve $0$. Questi sono
    solo pesi, una base da modificare e non un consiglio: li vedi prima di
    usarli, e un obiettivo che hai modificato non viene sovrascritto senza la
    tua conferma.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-targets" alt="Il passo Obiettivi dell'allocatore PAC: una percentuale obiettivo per asset, con la sua barra di distribuzione, che somma a 100%; Bilancia tutti, disabilitato perché gli obiettivi sono già bilanciati; e Copia distribuzione attuale">
</div>
