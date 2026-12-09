# 🛠️ Modificare un asset {: #editing-an-asset }

Nella [pagina di dettaglio](../detail/index.md) dell'asset, clicca **Edit** (✏️), cambia ciò che ti serve nel
modulo **Edit Asset**, e clicca **Save Changes**.

## 💱 Cambiare la valuta {: #changing-the-currency }

Una nuova **Currency** è sempre consentita, ma prezzi ed eventi sono memorizzati nella valuta in cui sono stati quotati,
quindi quelli vecchi non possono restare accanto ai nuovi. Cambiare la valuta elimina parte di ciò che è
memorizzato per l'asset e conserva il resto:

| Memorizzato per l'asset | Dopo il cambio |
|----------------------|------------------|
| La sua **cronologia dei prezzi** | Eliminata |
| I suoi **dividendi, interessi e altri eventi**, quelli che hai inserito e quelli generati dal provider | Eliminati |
| Le tue **transazioni** | Sempre **mantenute**. Quelle collegate a un evento eliminato restano, ma perdono quel collegamento |
| I suoi **split** | **Mantenuti**, e così le transazioni collegate: le rettifiche di uno split mantengono il loro collegamento e il loro costo |

Gli split sono un rapporto, non un importo di denaro, quindi valgono lo stesso in qualsiasi valuta.

Prima che qualsiasi cosa venga salvata, il modulo chiede al server cosa andrebbe perso. Se la risposta non può essere letta, il modulo
mostra l'errore e non salva nulla. Se non andrebbe perso nulla (l'asset non ha ancora prezzi, eventi o transazioni collegate), il cambio
viene semplicemente salvato. Se invece qualcosa andrebbe perso, una finestra **Change asset currency** lo elenca:

- i **punti di prezzo** che saranno eliminati, con il periodo che coprono;
- gli **eventi manuali** e gli **eventi generati dal provider** che saranno eliminati;
- le transazioni che **perdono il loro collegamento a un evento eliminato** (le transazioni stesse vengono mantenute);
- gli **eventi di split** che restano, con le transazioni collegate.

Nulla viene eliminato finché non clicchi **Delete & change currency**; **Cancel** lascia l'asset com'era.
La finestra ti permette anche di scaricare prima un **backup** dei prezzi e degli eventi (CSV o JSON), quando ce ne sono.

Dopo il cambio, se l'asset ha un provider e aveva prezzi, vengono scaricati di nuovo dal
provider, dalla data più vecchia che avevi, nella nuova valuta. Senza un provider, importi i prezzi
di nuovo tu stesso. Le transazioni che hanno perso il collegamento a un evento possono essere ricollegate in un colpo solo: vedi
[Relink events](../../transactions/relink-events.md).

Cambiare o rimuovere il provider ha le sue regole, qui sotto.

## 🏷️ Modificare gli identificatori {: #one-instrument-several-codes }

Un titolo può avere diversi codici. LibreFolio mantiene **un unico asset** con tutti loro, sotto
**More Info** nel modulo dell'asset:

- **Identifiers**: i codici principali, uno per tipo (ISIN, ticker…). **Add identifier** aggiunge una riga e
  **Ask Provider** li recupera. Se spunti più righe, accanto al titolo della sezione appare **Delete** con il loro numero; chiede conferma prima di rimuoverle.
- **Other identifiers**: qualsiasi codice extra o etichetta di broker. Digita uno e premi Invio, virgola, punto e virgola
  o Tab. Questi codici sono ricercabili e aiutano a riconoscere l'asset nelle importazioni successive.

!!! tip "Mantieni il codice quotato come ISIN principale"

    Un prezzo è il valore dell'ultimo scambio, quindi solo un codice negoziabile ha un prezzo. Metti quel codice in
    **ISIN** e tutto il resto in **Other identifiers**, altrimenti nessun provider può fornire un prezzo per l'asset.

### 🏛️ Titoli di Stato italiani per il retail (BTP Valore, BTP Più, BTP Italia)

Questi titoli vengono sottoscritti con un ISIN e negoziati con un altro:

| Fase | Codice | Cosa fa |
|---|---|---|
| Sottoscrizione all'emissione | l'ISIN "CUM" | Dà diritto al **premio di fedeltà** se lo detieni fino a scadenza. **Non negoziabile**, quindi nessun provider lo quota |
| Mercato secondario | un ISIN diverso | Liberamente negoziato e **quotato**: è questo ad avere un prezzo |

Per vendere prima della scadenza, il titolo viene convertito nel codice di mercato. Mantieni entrambi i codici su un unico asset:

1. Metti l'**ISIN di mercato** in **ISIN**.
2. Metti l'**ISIN CUM** in **Other identifiers**.
3. Registra il **premio di fedeltà**, quando viene pagato, come transazione **Interesse** su quell'asset.
   Questo funziona anche dopo la scadenza: un asset disattivato resta selezionabile.

Quando un'importazione porta il codice CUM per un asset che ha quello di mercato, LibreFolio chiede quale
codice debba guidare e mantiene l'altro sotto **Other identifiers**.

## 🧲 Unire asset duplicati

Se lo stesso strumento è finito come due asset, ciascuno detiene parte della sua cronologia. Per fondere uno
nell'altro:

1. Nella pagina **Assets**, usa **Merge with…** sull'asset che dovrebbe sparire: il pulsante sulla
   sua scheda, o il menu del tasto destro nella tabella.
2. Scegli l'asset da mantenere (anche quelli inattivi) e clicca **Continue**. In un giorno in cui entrambi hanno un prezzo,
   vince il prezzo dell'asset mantenuto; e lo stesso vale per il suo provider di prezzi, se ne ha uno.
3. Leggi **What moves**: i conteggi esatti di transazioni, prezzi ed eventi. Dove entrambi gli asset
   hanno un codice diverso dello stesso tipo, scegli quello che guida.
4. Clicca **Merge and delete**. Il primo asset viene eliminato; questo non può essere annullato.

Nessun identificatore va perso: ogni codice dell'asset eliminato riempie un campo vuoto di quello mantenuto o si unisce
ai suoi **Other identifiers**. Gli eventi identici vengono fusi.

Durante un'importazione, quando due dei tuoi asset portano l'ISIN di un titolo, la sua scheda **Resolve Assets**
dice *Two stored assets match this security* e offre **Merge**. La sola corrispondenza dei nomi non
lo attiva mai.
