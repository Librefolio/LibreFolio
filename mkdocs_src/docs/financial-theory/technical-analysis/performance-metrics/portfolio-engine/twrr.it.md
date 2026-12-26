# ⏱️ TWRR (Time-Weighted Rate of Return)

## 💡 Che cos'è?
Il TWRR misura la performance **"pura"** degli asset e della strategia che hai scelto (il Mercato), ignorando completamente il momento e l'entità dei tuoi depositi o prelievi.

LibreFolio rileva le interruzioni dei sottoperiodi dovute a flussi esterni a partire dalle variazioni della base patrimoniale. Ciò include il capitale in natura valorizzato derivante da RETTIFICA/TRASFERIMENTO ASSET, per cui gli asset conferiti inizialmente sono trattati come capitale dell'investitore che entra nel portafoglio, non come rendimento di mercato. Una rettifica in uscita non ha valore e non costituisce un flusso ([Capitale versato — Rettifiche in uscita](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)): il valore delle sue quote esce dal NAV, e il rendimento del giorno la interpreta come una perdita.

È la metrica standard utilizzata dai fondi comuni e dagli ETF, perché i gestori dei fondi non hanno alcun controllo su quando i clienti depositano o prelevano capitale; devono essere valutati esclusivamente in base ai rendimenti degli investimenti sottostanti.

---

## 🧩 Che cos'è un sottoperiodo?
Per isolare la performance degli asset dalla tempistica dei flussi di cassa, il TWRR suddivide l'arco temporale di valutazione in intervalli più piccoli chiamati **sottoperiodi**.

Un **sottoperiodo** è un intervallo di tempo continuo compreso tra due flussi di cassa esterni consecutivi (depositi o prelievi).

Per definizione:
* Un nuovo sottoperiodo inizia immediatamente dopo qualsiasi flusso di cassa esterno.
* Durante un dato sottoperiodo, **nessun capitale esterno viene aggiunto o rimosso** dal portafoglio.
* Di conseguenza, qualsiasi variazione del valore del portafoglio durante un sottoperiodo è determinata interamente dalla performance degli asset (fluttuazioni di prezzo, dividendi, interessi).

---

## 🧮 Come funziona
Il TWRR calcola il tasso di rendimento di ciascun sottoperiodo singolarmente e poi li concatena (moltiplicandoli) tra loro.

$$
R_{\text{TWRR}} = \prod_{i=1}^{n} (1 + r_i) - 1 = (1 + r_1) \times (1 + r_2) \times \dots \times (1 + r_n) - 1
$$

**Descrizione delle variabili:**

* $r_i$ = Il tasso di rendimento del sottoperiodo $i$.
* $n$ = Il numero totale di sottoperiodi.

---

## 🛒 Un giorno con nuovo denaro e un acquisto {: #new-money-day }

LibreFolio conosce un solo valore al giorno, quello di chiusura. Quando depositi e compri nello stesso giorno, il prezzo
può muoversi tra il tuo acquisto e la chiusura. Quel movimento riguarda tutto il denaro in gioco dopo l'acquisto, nuovo
denaro compreso.

Perciò il giorno viene tagliato in due all'acquisto, e i due rendimenti vengono moltiplicati:

$$
r = \left(1 + \frac{V_1 - F - G - V_0}{V_0}\right) \times \frac{V_1}{V_1 - G} - 1
$$

* $V_0$, $V_1$ = il valore del portafoglio alla chiusura di ieri e di oggi.
* $F$ = il deposito netto del giorno.
* $G$ = quanto hanno guadagnato gli acquisti del giorno dal prezzo che hai pagato alla chiusura, meno i costi del giorno:
  commissioni e imposte collegate a quegli acquisti, a un deposito o a nulla, e quanto un cambio di valuta ha perso rispetto al tasso
  del giorno.

!!! example "Un deposito grande accanto a un saldo piccolo"

    Hai €50 in contanti. Oggi depositi €5.000, compri 50 quote a €100, e chiudono a €98: una perdita di €100
    su €5.050. Allora $V_1 = 4.950$, $G = -100$, e il rendimento del giorno è $4.950 / 5.050 - 1 = -1.98\%$. Dividere la
    perdita per i €50 del giorno prima darebbe -200%.

