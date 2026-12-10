# 🗺️ Impostare descrizione, settori e paesi {: #set-sector-and-country-distributions }

La descrizione e le distribuzioni settoriali e geografiche fanno parte del **profilo** dell'asset. Gli
arricchitori dell'asset le compilano quando possono; per gli altri asset, impostale tu stesso. Le distribuzioni alimentano
i grafici di allocazione della dashboard e l'AI Export. Per scegliere gli arricchitori (il pulsante **Enrichers**
accanto a **Ask Provider**) e per il resto del profilo, vedi [Profile](../detail/profile/index.md).

- **La descrizione** è il campo **Description** del modulo dell'asset. Ciò che digiti lì viene
  salvato con l'asset, come modifica al suo profilo.
- **I settori e i paesi** sono nella finestra **Profile data**:
    - nel modulo dell'asset, clicca la riga **Profile data**, sotto la descrizione. La finestra si apre sopra il modulo;
      **Keep the changes** restituisce le tue modifiche al modulo, che le salva con l'asset,
      e la riga le conta fino a quel momento;
    - nella pagina dell'asset, clicca **Edit data** nella scheda **Profile**. Lì **Save all** le salva
      in un colpo solo.

Nella finestra, **Sector Distribution** e **Geographic Distribution** elencano ciascuna una riga per settore
o paese, con il suo peso in percentuale.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Distribuzione settoriale" alt="Editor della distribuzione settoriale nella finestra Profile data">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Distribuzione geografica" alt="Editor della distribuzione geografica nella finestra Profile data">
</div>

- **Add sector** / **Add country** aggiunge una riga: scegli la voce, poi digita il suo peso.
- Il **Total** diventa verde a 100%, ambra quando manca qualcosa, rosso quando superi.
- **Balance to 100%**, un'azione di riga, sposta l'intero scarto in quella riga. Se spunti più righe, la
  barra nella riga del titolo della sezione offre **Balance** con il loro numero: ripartisce lo scarto tra
  loro, in proporzione ai loro pesi. A un totale del 100% non c'è scarto, e non appare.
  **Delete** nella stessa barra rimuove le righe spuntate, dopo aver chiesto conferma.
- **Remove** elimina una riga, **Ask the source** recupera la distribuzione dagli arricchitori, e **Import CSV**
  ne carica una da un file. Rimuovere l'ultima riga cancella la distribuzione quando salvi.

## 📥 Importare una distribuzione da CSV {: #importing-a-distribution-csv }

**Import CSV** si aspetta un'intestazione `name,weight`, poi una riga per paese o settore, con pesi in
percentuale:

```csv
name,weight
USA,60
Italy,40
```

- I **nomi** devono corrispondere esattamente, ignorando maiuscole/minuscole e spazi circostanti. Paesi: un codice ISO
  (`IT`, `ITA`) o il nome nella tua lingua. Settori: la chiave del settore (come `Government Bonds`)
  o il nome nella tua lingua.
- I **pesi** vanno da `0` a `100` e devono totalizzare 100 (entro 0,005 punti); ogni nome appare
  una volta.
- L'importazione è **tutto o niente**: una riga errata la blocca. Quando riesce, **sostituisce** l'intera
  distribuzione.

!!! warning "Virgole decimali"

    Il separatore, `,` o `;`, si legge dall'intestazione. Con `,`, la riga `Italy,12,5` viene letta
    silenziosamente come `12`. Usa `;` dappertutto (`name;weight`, poi `Italy;12,5`), metti tra virgolette il valore
    (`Italy,"12,5"`), oppure scrivi `Italy,12.5`.
