# 🏦 Allinearsi con la banca {: #align-with-the-bank }

Il tuo export dei movimenti titoli copre al massimo un anno, quindi il set non può ricostruire ciò che è successo prima. LibreFolio lo riassume in un **punto di partenza** alla fine del giorno precedente al primo giorno dell'export; da lì in poi, ogni movimento viene importato uno per uno. La scheda del set ti indica la data. Se LibreFolio ha già quella storia, da un import precedente o inserita a mano, il confronto non trova differenze e non propone nulla.

## 📅 Se il tuo estratto del conto inizia più tardi {: #cash-statement-starts-later }

Se il tuo estratto del conto inizia **dopo** il primo giorno del tuo export dei movimenti titoli, il punto di partenza cade comunque il giorno precedente a quello dell'export dei movimenti titoli e prende il saldo da cui inizia il tuo estratto del conto.

- Un'operazione effettuata prima dell'inizio dell'estratto del conto e pagata al suo interno viene importata come di consueto, nel giorno in cui l'hai effettuata.
- Un'operazione già pagata prima dell'inizio dell'estratto del conto non è nell'estratto, quindi non può essere importata una per una: un avviso la elenca, e il dettaglio del set la conta come *regolata prima dell'inizio dell'estratto del conto*. Il suo denaro è già nel saldo da cui inizia l'estratto, quindi finisce nel punto di partenza, qualche giorno prima del giorno in cui l'hai effettuata. Anche le sue azioni, quando i tuoi file provano la posizione — un dividendo, per esempio; altrimenti verifica quel titolo sul sito della banca (vedi [Limiti](#limits)).

Per avere ogni operazione importata nel suo giorno, esporta l'estratto del conto dal giorno precedente all'export dei movimenti titoli, come dice [Cosa esportare](index.md#what-to-export).

## ✅ Verifica di fine periodo {: #end-of-period-check }

L'ultima scheda confronta la tua cassa con il saldo dell'estratto del conto alla fine dell'ultimo periodo dei movimenti titoli — contando, come gli altri punti, le operazioni importate effettuate ma non ancora pagate in quel giorno: **Corrisponde** o **Non corrisponde**. Non viene **mai corretta**: la tua prossima importazione porta le operazioni degli ultimi giorni, mancanti dalla tua cassa fino ad allora. Se non corrisponde, aggiungi a mano il movimento che l'importazione ha escluso (vedi il dettaglio del set in **Analizza**).

---

## 🕳️ Buchi tra gli export dei movimenti titoli {: #gaps }

Un **buco** è un periodo che nessun export dei movimenti titoli copre mentre l'estratto del conto vi mostra delle operazioni — hai saltato più di un anno, o hai lasciato un vuoto tra due export dei movimenti titoli. Senza le quantità, quelle operazioni non possono essere ricostruite:

- i depositi, i prelievi, le imposte, le commissioni e gli interessi del buco sono importati con la loro data;
- le sue operazioni sono riassunte nelle correzioni **Dopo il buco**;
- i titoli comprati o venduti nel buco vanno verificati sul sito della banca e corretti a mano.

La scheda del set ti avverte di un buco del genere: se la banca ha ancora quel periodo, esportalo e caricalo insieme agli altri.

---

## ⚠️ Limiti {: #limits }

- **Titoli che non compaiono mai**: le posizioni sono provate solo da un dividendo, dalla riga vecchia di una scissione o da una vendita di più azioni di quante ne hai comprate (*almeno N*). Un titolo che non si è mosso e non ha pagato dividendi non può essere visto: verifica le tue posizioni sul sito della banca e aggiungi a mano quelle mancanti.
- **Capitale investito**: una correzione negativa di posizione, o la riga vecchia di una scissione, rimuove azioni senza abbassare il tuo capitale investito.
- **Niente passi indietro nel tempo**: un export dei movimenti titoli più vecchio della cronologia che LibreFolio possiede per il broker non viene importato; la scheda del set lo dice.
- **Correzioni precedenti**: se un nuovo set copre la data di una correzione `gap_fix` importata in precedenza, elimina quella correzione dopo l'importazione, come chiede la scheda — altrimenti la cassa conta due volte.
