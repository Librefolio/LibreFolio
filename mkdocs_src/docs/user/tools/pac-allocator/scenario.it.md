# 🎬 1. Scenario, liquidità, broker e asset

I primi quattro passi del pianificatore indicano di che denaro disponi, dove puoi acquistare e cosa.

## 🎬 Scenario

Imposta la **Valuta di valutazione**: la valuta in cui gli importi vengono confrontati e sommati. Inizialmente è la
**Valuta predefinita** delle tue preferenze.

- Il denaro resta nella propria valuta: ogni cambio valuta necessario al piano compare nel piano.
- La data di riferimento è sempre oggi. Il pianificatore la imposta di nuovo prima di ogni copia da LibreFolio e prima di ogni
  calcolo.

## 💰 Liquidità

Scegli da dove proviene il denaro. Puoi combinare più fonti:

- **Dai tuoi Broker**: liquidità già presente sui tuoi Broker in LibreFolio. Scegli quanta usarne.
- **Nuovo versamento**: denaro nuovo che aggiungi, come la rata del PAC.
- **Conto esterno**: un saldo su un conto non registrato in LibreFolio, ad esempio presso la tua banca. Dichiari
  quanto c'è e quanto usarne.

Non si acquista nulla da un conto esterno o da un versamento: il loro denaro va a un Broker, che scegli nel passo
**Broker**. Ogni importo resta nella propria valuta.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-liquidity" alt="Il passo Liquidità, accanto all'elenco dei passi: liquidità da un Broker, con l'importo da usare rispetto a quello disponibile; un nuovo versamento, con il relativo importo e la relativa valuta; e un conto esterno, con la liquidità dichiarata e l'importo da usare">
</div>

## 🏦 Broker {: #brokers }
Aggiungi i Broker presso cui il piano può acquistare:

- **Scegli Broker esistente** copia uno dei tuoi, con le modalità d'ordine, le commissioni e la conversione di valuta registrate per esso.
  **Ripristina i valori copiati** riporta ciò che era stato copiato.
- **Broker manuale** ne aggiunge uno a mano.

In entrambi i casi il Broker è un dato dello scenario: modificarlo qui lascia invariato il tuo Broker.

### 🛒 Come acquisti, valuta per valuta

- **Tipo di ordine**: **Per numero di quote** oppure **Per importo**.
- **Incremento** $\Delta$: ogni ordine è un multiplo intero di esso, $q = k\,\Delta$ con $k = 0, 1, 2, \dots$. Per
  numero di unità, $\Delta = 1$ significa solo unità intere. Per importo, $\Delta$ è l'importo più piccolo che puoi inserire,
  ad esempio $0.01$, e le unità che ottieni possono essere frazionarie.
- **Commissione di acquisto**: una **Parte fissa** $f$ più una **Percentuale** $r$ dell'importo dell'ordine $A$, margine sul prezzo incluso.
  Il **Minimo** $f_{\min}$ e il **Massimo** $f_{\max}$ limitano solo la parte percentuale; un **Massimo**
  vuoto non fissa alcun limite.

$$
\text{commissione} = f + \min\big(\max(r\,A,\ f_{\min}),\ f_{\max}\big)
$$

La commissione viene pagata dalla tua liquidità, su ogni ordine; nessun ordine, nessuna commissione.

!!! example "Una commissione con un minimo e un massimo"

    Con $r = 0.19\%$, $f_{\min} = 1.50$, $f_{\max} = 18$ e nessuna parte fissa: un ordine da 500 paga 1,50, uno da
    2.000 paga 3,80, uno da 20.000 paga 18.

### 💶 Liquidità e conversione

- **Cassa utilizzabile**: il denaro che il piano può usare per acquistare presso quel Broker. Inizialmente è la liquidità propria del Broker più quella di ogni
  versamento e di ogni conto esterno. Puoi escludere una fonte, applicarle un tetto e assegnarle una **Priorità** ($0$ =
  preferita).
- **Conversione di valuta**: **Converti tu prima di comprare** oppure **Converte il Broker quando compri**. Entrambe le modalità usano il tasso di cambio
  del passo **FX** meno lo spread, quindi i numeri del piano sono gli stessi: cambia solo il modo in cui il piano mostra la conversione.

### 💾 Salva sul tuo Broker

Su un Broker copiato, **Salva nel broker** riscrive nel tuo Broker in LibreFolio la modalità d'ordine, l'**Incremento**, la
**Commissione di acquisto** e la **Conversione di valuta** per le valute dello scenario.

1. Fai clic su **Salva nel broker**: il pianificatore elenca ciò che cambierebbe, valuta per valuta.
2. Fai clic su **Conferma** per scriverlo.

Le altre valute del Broker e il suo regime fiscale restano come sono. Una commissione di vendita impostata allo stesso valore
di quella di acquisto segue la nuova commissione di acquisto.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-brokers" alt="L'editor del Broker, come dato dello scenario che lascia invariato il Broker: sotto Come acquisti, valuta per valuta, il Tipo di ordine Per importo, l'Incremento e la Commissione di acquisto con il suo minimo, la sua percentuale, il suo massimo e la sua parte fissa; Conversione di valuta con l'opzione Il Broker converte quando acquisti selezionata; Salva sul broker e Applica alla bozza">
</div>

??? info "Non supportati: regime fiscale, perdite e commissioni di vendita"

    Il regime fiscale, le perdite e le commissioni di vendita di un Broker riguardano le vendite, mentre il PAC acquista soltanto.

## 💼 Asset

Aggiungi gli Asset che il piano può acquistare, in qualsiasi combinazione:

- cerca gli Asset registrati in LibreFolio;
- **I tuoi Asset**: quelli con una posizione aperta oggi sui tuoi Broker, aggiunti solo come righe, senza quantità;
- **Asset manuale**: uno che descrivi a mano.

Ogni prezzo è uno dei seguenti:

- **Auto**: il prezzo più recente memorizzato in LibreFolio, riletto appena prima del calcolo. Non viene chiamato alcun provider di dati.
- **Manuale**: un tuo prezzo, usato così come digitato.

Un prezzo mancante resta nella bozza: il calcolo lo richiede. La composizione per paese, settore e tipo, copiata
o digitata, alimenta solo i grafici di esposizione del risultato, mai il calcolo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-assets" alt="Il passo Asset: Cerca Asset, I tuoi Asset e Asset manuale, poi un Asset da LibreFolio con prezzo Auto, un altro con prezzo Manuale, e un Asset manuale con il suo badge Manuale, ciascuno con il proprio prezzo e la propria composizione">
</div>

---

<nav class="lf-step-nav" markdown>
[← allocatore PAC](index.md){ .lf-step-nav__prev }
[2. Route e obiettivi →](routing-targets.md){ .lf-step-nav__next }
</nav>
