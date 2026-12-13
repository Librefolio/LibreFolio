# 🧠 4. Strategia e calcolo

Gli ultimi passaggi indicano quanto il piano può spendere per avvicinarsi agli obiettivi, controllano la bozza ed eseguono il calcolo.

## 🧠 Strategia

La strategia è **Proporzionale**: acquista in modo che il denaro investito sia distribuito tra gli asset nel modo più vicino possibile ai tuoi obiettivi. Acquista soltanto; non vende mai.

Scegli la **Fedeltà al target**: quanto il piano può spendere per avvicinarsi agli obiettivi.

| Livello | Che cosa fa il piano |
|---|---|
| **Attento ai costi** | Si muove solo per scostamenti grandi |
| **Bilanciato** (predefinito) | Una via di mezzo |
| **Fedele al target** | Si muove anche per scostamenti piccoli |
| **Target prima di tutto** | Paga qualsiasi costo pur di avvicinarsi |
| **Personalizzata** | Scrivi tu quanto accetti di spendere per la riga di riferimento della tabella qui sotto |

### 💰 Costo massimo accettabile

La tabella traduce la fedeltà in denaro. Ogni riga è una somma di denaro nel posto sbagliato; ogni cella è il massimo che il piano può spendere per rimetterla dove la vogliono gli obiettivi. Se rimetterla a posto costa di più, il piano lascia lo scostamento.

- La riga di **riferimento** è una cifra tonda, una potenza di dieci da 10 a 10.000 (da 1.000 a 1.000.000 in una valuta senza centesimi, come lo yen): quella più vicina al 5 % della base degli obiettivi. Su una base molto piccola o molto grande resta alla prima o all'ultima di esse.
- Le altre righe sono un quinto, la metà e il doppio del riferimento.
- Con **Personalizzata**, la cifra che scrivi è la cella della riga di riferimento. **Target prima di tutto** non ha colonna: non ha un massimo.

!!! example "Una base di 47.000 €"

    Le righe sono 200, 500, 1.000 e 2.000 €. Con **Bilanciato**, riportare 1.000 € sull'obiettivo vale al massimo 42,55 €; con **Attento ai costi**, 10,64 €; con **Fedele al target**, 170,21 €.

Quindi la tabella non è un budget che il piano spende: è il prezzo oltre il quale il piano preferisce lo scostamento al costo.

??? info "📐 Il punteggio che il piano minimizza"

    Tra tutti i piani che rispettano le tue impostazioni, il calcolo sceglie quello con il punteggio più basso

    $$
    J = \lambda\,\frac{D}{R} + C
    $$

    - $R$ è la **Base degli obiettivi**: la liquidità che hai scelto e che può raggiungere un broker presso cui può acquistare.
    - $D$ è la distanza dagli obiettivi, $D = \sum_i (V_i - w_i\,R)^2 + N^2$, con $V_i$ il valore dell'asset $i$
      dopo il piano, $w_i$ il suo obiettivo e $N$ la parte della base che non finisce in nessun asset. I valori sono al prezzo
      di quotazione, senza commissioni né margine. $D/R$ è la **Distanza in denaro** del risultato.
    - $C$ sono **Costi e commissioni**: commissioni, spread di cambio, margini sul prezzo e arrotondamenti.
    - $\lambda$ è $1/4$ per **Attento ai costi**, $1$ per **Bilanciato**, $4$ per **Fedele al target**; per
      **Personalizzata**, il valore ricavato dalla tua cifra.

    Spostare $d$ da dove ce n'è troppo a dove manca riduce $D$ di circa $2\,d^2$, quindi una cella della
    tabella è $2\,\lambda\,d^2 / R$. **Target prima di tutto** non ha $\lambda$: prima rende $D$ il più piccolo possibile, poi,
    tra quei piani, $C$.

??? info "Pareggi: quando due piani ottengono lo stesso punteggio"

    Tra i piani con lo stesso punteggio il calcolo preferisce, in ordine: il minor numero di operazioni (ordini, movimenti di denaro
    e scambi), la somma più bassa dei valori **Priorità** utilizzati, poi un ordine fisso di asset e broker.

    Più piani possono raggiungere esattamente lo stesso punteggio migliore: ciascuno è ottimale, e il calcolo dimostra solo che il
    punteggio non può essere battuto. Un piano proveniente da una ricerca fermata da un limite di tempo o di nodi non è dimostrato, e gli stessi dati possono
    darne uno diverso.

## ✅ Riepilogo {: #review }
Un ultimo controllo prima del calcolo:

1. Leggi il riepilogo di ogni passaggio. Un passaggio a cui manca qualcosa è segnalato, con un link al passaggio stesso.
2. Espandi **Dati del calcolo** per vedere la copia completa che sarà inviata: il calcolo riceve questa, e solo questa.
3. Clicca **Calcola piano**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-review" alt="Il passaggio Riepilogo: il riepilogo di ogni passaggio, con il passaggio Obiettivi segnalato; il campo ancora da completare prima del calcolo, con un link al suo passaggio; Dati del calcolo chiusi; e Calcola piano, disabilitato finché quel campo non è completato">
</div>

## ⏳ Mentre calcola {: #while-it-calculates }
Il pianificatore mostra **Calcolo in corso** e blocca la configurazione. **Interrompi attesa** ferma solo l'attesa: il
server può comunque finire, e quella risposta viene scartata.

Se modifichi la bozza dopo un risultato, compare un banner **Risultato non aggiornato**: le vecchie cifre restano leggibili,
ma non descrivono più la bozza.

- **Torna a Riepilogo** ti riporta all'ultimo passaggio.
- **Scarta il risultato precedente** elimina il vecchio risultato e ti porta lì anche in questo caso.

---

<nav class="lf-step-nav" markdown>
[← 3. FX (solo quando serve)](fx.md){ .lf-step-nav__prev }
[5. Leggere il risultato →](result.md){ .lf-step-nav__next }
</nav>
