# 🥧 Scheda Allocazione

La scheda **Allocazione** della [Dashboard](index.md) risponde a una domanda: **a cosa sono esposto, guardando solo una parte del mio portafoglio?** Mantieni le classi che ti interessano, togli ciò che non vuoi contare, e la scheda mostra come quella parte si suddivide per settore, area, tipo o asset. Si trova tra **Posizioni** e **Rischio**, e la pagina di ogni broker ha la stessa scheda, relativa a quel solo broker.

- 🧮 **[Le tre caselle](#three-boxes)** — cos'è il 100%, cosa lascia fuori il filtro, cosa è escluso
- 🎚️ **[Filtri](#filters)** — classi, cosa togliere dal 100%, singoli asset
- 🔀 **[Dimensioni e viste](#dimensions-and-views)** — settore, area, tipo o asset; ora o nel tempo
- 📋 **[La tabella](#table)** — le fette, gli asset che vi stanno dietro, cosa è escluso
- 🧩 **[La matrice Classe × dimensione](#matrix)** — dove si colloca la selezione nel portafoglio complessivo
- 📌 **[Da sapere](#good-to-know)** — ambito, privacy, cosa viene memorizzato

Per un'occhiata rapida alla tua allocazione nella scheda Panoramica, vedi il [Pannello Allocazione](charts/allocation-panel.md): il suo badge **Analizza** apre questa scheda. La scheda dell'allocazione nella scheda [Posizioni](positions/index.md) ha lo stesso badge e apre questa scheda sulla dimensione **Asset**.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="allocation-tab" alt="La scheda Allocazione: in alto le tre caselle (Base del 100%, Fuori dal filtro, Escluso dal 100%), i filtri accanto al grafico, il grafico a ciambella con la base al centro e la tabella delle fette sotto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧮 Le tre caselle {: #three-boxes }

Ogni euro del tuo patrimonio netto finisce in esattamente uno di tre posti, e le tre caselle in cima alla scheda li mostrano:

| Casella | Cosa contiene |
|---------|---------------|
| **Base del 100%** | La parte che stai guardando: l'importo che il grafico e la tabella suddividono in fette, con la sua quota del portafoglio complessivo e una barra che la disegna. |
| **Fuori dal filtro** | Ciò che il filtro delle classi lascia fuori: ogni asset di una classe che hai disattivato, e la tua liquidità quando **Liquidità** è disattivata, elencati classe per classe. |
| **Escluso dal 100%** | Ciò che hai tolto tu (un asset intero, oppure la parte **Senza dato** o **Altro** delle fette) e due importi che LibreFolio non riesce a collocare nella dimensione corrente, ciascuno con il suo motivo. |

**Base + Fuori dal filtro + Escluso dal 100% = il tuo patrimonio netto** nell'ultimo giorno del periodo, lo stesso valore della [scheda KPI](kpi-cards.md) del patrimonio netto. Senza filtri attivi, la base è l'intero portafoglio e le altre due caselle indicano *Niente*.

I due importi che LibreFolio non riesce a collocare sono righe fisse, non scelte:

- **Titoli in transito tra broker** — le quote che hanno lasciato un broker e non hanno ancora raggiunto l'altro non hanno un asset in quel giorno, quindi non hanno settore, area o tipo. Sono sempre mostrate come escluse.
- **La liquidità non ha un paese** — nella dimensione **Area**, la liquidità non appartiene a nessun paese, quindi con **Liquidità** attiva viene mostrata come esclusa.

Su un telefono le tre caselle diventano una sola: la base, la sua barra e una riga con gli altri due importi.

---

## 🎚️ Filtri {: #filters }

<div class="screenshot-container" style="max-width: 420px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="allocation-filters" alt="Il pannello dei filtri con i suoi tre pannelli a scomparsa: Classi, con un interruttore e un importo per ogni classe; Fuori dal 100%, con gli interruttori Non classificato e Altro; e Asset compresi, con un interruttore per ogni asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Su uno schermo ampio i filtri sono una colonna accanto al grafico; su un telefono si aprono dal pulsante **Filtri** sopra il grafico, con il numero di scelte attive sul pulsante, e ogni scelta compare anche come chip che puoi rimuovere con un clic. Ogni modifica ricalcola l'intera scheda.

### 🏷️ Classi {: #filters-classes }

Una **classe** è ciò che un asset *contiene*, non l'etichetta che porta: un ETF di azioni conta come **Azioni**, un ETF obbligazionario come **Obbligazioni**, e così via per materie prime, immobili e cripto. Un ETF senza contenuto dichiarato resta sotto **ETF**, e la tua liquidità è **Liquidità**. Sono elencate solo le classi che possiedi nel periodo, ciascuna con il suo totale nell'ultimo giorno e un interruttore; il conteggio in alto dice quante sono mantenute.

**Due livelli.** Una classe che contiene più di un tipo di asset si apre con un clic: sotto di essa, ogni tipo con il suo importo e il suo interruttore — **Azioni** si apre su *ETF azionario* e *Azione*, **Immobili** su *ETF immobiliare* e *Crowdfunding immobiliare*.

- L'interruttore di una **classe** attiva o disattiva tutti i suoi tipi, e una classe attiva comprende anche i tipi che acquisterai in futuro.
- Con solo alcuni dei suoi tipi attivi, la classe è **mista**: il suo interruttore resta a metà, con un trattino. Da lì, un clic la attiva per intero.

Lo stesso interruttore si trova sul titolo di ogni pannello e agisce su tutto ciò che il pannello elenca.

### ❔ Non classificato {: #filters-outside }

La parte delle fette che non dice nulla sul tuo portafoglio. All'inizio è tutto attivo; disattiva una voce per toglierla dalla base, dove la dimensione corrente la prevede:

| Voce | Cos'è | Dove esiste |
|------|-------|-------------|
| **Senza dato** | La fonte non fornisce il settore, il paese o il tipo | Settore, Area e Tipo |
| **Altro** | La fonte stessa dice «Altro» | Solo Settore |

Il pannello mostra solo le voci che esistono nella dimensione che stai guardando e si nasconde quando non ce ne sono (la dimensione **Asset** non ne ha nessuna delle due). **Liquidità** non è qui: è una classe, attivata e disattivata insieme alle altre.

### 🔎 Asset compresi {: #filters-assets }

Ogni asset dei tipi attivi, ciascuno con un interruttore: disattivarne uno toglie l'intero asset dalla base e il suo valore passa a **Escluso dal 100%**. Con più di 10 asset, una casella di ricerca ti permette di trovarne uno per nome o ticker, e l'interruttore sul titolo del pannello agisce allora sugli asset mostrati.

**Rimuovi filtri** ripristina tutto. Le tue scelte vengono memorizzate per ogni pagina: la Dashboard e la pagina di ogni broker hanno le proprie, così una selezione fatta su un broker non ne cambia mai un altro. La prima volta che apri una pagina, questa mostra l'intero portafoglio.

---

## 🔀 Dimensioni e viste {: #dimensions-and-views }

**Raggruppa per** sceglie in base a cosa si dividono le fette, con un pulsante per ogni dimensione e la sua icona. I nomi restano accanto alle icone finché c'è spazio; su un telefono stretto restano solo le icone, e passando il mouse su un'icona, oppure con una pressione prolungata, se ne vede il nome.

| Dimensione | Fette |
|------------|-------|
| **Settore** | Settori industriali, con **Liquidità** per la tua disponibilità liquida |
| **Area** | Paesi, disegnati su una mappa del mondo colorata in base alla selezione: una riga sotto la mappa spiega cosa significano i colori (100% è la base). La liquidità non ha paese ed è una riga esclusa fissa |
| **Tipo** | I tipi di asset che possiedi, più **Liquidità** |
| **Asset** | Una fetta per asset |

La scheda si apre su **Settore** e **Ora**; la dimensione e la vista non vengono memorizzate, solo i filtri lo sono.

- **Ora** — la suddivisione nell'ultimo giorno del periodo: una ciambella con la base scritta al centro, oppure la mappa per **Area**. Passando il mouse su una fetta se ne vedono la percentuale e l'importo.
- **Storico** — la stessa selezione lungo il periodo, disegnata a gradini: ogni fetta mantiene il suo valore fino al cambiamento successivo. Utile per vedere come si è evoluta la parte che hai scelto. Se la selezione non conteneva nulla nel periodo, la scheda lo segnala.

Quando i risultati hanno spazio per entrambi i grafici — circa 670 pixel: uno schermo grande, o un tablet tenuto in verticale, dove i filtri stanno dietro il pulsante **Filtri** — **Ora** e **Storico** vengono disegnati fianco a fianco e i due pulsanti che scelgono tra loro scompaiono. Su un portatile la colonna dei filtri occupa parte di quello spazio, quindi uno schermo fino a circa 1300 pixel di larghezza mantiene un solo grafico. Lo storico può arrivare un momento dopo la ciambella. Su uno schermo più stretto ci sono un grafico e i pulsanti, e la vista scelta lì ricompare quando la finestra torna a restringersi.

Se la base è zero o negativa, non si può calcolare alcuna quota e la scheda lo segnala invece di disegnare fette uguali. Anche un saldo di cassa negativo (uno scoperto) non può essere disegnato sulla ciambella: una nota ne mostra l'importo, che resta nella tabella.

---

## 📋 La tabella {: #table }

Sotto il grafico, una riga per fetta, dalla più grande alla più piccola:

| Colonna | Cosa mostra |
|---------|-------------|
| *La dimensione* | Il settore, il paese, il tipo o l'asset |
| **Importo** | Il valore della fetta |
| **% della selezione** | La sua quota della base: questa colonna totalizza il 100% |
| **% del portafoglio** | La sua quota del portafoglio complessivo: questa colonna totalizza la quota della base |
| **Asset** | Quanti asset compongono la fetta |

Clicca una riga per aprire gli asset che la compongono, ciascuno con il suo importo e la sua quota della fetta; clicca di nuovo per chiuderla.

**Trova una fetta nella tabella.** Fai doppio clic (o doppio tocco) su un paese della mappa, o su una fetta della ciambella, e la tabella apre la sua riga. Al contrario, passando il mouse su una riga si disegna il suo paese o la sua fetta come se il cursore fosse sopra il paese o la fetta.

- **Colonne.** Trascina il bordo di un'intestazione per allargare o restringere una colonna; il pulsante con l'icona a forma di occhio sopra la tabella nasconde le colonne e ne cambia l'ordine. Il tuo layout viene memorizzato, uguale sulla Dashboard e sulla pagina di ogni broker.
- I **nomi lunghi** scorrono da soli quando non ci stanno.
- La **riga di un asset** — un asset sotto una fetta, un asset della dimensione **Asset**, un asset che hai escluso — ha un menu (**⋮**, o clic destro): **Vedi asset** apre la sua pagina.

Ciò che è escluso resta in fondo, barrato e senza quota: gli asset e i raggruppamenti che hai tolto, poi le righe fisse (**La liquidità non ha un paese**, **Titoli in transito tra broker**).

---

## 🧩 La matrice Classe × Dimensione {: #matrix }

Sotto la tabella, una griglia con una riga per classe e una colonna per ogni raggruppamento della dimensione scelta sopra: **Settore** o **Area**. Non c'è matrice per **Tipo** e **Asset**, dove ogni raggruppamento appartiene a una sola classe.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="allocation-matrix" alt="La matrice Classe per Settore alla prima apertura: una riga per ogni classe, una colonna per ogni settore, ogni cella mostra la sua quota del portafoglio complessivo in una tinta proporzionale al suo peso, con le celle mantenute dalla selezione incorniciate" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Ogni cella è una **quota del portafoglio complessivo**, qualunque cosa dicano i filtri; un punto significa che la cella è vuota. La tinta disegna solo il peso della cella rispetto a quella più pesante.
- Le **celle incorniciate** sono la selezione: le classi attive, per intero o in parte, nelle colonne che non hai tolto. Così vedi dove si colloca la tua selezione nel tutto.
- **Clicca una cella** (o il nome di una classe) per mantenere solo quella classe; clicca di nuovo la stessa classe per riportare tutte le classi.
- **Clicca la colonna Senza dato o Altro** per toglierla dal 100%, e clicca di nuovo per rimetterla.
- Ciò che non ha una colonna — la liquidità nella geografia, i titoli in transito — è elencato sotto la griglia, così la griglia e quella riga danno come totale il tuo patrimonio netto.

La matrice è mostrata sotto la tabella sia in **Ora** sia in **Storico**.

---

## 📌 Da sapere {: #good-to-know }

- **Ambito.** La scheda della Dashboard copre i broker di tua proprietà in base alla tua quota di possesso e applica l'intervallo di date, il filtro broker e la valuta della Dashboard. La pagina di un broker conta quel broker **per intero**, qualunque sia la tua quota, come il resto della sua pagina. Vedi [Condivisione broker](../brokers/sharing.md).
- **Il periodo.** La suddivisione è quella dell'**ultimo giorno** del periodo; gli elenchi di classi e asset coprono ogni asset posseduto in un qualsiasi giorno del periodo, quindi un asset venduto nel frattempo può comunque comparire (con importo zero).
- **Privacy.** L'interruttore della privacy nasconde ogni importo, compreso quello al centro della ciambella; le percentuali restano visibili.
- **Aggiornamento.** Il pulsante **Aggiorna** della pagina ricalcola anche questa scheda.
- **Da dove vengono i numeri.** Ogni importo e ogni percentuale sono calcolati dal backend a partire dagli stessi valori del resto della Dashboard; la scheda si limita a disegnarli.

!!! note "Non è consulenza finanziaria"

    La scheda descrive come è composto il tuo portafoglio. Non ti dice cosa comprare, vendere o ribilanciare.

---

## 🔗 Correlati {: #related }

- 📊 **[Dashboard](index.md)** — le altre schede, l'intervallo di date, la valuta e il filtro broker
- 🥧 **[Grafici](charts/allocation-panel.md)** — il Pannello Allocazione della Panoramica, con il suo badge **Analizza**
- 🔍 **[Posizioni e Analisi](positions/index.md)** — le posizioni dietro le fette
- 🏦 **[Broker](../brokers/index.md)** — la pagina di ogni broker, con la sua scheda Allocazione
