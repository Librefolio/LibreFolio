# ✏️ Correggi i dati e guarda indietro

Scrivi a mano un valore del profilo, scopri cosa è cambiato di recente e ripercorri la cronologia di ogni voce.

## ✏️ Modifica i dati {: #edit-data }

**Modifica i dati** apre la finestra **Dati del profilo**, per scrivere il profilo a mano:

- **Cerca un dato e aggiungilo**, poi scrivine il valore, oppure scegli **Lascia vuoto** per svuotarla di proposito. **Aggiungi riga**
  aggiunge una riga in cui scegliere la voce, con una ricerca: la sua casella è contornata di rosso finché non ne scegli una.
- **Spunta più righe** per agire su di esse insieme: **Chiedi**, **Lascia vuoto** o **Togli dall'elenco**. La riga sotto
  il titolo conta le righe e quante sono nuove, quante provengono dalla fonte, quante dal file e quante sono lasciate vuote; ogni tipo ha il proprio
  colore di riga.
- I settori e i paesi hanno ciascuno il proprio editor, in un pannello che resta chiuso finché uno di essi non cambia:
  fai clic sul suo titolo per aprirlo. Vedi **Imposta la descrizione, i settori e i paesi** in [Crea e modifica](../../create-edit/index.md).
- Le voci della moneta (come le sue categorie) sono proposte solo su un cripto-asset; una voce che ha già un valore resta.
- **Chiedi** (su una riga) e **Chiedi tutto** interrogano gli arricchitori dell'asset senza salvare: una voce vuota viene compilata *dalla
  fonte*, una diversa va in **Confronto con le fonti**, dove scegli quale valore prendere. Un valore preso
  da una fonte viene salvato a nome di quella fonte, non a tuo nome.
- **Salva tutto** salva ogni cosa in una volta.

La stessa finestra si apre dalla riga **Dati del profilo** del modulo dell'asset, subito sotto la descrizione; lì **Tieni le modifiche** le passa al
modulo, che le salva insieme all'asset.

## 📜 Ultime variazioni {: #latest-changes }

Il pannello **Ultime variazioni**, in fondo alla scheda, è chiuso all'inizio: fai clic sul suo titolo per aprirlo. Elenca le
ultime modifiche dell'asset, dalla più recente, venti per pagina (le pagine sono nella barra in fondo alla tabella):

- **Quando** — il giorno della modifica;
- **Dato** — la voce;
- **Prima** e **Dopo** — i due valori, affiancati; un trattino quando non c'è. Per i paesi e i settori,
  solo quelli il cui peso è cambiato, le tre variazioni più grandi, poi quante altre, e **Mostra il grafico** fa comparire sotto la
  riga lo stesso grafico della [cronologia](#data-history). Una breve nota sotto **Dopo** dice
  ciò che i due valori non dicono: *Primo valore letto*, *Scritto a mano*, *Corretto a mano*, *Lasciato vuoto di proposito*, *Ritorno
  al valore di …*, *Confermato da …* (una fonte legge il valore che avevi scritto a mano), *Dato di … (prima, di …)*.
  Un valore scritto a mano in un giorno diverso da quello da cui vale riporta anche *Scritto a mano il …*;
- **Chi** — la persona che l'ha scritto a mano, o la fonte che l'ha fornito, con la sua icona; un valore che era già presente
  prima che il profilo esistesse riporta **Sistema**.

I valori che cambiano a ogni lettura (dimensione del fondo, capitalizzazione di mercato, rendimento lordo e netto, duration modificata,
interessi maturati) compaiono qui solo quando sono scritti a mano, e con la lettura che li ha sostituiti: i loro altri passaggi sono nella
loro [cronologia](#data-history).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-changes" alt="Il pannello Ultime variazioni: il costo annuo letto da justETF, corretto a mano, poi letto di nuovo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Dimentica** rimuove una modifica come se non fosse mai stata fatta: la voce torna al valore che aveva prima. Usalo su una
riga (il suo menu) o sulle righe che selezioni: la barra sopra la tabella mostra **Dimentica** con il numero di righe. LibreFolio
chiede prima conferma, poiché l'operazione non può essere annullata.

## 🕘 Cronologia dei dati {: #data-history }

L'orologio 🕘 apre la finestra **Cronologia di** per una voce. La trovi su una scheda di un dato chiave, accanto ai titoli della
distribuzione settoriale, della distribuzione geografica e della descrizione; anche un clic su una riga di dettaglio con un valore la apre.

- Per un **numero** (una percentuale, un importo, una durata…), un grafico dal primo giorno della voce: un segno apre ogni nuovo
  valore: un cerchio per una fonte, un rombo per uno scritto a mano, un rombo vuoto per uno di prima del profilo.
- Per i **paesi** e i **settori**, un grafico di una singola modifica, a partire dalla più recente; fai clic su un'altra riga della tabella per
  vedere quella. **Barre** mostra solo le voci il cui peso è cambiato, la variazione più grande per prima: il peso prima in grigio,
  il peso dopo nel colore della voce, e la differenza in punti percentuali. Dieci all'inizio, poi **Mostra altri N**.
  **Area** mostra l'intera cronologia, impilata, come nella dashboard. Una voce ha lo stesso colore in entrambi i grafici. La
  finestra ricorda la tua scelta in questo browser.
  Una quota con un solo paese o settore non ha grafico.
- Sotto, la stessa tabella di **Ultime variazioni**, con ogni modifica di questa singola voce, in ordine di **Vero dal**: una correzione del passato sta al suo giorno. C'è lo stesso comando **Dimentica**.
- Un testo non ha grafico.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history" alt="La cronologia del costo annuo: una linea con una fascia per valore nel colore di chi l'ha scritto, un grafico a gradini con un cerchio per ogni valore di una fonte e un rombo per quello scritto a mano, la loro legenda e ogni modifica di seguito" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="detail-profile-history-map" alt="La cronologia dei paesi: la linea delle sue versioni con la legenda, le barre della modifica più recente, il peso di ogni paese prima in grigio e dopo nel suo colore, con la differenza in punti, e ogni modifica di seguito" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Per scrivere un nuovo valore, chiudi la finestra e usa **Modifica i dati**.

---

## 🔗 Correlati

- 🗂️ **[Classificazione](../classification.md)** — La distribuzione settoriale e geografica in dettaglio
- ➕ **[Crea e modifica](../../create-edit/index.md)** — Il modulo dell'asset, dove si scelgono gli arricchitori
- 🔌 **[Provider](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko e le altre fonti
- 🕐 **[Scheduler dei dati di mercato](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Per gli amministratori: il giorno e l'ora della lettura settimanale
