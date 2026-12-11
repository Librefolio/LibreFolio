# 📊 Leggere il risultato {: #reading-the-result }

Un piano calcolato si apre con un'intestazione: la data dello scenario, la
valuta di valutazione e la revisione della bozza, poi una riga di badge. Ogni
badge si spiega quando lo indichi, lo tocchi o lo metti a fuoco. Un piano mostra
anche la sua **distanza L2** dagli obiettivi (la $D$ del passo **Strategia**),
quanto è **Non investito** e quante note ha lasciato il calcolo; le note sono
elencate subito sotto, in **Note sul calcolo**. **Modifica configurazione** ti
riporta al passo **Riepilogo**, e **Calcola nuovo piano** esegue di nuovo il
calcolo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result" alt="Un piano calcolato: l'intestazione con i suoi badge di esito, la distanza L2, Non investito e le note, Modifica configurazione e Calcola nuovo piano; i Valori principali, ciascuno con le sue parti, accanto al riquadro Calcolo; e la tabella Allocazione per Asset, con la quota obiettivo di ogni asset accanto alla sua quota dopo il piano, il suo valore dopo il piano e il suo valore ideale, e i totali">
</div>

Un calcolo termina con uno di questi esiti:

| Esito | Cosa significa |
|---|---|
| **Piano disponibile** | Un piano che rispetta ogni vincolo. Un secondo badge dice quanto vale. **Ottimo dimostrato**: il solver ha dimostrato, entro il suo piccolo margine di calcolo (che cresce con gli importi), che non esiste un piano migliore, obiettivo per obiettivo nell'ordine del passo **Strategia**, e la verifica esatta del piano corrisponde ai suoi numeri. **Ottimalità non dimostrata**: il solver ha raggiunto il suo limite di tempo o di nodi, oppure i suoi stessi numeri non corrispondono alla verifica esatta del piano; è quindi il miglior piano trovato, ma non è dimostrato che sia il migliore. |
| **Nessuna operazione** | Con la liquidità che hai scelto, nessun acquisto soddisfa i vincoli: il piano è non fare nulla. Nessun ordine, nessun cambio di valuta e nessun finanziamento. |
| **Infattibile con questi vincoli** | Contrassegnato **Infattibilità dimostrata**: nessuna combinazione soddisfa insieme tutti i vincoli rigidi. I vincoli coinvolti sono elencati (ogni **Acquisto obbligatorio**, e la liquidità che può raggiungere i broker), ciascuno con un link al passo dove puoi modificarlo. Il pianificatore non sceglie quale allentare, e nessun piano parziale viene mostrato come valido. |
| **Nessun piano entro i limiti** | Il solver non ha trovato alcun piano prima di raggiungere il suo limite. Questa non è una prova che non ne esista nessuno. Una ricerca più leggera aiuta: meno asset o route, un **Acquisto massimo** più basso, o un **Incremento** maggiore. |
| **Servono altri dati** | Manca qualcosa. La tua bozza è intatta, e nessun asset viene rimosso silenziosamente: aggiungi il dato mancante o rimuovi tu l'asset. |
| **Input non valido** | Alcuni dati non sono validi. |
| **Scenario non supportato** | Non è un errore nei tuoi dati: lo strumento non gestisce ancora questo caso. |

Ogni piano mostrato è stato verificato di nuovo in aritmetica decimale esatta,
indipendentemente dal solver: questo è il badge **Verificato in Decimal**. Un
ultimo badge dice come è terminata la ricerca: **Completato** (il solver ha
terminato la sua ricerca da solo), **Limite di tempo** o **Limite di nodi**.
Quando è stato trovato un piano ma la ricerca si è fermata a un limite, un
avviso aggiunge che potrebbe esistere un piano migliore; il risultato resta
completo e può essere consultato. Se l'arrotondamento all'unità minima della
valuta lascia un broker leggermente scoperto, un avviso dice quanta liquidità in
più serve a quel broker per eseguire il piano.

Gli ultimi tre esiti significano che il calcolo non è potuto partire sui tuoi
dati: nulla viene calcolato, e i problemi trovati sono elencati, con un link al
passo interessato quando esiste. **Dettagli** aggiunge il codice backend di ogni
problema.

Gli errori di piattaforma, come un timeout, una coda piena o un worker in crash,
non sono conclusioni finanziarie sul tuo scenario: la tua bozza resta intatta,
quindi riprova più tardi. Se lo strumento non è disponibile, vedi
[Impostazioni → Informazioni → Diagnostica plugin](../../settings/about/index.md).

