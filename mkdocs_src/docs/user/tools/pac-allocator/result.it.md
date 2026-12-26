# 📊 5. Leggere il risultato {: #reading-the-result }

Un piano calcolato si apre con un'intestazione: la data dello scenario, la valuta di valutazione, la revisione della bozza e la versione del backend. Sotto, due riquadri riassumono il piano, seguiti da una riga di badge. Passa il puntatore su un badge, toccalo o portagli il focus per leggere cosa significa.

- **Quanto è buono** dice se il piano è [dimostrato il migliore, o quanto può essere lontano dal migliore](#proven-or-not).
- Il **Punteggio** è il $J$ del piano ([Strategia](strategy.md)): più è basso, meglio è. Lo spiegano il suo titolo e il
  suo badge, con il $\lambda$, la **Distanza in denaro** e i **Costi e commissioni**. Con **Target prima di tutto** il
  riquadro mostra distanza e costi separati.
- Un badge conta le note lasciate dal calcolo; sono elencate sotto **Note sul calcolo**.
- **Modifica configurazione** ti riporta a **Riepilogo**; **Calcola nuovo piano** esegue di nuovo il calcolo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result" alt="Un piano calcolato: l'intestazione con i riquadri Quanto è buono e Punteggio, i badge di esito e le note, Modifica configurazione e Calcola nuovo piano; le Cifre chiave, con le parti della maggior parte di esse e, sotto Rimasto in cassa, la liquidità all'inizio e alla fine valuta per valuta, accanto al riquadro Calcolo; e la tabella Allocazione per voce, con la quota obiettivo di ogni Asset accanto alla sua quota finale, il suo valore ideale e il suo valore finale, poi le righe Cassa libera e Costi della base, ciascuna spiegata sotto la tabella">
</div>

---

## 🏁 L'esito

| Esito | Cosa significa |
|---|---|
| **Piano disponibile** | Un piano che rispetta ogni vincolo. Un secondo badge dice quanto è buono: vedi sotto |
| **Nessuna operazione** | Con la liquidità scelta, nessun acquisto soddisfa i vincoli: il piano è non fare nulla |
| **Infattibile con questi vincoli** | Nessuna combinazione soddisfa insieme ogni vincolo rigido (**Infattibilità dimostrata**). Non viene mostrato alcun piano parziale |
| **Nessun piano entro i limiti** | La ricerca non ha trovato alcun piano prima del suo limite (**Ottimalità non dimostrata**). Non è una prova che non ne esista nessuno |
| **Servono altri dati** | Manca qualcosa. La tua bozza è intatta: aggiungi il dato mancante o rimuovi l'Asset |
| **Input non valido** | Alcuni dati non sono validi |
| **Scenario non supportato** | Non è un errore nei tuoi dati: lo strumento non gestisce questo caso |

Per gli ultimi tre esiti non viene calcolato nulla. I problemi sono elencati con un link al loro passaggio; **Dettagli**
aggiunge il codice di ogni problema.

### 🏅 Dimostrato o no {: #proven-or-not }

Un **Piano disponibile** porta uno di due badge:

- **Ottimo dimostrato**: nessun piano ha un punteggio migliore, a meno del piccolo margine di calcolo del solver — di solito pochi centesimi, fino a qualche decina di centesimi con importi grandi — e la verifica esatta del piano coincide con i suoi numeri.
- **Ottimo locale**: il miglior piano trovato, ma non dimostrato come il migliore. La ricerca si è fermata a un limite di tempo o di nodi, i suoi numeri non corrispondevano alla verifica esatta, oppure una seconda ricerca non l'ha confermato. **Ottimo locale (entro …)** indica al massimo di quanto il piano migliore potrebbe superare quello trovato:
  una stima, non una dimostrazione. Quando un'altra ricerca può migliorare il piano, la pagina chiede se
  [continuare a cercare](strategy.md#keep-searching).

In **Quanto è buono**, una spunta segna un piano dimostrato. Altrimenti il riquadro, come il badge, va dal verde al giallo: più il piano può essere lontano dal migliore, più è giallo, e una barra mostra a che punto è. Quando quella distanza non è nota, il riquadro è giallo.

!!! example "Ottimo locale entro 2,00 €"

    Il miglior piano possibile dovrebbe avere un punteggio inferiore a questo di 2,00 € al massimo. Più il piano è grande, più euro servono perché il colore diventi giallo.

<!-- [Screenshot Placeholder: pac-result-margin — l'intestazione di un piano «Ottimo locale entro …», con i due riquadri e la barra di colore] -->

Ogni piano mostrato è stato ricontrollato in aritmetica decimale esatta, a parte il solver: **Verificato in Decimal**.
L'ultimo badge dice come è terminata la ricerca: **Completato**, **Limite di tempo** o **Limite di nodi**.

??? info "Avvisi su un piano"

    - Quando la ricerca si è fermata al limite di nodi, o per un errore numerico all'interno del solver, un avviso dice che potrebbe
      esistere un piano migliore. Quando l'arresto ha riguardato solo uno spareggio, l'avviso dice che potrebbe esistere un piano ugualmente buono.
    - Se l'arrotondamento lascia un Broker leggermente a corto, un avviso dice quanta liquidità in più serve a quel Broker.
    - Con importi pari a circa dieci miliardi di unità di una valuta o più, il solver può perdere precisione: lo strumento può fermarsi
      con un errore, oppure contrassegnare il piano come **Ottimo locale**.

### 🚧 Quando nulla quadra

- **Infattibile con questi vincoli** con limiti sugli obiettivi recita **Nessuna soluzione con questi limiti**. Elenca
  ogni voce con un limite, ciascuna con un link al passaggio **Obiettivi**. Altrimenti elenca la liquidità che può raggiungere i
  Broker, con un link al passaggio **Cassa**. Il pianificatore non sceglie cosa allentare.
- Nel PAC, quando il piano non può raggiungere una parte della cassa scelta, **Infattibile con questi vincoli**, con o
  senza limiti, dice quanta. Per usarla, falla usare a un Broker che può comprare (passo **Broker**, **Cassa
  utilizzabile**), oppure fai comprare un Asset al Broker che la tiene (passo **Route**).
- **Nessun piano entro i limiti**: prova una ricerca più leggera, con meno Asset o route, un **Acquisto massimo** più basso o un
  **Incremento** più grande.
- Un timeout, una coda piena o un worker in crash sono errori di piattaforma, non una conclusione sul tuo scenario. La tua bozza
  resta intatta: riprova più tardi e, se lo strumento non è disponibile, vedi
  [Impostazioni → Informazioni → Diagnostica plugin](../../settings/about/index.md).

---

## 🗂️ Come è strutturato un piano

**Allocazione per voce** e **Piano operativo** sono aperti all'inizio; le altre sezioni si aprono su richiesta. **Espandi tutto** e
**Comprimi tutto** agiscono su di esse insieme.

1. **Cifre chiave**: **Base degli obiettivi**, **Investito dopo**, **Rimasto in cassa**, **Cassa scelta**, **Costi e commissioni**
   e **Ordini**, ciascuna con un **?** che la spiega. Sotto la maggior parte di esse, le parti che le compongono. Accanto,
   il riquadro **Calcolo**: quanto ha lavorato l'ottimizzatore, con i suoi limiti e, dal secondo
   giro, il numero di **Giri**.
2. **Allocazione per voce**: per ogni Asset, e per ogni cassa con un obiettivo, la sua **Quota obiettivo** accanto alla sua **Quota finale**, il suo **Valore ideale**,
   il suo **Valore finale** e il suo **Scarto dall'ideale**. Due ultime righe, **Cassa libera** e **Costi della base**, chiudono
   il 100 % della base. Quando una voce ha un limite, compaiono le colonne **Minimo** e **Massimo**.
    - Con un obiettivo, la riga [**Tutta la cassa**](cash-targets.md#all-the-cash) prende il posto di **Cassa libera**.
    - Con soli limiti, **Tutta la cassa** è una riga in più, fuori dal 100 %, con il suo valore finale e i suoi limiti.
    - Le righe di cassa senza obiettivo possono mostrare gli stessi soldi più di una volta: lo dice una riga sotto la tabella.
3. **Piano operativo**: i passaggi da seguire, in ordine: la liquidità (**Liquidità disponibile**, **Trasferimento**, **Deposito**),
   i cambi valuta che fai tu stesso, poi una tabella di ordini per Broker. Una conversione che il Broker effettua quando acquisti
   compare sopra i suoi ordini come **Conversione automatica**.
4. **Esposizioni – ideale vs reale**: mappe e barre per paese, tipo e settore, dalle composizioni degli Asset.
   Non cambiano il piano.
5. **Saldi per Broker e valuta**: come si muove ogni saldo di cassa e cosa resta.
6. **Prova e solver**: i badge Esito, Prova e Arresto, il valore esatto del punteggio, i criteri di spareggio nel loro
   ordine, le fasi del solver e i tempi. **Prova e tempi**, in cima al risultato, la apre.

!!! example "Leggere una riga di Allocazione per voce"

    La base degli obiettivi è 1.000,00 EUR e un ETF ha un obiettivo del 60 %. Il suo **Valore ideale** è 600,00; il piano
    acquista 11 unità a 52,00, quindi il suo **Valore finale** è 572,00 e il suo **Scarto dall'ideale** −28,00.

Senza un piano (**Infattibile con questi vincoli** o **Nessun piano entro i limiti**), **Prova e solver** è
l'unica sezione, e le cifre chiave mostrano solo il riquadro **Calcolo**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="Il Piano operativo: passaggi numerati, prima i giroconti e il deposito che portano la liquidità a un Broker, poi un cambio valuta con il suo tasso, ciascuno con il suo importo; poi gli ordini di quel Broker, con Istruzione, Prezzo, Importo dell'ordine e Commissione; e gli ordini del Broker successivo">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="La sezione Prova e solver: i badge Esito, Prova e Arresto; il valore esatto del Punteggio, con il suo λ, la Distanza in denaro e i Costi e commissioni; i criteri di spareggio in ordine, Meno operazioni, Priorità di Broker e fonti e un ordine fisso di Asset e Broker; la tabella Stadi del solver; i Tempi del backend; e Come si distribuisce il tempo, una barra delle fasi del calcolo">
</div>

### 🔎 Un ordine nel dettaglio

Clicca un ordine, o il suo pulsante **Dettaglio**. Il dettaglio mostra l'istruzione, la quantità, i prezzi usati (fonte,
mid e con il margine sul prezzo), l'addebito di liquidità e la commissione, le conversioni che lo pagano e la priorità, il limite
e i minimi della sua route d'ordine. **Mostra provenienza** elenca da dove viene ogni valore, **Copiato** o **Manuale**, con data e ora.

---

## 🙈 Modalità privacy

Ogni cifra viene dal backend; la pagina non somma nulla. Con la modalità privacy attiva
([Preferenze utente](../../settings/preferences.md)), il risultato nasconde ciò che rivelerebbe quanto possiedi:

- **nascosti**: ogni importo, compresi il **Punteggio** e la **Distanza in denaro**, ogni quantità, e l'**Acquisto minimo** e
  l'**Acquisto massimo** di una route;
- **visibili**: prezzi di mercato, tassi di cambio, percentuali, il $\lambda$, incrementi, priorità, conteggi e date.

Lo stesso vale nei passaggi: le somme dei limiti, **Controlla i limiti**, il **Costo massimo accettabile** e il
valore **Personalizzata** sono nascosti.

---

## 🔗 Correlati

- 🧮 **[Allocatore PAC](index.md)** — panoramica del pianificatore
- 🧠 **[Strategia e calcolo](strategy.md)** — il punteggio e la fedeltà agli obiettivi

<nav class="lf-step-nav" markdown>
[← 4. Strategia e calcolo](strategy.md){ .lf-step-nav__prev }
</nav>
