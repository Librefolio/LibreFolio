# 📉 Rendimento delle posizioni {: #return-of-the-positions }

Quali delle tue posizioni hanno fatto meglio del portafoglio e quali peggio? Nella dashboard, la vista **Tabella** di
**Portafoglio** e di **Periodo** aggiunge una casella di spunta a ogni riga e, sotto la tabella, mostra un grafico
**Rendimento delle posizioni**. La vista **Mappa** non ha alcun grafico.

Accanto al grafico si trovano l'allocazione per asset, il grafico a torta di oggi e la sua storia; il badge
**Analizza** apre la scheda [Allocazione](../allocation.md) sulla dimensione **Asset**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-return-chart" alt="Il grafico Rendimento delle posizioni con due posizioni spuntate rispetto alla linea del portafoglio"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ☑️ Confrontare le posizioni

1. Se non è spuntato nulla, il grafico mostra solo la linea del portafoglio.
2. **Spunta una riga**, in una delle due tabelle, per aggiungere una linea per quella posizione; spuntane altre per
   confrontarle. Si possono disegnare fino a 50 posizioni contemporaneamente.
3. Scegli la vista con i pulsanti sul grafico, in alto a destra: **Abs**, **%** o **Mobile**. Passa il mouse su un
   pulsante per leggerne il nome. LibreFolio ricorda la vista.

| Vista | Cosa mostra una linea |
|---|---|
| **Abs** | Il profitto o la perdita della posizione in valore monetario, dall'inizio del periodo |
| **%** | Il suo rendimento in *base 100*: ogni linea parte da 100 il primo giorno, quindi 112 significa +12 % sulla stessa base di [Periodo](period.md#how-to-read-it) |
| **Mobile** | La variazione del prezzo dell'asset su una finestra mobile (sotto) |

## 👁️ Leggere le linee

- **La legenda** sotto il titolo ha un pulsante per ogni linea, con il nome dell'asset: cliccalo per attivare o
  disattivare la linea.
- **Un contrassegno** indica una posizione chiusa; la sua linea termina il giorno in cui la posizione si è chiusa
  (passa il mouse sul pulsante per la data).
- **Un simbolo di avviso** segnala un prezzo o un tasso di cambio mancante; la linea omette quei giorni.
- **I colori** sono quelli dell'asset, come nella torta di allocazione accanto al grafico. Due broker che detengono
  lo stesso asset condividono il colore: la prima linea è continua, l'altra tratteggiata. In
  [Globale](index.md#global-or-broker) l'asset ha una sola linea.
- **Il riquadro che segue il cursore** elenca tutte le linee disegnate in quel giorno.
- **Punta una riga** della tabella, in una vista o nell'altra, con il mouse o con il tasto Tab: la sua fetta si accende
  nella torta e, se la sua linea è disegnata, la linea risalta mentre le altre sbiadiscono.

??? info "📐 Perché la linea del portafoglio può differire dalle posizioni"

    La linea del portafoglio è il rendimento misurato dalla dashboard, il
    [rendimento ponderato nel tempo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md),
    non il profitto delle tue posizioni sul capitale impiegato. Quindi i due rendimenti possono differire, anche con
    tutte le posizioni spuntate; una frase sotto il grafico lo dice.

    Nei giorni in cui i tuoi debiti superano ciò che possiedi non esiste un rendimento ponderato nel tempo, quindi la
    linea ha un vuoto in **%**
    ([Quando il TWRR non viene mostrato](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).

---

## 🔄 Mobile — confrontare gli asset tra loro

**Mobile** mostra, per ogni posizione spuntata, la variazione percentuale del **prezzo** dell'asset su una finestra
che scorre lungo il periodo. Così gli asset acquistati in giorni diversi si confrontano alla pari.

- La finestra è la più ampia tra 1 settimana, 1 mese, 3 mesi e 1 anno che rientra nel periodo; 1 settimana se il
  periodo è più breve.
- La riga **Finestra** sopra il grafico offre quelle quattro opzioni e **Personalizzato**: una durata a tua scelta in
  settimane, mesi o anni. La tua scelta resta valida anche quando cambi il periodo e torna alla modalità automatica
  quando lasci la pagina.
- È **per asset**: due broker che detengono lo stesso asset condividono una sola linea. Non c'è una linea del
  portafoglio, dato che il portafoglio non ha un prezzo.

!!! example "Una finestra di 1 mese"

    La finestra di 1 mese è di 30 giorni. Il 31 marzo, una linea a +4 % significa che il prezzo dell'asset era
    superiore del 4 % rispetto al 1° marzo.

---

## 🔗 Correlati

- 📋 **[Posizioni](holdings.md)** — la tabella sopra il grafico
- 📈 **[Periodo](period.md)** — quanto ha guadagnato ogni posizione nel periodo
