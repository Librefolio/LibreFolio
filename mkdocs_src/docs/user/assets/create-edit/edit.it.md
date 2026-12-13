# 🛠️ Modificare un asset {: #editing-an-asset }

1. Nella [pagina di dettaglio](../detail/index.md) dell'asset, clicca **Edit** (✏️).
2. Cambia ciò che ti serve nel modulo **Edit Asset**.
3. Clicca **Save Changes**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="edit-modal" alt="Il modulo Modifica Asset di un asset esistente"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Il provider di prezzi ha una sua pagina: [Cambiare o rimuovere il provider](provider.md#changing-or-removing-the-provider).

---

## 💱 Cambiare la valuta {: #changing-the-currency }

Una nuova **Currency** è sempre consentita. Ma prezzi ed eventi sono memorizzati nella valuta in cui sono stati quotati,
quindi quelli vecchi non possono restare accanto ai nuovi: cambiare la valuta elimina parte di ciò che è memorizzato per
l'asset.

| Memorizzato per l'asset | Dopo il cambio |
|----------------------|------------------|
| La sua **cronologia dei prezzi** | Eliminata |
| I suoi **dividendi, interessi e altri eventi**, inseriti da te o dal provider | Eliminati |
| Le tue **transazioni** | Sempre **mantenute**. Quelle collegate a un evento eliminato restano, ma perdono quel collegamento |
| I suoi **split** | **Mantenuti**, con le transazioni collegate: uno split è un rapporto, uguale in qualsiasi valuta |

1. Cambia la **Currency** e clicca **Save Changes**. Il modulo chiede al server cosa andrebbe perso.
2. Se qualcosa andrebbe perso, la finestra **Change asset currency** lo elenca: i punti di prezzo con il loro periodo, gli
   eventi manuali e quelli del provider, le transazioni che perdono il collegamento, gli split che restano.
3. Scarica un **backup** dei prezzi e degli eventi (CSV o JSON), se lo vuoi.
4. Clicca **Delete & change currency**, oppure **Cancel** per lasciare l'asset com'era.

Se non andrebbe perso nulla, il cambio viene semplicemente salvato. Se la risposta del server non può essere letta, il
modulo mostra l'errore e non salva nulla.

!!! example "Da GBP a EUR"

    Un asset in GBP ha 800 prezzi e 4 dividendi; su di essi hai registrato 4 transazioni di dividendo. Dopo il cambio a
    EUR i prezzi e i 4 eventi vengono eliminati. Le 4 transazioni restano, senza un evento collegato.

Dopo il cambio, un asset con un provider scarica di nuovo i suoi prezzi, dalla data più vecchia che avevi, nella nuova
valuta. Senza un provider, importi tu i prezzi di nuovo. Ricollega le transazioni in un colpo solo con
[Ricollegare gli eventi](../../transactions/relink-events.md).

---

## 🏷️ Modificare gli identificatori {: #one-instrument-several-codes }

Un titolo può avere diversi codici. LibreFolio mantiene **un unico asset** con tutti loro, sotto
**More Info** nel modulo dell'asset:

- **Identifiers**: i codici principali, uno per tipo (ISIN, ticker…). **Add identifier** aggiunge una riga e
  **Ask Provider** li recupera. Se spunti più righe, accanto al titolo della sezione appare **Delete**; chiede conferma prima di rimuoverle.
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

Mantieni entrambi i codici su un unico asset:

1. Metti l'**ISIN di mercato** in **ISIN**.
2. Metti l'**ISIN CUM** in **Other identifiers**.
3. Registra il **premio di fedeltà**, quando viene pagato, come transazione **Interesse** su quell'asset.
   Questo funziona anche dopo la scadenza: un asset disattivato resta selezionabile.

Quando un'importazione porta il codice CUM per un asset che ha quello di mercato, LibreFolio chiede quale
codice debba guidare e mantiene l'altro sotto **Other identifiers**.

---

## 🧲 Unire asset duplicati {: #merge-duplicate-assets }

Se lo stesso strumento è finito come due asset, ciascuno detiene parte della sua cronologia. Per fondere uno
nell'altro:

1. Nella pagina **Assets**, usa **Merge with…** sull'asset che dovrebbe sparire: il pulsante sulla
   sua scheda, o il menu del tasto destro nella tabella.
2. Scegli l'asset da mantenere (anche quelli inattivi) e clicca **Continue**.
3. Leggi **What moves**: i conteggi esatti di transazioni, prezzi ed eventi. Dove entrambi gli asset
   hanno un codice diverso dello stesso tipo, scegli quello che guida.
4. Clicca **Merge and delete**. Il primo asset viene eliminato; questo non può essere annullato.

In un giorno in cui entrambi hanno un prezzo, vince il prezzo dell'asset mantenuto; e lo stesso vale per il suo provider
di prezzi, se ne ha uno. Nessun identificatore va perso: ogni codice dell'asset eliminato riempie un campo vuoto di
quello mantenuto o si unisce ai suoi **Other identifiers**. Gli eventi identici vengono fusi.

Durante un'importazione, quando due dei tuoi asset portano l'ISIN di un titolo, la sua scheda **Resolve Assets**
dice *Two stored assets match this security* e offre **Merge**. La sola corrispondenza dei nomi non
lo attiva mai.

---

## 🔗 Correlati

- 🔌 **[Provider di prezzi](provider.md)** — collegarlo, verificarlo, cambiarlo o rimuoverlo
- 🔁 **[Ricollegare gli eventi](../../transactions/relink-events.md)** — collegare di nuovo le transazioni ai loro eventi
