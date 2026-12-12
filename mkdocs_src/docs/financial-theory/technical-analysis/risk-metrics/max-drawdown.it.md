# 📉 Drawdown massimo

Il drawdown massimo (MDD) misura il **più ampio calo da picco a minimo** della curva dei rendimenti composti prima che venga stabilito un nuovo picco. Risponde alla domanda: *"Qual è stato il peggior calo attraversato da un investimento, da un massimo al minimo successivo?"*

La curva è costruita sui **rendimenti**, non sul denaro detenuto. Un deposito aumenta il valore di un portafoglio senza essere un recupero, e un prelievo lo diminuisce senza essere un calo; una curva dei valori registrerebbe entrambi come movimenti di mercato. Una curva dei rendimenti composti non registra né l'uno né l'altro.

---

## 🔢 Formula {: #formula }

I rendimenti $r_1, \dots, r_T$ del periodo sono composti in un indice di crescita che parte da $1$ il giorno precedente il primo rendimento:

$$
W_0 = 1, \qquad W_t = \prod_{s=1}^{t} (1 + r_s)
$$

Il drawdown in un punto qualsiasi $t$ è la distanza di quell'indice dal livello più alto raggiunto fino a quel momento:

$$
DD_t = \frac{W_t - \max_{\tau \leq t} W_\tau}{\max_{\tau \leq t} W_\tau}
$$

e il drawdown massimo è il valore minimo (il più negativo) di $DD_t$ sull'intero periodo di osservazione:

$$
MDD = \frac{\text{Minimo} - \text{Picco}}{\text{Picco}} = \min_{t} DD_t
$$

!!! info "Quali rendimenti compone la curva"

    I rendimenti sono quelli della serie preparata dall'analisi (`wealth_index` e `underwater_drawdown`, letti da `summarize_drawdown` e `drawdown_episodes`):

    - su un **portafoglio** o un **broker**, il [rendimento ponderato per il tempo](../performance-metrics/portfolio-engine/twrr.md) (TWRR) di ogni giorno, che per costruzione è neutrale rispetto a depositi e prelievi;
    - su un **asset**, i suoi rendimenti di prezzo, convertiti nella valuta dell'analisi;
    - su un portafoglio ristretto ad alcuni dei suoi asset, o nella modalità che misura la composizione odierna, con i pesi di oggi riapplicati ai rendimenti passati degli asset — un backtest delle posizioni attuali, che il risultato dichiara nel proprio `return_basis` (`current_composition_backtest`).

    Il [Drawdown attuale](current-drawdown.md), l'[indice di Ulcer](ulcer-index.md) e i quantili del drawdown percorrono la stessa curva.

---

## 💡 Interpretazione {: #interpretation }

| Drawdown massimo | Contesto tipico |
|---|---|
| $-5\%$ – $-10\%$ | Correzione normale, portafoglio ben diversificato |
| $-10\%$ – $-20\%$ | Correzione significativa |
| $-20\%$ – $-30\%$ | Territorio di mercato orso |
| $-30\%$ – $-50\%$ | Mercato orso severo (2008, COVID-2020) |
| $> -50\%$ | Catastrofico (posizioni concentrate, crypto) |

!!! example "Esempio numerico"

    Indice di crescita, ribasato a 100: 100 → 120 → 90 → 110 → 130 (rendimenti di $+20\%$, $-25\%$, $+22.2\%$, $+18.2\%$)

    - Picco: 120
    - Minimo: 90
    - MDD: $(90 - 120) / 120 = -25\%$
    - Recupero: 120 raggiunto di nuovo, poi nuovo massimo a 130

    Se l'investitore avesse depositato denaro nel giorno del minimo, il valore del portafoglio sarebbe balzato mentre l'indice qui sopra non si sarebbe mosso: il deposito è capitale aggiunto, non terreno riconquistato.

---

## ⏱️ Tempo di recupero {: #recovery-time }

Una metrica altrettanto importante è il **tempo di recupero** — quanto a lungo il portafoglio è rimasto sotto un picco che aveva già raggiunto. Il cronometro parte dal **picco**, non dal minimo: inizia il giorno in cui il portafoglio lascia il proprio livello massimo storico e si ferma solo quando quel livello viene raggiunto di nuovo.

$$
T_{recovery} = t_{recovery} - t_{peak}
$$

La discesa fa quindi parte del conteggio, e la durata è espressa in **giorni di calendario** tra quelle due date. L'episodio peggiore è sempre riportato insieme al suo stato, e lo stato decide cos'altro si può dire al riguardo:

| Stato di recupero | Cosa significa | Cosa lo accompagna |
|---|---|---|
| *recuperato* | Il picco precedente è stato raggiunto di nuovo | Date del picco, del minimo e del recupero; la durata è definitiva |
| *aperto* | Il picco non è stato raggiunto di nuovo entro il periodo osservato | Date del picco e del minimo, e **nessuna data di recupero**; la durata è ancora in corso |
| *nessun drawdown* | Il portafoglio non ha mai chiuso sotto un picco precedente | Nessuna data e nessuna frazione recuperata; profondità e durata sono zero |

Non si tratta di convenzioni di presentazione: le combinazioni sono imposte sul risultato stesso, perciò un episodio aperto non può portare una data di recupero, e un episodio che non è mai avvenuto non può portare un recupero parziale.

