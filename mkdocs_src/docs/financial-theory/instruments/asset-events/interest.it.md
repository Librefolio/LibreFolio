# 📈 Interessi

Un evento di **interessi** rappresenta un pagamento periodico di interessi derivante da uno strumento di debito, da un titolo a reddito fisso o da un accordo di finanziamento.

---

## 📖 Definizione

L'interesse è il costo del prestito di denaro, pagato dall'emittente (mutuatario) al detentore (prestatore). Per gli investitori, i pagamenti di interessi rappresentano il reddito ottenuto dal possesso di obbligazioni, note, depositi a termine o prestiti peer-to-peer.

A differenza dei dividendi (che dipendono dagli utili aziendali), i pagamenti di interessi sono **contrattualmente obbligatori**: l'emittente deve corrispondere il tasso concordato indipendentemente dai risultati finanziari.

**Piani interessi comuni:**

| Frequenza | Strumenti tipici |
|-----------|-------------------|
| Mensile | Conti di risparmio, prestiti P2P |
| Trimestrale | Obbligazioni societarie, alcune obbligazioni governative |
| Semestrale | Titoli del Tesoro statunitensi, molte obbligazioni governative europee |
| Annuale | Alcune obbligazioni societarie, depositi a termine |
| A scadenza | Obbligazioni zero-coupon, certificati di deposito |

---

## 🧮 Formule degli interessi

??? example "📏 Interesse semplice"

    Interesse calcolato solo sul capitale iniziale, senza capitalizzazione:

    $$
    I = P \times r \times t
    $$

    Dove:

    - $P$ = capitale (investimento iniziale)
    - $r$ = tasso di interesse annuo (ad es. 0,04 per il 4%)
    - $t$ = tempo in anni

    Utilizzato per: prestiti a breve termine, alcuni conti di risparmio, buoni del Tesoro a breve termine.

??? example "📈 Interesse composto"

    Interesse calcolato sul capitale **più** gli interessi precedentemente accumulati:

    $$
    A = P \times \left(1 + \frac{r}{n}\right)^{n \times t}
    $$

    Dove:

    - $A$ = importo finale (capitale + interessi)
    - $P$ = capitale
    - $r$ = tasso di interesse annuo
    - $n$ = frequenza di capitalizzazione per anno (12 = mensile, 4 = trimestrale, 1 = annuale)
    - $t$ = tempo in anni

    L'interesse maturato è: $I = A - P$

    Utilizzato per: la maggior parte delle obbligazioni, conti di risparmio con reinvestimento, piattaforme P2P.

---

## 📉 Impatto sul prezzo di mercato

Per le **obbligazioni con cedola**, i pagamenti di interessi provocano un azzeramento periodico della componente di **rateo** (interessi maturati):

1. Tra una data di cedola e l'altra, il "prezzo tel quel" dell'obbligazione (prezzo secco + rateo) aumenta gradualmente
2. Alla data di pagamento della cedola, il rateo si azzera
3. Il prezzo secco può calare leggermente intorno alla data di stacco della cedola

??? example "Ciclo cedolare di un'obbligazione"

    Un'obbligazione con valore nominale di 1.000 € paga una cedola annua del 4% su base semestrale (20 € ogni 6 mesi).

    - **Giorno prima della cedola**: prezzo secco 980 €, rateo 20 € → prezzo tel quel 1.000 €
    - **Data della cedola**: il rateo si azzera a 0 €, l'investitore riceve 20 € in contanti
    - **Giorno dopo la cedola**: prezzo secco 980 €, rateo ≈ 0,11 € → prezzo tel quel 980,11 €

Per gli asset di tipo **investimento programmato** in LibreFolio, gli eventi di interessi modificano direttamente il prezzo calcolato. A partire dall'ultima cedola pagata (o dall'inizio, quando nessuna è stata pagata):

$$
\text{prezzo}(d) = V_0 + I_{accrued}(d) - \sum_{k} C_k
$$

Dove:

- $V_0$ = valore iniziale dell'investimento
- $I_{accrued}(d)$ = interessi maturati fino alla data $d$
- $\sum_k C_k$ = somma degli eventi `INTEREST` manuali (i pagamenti che registri) con data fino a $d$

