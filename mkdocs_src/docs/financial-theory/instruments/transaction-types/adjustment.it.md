# ![](../../../static/icons/transactions/adjustment.png){: width="32" style="vertical-align: middle;" } Rettifica

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-adjustment" alt="Modulo transazione — Rettifica">
</div>

Le **rettifiche** sono correzioni autonome della quantità di un asset. Nello schema delle transazioni fornito non comportano movimenti di cassa: cambia la quantità, non la cassa. A differenza dei tipi accoppiati (Trasferimento asset, Giroconto, Conversione FX), ogni rettifica è una riga singola e indipendente.

---

## 🔑 Proprietà principali

| Proprietà | Valore |
|----------|-------|
| **Codice** | `ADJUSTMENT` |
| **Effetto sulla cassa** | Nessuno — `ADJUSTMENT` non comporta movimenti di cassa |
| **Effetto sull'asset** | Obbligatorio (± qualsiasi quantità) |
| **Evento fiscale** | No |

---

## 📊 Casi d'uso

Le rettifiche si usano quando nessun altro tipo di transazione è adatto:

- **Correzione di errori di importazione** — ad es. un'importazione dal broker ha mancato un'operazione societaria
- **Split azionari / split inversi** — rettificare la quantità senza movimenti di cassa
- **Donazioni** — ricevere o cedere azioni
- **Posizioni ereditate o per successione** — i titoli arrivano in natura, senza movimenti di cassa dal broker
- **Impostazione del saldo iniziale** — inizializzare un portafoglio a partire da un'istantanea
- **Operazioni societarie** non coperte da altri tipi (scorpori, fusioni, ecc.)

Esempi importati: le istantanee `patrimonio` di Intesa Sanpaolo usano rettifiche `ADJUSTMENT` con quantità positiva per inizializzare le posizioni esistenti con un `cost_basis_override` per unità; anche le righe di successione Crédit Agricole (`GIRO ALTRO DOSSIER`, `VERS.TITOLI`) sono modellate come rettifiche `ADJUSTMENT` positive senza cassa, non come `TRANSFER` accoppiati, perché il dossier di origine è esterno a LibreFolio.

!!! note "Promuovi a trasferimento"

    Due righe `ADJUSTMENT` con **quantità opposte**, **stesso asset** e **broker diversi** possono essere **promosse** a una coppia di trasferimenti asset: utile quando hai registrato due rettifiche e in seguito vuoi collegarle come trasferimento.

    Nessuna delle due righe può essere collegata a un evento dell'asset, ad esempio uno split: un trasferimento non può portare quel collegamento, quindi LibreFolio non suggerisce né accetta una simile promozione.

---

## 📐 Impatto sul costo di carico

Le rettifiche con quantità positiva **aumentano** il numero di lotti (FIFO). Il costo di carico dei lotti creati da una rettifica dipende dalla presenza di un **Override del costo di carico**:

- **Con override**: il valore è il **costo di acquisizione per unità** (PMC — prezzo medio di carico), nella valuta del costo di carico stesso. Un override pari a **zero** registra un'acquisizione gratuita, come un airdrop.
    - Anche il lotto FIFO aperto dalla rettifica assume quella valuta, non quella della riga, spesso vuota poiché una rettifica non muove cassa.