In un giorno senza deposito netto, o in cui gli acquisti non hanno guadagnato nulla entro la chiusura, $r$ è il semplice
$(V_1 - F - V_0) / V_0$.

??? info "Cosa un solo valore al giorno non può dire"

    - **Quale denaro ha pagato.** Con un deposito e un acquisto nello stesso giorno, la regola legge l'acquisto come fatto
      dopo il deposito, anche se l'ha pagato liquidità più vecchia.
    - **Il percorso della giornata.** Ciò che già detenevi è misurato da chiusura a chiusura, prima che l'acquisto venga
      contato. Se compri altre quote di un'azione al prezzo di ieri e chiude in calo del 2%, il calo conta in entrambe le
      metà.
    - **Un costo vecchio.** Una commissione senza [collegamento](../../../../user/transactions/linked-charges/index.md) conta su tutto il denaro, anche
      quando era del denaro vecchio. Hai €1.000, depositi €10.000 e paghi €10 di custodia: il giorno segna -0,09%. Senza
      il deposito segna -1%.
    - **Un costo collegato a una vendita o a un dividendo** conta con quell'operazione, sul denaro che c'era prima del
      deposito.

### 🌱 Un giorno che parte da zero {: #zero-start-day }

Il primo giorno di un portafoglio, o il giorno in cui ne riempi uno svuotato, non ha un «prima». Conta solo la seconda
metà:

$$
r = \frac{V_1}{V_1 - G} - 1
$$

!!! example "Il primo giorno"

    Depositi €5.000 e compri 50 quote a €100; chiudono a €98. Il rendimento del giorno è $4.900 / 5.000 - 1 = -2\%$, e la
    linea del TWRR parte da lì, non da 0.

Un giorno che parte sotto zero, con un portafoglio in debito, rende 0: una percentuale di un debito non ha significato.

---

??? note "Esempio di scomposizione del TWRR"

    ### 🧾 1. Lo scenario

    * **Giorno 0:** Inizi il tuo portafoglio con un deposito iniziale di **€1.000**.
    * **Giorno 10:** Il mercato sale. Il tuo portafoglio vale ora **€1.100**. In questo stesso giorno, depositi altri **€500** in contanti.
    * **Giorno 20:** Il mercato scende. Il tuo portafoglio chiude con un valore finale di **€1.440**.
    
    ### 🧩 2. Suddivisione in sottoperiodi
    La linea temporale viene divisa in due sottoperiodi a causa del flusso di cassa del Giorno 10:
    
    **Sottoperiodo 1 (dal Giorno 0 al Giorno 10):**

    * Valore iniziale (\(V_{\text{start}}\)): **€1.000**
    * Valore finale (\(V_{\text{end}}\) prima del flusso di cassa): **€1.100**
    * Rendimento del sottoperiodo (\(r_1\)):

    \[
    r_1 = \frac{V_{\text{end}}}{V_{\text{start}}} - 1 = \frac{1.100}{1.000} - 1 = +10\%
    \]
    
    **Sottoperiodo 2 (dal Giorno 10 al Giorno 20):**

    * Valore iniziale (\(V_{\text{start}}\) dopo il flusso di cassa): €1.100 + €500 di deposito = **€1.600**
    * Valore finale (\(V_{\text{end}}\)): **€1.440**
    * Rendimento del sottoperiodo (\(r_2\)):

    \[
    r_2 = \frac{V_{\text{end}}}{V_{\text{start}}} - 1 = \frac{1.440}{1.600} - 1 = -10\%
    \]
    
    ### 🧮 3. Svolgimento del calcolo del TWRR
    Concateniamo i rendimenti dei sottoperiodi tra loro:
    
    \[
    \begin{aligned}
    R_{\text{TWRR}} &= (1 + r_1) \times (1 + r_2) - 1 \\
    &= (1 + 0.10) \times (1 - 0.10) - 1 \\
    &= 1.10 \times 0.90 - 1 \\
    &= 0.99 - 1 \\
    &= -1\%
    \end{aligned}
    \]
    
    Gli asset che hai scelto sono saliti del 10% e poi scesi del 10%, con un rendimento netto a livello di asset pari a **-1%**.
    
    ### ⚖️ 4. TWRR vs. ROI semplice
    Calcoliamo il **ROI semplice** per lo stesso identico scenario, per vedere il contrasto:

    * Liquidità netta totale investita = €1.000 + €500 = **€1.500**
    * Valore finale del portafoglio = **€1.440**
    * ROI semplice:

    \[
    ROI = \frac{1.440 - 1.500}{1.500} = -4\%
    \]
    
    **Perché sono diversi?**

    * Il **ROI semplice (-4%)** mostra la performance effettiva e grezza del tuo portafoglio. Viene penalizzato perché hai depositato €500 subito prima di un calo del 10%, rendendo la tua perdita più pesante in termini assoluti.
    * Il **TWRR (-1%)** isola la performance della strategia degli asset. Mostra cosa sarebbe successo se avessi investito un'unica somma all'inizio senza mai più toccarla.

