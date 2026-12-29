---
title: Ribilanciatore di portafoglio
description: Avvicina un portafoglio che possiedi già ai suoi obiettivi con la liquidità che aggiungi, contando commissioni e costi, senza inviare ordini.
---

# ⚖️ Ribilanciatore di portafoglio

Il **Ribilanciatore di portafoglio** risponde a una domanda:

> Considerando ciò che possiedo già e la liquidità che apporto, quali acquisti
> portano l'intero portafoglio il più vicino possibile ai suoi obiettivi, e
> quanto costano?

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="rebalancer-result" alt="Un piano calcolato dal Ribilanciatore: l'intestazione con il riquadro Quanto è buono (Ottimo dimostrato) e il riquadro Punteggio, i badge di esito, Modifica configurazione e Calcola nuovo piano; le Cifre chiave Vale oggi, Varrà dopo, Costi e commissioni, Distanza massima dall'obiettivo, Rimasto in cassa e Ordini, accanto al riquadro Calcolo; e la tabella Allocazione per voce, con la quota oggi, la quota obiettivo e la quota finale di ogni Asset">
</div>

Apri **Strumenti** dalla barra laterale e fai clic sulla scheda del Ribilanciatore di portafoglio: si apre un pianificatore guidato. Descrivi uno scenario passo per passo, premi **Calcola piano** e ottieni un piano da valutare. È una simulazione: non viene acquistato nulla e nessun ordine viene inviato a un broker.

Il ribilanciatore è lo stesso pianificatore dell'[allocatore PAC](../pac-allocator/index.md), con una differenza che cambia tutto il resto: parte dalle **posizioni che possiedi**. Il PAC suddivide il nuovo denaro come se il portafoglio fosse vuoto; il ribilanciatore conta insieme le tue posizioni, la tua liquidità e i tuoi contributi, e sposta l'insieme il più vicino possibile agli obiettivi. Lo fa comprando e, se scegli **Investi e vendi**, anche vendendo (vedi [Strategia](strategy.md#strategy){: #strategy }).

## 🗺️ Usare il pianificatore

Il pianificatore ha gli stessi passaggi dell'allocatore PAC, nello stesso ordine. Il passaggio **FX** compare solo quando lo scenario richiede tassi di cambio, e un passaggio in più, **Fisco**, solo quando il piano può vendere. Le pagine seguenti descrivono ciò che qui è diverso; dove un passaggio funziona esattamente come nel PAC, rimandano all'[allocatore PAC](../pac-allocator/index.md) invece di ripeterlo.

- 🎬 **[1. Scenario, liquidità, broker e posizioni](scenario.md)** — inclusi [asset e posizioni](scenario.md#assets-and-positions){: #assets-and-positions }
- 🔀 **[2. Route e obiettivi](routing-targets.md)** — dove viene acquistato ogni asset, e i suoi [obiettivi](routing-targets.md#targets){: #targets }
- 🧠 **[3. Strategia e calcolo](strategy.md)** — FX, [Strategia](strategy.md#strategy), Riepilogo, e cosa fa il motore
- 📊 **[4. Leggere il risultato](result.md){: #reading-the-result }** — il piano, voce per voce e broker per broker

## ⚠️ Limiti da conoscere {: #limits }

- **Serve un portafoglio da cui partire.** Senza posizioni, o con posizioni che valgono zero, il calcolo non parte: segnala che le posizioni mancano o che il portafoglio attuale non ha valore. Per pianificare un nuovo investimento da un portafoglio vuoto, usa l'[allocatore PAC](../pac-allocator/index.md).
- **Con Investi soltanto non vende mai.** Una posizione al di sopra del proprio obiettivo resta tale, anche con un obiettivo di $0\%$: il piano acquista soltanto, per avvicinare le altre righe, quindi un obiettivo basso non è un ordine di vendita. Per permettere al piano di vendere, scegli **Investi e vendi**.
- **La liquidità sotto la soglia resta dov'è.** Se investire una certa somma costa più di quanto essa avvicini il portafoglio agli obiettivi, come mostra la tabella **Costo massimo accettabile**, il piano non la sposta. Per fare in modo che il piano investa su scostamenti più piccoli, scegli una fedeltà più alta, fino a **Target prima di tutto**.
- **La fedeltà è un costo massimo accettabile, non un tetto di spesa.** Indica quanto il piano può spendere in termini di costi per rimettere al posto giusto una determinata somma mal posizionata; oltre quella soglia, lascia il denaro dov'è. **Personalizzato** ti consente di scrivere tu stesso quel valore.
- **Target prima di tutto non ha un massimo.** Paga qualsiasi costo pur di avvicinarsi, ed è per questo che non ha una colonna nella tabella.
- **Nessun acquisto obbligatorio.** **Acquisto minimo** su una route si applica solo se il piano effettua acquisti su quella route. Per forzare un acquisto, imposta un minimo sull'asset nella colonna **Limiti**, superiore al valore attuale dell'asset.
- **I trasferimenti tra broker sono considerati gratuiti e immediati.** Se i tuoi broker applicano un costo per un trasferimento, o questo richiede giorni, il piano non lo sa.
- **Le posizioni non possono essere inserite manualmente.** Provengono solo da LibreFolio; puoi modificare una quantità copiata, non aggiungere una posizione a mano.

## 🚫 Cosa questo strumento non fa mai

- non invia ordini, non esegue operazioni e non contatta un broker;
- non registra transazioni, non scrive nei tuoi asset o nelle tue posizioni, e modifica un broker solo tramite **Salva nel broker**, dopo che hai confermato l'elenco delle modifiche;
- non legge il tuo portafoglio da solo: il calcolo riceve solo lo scenario inviato dal **Riepilogo**, e il pianificatore legge i tuoi dati LibreFolio solo quando copi qualcosa, apri il passaggio **FX** (per i suoi tassi **Auto**), aggiungi al piano un broker **solo posizioni**, o salvi su un broker, e poi di nuovo poco prima di un calcolo, per i valori copiati e le posizioni che non hai modificato;
- il suo risultato è un piano da valutare, non un consiglio né un'istruzione.

## 🔒 I tuoi dati finanziari

Come nel PAC, il calcolo viene eseguito sullo scenario inviato con la richiesta e non memorizza nulla. La tua bozza vive solo nella pagina aperta: uscire dal pianificatore, oppure ricaricare o chiudere la scheda con una bozza in corso, richiede una tua conferma prima di procedere; la disconnessione o il cambio di account la scartano senza chiedere.

## 🔗 Correlati

- [Panoramica degli Strumenti](../index.md)
- [allocatore PAC](../pac-allocator/index.md)
- [Preferenze utente](../../settings/preferences.md), inclusa la modalità privacy
