# 🗺️ Impostare descrizione, settori e paesi {: #set-sector-and-country-distributions }

La descrizione e le distribuzioni settoriali e geografiche fanno parte del **profilo** dell'asset. Gli
arricchitori dell'asset le compilano quando possono; per gli altri asset, impostale tu stesso. Le distribuzioni alimentano
i grafici di allocazione della dashboard e l'AI Export.

Per scegliere gli arricchitori (il pulsante **Enrichers** accanto a **Ask Provider**) e per il resto del profilo, vedi
[Profile](../detail/profile/index.md).

---

## ✏️ Dove modificarli

- **La descrizione** è il campo **Description** del modulo dell'asset. Viene salvata con l'asset.
- **I settori e i paesi** sono nella finestra **Profile data**, che si apre da due posti:
    - nel modulo dell'asset, la riga **Profile data**, sotto la descrizione. **Keep the changes** restituisce le
      modifiche al modulo, che le salva con l'asset;
    - nella pagina dell'asset, **Edit data** nella scheda **Profile**. Lì **Save all** le salva in un colpo solo.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Distribuzione settoriale" alt="Editor della distribuzione settoriale nella finestra Profile data">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Distribuzione geografica" alt="Editor della distribuzione geografica nella finestra Profile data">
</div>

## ⚖️ Compilare una distribuzione

**Sector Distribution** e **Geographic Distribution** elencano ciascuna una riga per settore o paese, con il suo peso
in percentuale.

1. **Add sector** / **Add country** aggiunge una riga: scegli la voce, poi digita il suo peso.
2. Controlla il **Total**: verde a 100 %, ambra quando manca qualcosa, rosso quando superi.
3. Chiudi lo scarto con **Balance to 100%**, un'azione di riga che sposta l'intero scarto in quella riga. Oppure spunta
   più righe e clicca **Balance** nella barra del titolo della sezione: ripartisce lo scarto tra loro, in proporzione
   ai loro pesi.

**Remove** elimina una riga, e **Delete** nella stessa barra rimuove le righe spuntate, dopo aver chiesto conferma.
Rimuovere l'ultima riga cancella la distribuzione quando salvi. **Ask the source** recupera la distribuzione dagli
arricchitori.

!!! example "Bilanciare due righe"

    USA 50 % ed Europe 30 % fanno 80 %. Spunta entrambe e clicca **Balance**: i 20 punti vengono ripartiti in
    proporzione, così USA diventa 62,5 % ed Europe 37,5 %.

---

## 📥 Importare una distribuzione da CSV {: #importing-a-distribution-csv }

**Import CSV** carica una distribuzione da un file con un'intestazione `name,weight`, poi una riga per paese o
settore, con pesi in percentuale:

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

---

## 🔗 Correlati

- 👤 **[Profile](../detail/profile/index.md)** — il profilo dell'asset e i suoi arricchitori
- ➕ **[Crea e modifica asset](index.md)** — il modulo dell'asset
