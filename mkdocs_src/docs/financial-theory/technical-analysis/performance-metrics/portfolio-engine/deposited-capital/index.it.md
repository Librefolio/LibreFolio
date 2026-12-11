# 💸 Capitale versato e P&L totale {: #deposited-capital-total-pnl-and-cash-pools }

## 💡 Panoramica del concetto

**Base di capitale** = capitale economico cumulativo conferito dall'inizio:

$$
\mathrm{CapitalBaseline}(t)=
\sum_{\tau \leq t}\mathrm{ExternalCashFlow}(\tau)
+ \sum_{\tau \leq t}\mathrm{InKindCapital}(\tau)
$$

**P&L totale** = tutto il valore generato al di sopra dei contributi esterni:

$$
\boxed{\mathrm{TotalPnL}(t) = \mathrm{NAV}(t) - \mathrm{CapitalBaseline}(t)}
$$

<div class="screenshot-container chart-crop-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="main" alt="Grafico di crescita — Modalità assoluta: le aree Costo di acquisto, Rendimenti e Capitale, la linea del Valore netto patrimoniale e la linea tratteggiata del Capitale versato">
</div>

Nel grafico di crescita la linea tratteggiata è la base di capitale: la distanza tra essa e la linea del Valore netto patrimoniale è il P&L totale di quel giorno.

`InKindCapital` copre i titoli che entrano o escono dal perimetro senza liquidità:

- righe di RETTIFICA in entrata che portano un costo di carico (`cost_basis_override`, non collegate a uno split), **al costo**: il costo che aggiungono alla posizione; una riga in uscita non conta mai: non ha valore ([Rettifiche in uscita](outgoing-adjustments.md#outgoing-adjustments));
- gambe di TRASFERIMENTO la cui altra gamba non è nel perimetro — si trova presso un broker fuori dalla vista, è mancante o non è mai stata collegata — **al valore di mercato** alla propria data: $+$ per i titoli ricevuti, $-$ per i titoli inviati (dettagli sotto).

Queste righe spostano valore senza liquidità: sono capitale, non utile o perdita. Una RETTIFICA in uscita non è capitale: realizza come perdita il PMC a cui la sua posizione rinuncia.

??? info "Una gamba di TRASFERIMENTO il cui titolo non ha prezzo di mercato"

    - **Costo come stima.** Una gamba ricevuta con un costo di carico, per un titolo senza quotazione e senza altre operazioni alla sua data o prima, attribuisce al titolo il suo prezzo: il proprio costo, come [stima](../price-resolution.md#transfer-cost-estimate). Alla sua data il suo valore di mercato è quel costo, così la gamba è neutra.
    - **Nessun prezzo.** Un titolo senza quotazione, senza ACQUISTO o VENDITA e senza una tale stima alla data o prima viene conteggiato **al costo**: il costo che una gamba ricevuta aggiunge, o il prezzo medio di carico (PMC) che una gamba inviata rimuove. Un costo sconosciuto conta come zero, come nel costo proprio della posizione.
    - **Costo completo o parziale.** Finché il costo della posizione è completo, il NAV valuta la posizione a quello stesso costo e la gamba è neutra. Con parte del costo sconosciuta, la posizione non ha valore nel NAV, ma la gamba sposta comunque il suo costo noto, così non resta nulla nel capitale una volta esaurite le unità.
    - **Nessun tasso di cambio.** Non conta nulla se il titolo ha un prezzo ma quel giorno non può essere valorizzato perché manca il tasso di cambio.

---

## 🎯 Cosa conta {: #what-counts }

| Transazione | Effetto sulla base di capitale |
|------------|-----------------|
| DEPOSITO / PRELIEVO (non collegati) | ✅ Sì |
| GIROCONTO / CONVERSIONE FX la cui altra gamba è fuori dalla vista, mancante o mai collegata (orfana) | ✅ Sì, per il suo importo, come un deposito o un prelievo |
| GIROCONTO / CONVERSIONE FX / TRASFERIMENTO con entrambe le gambe nella vista (coppia interna) | ❌ No. Per broker, una coppia tra due broker sposta capitale dal mittente al destinatario il giorno di arrivo, con somma zero ([Trasferimenti interni](broker-lines.md#internal-transfers-broker-lines)) |
| TRASFERIMENTO di titoli la cui altra gamba è fuori dalla vista, mancante o mai collegata (orfana) | ✅ Sì, capitale in natura al valore di mercato alla sua data, oppure al costo per un titolo senza alcun prezzo |
| RETTIFICA in entrata con `cost_basis_override`, non collegata a uno split | ✅ Sì, capitale in natura al costo |
| RETTIFICA in uscita | ❌ No: non ha valore e realizza come perdita il costo delle sue unità ([Rettifiche in uscita](outgoing-adjustments.md#outgoing-adjustments)) |
| RETTIFICA collegata a SPLIT | ❌ No, solo ridimensionamento della quantità |
| ACQUISTO, VENDITA, DIVIDENDO, INTERESSE, COMMISSIONE, IMPOSTA | ❌ No |
| Variazione del tasso di cambio sulla liquidità detenuta in un'altra valuta (nessuna transazione) | ❌ No: è un risultato, parte del P&L totale; i flussi di capitale (depositi, prelievi, gambe di liquidità orfane) sono entrati nella base di capitale al tasso delle proprie date |

---

## 🔗 Correlati

- 📤 [Rettifiche in uscita](outgoing-adjustments.md) — unità che escono senza valore
- 🔀 [Trasferimenti nelle linee dei broker](broker-lines.md) — un capitale e un P&L per broker
- 🔍 [Viste filtrate](filtered-views.md) — una gamba di trasferimento la cui altra gamba è fuori dai broker selezionati
- 📊 [Modello di liquidità a tre pool](../cash-pools.md) — quanta liquidità è capitale, quanta è rendimento
- 💼 [NAV](../nav.md) — l'altro termine nel P&L totale
- 📊 [P&L periodo](../period-pnl/index.md) — versione su finestra
- ⚙️ [Motore del portafoglio](../index.md) — modello matematico completo
- 📈 [Panoramica delle metriche di performance](../../index.md) — tutte le metriche di performance a colpo d'occhio