## 🗂️ Come è disposto un piano

Sotto l'esito, un piano è disposto in questo ordine:

1. **Valori principali**: il piano in pochi numeri, **Base degli obiettivi**,
   **Investito dopo**, **Non investito**, **Liquidità scelta**, **Costi** e
   **Ordini**, ciascuno con un **?** che lo spiega e, sotto il valore, le parti
   che lo compongono. Accanto, il riquadro **Calcolo** mostra per quanto tempo
   ha lavorato l'ottimizzatore, il tempo consentito per ogni obiettivo e quanti
   obiettivi ha chiuso.
2. **Allocazione per Asset**: per ogni asset, la sua quota obiettivo accanto
   alla sua quota dopo il piano, con il suo valore ideale $w_i\,R$, il suo
   valore dopo il piano $V_i$, lo scarto dall'ideale $V_i - w_i\,R$, e il
   valore acquistato.
3. **Piano operativo**: i passi da seguire, in ordine. Prima la liquidità
   (**Liquidità disponibile**, **Giroconto**, **Deposito**), poi i cambi di
   valuta che fai tu stesso, poi una tabella di ordini per broker, con
   l'**Istruzione** da inserire presso il broker, il **Prezzo**, l'**Importo
   ordine** e la **Commissione**. Una conversione che il broker fa da solo
   quando acquisti non ha numero: appare sopra gli ordini di quel broker come
   una **Conversione automatica**. Questa sezione è mostrata solo quando il
   piano ha qualcosa da fare.
4. **Esposizioni – ideale vs effettivo**: mappe e barre per paese, tipo e
   settore, costruite dalle composizioni degli asset. I grafici non cambiano il
   piano.
5. **Saldi per broker e valuta**: come si muove ogni saldo di cassa, e cosa
   resta.
6. **Prova e solver**: come è stato stabilito l'esito. I badge di esito,
   dimostrazione e arresto, il valore esatto di ogni obiettivo, le fasi del
   solver e le tempistiche backend.

**Allocazione per Asset** e **Piano operativo** sono già aperti; le altre
sezioni si aprono su richiesta, e **Espandi tutto** / **Comprimi tutto** le apre
o le chiude insieme. Senza un piano (**Infattibile con questi vincoli** o
**Nessun piano entro i limiti**), **Prova e solver** è l'unica sezione,
e i valori principali mostrano solo il riquadro **Calcolo**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="Il Piano operativo: passi numerati, prima i giroconti e il deposito che portano la liquidità a un broker, poi un cambio valuta con il suo tasso, ciascuno con il suo importo; poi gli ordini di quel broker, con Istruzione, Prezzo, Importo ordine e Commissione; e gli ordini del broker successivo">
</div>

Fai clic su un ordine, o sul suo pulsante **Dettaglio**, per aprire il suo
dettaglio: l'istruzione, la quantità economica, i prezzi usati (prezzo sorgente,
prezzo medio e prezzo applicato con il margine sul prezzo), l'addebito di
liquidità e la commissione, le conversioni che lo pagano, e la priorità, il
limite e i minimi della sua route. **Mostra provenienza** elenca da dove
proviene ogni valore, **Copiato** o **Manuale**, con la data e l'ora della copia
o del tuo inserimento.

**Prova e tempi**, in alto nel risultato, apre **Prova e
solver** e scorre fino a essa.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="La sezione Dimostrazione e solver: i badge Esito, Dimostrazione e Arresto; il valore esatto di ogni obiettivo, in ordine, con lo spareggio finale; la tabella Fasi del solver; le Tempistiche backend; e Dove è andato il tempo, una barra delle fasi del calcolo">
</div>

Ogni cifra proviene dalla contabilità del backend; l'interfaccia non somma
nulla. Con la modalità privacy attiva (vedi
[Preferenze utente](../../settings/preferences.md)), il risultato nasconde ciò
che direbbe quanto possiedi: ogni importo (valori principali, valori, saldi,
importi degli ordini, commissioni e costi, e i valori di obiettivo e solver
misurati in denaro, **distanza L2** inclusa), ogni quantità, e i limiti di
acquisto di una route (**Acquisto minimo**, **Acquisto obbligatorio**, **Acquisto
massimo**). Sono nascosti anche gli importi nei problemi elencati quando un
calcolo non è potuto partire. Prezzi di mercato, tassi di cambio, percentuali
(obiettivi, quote, pesi di esposizione, spread e margini), incrementi,
priorità, conteggi e date restano visibili, perché non dicono nulla su quanto
possiedi.