!!! info "Quando il drawdown è ancora aperto"

    Se il picco non è stato raggiunto di nuovo entro la fine del periodo osservato non c'è una data di recupero, e la durata viene invece misurata fino all'ultima osservazione:

    $$
    T_{open} = t_{last} - t_{peak}
    $$

    Questo valore **cresce con ogni giorno che passa** finché il portafoglio resta sotto il picco: il numero non è instabile, l'episodio semplicemente non è ancora terminato.

    Un episodio aperto porta anche una **frazione recuperata** tra $0$ e $1$: quanta parte del calo, misurata dal minimo, è già stata risalita. È una lettura di avanzamento più che un verdetto — la parte della discesa che è stata annullata finora — ed è il valore che risponde alla domanda che un investitore ancora sotto il picco si sta davvero ponendo.

!!! warning "Perché il conteggio parte dal picco"

    Misurare solo la risalita — dal minimo a un nuovo picco — restituisce sempre un numero **più piccolo**, perché scarta la discesa stessa. Ma l'investitore era già sotto il livello massimo storico mentre il portafoglio scendeva: quel tratto non è un preludio alla perdita, è la perdita che si sta verificando. Iniziare il conteggio dal picco riporta l'intero periodo trascorso sotto il picco, che è il periodo che l'investitore ha dovuto davvero attraversare.

Contesto storico, per classe di asset:

| Classe di asset | Tempo di recupero tipico (dopo un drawdown rilevante) |
|-------------|---------------------------------------------|
| Azioni USA (S&P 500) | 1-5 anni |
| Obbligazioni | Da mesi a 1-2 anni |
| Crypto | Molto variabile (da mesi ad anni) |

Questi valori sono storia di mercato generale, non una misura di LibreFolio, e non è indicato su quale base siano stati contati — i tempi di recupero pubblicati sono talvolta misurati dal minimo e talvolta dal picco. Non sono quindi **direttamente confrontabili** con la durata riportata sopra, che conta sempre dal picco e copre dunque un tratto più lungo rispetto a un valore basato sul minimo per lo stesso episodio.

!!! warning "Asimmetria delle perdite"

    Una perdita del 50% richiede un **guadagno del 100%** per essere recuperata:

    $$
    \text{Guadagno richiesto} = \frac{1}{1 + MDD} - 1 = \frac{-MDD}{1 + MDD}
    $$

    <div style="display: flex; justify-content: center;">

    | Perdita | Guadagno richiesto |
    |:----:|:-------------:|
    | -10% | +11.1% |
    | -25% | +33.3% |
    | -50% | +100% |
    | -75% | +300% |

    </div>

    Una perdita totale non ha alcun guadagno di recupero finito: con $MDD = -100\%$ il denominatore $1 + MDD$ è zero, e nessun guadagno riporta indietro un valore che è andato a zero.

La tabella sopra è l'aritmetica generale dell'asimmetria, tabulata rispetto alla profondità del drawdown **massimo**, e il risultato del drawdown riporta quel valore per il calo peggiore stesso. Accanto alla sua profondità riporta il **guadagno dal minimo al picco**, $-MDD / (1 + MDD)$: il guadagno necessario per risalire dal minimo peggiore al picco che lo precede — $+33.3\%$ da 90 a 120 nell'esempio sopra. Il valore è fornito sia per un episodio aperto sia per uno recuperato, perché descrive quanto è stato profondo il calo, non se è stato risalito. È zero quando non c'era drawdown; una perdita totale lo lascia senza un numero, e il risultato porta un avviso che ne spiega il motivo.

La stessa formula, calcolata da un'unica funzione condivisa da entrambi i valori, è applicata anche al drawdown **attuale**: lì risponde a quanto guadagno serve per tornare al picco *da dove si trova oggi il portafoglio*, che è l'unica versione della domanda su cui si può ancora agire. Le due letture coincidono solo quando il portafoglio si trova per caso nel suo punto più profondo di sempre — vedi [Drawdown attuale](current-drawdown.md#what-it-takes-to-get-back).

---

## 📊 Grafico del drawdown {: #drawdown-chart }

Un grafico del drawdown rappresenta $DD_t$ nel tempo. È sempre zero o negativo, e tocca lo zero a ogni nuovo picco. La valle più profonda è il drawdown massimo. Questa visualizzazione permette di:

- Individuare la **collocazione temporale** dei periodi peggiori
- Vedere con quale frequenza si verificano i drawdown
- Confrontare i pattern di recupero tra strategie diverse

Sul grafico dell'asset questo è il segnale **Drawdown dal massimo**. Visto come filtro, divide la serie per un rivelatore di picco con tenuta — vedi [Drawdown attuale](current-drawdown.md#signal-processing-equivalent).

---

## 🔗 Correlati {: #related }

- 📊 **[Volatilità](volatility.md)** — La deviazione standard non cattura la gravità del drawdown
- 📐 **[Indice di Sharpe](sharpe-ratio.md)** — Rendimento corretto per il rischio (usa la volatilità, non il drawdown)
- 🔀 **[Diversificazione](../../portfolio-theory/diversification.md)** — Lo strumento principale per ridurre il drawdown massimo
