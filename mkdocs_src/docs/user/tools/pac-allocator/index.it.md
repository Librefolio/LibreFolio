---
title: Allocatore PAC
description: Pianifica gli acquisti che portano un nuovo investimento il più vicino possibile alla sua allocazione obiettivo, in unità intere o per importo, senza inviare ordini.
---

# 🧮 Allocatore PAC

L'**allocatore PAC** risponde a una domanda:

> Con il denaro disponibile per questo ciclo di versamento, quali acquisti portano
> la mia allocazione il più vicino possibile al suo obiettivo?

È una simulazione: non si acquista nulla e nessun ordine viene inviato a un Broker. Parte da un portafoglio vuoto, quindi ciò
che già possiedi non conta. Per pianificare a partire dal portafoglio che possiedi, usa **Investi soltanto** nel
[Ribilanciatore del portafoglio](../portfolio-rebalancer/index.md).

!!! example "Un versamento mensile"

    Investi 1.000,00 EUR al mese in due ETF, con obiettivi del 60 % e del 40 %. Il pianificatore propone quante unità
    di ciascuno acquistare presso il tuo Broker, tenendo conto delle sue commissioni e dei suoi incrementi d'ordine,
    in modo che il denaro finisca il più vicino possibile a 600,00 e 400,00 EUR.

## 🗺️ Usare il pianificatore

1. Apri **Strumenti** dalla barra laterale e fai clic sulla scheda Allocatore PAC.
2. Segui i passaggi, in ordine:
    - 🎬 **[1. Scenario, liquidità, broker e asset](scenario.md)** — la valuta di valutazione, da dove proviene
      il denaro, dove e cosa può acquistare il piano.
    - 🔀 **[2. Route e obiettivi](routing-targets.md)** — quale Broker può acquistare quale Asset, e l'obiettivo
      e i limiti di ciascun Asset.
    - 💱 **[3. FX](fx.md)** — tassi di cambio e spread di conversione; il passaggio appare solo quando lo scenario ne
      ha bisogno.
    - 🧠 **[4. Strategia e calcolo](strategy.md)** — quanto il piano può spendere per avvicinarsi agli obiettivi,
      l'ultimo controllo, il calcolo.
3. Fai clic su **Calcola piano** e leggi il piano: 📊 **[5. Leggere il risultato](result.md)**.

<div class="lf-screenshot-carousel" data-carousel="carousel-pac-steps" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="tools" data-name="pac-step-liquidity" data-title="1. Cassa" alt="Il passaggio Cassa, accanto all'elenco dei passaggi: liquidità da un Broker, con l'importo da usare su quanto è disponibile; un nuovo versamento, con il suo importo e la sua valuta; e un conto esterno, con la sua liquidità dichiarata e l'importo da usare">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-assets" data-title="1. Asset" alt="Il passaggio Asset: Cerca Asset, I tuoi Asset e Asset manuale, poi un Asset da LibreFolio prezzato Automatico, un altro prezzato Manuale, e un Asset manuale con il suo badge Manuale, ciascuno con il suo prezzo e la sua composizione">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-routing" data-title="2. Route" alt="Il passaggio Route: per ciascun Broker, le sue impostazioni degli ordini, Consenti tutto, Escludi tutto e quanti Asset può acquistare; sul primo Broker, gli Asset esclusi e uno consentito con il suo Acquisto minimo, Acquisto massimo, Margine sul prezzo e Priorità">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-targets" data-title="2. Obiettivi" alt="Il passaggio Obiettivi dell'allocatore PAC: la nota su cosa scrivere nella colonna Limiti; per ciascun Asset la sua barra di distribuzione, la sua percentuale obiettivo e i suoi campi min e max; la riga Totale al 100%; Bilancia tutto, disattivato perché gli obiettivi sono già bilanciati, Copia distribuzione attuale e Aggiungi una voce di liquidità">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-step-review" data-title="4. Riepilogo" alt="Il passaggio Riepilogo: il riepilogo di ciascun passaggio, con il passaggio Obiettivi segnalato; il campo ancora da completare prima del calcolo, con un link al suo passaggio; Dati di calcolo compressi; e Calcola piano, disattivato finché quel campo non è completato">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="tools" data-name="pac-result" data-title="5. Il risultato" alt="Un piano calcolato: l'intestazione con i riquadri Quanto è buono e Punteggio, i badge di esito e le note, Modifica configurazione e Calcola nuovo piano; le Cifre chiave, con le parti della maggior parte di esse e, sotto Liquidità rimanente, la liquidità all'inizio e alla fine valuta per valuta, accanto al riquadro Calcolo; e la tabella Allocazione per voce, con la quota obiettivo di ciascun Asset accanto alla sua quota finale, il suo valore ideale e il suo valore finale, poi le righe di base Liquidità libera e Costi, ciascuna spiegata sotto la tabella">
</div>

