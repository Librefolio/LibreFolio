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

    - $R$ è la **Base degli obiettivi**: la liquidità che hai scelto e che può raggiungere un broker presso cui può acquistare, oppure una
      [cassa con un obiettivo](routing-targets.md#cash-as-a-target). Con un obiettivo su
      [**Tutta la cassa**](routing-targets.md#all-the-cash), comprende tutti i soldi che hai scelto.
    - $D$ è la distanza dagli obiettivi. Senza un obiettivo su una cassa, $D = \sum_i (V_i - w_i\,R)^2 + N^2$, con $V_i$
      il valore dell'asset $i$ dopo il piano, $w_i$ il suo obiettivo e $N$ la parte della base che non finisce in nessun asset.
    - Con un obiettivo su una cassa, quella cassa conta come un asset, e il denaro speso in costi conta come se fosse ancora
      in cassa, dove pesa di più. Quindi pagare una commissione non avvicina mai il piano.
    - Con un obiettivo $w$ su **Tutta la cassa**, la liquidità senza un obiettivo proprio si misura da $w\,R$, non da zero.
    - I valori sono al prezzo di quotazione, senza commissioni né margine. $D/R$ è la **Distanza in denaro** del risultato.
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

??? info "Uno scenario molto grande viene rifiutato"

    Uno scenario oltre la dimensione che lo strumento accetta non viene calcolato, e i passaggi che mostrano cifre lo
    dicono prima che tu clicchi **Calcola piano**. Togli qualche asset o broker, oppure disattiva le route che non ti
    servono. Un asset con molti paesi e settori è quello che pesa di più.

## ⏳ Mentre calcola {: #while-it-calculates }
Il pianificatore mostra **Calcolo in corso** e blocca la configurazione. **Interrompi il calcolo** lo
ferma; la configurazione resta com'è.

Il calcolo esegue tre ricerche. Su un server con meno di tre processori utilizzabili fanno a turno, e il pannello dice a
che turno è. Mentre cercano, la sua barra conta i secondi sul loro limite di tempo; prima e dopo si muove soltanto.

Se modifichi la bozza dopo un risultato, compare un banner **Risultato non aggiornato**: le vecchie cifre restano leggibili,
ma non descrivono più la bozza.

- **Torna a Riepilogo** ti riporta all'ultimo passaggio.
- **Scarta il risultato precedente** elimina il vecchio risultato e ti porta lì anche in questo caso.

### 🔁 Continuare a cercare, o tenere il piano {: #keep-searching }

Quando la ricerca si ferma al limite di tempo con un piano che non ha potuto dimostrare essere il migliore, la pagina
mostra quel piano e chiede che cosa fare. Quando lo sa, dice anche quanto dista al massimo il piano dal migliore possibile.

- **Continua a cercare** esegue un altro giro, da dove si era fermato il precedente e con tutto il tempo da capo.
- **Va bene così** tiene il piano. Durante un altro giro questo pulsante prende il posto di **Interrompi il calcolo**, e tiene
  il piano già trovato.

Senza una risposta entro 2 minuti la ricerca si chiude e il piano resta. Un altro giro può solo migliorare il piano: quello
che vedi non lo perdi mai.

<!-- [Screenshot Placeholder: pac-search-paused — la fascia sopra un piano non dimostrato ottimo, con Continua a cercare e Va bene così] -->

!!! example "Un altro giro"

    Il primo giro si ferma con un piano che dista al massimo 4,20 € dal migliore possibile. Fai clic su **Continua a
    cercare**, e il secondo giro porta la distanza a 0,90 €. Fai clic su **Va bene così**: un'altra attesa potrebbe
    migliorare il piano di 0,90 € al massimo.

La pagina lo chiede solo per un piano che un'altra ricerca può migliorare: mai per un **Ottimo dimostrato**, né quando non
c'è un piano.

??? info "Perché una ricerca si chiude prima"

    Il piano resta, e una riga dice perché la ricerca è stata chiusa:

    - un altro calcolo aveva bisogno del suo posto sul server;
    - hai chiesto un piano nuovo in un'altra scheda;
    - il server non aveva memoria per un altro giro;
    - il server si sta fermando;
    - il collegamento col server è caduto;
    - la ricerca successiva si è fermata per un errore;
    - sei tornato alla configurazione, o l'hai cambiata.

---

<nav class="lf-step-nav" markdown>
[← 3. FX (solo quando serve)](fx.md){ .lf-step-nav__prev }
[5. Leggere il risultato →](result.md){ .lf-step-nav__next }
</nav>
