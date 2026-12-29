# 🧠 3. Strategia e calcolo

Quanto il piano può spendere per avvicinarsi agli obiettivi, l'ultimo controllo prima del calcolo, e cosa fa il motore con esso.

## 💱 FX (solo quando serve)

Come nel PAC: un tasso per coppia di valute, **Auto** o **Manuale**, uno
**Spread di conversione**, il controllo di coerenza tra i tassi e la regola di
arrotondamento. Vedi [FX](../pac-allocator/fx.md) nell'allocatore PAC.

## 🧠 Strategia {: #strategy }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-strategy" alt="Il passaggio Strategia con Investi e vendi scelto: sotto, le cinque scelte di Fedeltà al target, con Bilanciato scelto, e la tabella Costo massimo accettabile, con somme di soldi nel posto sbagliato, una segnata come riferimento, e quanto il piano può spendere per ciascuna a tre livelli di fedeltà">
</div>

Ci sono due strategie:

- **Investi soltanto**: usa la liquidità per comprare ciò che è sotto
  l'obiettivo. Non vende nulla.
- **Investi e vendi**: può anche vendere, sulle route dove **Vendi** è attivo, per
  avvicinarsi di più agli obiettivi.

Per stimare le tasse sulle vendite, **Investi e vendi** ha bisogno del **Prezzo
medio di carico** delle posizioni che può vendere, nel passaggio **Asset**, e delle
tue regole fiscali, nel passaggio **Fisco**. Sono stime prudenti, non un calcolo fiscale.

Sotto di esse scegli la **Fedeltà al target**, con le stesse cinque opzioni
del PAC: **Attento ai costi**, **Bilanciato** (il predefinito), **Fedele al target**,
**Target prima di tutto** e **Personalizzata**.

Tra tutti i piani che rispettano le tue impostazioni, il calcolo sceglie quello
con il punteggio più basso

$$
J = \lambda\,\frac{D}{F} + C
$$

- $F$ è il totale che entra nel piano, la base degli obiettivi.
- $D$ è la distanza dagli obiettivi, su ogni asset, ogni voce di liquidità con
  un obiettivo e la parte del totale che non finisce né negli asset né nelle voci
  di liquidità. Questa somma è tutta la regola solo quando nessuna cassa ha un
  obiettivo:

    $$
    D = \sum_i \big(V_i - w_i\,F\big)^2 + \sum_c \big(K_c - w_c\,F\big)^2 + N^2,
    \qquad N = F - \sum_i V_i - \sum_c K_c
    $$

    dove $V_i$ è il valore dell'asset $i$ dopo il piano (le unità che possiedi
    più quelle acquistate, meno quelle vendute, al prezzo di quotazione, senza commissioni né margine
    sul prezzo), $K_c$ la liquidità rimasta nella voce di liquidità $c$, entrambi
    nella valuta di valutazione, e $N$ ciò che non finisce in nessun asset e in
    nessuna voce di liquidità con un obiettivo proprio: l'altra liquidità, i
    contributi non utilizzati e il denaro che il piano spende.

    Con un obiettivo su una cassa, il denaro che il piano spende conta come se
    fosse ancora in cassa, dove pesa di più: pagare una commissione non avvicina
    mai il piano agli obiettivi. Con un obiettivo $w$ su
    [**Tutta la cassa**](routing-targets.md#targets), la liquidità senza un
    obiettivo proprio si misura da $w\,F$, non da zero.

- $C$ sono i **Costi e commissioni**: quanto ti costa il piano, cioè commissioni,
  spread di cambio valuta, margini sul prezzo, tasse sulle vendite e
  arrotondamento.
- $\lambda$ deriva dalla fedeltà: $1/4$ per **Attento ai costi**, $1$ per
  **Bilanciato**, $4$ per **Fedele al target** e, per **Personalizzata**, il
  valore ricavato dalla cifra che scrivi. **Target prima di tutto** non ha
  $\lambda$: il piano prima rende $D$ il più piccolo possibile, poi, tra quei
  piani, $C$.

La tabella **Costo massimo accettabile** traduce la fedeltà in denaro, come nel
PAC, ma su $F$: la riga sopra di essa recita *Le cifre valgono per il tuo totale
di* ed è seguita da $F$. Ogni riga è un importo di denaro nel posto sbagliato $d$: la
riga di **riferimento** è la cifra tonda più vicina al $5\%$ di $F$, scelta come
nel PAC, e le altre righe sono un quinto, la metà e il doppio di essa. Ogni
cella è il massimo che il piano può spendere per rimettere quel denaro dove lo
vogliono gli obiettivi:

$$
\frac{2\,\lambda\,d^2}{F}
$$

Se rimetterlo a posto costa di più, il piano lascia il denaro dov'è. La tabella
quindi non è un budget che il piano spende: è il prezzo oltre il quale il piano
preferisce lo scostamento al costo. **Target prima di tutto** non ha colonna, perché
non ha un massimo. Con **Personalizzata**, la cifra che scrivi è la cella della
riga di riferimento.

Tra piani con lo stesso punteggio, il calcolo preferisce il minor numero di
operazioni (ordini, depositi, trasferimenti e cambi valuta), poi la somma più
piccola dei numeri di **Priorità** delle route usate dal piano, poi un ordine
fisso di asset e broker.

## ✅ Riepilogo, copie e attesa

La fase **Riepilogo**, il modo in cui i valori copiati vengono contrassegnati
e riletti e il pannello **Calcolo in corso** funzionano come nel PAC: vedi
[Riepilogo](../pac-allocator/strategy.md#review),
[Valori copiati o digitati](../pac-allocator/index.md#copied-or-typed-values) e
[Mentre calcola](../pac-allocator/strategy.md#while-it-calculates) nell'allocatore PAC.
Lo stesso vale per la scelta di
[continuare a cercare](../pac-allocator/strategy.md#keep-searching) quando un piano non è
dimostrato il migliore.

Prima di un calcolo, le
posizioni che hai copiato e non modificato vengono rilette da LibreFolio, come
prezzi, tassi e saldi; una posizione copiata che LibreFolio non ha più viene
letta come chiusa, a zero. Una quantità che hai modificato resta come l'hai
digitata.

## 🧮 Cosa fa il motore di calcolo

Il motore è quello dell'allocatore PAC, con le tue posizioni al suo interno. Le sue tre
proprietà valgono anche qui: compra secondo gli incrementi di ciascun broker, i
numeri che pubblica derivano da aritmetica esatta e non spaccia mai per ottimale
un piano non dimostrato.

Ogni calcolo esegue **tre ricerche**, ciascuna con il proprio punto di partenza
casuale. Un piano è contrassegnato come **Ottimo dimostrato** solo quando almeno
due di esse hanno chiuso la ricerca sullo stesso valore migliore; altrimenti il
miglior piano trovato viene pubblicato come **Ottimo locale**. Allo stesso modo,
**Infattibilità dimostrata** richiede due ricerche che siano arrivate a quel
verdetto. Ogni ricerca ha un limite di tempo, oggi 30 secondi, e
di nuovo tutto intero a ogni altro giro. Su un server con
meno di tre processori utilizzabili le ricerche procedono a turni, quindi
l'attesa può essere più lunga.

---

<nav class="lf-step-nav" markdown>
[← 2. Route e obiettivi](routing-targets.md){ .lf-step-nav__prev }
[4. Leggere il risultato →](result.md){ .lf-step-nav__next }
</nav>
