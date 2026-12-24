# 🪙 La cassa negli obiettivi

Nel [passo Obiettivi](routing-targets.md#targets), una riga può anche essere cassa: la liquidità di un broker in una
valuta, oppure tutta la liquidità senza un obiettivo proprio.

## 💶 La cassa come obiettivo {: #cash-as-a-target }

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

??? info "Arrotondamento e una fascia di liquidità stretta"

    L'arrotondamento al centesimo può spingere una voce di liquidità con una fascia molto stretta leggermente oltre il suo limite. Una nota sul risultato
    indica poi di quanto.

## 🧺 Tutta la cassa {: #all-the-cash }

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

---

<nav class="lf-step-nav" markdown>
[← 2. Route e obiettivi](routing-targets.md){ .lf-step-nav__prev }
[3. FX (solo quando necessario) →](fx.md){ .lf-step-nav__next }
</nav>