- **Senza override**: il lotto FIFO si apre a costo zero, ma il prezzo medio di carico (PMC) considera il costo **sconosciuto**, non gratuito ([Override del costo di carico](../../technical-analysis/performance-metrics/weighted-average-cost.md#cost-basis-override)):
    - le unità entrano nella posizione senza un costo e il suo PMC resta incompleto finché la posizione non viene chiusa;
    - la Dashboard mostra il suo costo medio e il P&L latente come non disponibili, e un avviso di qualità dei dati indica l'asset.

Una rettifica positiva non può essere salvata senza un costo di carico: inseriscine uno oppure scegli **Auto**, che memorizza il costo medio della posizione a cui le unità si uniscono. Se quella posizione non contiene unità alla data, o contiene solo unità prive di un costo noto, Auto rifiuta la riga: inserisci il costo manualmente.

Una rettifica collegata a uno **split** è l'unica salvata senza costo di carico: lo split conserva il costo già posseduto e lo ripartisce sulla nuova quantità.

!!! info "Valore per unità"

    L'Override del costo di carico è il costo medio **per singola unità** dell'asset.
    Per ottenere il costo totale del blocco trasferito, moltiplica per la quantità:

    $$\text{Costo totale} = \text{PMC} \times \text{quantità}$$

### 📤 Rettifiche in uscita {: #outgoing-adjustments }

Le rettifiche con quantità negativa **riducono** la posizione: unità donate, inviate a un conto di cui LibreFolio non tiene traccia, o rimosse da una correzione. Una rettifica di questo tipo **non ha valore** — riduce solo la quantità — quindi non accetta alcun **Override del costo di carico**:

- **Capitale e rendimenti**: nessun capitale esce, quindi la rettifica non è un flusso per la [base del capitale](../../technical-analysis/performance-metrics/portfolio-engine/deposited-capital/outgoing-adjustments.md#outgoing-adjustments), il TWRR o il MWRR: il valore delle unità esce dal NAV e i rendimenti lo leggono come una perdita.
- **Costo medio**: la posizione rinuncia al costo medio di quelle unità, quindi il prezzo medio di carico (PMC) di ciò che resta non cambia.
- **Realizzato**: le unità escono a **zero**, quindi la rettifica realizza un valore negativo pari al loro costo, $-q \times \text{AverageCost}$ nella Dashboard.
- **Lotti**: la rettifica consuma i lotti aperti del broker nell'ordine del [metodo di abbinamento](../../technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md#fifo-or-lifo), come in una vendita, e li chiude a zero: $q$ unità prelevate da un lotto realizzano $-q \times \text{LotUnitCost}$, senza alcun ricavo.

Per registrare unità uscite in cambio di denaro, usa una **Vendita**. L'API rifiuta un costo di carico su una rettifica in uscita (`costBasisNotAllowed`). Fa eccezione una rettifica collegata a uno **split**: lo split si limita a ripartire il costo già posseduto sulla nuova quantità e non realizza nulla.

!!! example "Due azioni donate"

    Ogni importo è nella valuta del report. Acquista 10 azioni a 50 (investito 500); il prezzo sale a 80, quindi la posizione vale 800 e il suo P&L totale è $800 - 500 = +300$. Una rettifica di −2 azioni ne dona due:

    - restano 8 azioni, del valore di $8 \times 80 = 640$; il capitale investito resta 500 e il costo medio 50;
    - P&L realizzato: $0 - 2 \times 50 = -100$; P&L latente: $8 \times (80 - 50) = +240$;
    - P&L totale: $640 - 500 = +140$, cioè $-100 + 240$;
    - il TWRR del giorno: $640 / 800 - 1 = -20\%$, poiché nessun flusso compensa il valore uscito.

??? info "Dati di una versione precedente"

    - Una rettifica positiva salvata da una versione precedente può non avere un costo di carico: il suo costo conta come sconosciuto, come per ogni rettifica senza override.
    - Una rettifica in uscita salvata da una versione precedente può ancora contenere un costo di carico. Resta nel database e viene ignorato: la rettifica non ha valore.

### 🏦 Costo di carico automatico su trasferimenti e inizializzazioni

Quando si trasferiscono asset tra broker, LibreFolio **calcola automaticamente** l'Override del costo di carico sul lato ricevente usando il **prezzo medio di carico (PMC)** della posizione del broker di origine. Le inizializzazioni da importazione del broker possono invece impostarlo direttamente dal report di origine.

Il valore è sempre **per unità**, non il valore totale della posizione; per un'istantanea con valore fiscale totale \(C\) e quantità \(q\), i plugin memorizzano:

$$\text{Override del costo di carico} = \frac{C}{q}$$

Questo registra capitale in natura, non P&L: la rettifica crea/modifica lotti ma non genera un contributo di cassa né una plusvalenza realizzata.

!!! tip "Per saperne di più"

    Per la formula completa, esempi e casi limite, consulta la pagina dedicata:
    **[📊 Prezzo medio di carico (PMC)](../../technical-analysis/performance-metrics/weighted-average-cost.md)**

??? note "✏️ Quando eseguire l'override manualmente"

    La formula automatica funziona per il caso standard (stesso regime fiscale, nessun evento fiscale
    al trasferimento). Nei seguenti scenari l'utente deve impostare il valore manualmente:

    | Scenario | Cosa impostare |
    |----------|------------|
    | **Trasferimento normale** | Lascia il costo su **Auto** — calcolato dai tuoi acquisti |
    | **Exit Tax** | Valore di mercato alla data del trasferimento (specifico della giurisdizione) |
    | **Successione** | Valore di mercato equo alla data del decesso (o base rivalutata) |
    | **Donazione** | Costo di carico originale del donatore (carryover basis) |
    | **Operazione societaria** | Base rettificata secondo i termini dell'operazione societaria |

    !!! warning "Responsabilità dell'utente"

        Quando esegue manualmente l'override del costo di carico, l'utente è responsabile della
        correttezza del valore. LibreFolio non convalida gli importi di override
        rispetto alle norme fiscali — consulta un consulente fiscale per indicazioni specifiche della giurisdizione.

---

## 🔗 Correlati

- 📊 **[Prezzo medio di carico (PMC)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** — Come viene calcolato automaticamente il costo di carico
- 🔄 **[Trasferimento asset](transfer.md)** — Due rettifiche collegate possono essere promosse a un trasferimento asset
- 🛒 **[Acquisto e vendita](buy-sell.md)** — Transazioni standard su asset con movimenti di cassa
- 💰 **[Commissioni e imposte](fee.md)** — Correzioni solo di cassa (usa Commissioni/Imposte invece di una Rettifica)
