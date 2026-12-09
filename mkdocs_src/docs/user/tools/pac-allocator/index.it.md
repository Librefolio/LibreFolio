---
title: Allocatore PAC
description: Pianifica gli acquisti che avvicinano il più possibile un nuovo investimento alla sua allocazione obiettivo, in unità intere o per importo, senza inviare ordini.
---

# 🧮 Allocatore PAC

L'**allocatore PAC** risponde a una domanda:

> Con il denaro disponibile per questo ciclo di versamenti, quali acquisti
> avvicinano la mia allocazione il più possibile al suo obiettivo?

Apri **Strumenti** dalla barra laterale e fai clic sulla scheda Allocatore PAC:
si apre un pianificatore guidato. Descrivi uno scenario passo per passo, premi
**Calcola piano** e ottieni un piano di acquisto da valutare. È una
simulazione: non si acquista nulla e nessun ordine viene inviato a un broker.

## 🗺️ Usare il pianificatore

Il pianificatore ti guida attraverso questi passi, in ordine. Il passo **FX**
appare solo quando lo scenario necessita di tassi di cambio.

- 🎬 **[Scenario, liquidità, broker e asset](scenario.md)** — la valuta di valutazione, da dove arriva il denaro, dove e cosa può comprare il piano.
- 🔀 **[Route e obiettivi](routing-targets.md)** — quale Broker può comprare quale Asset, e l'obiettivo e i limiti di ogni Asset.
- 💱 **[FX](fx.md)** — i tassi di cambio e lo spread di conversione, solo quando lo scenario ne ha bisogno.
- 🧠 **[Strategia e calcolo](strategy.md)** — quanto può spendere il piano per avvicinarsi agli obiettivi, l'ultimo controllo, il calcolo.
- 📊 **[Leggere il risultato](result.md)** — l'esito, il piano da seguire e la sua prova.

## 📋 Valori copiati o digitati {: #copied-or-typed-values }
Il pianificatore funziona senza alcun broker o asset registrato: tutto può
essere digitato. Quando preferisci partire dai tuoi dati LibreFolio, li copi con
un'azione esplicita: **Scegli Broker esistente**, **Dai tuoi Broker**, la
ricerca asset o **I tuoi Asset**, e **Copia la distribuzione attuale**. Nel passo
**FX**, un tasso **Auto** viene letto da LibreFolio non appena il passo si apre.

Ogni valore mostra da dove proviene (**Copiato**, **Manuale** o **Modificato**),
e una copia mostra anche la sua data. Una copia non segue la sua fonte mentre
modifichi, e una copia che hai modificato può essere ripristinata.

Quando premi **Calcola piano**, il pianificatore legge di nuovo da LibreFolio i
prezzi, i tassi e i saldi che hai copiato e non hai modificato. I valori che hai
digitato o modificato restano come sono. Se quella lettura fallisce, non viene
calcolato nulla: puoi scegliere **Riprova**, o **Calcola con i dati copiati** per usare
le copie precedenti.

## 🎯 Come va letto il suo obiettivo

L'allocatore PAC distribuisce la liquidità disponibile **ora** — liquidità
esistente più nuovi versamenti. I suoi obiettivi descrivono come quel denaro
dovrebbe essere allocato; non descrivono la composizione finale di un
portafoglio che già possiedi.

Il calcolo non prende affatto in input le posizioni che già possiedi, quindi
modificarle non può cambiare ciò che questo strumento pianifica. **Copia
distribuzione attuale** le trasforma solo in pesi obiettivo da modificare, e
quei pesi non seguono cambiamenti successivi.

## 🚫 Cosa questo strumento non fa mai

Il pianificatore e il calcolo dietro di esso restano entro il contratto della
piattaforma Strumenti:

- non piazza ordini, non esegue operazioni e non contatta un broker;
- non scrive nei tuoi asset, broker o transazioni;
- non legge il tuo portafoglio da solo: il calcolo riceve solo lo scenario
  inviato dal **Riepilogo**, e il pianificatore legge i tuoi dati LibreFolio solo
  quando copi qualcosa o apri il passo **FX** (per i suoi tassi **Auto**), poi
  di nuovo appena prima di un calcolo per i valori copiati che non hai
  modificato;
- il suo risultato è un piano da valutare, non un consiglio e non
  un'istruzione.

## 🔒 I tuoi dati finanziari

Il calcolo viene eseguito sullo scenario inviato con la richiesta. Non gli viene
passato un portafoglio live, una connessione al database o la tua sessione
autenticata, e non produce nulla che venga memorizzato.

La tua bozza vive solo nella pagina aperta: non viene salvata né sul server né
nel browser. Lasciare il pianificatore, o ricaricare o chiudere la scheda, con
una bozza in corso ti chiede prima di confermare. Uscendo dall'account o
cambiando account la bozza viene eliminata senza chiedere.

Come sempre, evita di incollare valori reali di portafoglio, esportazioni del
broker o identificatori di conto in esempi o messaggi di supporto.

## 📊 Leggere il risultato {: #reading-the-result }

Gli esiti di un calcolo e come è disposto un piano: [Leggere il risultato](result.md).

## 🔗 Correlati

- [Panoramica degli strumenti](../index.md)
- [Preferenze utente](../../settings/preferences.md), incluse la modalità privacy
