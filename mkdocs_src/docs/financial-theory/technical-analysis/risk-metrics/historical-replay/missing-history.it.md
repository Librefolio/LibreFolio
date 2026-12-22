# 🧩 Posizioni senza una storia sufficiente {: #holdings-without-enough-history }

Un episodio del 2008 non può essere replicato su un fondo lanciato nel 2019: non ci sono rendimenti da applicare. L'analisi
non colma la lacuna con una supposizione né si ferma: **lascia fuori la posizione** e replica le altre.

Ogni posizione è giudicata sulle proprie quotazioni, non sul calendario condiviso. Partecipa solo se è quotata a entrambi gli
estremi della finestra, con una tolleranza di sette giorni di calendario rispetto alla
[soglia di obsolescenza](../data-quality/freshness.md#staleness-threshold):

- **all'inizio**, una quotazione nei sette giorni precedenti l'inizio della finestra — oppure, per una storia che inizia
  all'interno della finestra, una prima quotazione non oltre sette giorni dopo l'inizio della finestra;
- **alla fine**, un'ultima quotazione non oltre sette giorni prima della fine della finestra.

Il controllo avviene prima che le serie di rendimenti siano preparate, e l'ordine conta. Le serie replicate condividono un
unico calendario (vedi [Limitazioni](index.md#limitations)): una posizione che inizia tardi, se inclusa, sposterebbe
l'inizio di quel calendario e accorcerebbe la replica di ogni altra posizione per adattarla al proprio inizio.

---

## 🏷️ Perché una posizione viene lasciata fuori {: #why-a-holding-is-left-out }

Ogni posizione lasciata fuori riporta esattamente un motivo:

| Motivo | Cosa mostrano le quotazioni della posizione |
|---|---|
| Nessun prezzo nel periodo | Nessuna quotazione all'interno della finestra, e nessuna nei sette giorni precedenti il suo inizio. |
| Prima quotazione dopo l'inizio del periodo | La sua storia inizia all'interno della finestra, più di sette giorni dopo l'inizio. |
| Nessun prezzo recente all'inizio del periodo | Era quotata prima della finestra, ma non nei sette giorni precedenti il suo inizio — una lacuna in una storia più vecchia, o un ritmo rado come un NAV mensile. |
| Nessun prezzo recente alla fine del periodo | Nessun prezzo negli ultimi sette giorni della finestra. Le quotazioni sono lette solo fino alla fine della finestra, quindi in quel punto una lacuna e un delisting appaiono identici e condividono questo motivo. |
| Nessun tasso di cambio verso la tua valuta | Nessun tasso di cambio dalla sua valuta verso la valuta in cui è espressa l'analisi. |
| Prezzo a zero nel periodo | Una quotazione dentro la finestra, o quella da cui parte, è zero: da lì non si può calcolare un rendimento. |
| Lasciata fuori da te | Il lettore l'ha esclusa manualmente, dove ciò è possibile — vedi [Proxy](#proxies). |

---

## ⚖️ Cosa prende il suo posto {: #what-takes-its-place }

Ciò che accade a una posizione lasciata fuori dipende dal fatto che la replica abbia dei pesi.

**Su un portafoglio** — la scheda Rischio della dashboard o della pagina di un broker — la posizione esce dalla replica, ma il
suo peso no. Il peso escluso viene aggiunto alla quota di liquidità $c$: viene replicato come se **rendesse esattamente zero** per l'intero episodio.

Quello zero appartiene al totale, non alla posizione. La posizione non riceve un rendimento proprio, e i rendimenti per posizione
elencano solo le posizioni che sono state replicate: uno zero tra esse dichiarerebbe un rendimento che nessuno ha misurato.

!!! warning "Una posizione lasciata fuori viene mantenuta piatta"

    Lasciare fuori una posizione non rende il portafoglio più piccolo; rende piatta quella frazione del portafoglio. In un
    episodio in cui tutto è caduto, una posizione del 10% mantenuta piatta è un'affermazione implicita che sarebbe stata la
    cosa migliore che possedevi.

    Il motore lo applica da solo, ed è per questo che il risultato nomina ogni posizione lasciata fuori, con il suo motivo e la sua
    quota di valore.

**Su una selezione di asset senza pesi** — la [scheda Correlazione](../../../../user/assets/correlation/index.md) della
pagina Asset — non c'è alcuna quota di liquidità in cui tenere qualcosa.

L'asset viene semplicemente omesso: non riceve alcun rendimento, non un rendimento pari a zero. Una selezione non ha una
composizione da sommare, quindi i rendimenti per asset degli asset replicati sono l'intera risposta.

---

## 🔎 Cosa mostra il risultato {: #what-the-result-shows }

Su quelle tre schede, la replica dice cosa ha lasciato fuori prima dei valori che riporta.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-replay" alt="E se…? nella scheda Correlazione dopo Avvia replica: il riquadro degli asset lasciati fuori, come badge raggruppati per motivo, con il pulsante del periodo comune, sopra la tabella degli asset replicati, con Rendimento ed Effetto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Oltre metà del valore del portafoglio lasciata fuori**: un avviso in cima a tutto indica la quota che il risultato
  copre ancora. Oltre quel punto il totale rappresenta solo una minoranza del portafoglio, con il resto mantenuto piatto accanto.
- **Almeno una posizione lasciata fuori**: un riquadro sopra il totale, e la tabella le elenca, raggruppate per motivo. Su un portafoglio
  ognuna riporta la propria quota di valore, sotto una riga che indica quanta parte del valore conta come liquidità a rendimento zero. Il
  [periodo comune](#the-common-period), quando esiste, è offerto nello stesso riquadro.
- **Tutte le posizioni lasciate fuori**: nessun valore. Il risultato dice che non c'è **nulla da replicare** e ne elenca i motivi.

La tabella elenca solo le posizioni che sono state **replicate**, prima le peggiori; un clic sull'intestazione di una colonna ordina
in base a quella colonna.

| Colonna | Cosa contiene |
|---|---|
| **Peso** | Il suo peso nella composizione odierna (solo portafoglio) |
| **Rendimento** | Il suo rendimento nel periodo |
| **Contributo** | Il peso moltiplicato per quel rendimento: la somma dei contributi dà il totale (solo portafoglio) |
| **Impatto** | L'importo guadagnato o perso (solo portafoglio) |
| **Effetto** | Una barra che parte da una linea dello zero al centro — perdite a sinistra in rosso, guadagni a destra in verde — su un'unica scala condivisa da ogni riga, con la grandezza maggiore che raggiunge il bordo: il contributo su un portafoglio, il rendimento su una selezione. Trascina il bordo della sua intestazione per allargarla |

Una colonna senza nulla da mostrare viene omessa, non riempita di trattini: una selezione di asset non ha pesi, contributi
né importi, quindi la sua tabella mostra solo **Rendimento** ed **Effetto**. Una posizione lasciata fuori non ha
[un rendimento proprio](#what-takes-its-place), quindi non riceve una riga, non una riga a zero.

---

## 📆 Il periodo comune {: #the-common-period }

Quando sono i bordi della finestra ad aver lasciato fuori delle posizioni — un inizio tardivo, una lacuna prima della finestra,
nessun prezzo recente alla sua fine — l'analisi propone la parte della finestra in cui anch'esse sono quotate:

- **inizia** il giorno dopo la prima quotazione più recente, all'interno della finestra, di una posizione priva di prezzo
  all'inizio, così che questa quotazione diventi il suo prezzo iniziale;
- **termina** in corrispondenza dell'ultima quotazione più anticipata di una posizione priva di un prezzo recente alla fine.

Prima di essere offerta, una seconda lettura delle quotazioni su quella finestra più breve la conferma: ogni posizione che
la proposta recupera, e ogni posizione già coperta dalla finestra, deve essere quotata a entrambi i suoi estremi, altrimenti non viene
proposto nulla.

Una posizione lasciata fuori per l'assenza di prezzi nella finestra, o di un tasso di cambio, non ne fa mai parte: nessuna
finestra più breve la recupererebbe.

!!! example "Un prestito quotato per la prima volta a gennaio"

    Replichi dal 9 novembre 2025 al 9 novembre 2026, e la prima quotazione di un prestito è l'8 gennaio 2026. La proposta è
    *Replica dal 9 gennaio 2026 al 9 novembre 2026*: la prima quotazione del prestito diventa il suo prezzo iniziale, e il
    prestito rientra.

Su quelle schede, la proposta è un pulsante dentro il riquadro di ciò che è stato lasciato fuori: mostra le sue date e
quante posizioni recupera, e un clic la replica — anche quando non si sarebbe potuto replicare nulla sulla finestra originale.

!!! info "Un periodo comune all'interno di una crisi predefinita"

    Quando la replica è stata eseguita su una delle crisi predefinite e la proposta è più breve, questa è contrassegnata
    con l'indicazione che copre solo una parte della crisi. Recuperi le posizioni, ma qualunque cosa il mercato abbia fatto al di fuori di
    quel tratto resta fuori dalla risposta.

    Scegliendo **Nessun preset**, un intervallo rapido o una data a tua scelta, la crisi viene messa da parte: la replica
    successiva riguarda un periodo e non porta tale contrassegno.

---

## 🎭 Proxy {: #proxies }

Un proxy consente alla serie di rendimenti di un altro asset di sostituire una posizione priva della storia necessaria. Il
backend accetta un proxy per una posizione, o la sua esclusione, come parametri della richiesta; nessuna replica nell'app
invia né l'uno né l'altra, né sulle tre schede sopra né nella scheda **Rischio e scenari** della pagina di dettaglio di un
asset.

Una posizione con proxy viene replicata sui rendimenti del suo proxy invece di essere lasciata fuori. Un proxy senza
rendimenti utilizzabili sulla finestra viene rifiutato come scelta non valida, mai scartato in silenzio.

!!! warning "Un proxy è una scelta, non un fatto"

    Un risultato con proxy non dice più cosa sarebbe successo a quella posizione; dice cosa sarebbe successo **se
    quella posizione si fosse comportata come il suo sostituto** in quell'episodio.

    Questa condizione fa parte della risposta: un indice ampio usato come proxy di una posizione concentrata sottostimerà
    l'ampiezza dei movimenti di quella posizione, e nessuna parte dell'aritmetica può rilevare la discrepanza. Il risultato registra
    quali posizioni avevano un proxy.