## 📋 Valori copiati o digitati {: #copied-or-typed-values }
Tutto può essere digitato: il pianificatore funziona senza alcun Broker o Asset registrato. Per partire dai tuoi dati
LibreFolio, copiali con una di queste azioni: **Scegli Broker esistente**, **Dai tuoi Broker**, la ricerca Asset o
**I tuoi Asset**, e **Copia la distribuzione attuale**.

- Ogni valore mostra da dove proviene: **Copiato**, **Manuale** o **Modificato**. Una copia mostra anche la sua data.
- Una copia non segue la sua fonte mentre modifichi. Una copia che hai modificato può essere ripristinata.
- Nel passaggio **FX**, un tasso **Auto** viene letto da LibreFolio non appena il passaggio si apre.

Prima di ogni calcolo il pianificatore rilegge i prezzi, i tassi e i saldi che hai copiato e non hai modificato. Se questa
lettura fallisce, non viene calcolato nulla: **Riprova**, oppure **Calcola con i dati copiati** per usare le copie precedenti.

## 🎯 Cosa descrivono gli obiettivi

Gli obiettivi suddividono la liquidità disponibile **ora**, la liquidità esistente più i nuovi versamenti. Non descrivono la
composizione finale di un portafoglio che già possiedi. **Copia la distribuzione attuale** trasforma soltanto le posizioni di oggi
in pesi obiettivo che puoi modificare.

## 🚫 Cosa non fa mai questo strumento

- Non inserisce ordini, non esegue operazioni e non contatta un Broker.
- Non scrive nei tuoi Asset né nelle transazioni. Modifica un Broker solo tramite **Salva nel broker**, dopo
  che confermi l'elenco delle modifiche.
- Legge i tuoi dati LibreFolio solo quando copi qualcosa, apri il passaggio **FX**, salvi su un Broker o calcoli.
- Il suo risultato è un piano da valutare, non un consiglio e non un'istruzione.

## 🔒 La tua bozza

La tua bozza vive solo nella pagina aperta: non viene salvata né sul server né nel browser, e il calcolo
non memorizza nulla.

- Uscire dal pianificatore, oppure ricaricare o chiudere la scheda, ti chiede una conferma prima.
- Disconnettersi o cambiare account scarta la bozza senza chiedere.

## 📊 Leggere il risultato {: #reading-the-result }

Gli esiti di un calcolo e come è strutturato un piano: [Leggere il risultato](result.md), [Come è strutturato un piano](plan-layout.md).

## 🔗 Correlati

- 🧰 **[Panoramica Strumenti](../index.md)**
- ⚖️ **[Ribilanciatore del portafoglio](../portfolio-rebalancer/index.md)** — lo stesso pianificatore, a partire dalle tue posizioni
- 🙈 **[Preferenze utente](../../settings/preferences.md)** — modalità privacy
- 🛠️ **[Motore del pianificatore](../../../developer/backend/pac_allocator/index.md)** — per sviluppatori: come funziona il calcolo
  e come dimostra la validità del suo piano
