# 🔀 2. Route e obiettivi

Dove ogni asset può essere acquistato e la quota dell'intero portafoglio che dovrebbe raggiungere.

## 🔀 Route

Come nel PAC: per ogni broker, scegli quali asset può acquistare, poi, solo dove servono, un **Acquisto minimo**, un **Acquisto massimo**, una **Priorità** e un **Margine sul prezzo**. Vedi
[Route](../pac-allocator/routing-targets.md#routing) nell'allocatore PAC.

Una route non impone mai un acquisto: **Acquisto minimo** si applica solo se il piano
acquista lì. Per fare in modo che il piano raggiunga un determinato valore di un asset, assegna all'asset
stesso un minimo nella colonna **Limiti** del passo **Obiettivi** (vedi
[Obiettivi](#targets)).

## ⚖️ Obiettivi {: #targets }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-step-targets" alt="Il passaggio Obiettivi del Ribilanciatore: la nota su cosa scrivere nella colonna Limiti; per ogni Asset il peso di oggi, la percentuale obiettivo e i campi min e max, con un massimo di 9000 su Apple; e la riga Totale al 100%, con il massimo dei limiti">
</div>

Qui gli obiettivi suddividono il **totale che entra nel piano**; il passo lo denomina
nella prima riga: le posizioni al prezzo odierno, più la liquidità e i
contributi che hai scelto. Chiamiamolo $F$. Un obiettivo $w_i$ per riga, in percentuale,
e gli obiettivi devono sommare esattamente a $100\%$:

$$
\sum_i w_i = 100\%
$$

Il valore ideale di una riga alla fine del piano è $w_i\,F$.

Le righe sono gli asset e, se le aggiungi, le **voci di liquidità**.
**Aggiungi una cassa** crea una riga degli obiettivi a partire dalla liquidità di un broker
in una singola valuta, con un obiettivo e dei limiti, come un asset. Il suo
obiettivo rientra nel $100\%$. È così che mantieni di proposito una parte del
portafoglio in liquidità: il denaro che non finisce né in un asset né in una riga
con un obiettivo viene considerato fuori obiettivo.

**Tutta la cassa**, una scelta di **Aggiungi una cassa**, è un'unica riga per ogni
cassa senza un obiettivo proprio: il suo obiettivo dice *tieni in liquidità questa
quota del portafoglio, ovunque si trovi*. Funziona
[come nel PAC](../pac-allocator/cash-targets.md#all-the-cash), con la differenza
che la base è già tutto, quindi non vi si aggiunge nulla.

!!! example "10 % in cassa"

    Il totale che entra nel piano è 10.000,00 EUR, con obiettivi del 60 % sull'ETF A,
    del 30 % sull'ETF B e del 10 % su **Tutta la cassa**. Il piano punta a tenere
    1.000,00 EUR in liquidità, su qualsiasi broker.

Una colonna **Ora** mostra il peso odierno di ogni riga sullo stesso totale, solo
a titolo informativo: non è un obiettivo. Su **Tutta la cassa** è il peso odierno
di quella liquidità. Senza quella riga, la liquidità senza una voce non ha una
riga, quindi la somma di **Ora** può essere inferiore a $100\%$: la riga **Totale** indica allora
quanto pesa oggi quella liquidità sul totale.

**Bilancia tutto**, **Bilancia al 100%**, il bilanciamento delle righe selezionate e
**Copia la distribuzione attuale** funzionano come nel PAC. **Copia la distribuzione attuale**
pesa solo gli asset, non la liquidità, e lascia invariati gli obiettivi delle voci
di liquidità.

La colonna **Limiti** contiene un minimo e un massimo del valore di ogni riga alla
fine del piano, come nel PAC, ma una percentuale è calcolata su $F$: `35%` significa
$35\%$ del totale che entra nel piano. Un campo vuoto non stabilisce alcun limite. Un limite
è un vincolo rigido: il piano non termina al di fuori di esso, salvo che
l'arrotondamento al centesimo possa spingere una voce di liquidità con una fascia
molto stretta leggermente oltre il suo limite, e una nota sul risultato indica allora
di quanto. **Controlla i limiti** e la riga **Totale** funzionano come nel PAC, sullo
stesso totale.

Il valore alla fine del piano include ciò che già possiedi e, con **Investi soltanto**,
non viene venduto nulla. Quindi un minimo su un asset fa sì che il piano acquisti
solo se tale minimo è superiore al valore odierno dell'asset, mentre un massimo
inferiore al valore odierno dell'asset non lascia alcun piano possibile.

### 🚫 Non comprare mai un Asset {: #never-buy }

Come nel PAC, un obiettivo dello 0 % o una casella vuota non impedisce al piano di
[comprare un Asset con i soldi che avanzano](../pac-allocator/routing-targets.md#never-buy).

- **Non ne possiedi**: metti un massimo di `0`.
- **Ne possiedi**: escludilo per ogni Broker in **Route**, così non ne viene comprato altro. Un massimo di `0` chiederebbe di
  venderlo tutto: con **Investi soltanto** allora non c'è alcun piano.

---

<nav class="lf-step-nav" markdown>
[← 1. Scenario, liquidità, broker e posizioni](scenario.md){ .lf-step-nav__prev }
[3. Strategia e calcolo →](strategy.md){ .lf-step-nav__next }
</nav>
