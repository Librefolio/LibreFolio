# 👤 Profilo

La scheda **Profilo** della pagina dell'asset, tra **Panoramica** e **Rischio e scenari**, ti dice *cos'è l'asset*:
dove investe, quanto costa, cosa paga, chi lo emette. Questa pagina spiega da dove arrivano quei dati — gli
**arricchitori** dell'asset — quando vengono letti e come correggerli o ripercorrerne la cronologia.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="La scheda Profilo di un asset: la sua distribuzione settoriale e geografica" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 Cosa contiene il profilo {: #what-the-profile-holds }

Il profilo è l'insieme dei dati descrittivi dell'asset, distinti dai suoi prezzi:

- **Classificazione** — la **Distribuzione settoriale** e la **Distribuzione geografica** (vedi
  [Classificazione](../classification.md)).
- **Descrizione** — un breve testo sull'asset.
- **Numeri chiave** — il **Costo annuo (TER)**, la **Ritenuta estera**, la **Dimensione del fondo**, la **Capitalizzazione**, il **Rendimento lordo**, la **Duration modificata**, la **Cedola annua** e la **Scadenza**.
- **Dettagli**, per gruppo:
    - **Il fondo** — società di gestione, indice replicato, replica, trattamento dei proventi (ad accumulazione o a
      distribuzione), domicilio, valuta del fondo, data di lancio, commissione di gestione;
    - **La società** — settore, ramo, paese dell'emittente, sito web, e il fatturato e l'utile netto dell'ultimo esercizio
      fiscale, con l'anno accanto (per esempio *78.057.000.000 € (esercizio 2025)*);
    - **La moneta** — data di lancio (il giorno del primo blocco), sito web, categorie; solo su una criptovaluta
      (la nota qui sotto);
    - **Identità** — forma giuridica e tipo di emittente, accanto all'ISIN, al ticker e agli altri identificatori dell'asset (quelli liberi, senza tipo, sono una riga di chip);
    - **L'obbligazione** — cedola del periodo, frequenza e tipo di cedola, calcolo dei giorni, rendimento netto, rateo,
      emittente, lotto minimo, data di godimento, premio fedeltà, piano delle cedole, condizioni di rimborso.

!!! info "🪙 La moneta"

    Una criptovaluta mostra **La moneta** e **Identità**; **Il fondo**, **La società** e **L'obbligazione** non la riguardano e
    compaiono lì solo se hanno un valore salvato. Su qualsiasi altro asset vale il contrario: **La moneta** non viene mostrata,
    a meno che un suo valore non sia già salvato su quell'asset, e quel valore resta visibile.

Ogni voce ha la propria **icona**, la stessa ovunque la voce sia nominata: le schede, i dettagli, la finestra **Dati del
profilo**, le ultime modifiche e la cronologia.

Ogni voce ha una **cronologia**. Un valore vale da un certo giorno finché un altro non lo sostituisce, e LibreFolio ricorda chi
lo ha fornito: una fonte, oppure una persona che l'ha scritto a mano. Un nuovo valore viene salvato solo quando differisce da quello attuale,
così la cronologia mostra i cambiamenti reali, non ogni lettura.

