# 🧠 Strategia e calcolo

## 🧠 Strategia

La strategia è **Proporzionale**: solo acquisti, non vende nulla.

Tra tutti i piani di acquisto che rispettano le tue impostazioni, sceglie il
migliore con una cascata di criteri, ciascuno dei quali decide solo tra i piani
ancora in parità su quelli precedenti:

1. **Vicinanza agli obiettivi (distanza L2)**: la distanza più piccola

    $$
    D = \sum_i \big(V_i - w_i\,R\big)^2
    $$

    dove $V_i$ è il valore dell'asset $i$ dopo il piano, $w_i$ il suo
    obiettivo, e $R$ la **Base degli obiettivi**: la liquidità che hai scelto
    che può raggiungere un broker dove può acquistare (in un PAC nulla è già
    investito). Quindi $w_i\,R$ è il valore ideale dell'asset $i$. I valori
    sono nella valuta di valutazione, al prezzo di quotazione, senza commissioni
    o margine sul prezzo. Elevare al quadrato fa pesare di più gli scarti
    grandi, e $D$ è misurato in unità monetarie al quadrato, per esempio EUR².

2. **Liquidità non investita**: il minimo denaro lasciato fuori dagli asset,
    $R - \sum_i V_i$.

3. **Priorità di Broker e fonti**: la somma più piccola dei numeri di
    **Priorità** degli ordini e delle fonti di liquidità che il piano usa.

4. **Costi espliciti (commissioni, spread, margine)**: il totale più basso di
    commissioni, spread di conversione e margine sul prezzo, nella valuta di
    valutazione.

5. **Numero di ordini**: il minor numero di ordini.

Un ordine fisso di asset e broker risolve qualsiasi parità finale, quindi una
ricerca che si completa dà sempre lo stesso piano per gli stessi dati; una
ricerca interrotta da un limite di tempo o di nodi può dare un piano diverso su
una macchina più lenta o più occupata.

## ✅ Riepilogo {: #review }
Un ultimo controllo prima del calcolo. Elenca la copia completa che verrà
inviata (il backend riceve questa copia, e solo questa), segnala i campi ancora
da completare e offre **Calcola piano**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-review" alt="Il passo Riepilogo: il riepilogo di ogni passo, con il passo Obiettivi segnalato; il campo ancora da completare prima di calcolare, con un link al suo passo; Dati di calcolo compressi; e Calcola piano, disabilitato finché quel campo non viene completato">
</div>

## ⏳ Mentre calcola {: #while-it-calculates }
Mentre la richiesta è attiva, il pianificatore mostra **Calcolo in corso** e la
configurazione è bloccata. **Interrompi attesa** interrompe solo l'attesa: il
server può comunque finire, e quella risposta viene scartata.

Se modifichi la bozza dopo un risultato, appare un banner **Risultato non
aggiornato**: i valori precedenti possono ancora essere consultati, ma non
descrivono più la bozza corrente. Dal banner, **Torna a Riepilogo** riporta
all'ultimo passo, e **Elimina il risultato precedente** rimuove il vecchio
risultato e ti porta lì.
