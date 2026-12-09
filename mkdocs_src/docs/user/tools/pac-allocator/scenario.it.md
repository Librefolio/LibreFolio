# 🎬 Scenario, liquidità, broker e asset

## 🎬 Scenario

Pianifichi un nuovo investimento, un "PAC puro": il calcolo parte da un
portafoglio vuoto, quindi ciò che già possiedi non viene conteggiato, e
ripartisce la liquidità che scegli tra gli asset, il più vicino possibile ai
pesi obiettivo.

Qui imposti la **Valuta di valutazione**, in cui gli importi vengono
confrontati e riepilogati. All'inizio è la **Valuta predefinita** delle tue
preferenze. Il denaro resta nella propria valuta: ogni conversione necessaria
appare nel piano.

La data di riferimento è sempre oggi: il pianificatore la imposta di nuovo
prima di ogni copia da LibreFolio e prima di ogni calcolo.

## 💰 Liquidità

Da dove viene il denaro? Puoi combinare diverse fonti:

- **Dai tuoi Broker**: liquidità già presente sui tuoi broker in LibreFolio.
  Scegli quanto utilizzarne.
- **Nuovo versamento**: denaro nuovo che aggiungi, come la rata PAC.
- **Conto esterno**: un saldo su un conto non registrato in LibreFolio, per
  esempio presso la tua banca. Dichiari quanto c'è e quanto utilizzarne.
  Niente viene acquistato da un conto esterno: il suo denaro viene inviato a un
  broker.

Il broker che riceve un versamento o il denaro di un conto esterno viene scelto
nel passo **Broker**. Ogni importo resta nella propria valuta.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-liquidity" alt="Il passo Liquidità, accanto all'elenco dei passi: liquidità da un broker, con l'importo da usare su quanto disponibile; un nuovo versamento, con il suo importo e la sua valuta; e un conto esterno, con la sua liquidità dichiarata e l'importo da usare">
</div>

## 🏦 Broker {: #brokers }
Aggiungi i broker dove il piano può acquistare: **Scegli Broker esistente** ne
copia uno dei tuoi, e **Broker manuale** ne aggiunge uno a mano. In entrambi i
casi sono dati di scenario: il broker stesso non viene mai modificato. Le
commissioni e le modalità d'ordine non sono registrate in LibreFolio, per
questo le imposti qui.

Per ogni valuta in cui acquisti, imposta:

- La modalità d'ordine: **Per numero di quote** o **Per importo**.
- L'**Incremento** $\Delta$: ogni ordine proposto è un multiplo intero di
  esso. Con $q$ la dimensione di un ordine, in unità o come importo:

    $$
    q = k\,\Delta, \qquad k = 0, 1, 2, \dots
    $$

    Per numero di quote, $\Delta$ è un numero intero: $\Delta = 1$ significa
    solo unità intere. Per importo, $\Delta$ è il più piccolo importo che puoi
    inserire, come $\Delta = 0.01$, e le unità che ottieni possono essere
    frazioni di unità.

- La **Commissione di acquisto**: una **Parte fissa** $f$ più una
  **Percentuale** $r$ dell'importo dell'ordine $A$, margine sul prezzo
  incluso. Il **Minimo** $f_{\min}$ e il **Massimo** $f_{\max}$ limitano solo
  la parte percentuale, e un **Massimo** vuoto non imposta alcun limite
  superiore:

    $$
    \text{commissione} = f + \min\big(\max(r\,A,\ f_{\min}),\ f_{\max}\big)
    $$

    La commissione viene addebitata su ogni ordine, e nessun ordine significa
    nessuna commissione. Viene pagata dalla tua liquidità e non viene
    investita. Per esempio, con $r = 0.19\%$, $f_{\min} = 1.50$,
    $f_{\max} = 18$ e nessuna parte fissa, un ordine di $500$ paga $1.50$, uno
    di $2.000$ paga $3.80$, e uno di $20.000$ paga $18$.

Ogni broker ha anche due impostazioni proprie:

- **Liquidità utilizzabile**: il denaro che il piano può usare per acquistare
  lì, cioè la liquidità propria del broker più i versamenti e gli altri conti
  che consenti. Tutti sono consentiti all'inizio: puoi escludere una fonte,
  limitare quanto ne viene usato lì e assegnarle una **Priorità** ($0$ =
  preferita).
- **Conversione di valuta**: **Converti tu prima di comprare** o
  **Converte il Broker quando compri**. Entrambe convertono al tasso del
  passo **FX** meno lo spread, quindi il calcolo è lo stesso in entrambi i
  casi: cambia solo il modo in cui il piano mostra la conversione.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-brokers" alt="L'editor del broker, come dati di scenario che lasciano il broker invariato: sotto Come acquisti, valuta per valuta, la Modalità d'ordine Per importo, l'Incremento e la Commissione di acquisto con minimo, percentuale, massimo e parte fissa; Conversione di valuta con Il Broker converte quando acquisti selezionato; e Applica alla bozza">
</div>

Non ancora supportato: un regime fiscale, minusvalenze e commissioni di vendita
per un broker.

## 💼 Asset

Aggiungi gli asset che il piano può acquistare, in qualsiasi combinazione:

- cerca gli asset registrati in LibreFolio;
- aggiungi **I tuoi Asset**: quelli con una posizione aperta oggi nei tuoi
  broker, aggiunti solo come righe, senza quantità;
- aggiungi un **Asset manuale**.

Ogni prezzo è:

- **Auto**: l'ultimo prezzo memorizzato in LibreFolio, letto di nuovo appena
  prima del calcolo. Nessun provider di dati viene chiamato.
- **Manuale**: un tuo prezzo, usato come digitato e mai più letto.

Un prezzo mancante resta nella bozza: il calcolo lo richiede.

La composizione per paese, settore e tipo, copiata dall'asset o digitata,
alimenta solo le mappe e le barre di esposizione del risultato, non il calcolo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-step-assets" alt="Il passo Asset: Cerca Asset, I tuoi Asset e Asset manuale, poi un asset da LibreFolio prezzato Auto, un altro prezzato Manuale, e un asset manuale con il suo badge Manuale, ciascuno con il suo prezzo e la sua composizione">
</div>