Il profilo alimenta anche altre parti di LibreFolio: i grafici di allocazione della dashboard, la
scheda **Rischio e scenari** ([Pagina di dettaglio dell'asset](../index.md)) (per esempio la duration modificata di un'obbligazione) e l'AI Export.

---

## 🗂️ La scheda Profilo {: #profile-tab }

Dall'alto verso il basso:

1. **[Classificazione](../classification.md)** — la distribuzione settoriale e geografica.
2. **Descrizione**.
3. **Dati** — una scheda per ogni cifra chiave. Costo annuo, patrimonio del fondo, capitalizzazione di mercato, rendimento lordo, duration modificata
   e cedola annua disegnano anche un piccolo grafico dei loro valori nel periodo.
4. **Dettagli** — i gruppi elencati [sopra](#what-the-profile-holds).
5. **[Cedole](#coupons)**, solo su un'obbligazione: quando paga, e quanto.
6. **Ultime variazioni** — un pannello, inizialmente chiuso ([sotto](changes.md#latest-changes)).
7. **Arricchitori dell'asset** — gli arricchitori dell'asset nel loro ordine, ciascuno con un link alla sua pagina sulla fonte, per confrontare a occhio un valore con la fonte. Questa sezione non viene mostrata quando l'asset non ha arricchitori.

Da sapere:

- I valori **seguono il periodo** scelto in cima alla pagina: la scheda mostra il valore che ogni voce aveva alla fine
  di quel periodo, e i grafici delle schede coprono quel periodo. Una voce senza valore nel periodo mostra *non disponibile*.
- Patrimonio del fondo, capitalizzazione di mercato, rendimenti, duration e rateo cambiano a ogni lettura. Quando una fonte non ne ha
  confermato uno da più di 30 giorni, sotto il valore compare *Confermato il …, non aggiornato*.
- Un **pallino** sulla scheda **Profilo** significa che l'asset non ha arricchitori: nulla mantiene aggiornato il suo profilo.

## 🎟️ Le cedole di un'obbligazione {: #coupons }

Su un asset di tipo **Obbligazione**, la scheda **Cedole** dice quando l'obbligazione paga e quanto per 100 di nominale,
dall'inizio del periodo della pagina alla scadenza.

<div class="lf-screenshot-carousel" data-carousel="carousel-profile-coupons" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="detail-profile-coupons" data-title="Cedola fissa" alt="La scheda Cedole di un'obbligazione a tasso fisso: la prossima cedola con il suo giorno e il suo importo per 100, il godimento, la scadenza, la frequenza, il tipo e il calcolo dei giorni, il grafico con le corsie Piano e Cedole, e la tabella dei giorni di pagamento, ciascuno a 2,00 per 100">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="detail-profile-coupons-floating" data-title="Cedola variabile" alt="La scheda Cedole di un'obbligazione a tasso variabile: la prossima cedola a 1,90 per 100, le successive da fissare, e il premio fedeltà di 0,80 nell'ultimo giorno di pagamento">
</div>

Clicca una cedola nel grafico per trovare la sua riga nella tabella, o una riga per trovare la sua cedola nel grafico.

!!! example "Cosa significa 2,00 per 100"

    Chi ha 1.000 di nominale riceve 20,00 a ogni pagamento, prima delle imposte.

Da sapere:

- Una cedola *pagata* è una cedola il cui giorno di pagamento è passato. Se i soldi sono arrivati a **te** lo dice la
  Dashboard, nel [Calendario delle cedole](../../../dashboard/coupon-calendar.md) delle obbligazioni che hai.
- *Da fissare* significa che la data è nota e l'importo non ancora, come per le cedole più lontane di un'obbligazione a
  tasso variabile.
- La scheda legge il profilo **di oggi**, qualunque sia il periodo. Il periodo decide solo da quale giorno parte la
  tabella, e da quale giorno si contano *prossima* e i giorni.

### 🧩 I dati che servono al calendario {: #coupons-missing }

Quando manca qualcosa, la scheda lo nomina, con accanto un pulsante **Modifica i dati** per [scriverlo a
mano](changes.md#edit-data). Per un'obbligazione quotata, un [arricchitore](enrichers.md) può compilarlo per te.

| Dato | Cosa fornisce |
|------|---------------|
| **Scadenza** e **Frequenza della cedola** | I giorni di pagamento. Senza, non c'è calendario. A un'obbligazione **Zero coupon** basta la scadenza. |
| **Data di godimento** | Le cedole già pagate. Senza, sono elencate dal primo prezzo salvato; se nessun prezzo è più vecchio, da oggi, o dalla fine del periodo se viene prima. Una riga sotto il calendario lo dice. |
| **Tipo di cedola** | Come si leggono gli importi. Senza, i giorni ci sono, e un importo solo per un periodo che ha la sua **Cedola del periodo**. |
| **Cedola annua** o **Cedola del periodo** | L'importo di una cedola **Fissa**. |
| **Piano delle cedole** | Gli importi di una cedola **Crescente**, un tasso per ogni tratto. |
| **Cedola del periodo**, aggiornata a ogni periodo | L'importo di una cedola **Variabile**, **Indicizzata all'inflazione** o **Strutturata**. Un periodo senza valore resta *da fissare*. |
| **Premio fedeltà** | Un secondo importo nell'ultimo giorno di pagamento, solo per chi tiene il titolo dall'emissione alla scadenza. |

Un'obbligazione **Zero coupon**, o una che paga **Alla scadenza**, non ha cedole da elencare: il grafico mostra solo la
sua scadenza.

---

## 🔌 Da dove arrivano i dati {: #where-from }

Ogni asset legge il proprio profilo dai suoi **arricchitori**, fonti come justETF, Yahoo Finance o Borsa Italiana, in
un ordine che scegli tu. Leggono una volta a settimana e ogni volta che lo richiedi.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="enrichers-window" alt="La finestra Arricchitori dell'asset per un asset privo di arricchitori: justETF ed ESMA riconosciuti e selezionati, Yahoo Finance trovato solo tramite il suo ticker e lasciato fuori, e Cerca online aperto con tre risultati di Yahoo Finance, ciascuno pronto da aggiungere con +" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🔌 **[Arricchitori](enrichers.md){: #enrichers }** — quali fonti esistono, come [sceglierle](enrichers.md#choose-enrichers){: #choose-enrichers } e
  [quando viene letto il profilo](enrichers.md#when-read){: #when-read }
- 🔄 **[Riallinea](realign.md){: #refresh }** — rileggi un asset, oppure [tutti](realign.md#refresh-all){: #refresh-all }; cosa fare quando un
  asset non ha [arricchitori](realign.md#no-enricher){: #no-enricher }
- ✏️ **[Correggere i dati e ripercorrere la cronologia](changes.md)** — [scrivere un valore a mano](changes.md#edit-data){: #edit-data }, le
  [ultime modifiche](changes.md#latest-changes){: #latest-changes } e la [cronologia](changes.md#data-history){: #data-history } di ogni voce

---

## 🔗 Correlati

- 🗂️ **[Classificazione](../classification.md)** — La distribuzione settoriale e geografica in dettaglio
- ➕ **[Crea e modifica](../../create-edit/index.md)** — Il modulo dell'asset, dove si scelgono gli arricchitori
- 🔌 **[Provider](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko e le altre fonti
- 🕐 **[Scheduler dei dati di mercato](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Per gli amministratori: il giorno e l'ora della lettura settimanale
