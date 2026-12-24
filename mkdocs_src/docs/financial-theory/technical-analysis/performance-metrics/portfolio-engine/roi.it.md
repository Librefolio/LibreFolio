# 📉 ROI semplice (ritorno sull'investimento)

## 💡 Che cos'è?

Il ROI semplice misura il valore generato rispetto al capitale investito. Nell'attuale motore di portafoglio, il denominatore del capitale investito è la **baseline del capitale** proveniente da `cumulative_external_cash_flow`, non soltanto i depositi in denaro.

## 🧮 Formula

$$
\mathrm{ROI}(t)=
\frac{\mathrm{NAV}(t)-\mathrm{CapitalBaseline}(t)}
{\mathrm{CapitalBaseline}(t)}
$$

La stessa baseline è alla base del valore principale `total_gain_loss`:

$$
\mathrm{TotalGainLoss}(t)=\mathrm{NAV}(t)-\mathrm{CapitalBaseline}(t)
$$

`CapitalBaseline` include i flussi di cassa esterni ordinari e il capitale in natura valorizzato tramite ADJUSTMENT/TRANSFER. Ciò evita che portafogli ereditati o inizializzati mostrino un ROI assurdo perché un asset è stato inserito senza un versamento in denaro.

## 🪟 Il ROI di un periodo {: #dashboard-period-roi }

Il ROI nella scheda Rendimenti della Dashboard e la sua linea nel grafico `%` misurano il periodo selezionato, non l'intera cronologia. Il loro capitale è il valore con cui il periodo si apre, più i depositi e meno i prelievi effettuati successivamente:

$$
\mathrm{ROI}_{\mathrm{period}}(t)=
\frac{\mathrm{NAV}(t)-\mathrm{NetInvested}(t)}{\mathrm{NetInvested}(t)},
\qquad
\mathrm{NetInvested}(t)=\max\!\left(0,\ \mathrm{NAV}(t_0)+\sum_{t_0<s\le t}\mathrm{CF}_s\right)
$$

dove $t_0$ è l'ultimo giorno della cronologia pari o precedente all'inizio del periodo, e $\mathrm{CF}_s$ conta i flussi esterni — depositi positivi, prelievi negativi, capitale in natura incluso come per la baseline del capitale sopra. Il valore della scheda corrisponde all'ultimo punto della linea; dove $\mathrm{NetInvested}(t)$ è zero il ROI è $0$, mai un valore mancante.

Quando il periodo inizia **prima del primo giorno del portafoglio**, non c'è un valore con cui aprire il periodo e i flussi di quel primo giorno — il primo deposito — resterebbero fuori dalla somma. Il periodo contiene quindi l'intera cronologia, per cui il suo capitale è costituito da tutti i flussi, incluso il primo deposito: il ROI è lo stesso che si otterrebbe senza alcuna data di inizio, sia sulla scheda sia in ogni punto della linea.

### 🏁 Un portafoglio che hai svuotato {: #emptied }

Quando vendi tutto e prelevi la liquidità, l'investimento è chiuso. Quello che resta dei depositi dopo i prelievi non misura
più niente, quindi da quel giorno il guadagno o la perdita si divide per **tutto il denaro entrato**:

$$
\mathrm{ROI}(t)=
\frac{\mathrm{NAV}(t)+\mathrm{MoneyOut}(t)-\mathrm{MoneyIn}(t)}{\mathrm{MoneyIn}(t)}
$$

Il denaro entrato è il valore con cui il periodo si apre più i suoi depositi, quello uscito i suoi prelievi. Un deposito e un
prelievo nello stesso giorno contano per la loro differenza.

!!! example "Svuotato in perdita, poi un nuovo deposito"

    Depositi 5.000 €, vendi tutto e prelevi 4.487 €: hai perso 513 € e il ROI è −10,26 %. Più tardi depositi altri 1.000 €.
    La perdita è sempre di 513 €, ora su 6.000 €: il ROI è −8,55 %.

- La regola vale anche per un broker, e per il ROI dall'inizio, il cui periodo è l'intera cronologia.
- Un periodo che inizia dopo che hai svuotato il portafoglio non contiene quel giorno: il suo ROI segue la formula sopra.
- Vale anche quando hai perso tutto. Depositi 5.000 €, prelevi 900 € e perdi il resto: il ROI è −82 %, perché 900 € sono
  tornati. Senza prelievi è −100 %.

## 🎯 Quando usarlo

- Per leggere il guadagno o la perdita complessivi del portafoglio rispetto al capitale economico conferito.
- Per confrontare il NAV attuale con la baseline attuale del capitale.
- Per verificare rapidamente la performance rettificata per i flussi di cassa prima di passare a TWRR/MWRR.

## 📈 Rendimento netto annualizzato della posizione

Le posizioni aperte mostrano anche un CAGR netto:

$$
r_{\mathrm{net}}=
\frac{\mathrm{MarketComponent}+\mathrm{Income}-\mathrm{FeesTaxes}}
{\mathrm{CostBasis}}
$$

L'annualizzazione usa:

$$
r_{\mathrm{ann}}=(1+r_{\mathrm{net}})^{365/d}-1
$$

La finestra parte dalla prima transazione che influisce sul lotto: BUY, SELL, ADJUSTMENT, TRANSFER o REWARD. I valori relativi a periodi inferiori a 30 giorni vengono soppressi. Le definizioni complete sono in [Rendimento netto annualizzato](net-annualized-return.md).

## ⚠️ Il difetto: diluizione dei flussi di cassa

Il ROI semplice resta sensibile all'importo e alla tempistica del capitale aggiunto. Se aggiungi un apporto consistente dopo che i guadagni si sono già verificati, il rapporto può calare anche se il valore di mercato non è diminuito. Usa [P&L periodo](period-pnl/index.md), [TWRR](twrr.md) e [MWRR](mwrr.md) per separare il profitto assoluto, il rendimento della strategia e il rendimento dell'investitore ponderato per il denaro.