Una cedola generata automaticamente (un periodo con `generate_interest`) non è un termine di questa somma: azzera il rateo e le rettifiche manuali, e il giorno successivo riparte da $V_0$. Gli eventi manuali `PRICE_ADJUSTMENT` si sommano allo stesso valore corrente (vedi [Rettifica prezzo](price-adjustment.md)).

---

## 📊 Metriche di rendimento

??? example "📐 Rendimento corrente"

    La misura di rendimento più semplice: il reddito annuo rispetto al prezzo corrente:

    $$
    \text{Rendimento corrente} = \frac{\text{Cedola annua}}{\text{Prezzo di mercato corrente}} \times 100
    $$

    Dove:

    - **Cedola annua** = totale dei pagamenti cedolari per anno (ad es. 40 € per un'obbligazione con cedola del 4% e valore nominale di 1.000 €)
    - **Prezzo di mercato corrente** = quanto pagheresti per acquistare l'obbligazione oggi

    Limite: ignora le plusvalenze/minusvalenze in caso di detenzione fino a scadenza.

??? example "📐 Rendimento alla scadenza (YTM)"

    Il rendimento totale atteso se l'obbligazione viene detenuta fino alla scadenza, tenendo conto di **tutti** i flussi di cassa: pagamenti delle cedole, rimborso del valore nominale e differenza tra prezzo di acquisto e valore nominale.

    Lo YTM è il tasso $y$ che soddisfa:

    $$
    P = \sum_{t=1}^{T} \frac{C}{(1+y)^t} + \frac{F}{(1+y)^T}
    $$

    Dove:

    - $P$ = prezzo di mercato corrente
    - $C$ = pagamento cedolare per periodo
    - $F$ = valore nominale (rimborsato a scadenza)
    - $T$ = numero di periodi fino alla scadenza
    - $y$ = rendimento alla scadenza (per periodo)

    Lo YTM deve essere risolto numericamente (non esiste una soluzione in forma chiusa).

---

## 🧮 Come LibreFolio gestisce gli interessi

In LibreFolio, un evento `INTEREST` (e la corrispondente transazione di portafoglio) viene registrato con:

- **Data**: la data di pagamento degli interessi
- **Importo**: l'importo in contanti ricevuto
- **Valuta**: la valuta del pagamento

### La differenza contabile: interessi vs. dividendi
È fondamentale distinguere a livello di database tra una transazione di **interessi** e una di **dividendi**:

1. **Interessi (basati su debito/rendimento)**: un pagamento di interessi rappresenta il rendimento su debito o depositi in contanti (ad es. conti di risparmio bancari, prestiti P2P o cedole obbligazionarie). Nel monitoraggio del portafoglio in partita doppia, questi rappresentano flussi di cassa in entrata (`cash.amount > 0`) in cui l'asset sottostante è facoltativo. La transazione nel database richiede `quantity = 0` perché durante un pagamento di interessi in contanti non viene scambiata alcuna unità dell'asset.
2. **Dividendi (basati su capitale proprio)**: un dividendo è una distribuzione di utili pagata agli azionisti. Richiede tassativamente l'esistenza di un asset azionario sottostante (l'asset è obbligatorio) e il pagamento dipende direttamente dal numero di azioni possedute alla data di stacco. Proprio come gli interessi, i dividendi sono puri movimenti di cassa (`quantity = 0`).

Per i provider asset di tipo **investimento programmato**, il rateo guida direttamente il calcolo del prezzo. Un evento `INTEREST` viene generato automaticamente solo per i periodi configurati con `generate_interest` abilitato: a ogni data di maturazione di tale periodo, l'evento riporta gli interessi maturati (il valore al di sopra del capitale, solo quando positivo), poi il valore viene riportato al capitale e la maturazione ricomincia. Senza questo flag, nessun evento `INTEREST` viene emesso e la maturazione si limita ad aumentare il valore. Per le obbligazioni con prezzo di mercato, gli eventi di interessi servono come indicatori informativi.

---

## 🔗 Correlati

- 📅 **[Panoramica degli eventi degli asset](index.md)** — Tutti i tipi di evento
- 📆 **[Convenzioni di conteggio dei giorni](../../fundamentals/day-count.md)** — Come vengono calcolati i periodi di maturazione degli interessi
- 🏁 **[Regolamento a scadenza](maturity-settlement.md)** — Rimborso finale del capitale alla scadenza dell'obbligazione
- 📈 **[Rendimenti e tassi di crescita](../../fundamentals/returns.md)** — Misurare il rendimento totale
