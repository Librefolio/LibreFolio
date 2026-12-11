# 📈 Periodo — quanto ha guadagnato ciascuna posizione {: #performance }

Quali posizioni hanno guadagnato o perso denaro nel periodo, e come? **Periodo** elenca ogni posizione del periodo, aperta o chiusa nel frattempo, partendo dalle variazioni maggiori. LibreFolio lo calcola la prima volta che lo apri, quindi può richiedere un momento.

**Metriche mostrate**

- **P&L periodo**, suddiviso come nella [scheda P&L periodo](../kpi-cards.md#card-1-period-pl) in **Variazione non realizzata**, **Vendite**, **Redditi** e **Costi** → [P&L periodo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Annualizzato** — il risultato del periodo come tasso annuo, sul tempo in cui la posizione è stata detenuta nel periodo; `—` per una posizione chiusa nel periodo dopo meno di 30 giorni di detenzione, troppo poco perché un tasso annuo significhi qualcosa → [Rendimento annualizzato netto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** per le posizioni aperte e, nascosti per impostazione predefinita, **Valore iniziale**, **Valore finale**, **Lotto aperto più vecchio** e **Stato**
- **Altri effetti del periodo** — ciò che non appartiene a nessuna posizione: **Redditi non allocati** e **Costi non allocati**, registrati senza un asset; **Effetto cambio sulla liquidità**, ciò che i tassi di cambio hanno fatto nel periodo sulla liquidità che detieni in un'altra valuta, con una riga solo per un broker la cui liquidità si è mossa; **Trasferimenti a valore di mercato**, quando guardi solo alcuni dei tuoi broker, il guadagno che i titoli trasferiti verso o da un broker fuori dalla tua selezione hanno maturato prima di attraversare il confine, una riga per broker ([Trasferimenti a valore di mercato](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value)); e il **residuo Altro / riconciliazione**, ciò che resta — una valuta scambiata a un costo, la variazione del tasso di cambio della liquidità in viaggio tra due tuoi broker, titoli in viaggio tra loro il primo o l'ultimo giorno del periodo, una vendita esclusa dalle **Vendite** perché manca un tasso o un valore di acquisto, oppure il valore di acquisto di un minuscolo residuo — 0,00001 unità o meno, che una vendita di quasi tutte le unità può lasciare e che non conta come posizione → [Effetto cambio sulla liquidità](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#fx-on-cash)

**Come leggerlo**

- **Le posizioni chiuse** sono in corsivo, oppure portano un badge **Chiuso** nel grafico; per elencare un solo tipo, mostra **Stato** e filtralo.
- **Nella Mappa**, i guadagni si impilano a destra dello zero e le perdite a sinistra, con il risultato netto che chiude la riga; ogni percentuale si confronta con il valore iniziale della posizione.
- **Il P&L periodo di una posizione** può differire dal suo guadagno complessivo: conta solo il periodo.
- **Valore iniziale** e **Valore finale** sono calcolati come il **Valore** in **Portafoglio** — stessi prezzi, un asset senza prezzo a quanto ti è costato, il tasso di cambio di ogni giorno — quindi le righe più gli **Altri effetti del periodo** danno come totale la [scheda P&L periodo](../kpi-cards.md#card-1-period-pl). Un **`—`** in **Variazione non realizzata** significa che non è stato possibile calcolare un valore, come per un tasso di cambio o un valore di acquisto mancante: non è uno zero.
- **I titoli spostati tra due tuoi broker** durante il periodo dividono il loro risultato: la riga del broker mittente conserva ciò che hanno fatto fino all'arrivo, quella del broker ricevente ciò che hanno fatto dopo; il totale non cambia.

??? tip "🙈 Nascondi importi — cosa mostra ancora il grafico"

    Con **Nascondi importi** attivo (il pulsante a forma di occhio nella barra superiore), gli importi e l'asse del grafico diventano `•••`, come in `+€•••`. Segni, valute, percentuali, lunghezze delle barre e colori restano, quindi vedi comunque chi ha guadagnato o perso e quanto rispetto agli altri. Vedi [Modalità privacy](../../settings/preferences.md#privacy-mode).
