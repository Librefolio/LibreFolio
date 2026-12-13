# 🗂️ Classificazione

La scheda **Profilo** della pagina dell'asset si apre con la distribuzione **settoriale** e **geografica** dell'asset, quando questi dati sono presenti nel profilo dell'asset (impostati a mano o letti dai suoi arricchitori). Sotto trovano posto la descrizione, i valori principali e i dettagli: l'intera scheda è spiegata in [Profilo](profile/index.md). L'icona 🕘 accanto al titolo di ogni grafico, e della descrizione, apre la sua [cronologia](profile/changes.md#data-history): ogni modifica di quei dati, con chi l'ha effettuata.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-classification" alt="Pannello di classificazione dell'asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📊 Distribuzione settoriale

Un **grafico a torta** che mostra la ripartizione per settore industriale (es. Tecnologia 35%, Sanità 20%, Finanza 15%...). È particolarmente utile per gli ETF e i fondi diversificati, per capire l'allocazione settoriale sottostante.

## 🌍 Distribuzione geografica

### Mappa mondiale

Una **mappa mondiale interattiva** con i paesi colorati in base al peso dell'allocazione. Passa il mouse su un paese per vederne la percentuale. La distribuzione geografica è mostrata solo tramite questa mappa, senza un grafico a torta separato; i paesi privi di dati non vengono disegnati.

---

## 🛠️ Come si usa

1. Apri la scheda **Profilo**, tra **Panoramica** e **Rischio e scenari**
2. La classificazione è in alto, con la data di riferimento dei dati («dati al …», oppure «da …» quando la fonte non ne fornisce alcuna)
3. Quando la composizione è cambiata nel periodo scelto in cima alla pagina, scegli un'altra data per vedere la
   composizione di quel giorno. Ogni data della fonte («dati al …») è elencata una sola volta, con la sua rilevazione più recente
4. Passa il mouse sulle fette del grafico a torta o sulle regioni della mappa per i dettagli

---

## ⚙️ Configurare la classificazione

I dati di classificazione fanno parte del profilo dell'asset e possono essere impostati in due modi:

1. **Dalle sue fonti**: gli [arricchitori](profile/enrichers.md) dell'asset (justETF, Yahoo Finance, Borsa Italiana…) leggono i dati settoriali e geografici e compilano il profilo. Rileggono i dati ogni settimana, e **[Riallinea](profile/realign.md)** li legge subito. Un asset senza arricchitori mostra invece il riquadro **[Nessun arricchitore configurato](profile/realign.md#no-enricher)**
2. **A mano**: **Modifica i dati** nella scheda **Profilo**, oppure la riga **Dati del profilo** del modulo dell'asset (✏️), apre la finestra **Dati del profilo**, in cui ogni distribuzione ha il proprio editor

---

## 🔗 Correlati

- 👤 **[Profilo](profile/index.md)** — L'intera scheda Profilo: arricchitori, Aggiorna, ultime modifiche e cronologia
- ➕ **[Creazione e modifica](../create-edit/profile-data.md)** — Imposta a mano la descrizione, i settori e i paesi