---

## 🎯 Quando usarlo
* Per giudicare la qualità degli **asset e della strategia che hai scelto**, indipendentemente dal tuo tasso di risparmio personale o dalla tua tempistica.
* Per confrontare la performance del tuo portafoglio direttamente con benchmark esterni (come l'S&P 500 o un ETF su indice).

---

## 🚫 Quando il TWRR non viene mostrato {: #when-no-twrr }

La scheda KPI e la linea TWRR del grafico della dashboard seguono la stessa regola: la scheda è l'ultimo punto della linea.
Un giorno non ha un TWRR in cinque casi:

- **I tuoi debiti superano ciò che possiedi**: il portafoglio vale meno di zero, e la percentuale di un debito non ha significato.
- **È stato perso tutto**: non resta nulla su cui capitalizzare i rendimenti successivi.
- **Il portafoglio è vuoto da quando il periodo si è aperto**: nulla ha ancora prodotto un rendimento.
- **Il periodo non contiene depositi né prelievi**: per esempio, inizia dopo il tuo ultimo movimento di questo tipo.
- **Il valore non è noto**: un asset non ha né un prezzo né un costo, e il resto non vale nulla.

In un giorno simile la scheda mostra `—` e la linea presenta un'interruzione. Anche l'[effetto timing](timing-effect.md), che
richiede il TWRR, mostra `—`. La linea riprende quando il valore torna sopra lo zero.

!!! example "Un giorno senza prezzo"

    I tuoi 1.000 € sono tutti in un fondo. Viene sostituito da uno nuovo, che per un giorno non ha un prezzo e poi vale
    1.050 €. Quel giorno segna `—`, e il successivo +5 %. Il denaro che metti o togli in un giorno simile conta nel primo
    giorno successivo con un valore.

### 🏁 Un portafoglio che hai svuotato {: #emptied }

Quando vendi tutto e prelevi la liquidità, il denaro che hai tolto dice quanto ha reso l'ultimo giorno. Quel giorno ha quindi
il suo rendimento, e la scheda e la linea restano su quel numero finché non depositi di nuovo. I giorni a zero non aggiungono
né guadagni né perdite.

!!! example "Venduto sotto l'ultimo prezzo"

    Un anno inizia con un portafoglio che vale 1.000 €. A novembre vale 1.050 €; vendi tutto per 980 € e li prelevi. Il TWRR
    dell'anno è −2 %, ed è ancora −2 % a dicembre.

Il primo punto della linea è sempre 0, il punto da cui parte ogni rendimento del periodo, a meno che il periodo si apra con un
[giorno che parte da zero](#zero-start-day).

---

!!! tip "Analizzare la differenza di performance"

    Per capire come i tuoi flussi di cassa personali hanno fatto sì che i tuoi rendimenti effettivi si discostassero dal rendimento puro della strategia (TWRR), consulta la pagina [effetto timing](timing-effect.md).
