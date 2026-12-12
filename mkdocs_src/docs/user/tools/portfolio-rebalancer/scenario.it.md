# 🎬 1. Scenario, liquidità, broker e posizioni

I primi quattro passaggi del [ribilanciatore di portafoglio](index.md): cosa pianifichi, con quale liquidità, su quali broker, partendo da quali posizioni.

## 🎬 Scenario

Ribilanci un portafoglio che già possiedi: il calcolo parte dalle posizioni e dalla liquidità che inserisci nel piano, le conta e sposta l'intero insieme il più vicino possibile ai pesi obiettivo.

La **Valuta di valutazione** e la data di riferimento funzionano come nel PAC: gli importi vengono confrontati e riepilogati nella valuta di valutazione, il denaro resta nella propria valuta e la data è sempre oggi.

## 💰 Liquidità

Le tre fonti sono le stesse del PAC: **Dai tuoi broker** (liquidità già presente sui tuoi broker, con l'indicazione di quanto utilizzarne), **Nuovo versamento** e **Conto esterno**. Conta solo ciò che scegli qui: la liquidità che un broker detiene oltre l'importo da utilizzare resta fuori dal piano.

La differenza è dove può andare il denaro. Non ci sono percorsi di finanziamento da impostare: ogni liquidità e ogni versamento possono raggiungere ogni broker del piano e il calcolo decide quanto si sposta e dove.

- Un **versamento** può essere depositato, nella propria valuta, su qualsiasi broker presso cui il piano può acquistare.
- La liquidità già presente su un broker, o su un conto esterno, può essere **trasferita** a un altro broker del piano, nella valuta che già possiede.

I giroconti tra broker sono trattati come **gratuiti e immediati**: il piano non applica commissioni né ritardi. Tra piani ugualmente validi, preferisce quello con meno operazioni, così non sposta denaro senza motivo. Due regole mantengono il piano eseguibile passo dopo passo: il denaro viaggia tra broker solo nella valuta che già possiede, e una liquidità che riceve una conversione di valuta non invia nulla a un altro broker. Un broker inattivo conserva ciò che detiene ma non sposta nulla.

## 🏦 Broker

Aggiungere e configurare un broker funziona come nel PAC: **Scegli broker esistente** o **Broker manuale**, la modalità d'ordine, l'**Incremento**, la **Commissione di acquisto**, la **Conversione di valuta** e **Salva nel broker**. Vedi [Broker](../pac-allocator/scenario.md#brokers) nell'allocatore PAC per le formule dell'incremento e della commissione.

Qui non c'è l'impostazione **Cassa utilizzabile**, perché ogni liquidità può raggiungere ogni broker. Sotto i broker del piano possono comparire altri due tipi di scheda:

- **solo cassa**: un conto la cui liquidità conta nel portafoglio ma su cui non viene effettuato alcun ordine, come un conto esterno. Il piano può spostare la sua liquidità verso i broker presso cui acquista. Lo modifichi nel passaggio **Cassa**.
- **solo posizioni**: un broker presso cui detieni alcune delle posizioni dello scenario ma che non è tra i broker del piano. Le sue posizioni contano nel portafoglio, ma il piano non acquista nulla lì e non utilizza la sua liquidità. **Aggiungi al piano** legge quel broker da LibreFolio e lo aggiunge come qualsiasi broker copiato, così anche il piano può operare lì.

## 💼 Asset e posizioni {: #assets-and-positions }

Aggiungi gli asset come nel PAC: cerca gli asset registrati in LibreFolio, aggiungi **I tuoi asset** o aggiungi un **Asset manuale**. I prezzi (**Auto** o **Manuale**) e le composizioni funzionano allo stesso modo.

Ciò che cambia è che un asset di LibreFolio arriva con **le tue posizioni**:

- **I tuoi asset** copia, per ogni asset che selezioni, ciò che ne detieni broker per broker. Un asset già presente nello scenario resta selezionabile: aggiungerlo di nuovo aggiorna le sue posizioni con i dati più recenti e mantiene qualsiasi quantità tu abbia modificato.
- Un asset trovato con la ricerca porta con sé anche le tue posizioni, quando lo detieni.

Sotto ogni asset, una tabella **Posizioni** le elenca:

- **Broker**: dove detieni la posizione. Su un conto condiviso, un badge accanto al nome mostra la tua quota.
- **Quantità**: le unità da cui parte il piano, cioè la tua parte di ciò che detiene il broker. Puoi modificarla per simulare un portafoglio diverso: la posizione viene quindi contrassegnata come modificata e LibreFolio non viene modificato. Una quantità deve essere un numero da $0$ in su.
- **In custodia**: le unità che il broker detiene sul conto, insieme alla tua quota del conto quando è condiviso.

Le posizioni provengono solo da LibreFolio: non puoi aggiungerne una manualmente. Un asset manuale, o un asset che non detieni, parte da zero. Ogni posizione è valorizzata al prezzo del suo asset, quindi una posizione il cui asset non ha un prezzo fa sì che il calcolo lo richieda.

---

<nav class="lf-step-nav" markdown>
[← Ribilanciatore di portafoglio](index.md){ .lf-step-nav__prev }
[2. Route e obiettivi →](routing-targets.md){ .lf-step-nav__next }
</nav>
