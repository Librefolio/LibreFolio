# 📤 Rettifiche in uscita {: #outgoing-adjustments }

Una RETTIFICA che rimuove $|q|$ unità dell'asset $a$ dal broker $b$ alla data $d$ **non ha valore**, qualunque costo di carico porti la riga: riduce solo la quantità. Le unità possono essere regalate, inviate a un conto che LibreFolio non monitora o rimosse da una correzione.

La posizione rinuncia al costo storico di quelle unità, al suo [PMC](../../weighted-average-cost.md) prima della rettifica, ogni acquisto al tasso della propria data, e non rientra nulla:

$$
C = s_b \cdot |q| \cdot w_{\text{pre}}(a,b)
$$

$$
\Delta\mathrm{CapitalBaseline}(d) = 0, \qquad \mathrm{Realized} = -C
$$

$s_b$ è la [quota di proprietà](../../../../../user/brokers/sharing.md) del broker.

- **Capitale.** Nulla esce dalla base di capitale, né dal capitale della linea del broker $b$. Nessuna liquidità si muove, quindi i [pool di liquidità](../cash-pools.md#three-pool-cash-model) non cambiano.
- **Realizzato.** $-C$ conta nel P&L realizzato del periodo e nel contributo della posizione ([P&L periodo](../period-pnl/index.md)), ed è escluso, come per una vendita, quando il costo della posizione è incompleto. Il PMC delle unità che restano non cambia.
- **Rendimenti.** TWRR e MWRR prendono i loro flussi dalle variazioni della base di capitale, quindi la rettifica non è un flusso: il valore delle unità esce dal NAV e il rendimento del giorno la interpreta come una perdita.

Una RETTIFICA collegata a uno split è l'eccezione ([Cosa conta](index.md#what-counts)): ridimensiona solo la quantità. Le unità che escono in cambio di denaro sono una VENDITA.

!!! example "Due azioni regalate"

    Valuta di riferimento EUR, quota 100%. Un deposito di €500 acquista 10 azioni a €50; il prezzo sale a €80. Una RETTIFICA di −2 azioni ne regala due, con il prezzo invariato quel giorno: $C = 2 \times 50 = 100$.

    | Momento | NAV | CapitalBaseline | P&L totale | Realizzato |
    |--------|-----|-----------------|----------|----------|
    | Prima della rettifica | 800 | 500 | +300 | 0 |
    | Dopo la rettifica | 640 | 500 | +140 | −100 |

    Le 8 azioni rimaste mantengono un PMC di €50, quindi la loro plusvalenza latente è $8 \times (80 - 50) = 240$, e $-100 + 240 = +140$. Il flusso del giorno è 0, quindi il TWRR risulta $640 / 800 - 1 = -20\%$ quel giorno.

