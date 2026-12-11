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
      distribuzione), domicilio, valuta del fondo, data di avvio, commissione di gestione;
    - **La società** — settore, industria, paese dell'emittente, sito web, e i ricavi e l'utile netto dell'ultimo esercizio
      fiscale, con l'anno accanto (per esempio *78.057.000.000 € (esercizio 2025)*);
    - **La moneta** — data di avvio (il giorno del primo blocco), sito web, categorie; solo su una criptovaluta
      (la nota qui sotto);
    - **Identità** — forma giuridica e tipo di emittente, accanto all'ISIN, al ticker e agli altri identificatori dell'asset (quelli liberi, senza tipo, sono una riga di chip);
    - **L'obbligazione** — cedola per periodo, frequenza e tipo di cedola, base di calcolo, rendimento netto, rateo
      interessi, emittente, lotto minimo, data di inizio interessi, bonus fedeltà, calendario delle cedole, condizioni di pagamento.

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
5. **Ultime variazioni** — un pannello, inizialmente chiuso ([sotto](changes.md#latest-changes)).
6. **Arricchitori dell'asset** — gli arricchitori dell'asset nel loro ordine, ciascuno con un link alla sua pagina sulla fonte, per confrontare a occhio un valore con la fonte. Questa sezione non viene mostrata quando l'asset non ha arricchitori.

Da sapere:

- I valori **seguono il periodo** scelto in cima alla pagina: la scheda mostra il valore che ogni voce aveva alla fine
  di quel periodo, e i grafici delle schede coprono quel periodo. Una voce senza valore nel periodo mostra *non disponibile*.
- Patrimonio del fondo, capitalizzazione di mercato, rendimenti, duration e rateo interessi cambiano a ogni lettura. Quando una fonte non ne ha
  confermato uno da più di 30 giorni, sotto il valore compare *Confermato il …, non aggiornato*.
- Un **pallino** sulla scheda **Profilo** significa che l'asset non ha arricchitori: nulla mantiene aggiornato il suo profilo.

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
