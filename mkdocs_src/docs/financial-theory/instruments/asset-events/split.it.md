# ✂️ Split

Uno **split azionario** (o split inverso) è un'operazione societaria che modifica il numero di azioni in circolazione mantenendo costante la capitalizzazione di mercato totale.

---

## 📖 Definizione

In uno split azionario, una società suddivide le proprie azioni esistenti in più nuove azioni. Il **valore totale** della posizione di un investitore resta invariato: cambiano solo il numero di azioni e il prezzo per azione.

### Split diretto

La società aumenta il numero di azioni. Ogni azione esistente diventa più azioni a un prezzo proporzionalmente inferiore.

| Rapporto | Significato |
|-------|---------|
| **2:1** | Ogni azione diventa 2 azioni a metà del prezzo |
| **3:1** | Ogni azione diventa 3 azioni a un terzo del prezzo |
| **4:1** | Ogni azione diventa 4 azioni a un quarto del prezzo |
| **10:1** | Ogni azione diventa 10 azioni a un decimo del prezzo |

### Split inverso

La società riduce il numero di azioni. Più azioni esistenti si fondono in meno azioni a un prezzo proporzionalmente superiore.

| Rapporto | Significato |
|-------|---------|
| **1:2** | Ogni 2 azioni diventano 1 azione al doppio del prezzo |
| **1:10** | Ogni 10 azioni diventano 1 azione a 10 volte il prezzo |
| **1:20** | Ogni 20 azioni diventano 1 azione a 20 volte il prezzo |

---

## 📉 Impatto sul prezzo di mercato

Uno split provoca una **variazione di prezzo immediata e proporzionale** che è matematicamente neutra:

$$
P_{\text{dopo}} = \frac{P_{\text{prima}}}{\text{rapporto di split}}
$$

$$
Q_{\text{dopo}} = Q_{\text{prima}} \times \text{rapporto di split}
$$

Dove $P$ è il prezzo per azione e $Q$ è la quantità di azioni.

!!! example "Esempio: Split Apple 4:1 (agosto 2020)"

    - **Prima dello split**: 100 azioni × $500 = $50.000 di valore totale
    - **Dopo lo split**: 400 azioni × $125 = $50.000 di valore totale
    - **Variazione di prezzo**: −75% (ma valore della posizione invariato)

!!! example "Esempio: Split inverso 1:10"

    - **Prima**: 1.000 azioni × $0,50 = $500 di valore totale
    - **Dopo**: 100 azioni × $5,00 = $500 di valore totale
    - **Motivo**: La società vuole portare il prezzo delle azioni al di sopra dei requisiti minimi di quotazione della borsa

---

## 📊 Perché le società effettuano split

### Split diretti

- **Accessibilità**: Un prezzo per azione più basso rende il titolo più accessibile agli investitori retail
- **Liquidità**: Più azioni in circolazione possono aumentare i volumi di scambio
- **Psicologia**: Un prezzo nominale più basso può attrarre più acquirenti
- **Opzioni**: Un prezzo per azione più basso riduce il capitale necessario per i contratti di opzione (100 azioni per contratto)

### Split inversi

- **Conformità ai requisiti di quotazione**: Le borse richiedono prezzi minimi per azione (ad esempio, $1,00 su NASDAQ)
- **Percezione istituzionale**: Alcuni fondi hanno requisiti di prezzo minimo
- **Spesso un segnale di allarme**: Gli split inversi sono frequentemente associati ad aziende in difficoltà

---

## 📈 Rettifica dei prezzi storici

Quando si analizzano i prezzi storici attraverso gli split, i provider di dati in genere forniscono **prezzi rettificati**: tutti i prezzi storici vengono divisi per il rapporto di split cumulativo, in modo che il grafico mostri una linea uniforme.

Ad esempio, se Apple valeva $100 prima di uno split 4:1, il prezzo storico rettificato diventa $25 per allinearsi alla scala successiva allo split.

---

## 🧮 Come LibreFolio gestisce gli split

In LibreFolio, un evento `SPLIT` viene registrato con:

- **Data**: La data di efficacia dello split
- **Importo**: Il rapporto di split (ad esempio, `2` per uno split 2:1, `0.1` per uno split inverso 1:10)
- **Note**: Descrizione opzionale (ad esempio, "split diretto 4:1")

Gli eventi di split appaiono come **indicatori sul grafico** e aiutano a spiegare improvvise discontinuità di prezzo. Quando si utilizzano **prezzi rettificati** da provider come Yahoo Finance, lo split è già incorporato nei dati di prezzo.

### Effetto sul portafoglio

Uno split **ridistribuisce il costo esistente di una posizione su una nuova quantità**: il costo totale resta invariato, il numero di azioni cambia. Nel registro delle transazioni è rappresentato da transazioni `ADJUSTMENT` collegate all'evento `SPLIT`, e tali righe non aggiungono né rimuovono mai costo o capitale.

- **Un'unica interpretazione condivisa.** Tutti questi elementi — il motore del portafoglio, i replay del prezzo medio di carico (PMC), l'analisi dei lotti, il rendimento sul costo e il riepilogo del broker — riconoscono queste righe tramite un unico modulo condiviso, e concordano su ciò che fa uno split.
- **Rapporto valido.** Il rapporto deve essere un numero finito maggiore di zero; uno split con qualsiasi altro rapporto non può essere utilizzato.
- **Nessun valore di acquisto necessario.** Un `ADJUSTMENT` in entrata collegato e privo di costo è un ridimensionamento della posizione, non un'acquisizione, quindi non richiede alcun valore di acquisto.
- **Protetto dalle modifiche.** Finché esistono tali rettifiche in entrata senza costo, l'archivio degli eventi rifiuta di cambiare il tipo di quell'evento `SPLIT` o di eliminarlo: senza lo split sarebbero acquisizioni di costo sconosciuto.

---

## 🔗 Correlati

- 📅 **[Panoramica eventi sugli asset](index.md)** — Tutti i tipi di evento
- 💸 **[Tipi di transazione](../transaction-types/index.md)** — Come gli split influiscono sulle transazioni del portafoglio
- 📚 **[Tipi di asset](../asset-types/index.md)** — Tipi di asset che possono subire split
