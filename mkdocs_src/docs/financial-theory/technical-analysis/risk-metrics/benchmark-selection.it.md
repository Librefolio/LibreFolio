# 🎯 Selezione del benchmark

Ogni cifra relativa porta con sé un passeggero invisibile: la cosa rispetto alla quale è stata misurata. «Il portafoglio ha battuto il mercato di tre punti» non è un'affermazione sul portafoglio — è un'affermazione sul portafoglio **e** su qualunque cosa sia stata chiamata «il mercato». Cambia il secondo termine e il verdetto cambia con esso, senza che si sia mossa una singola posizione.

Questa pagina riguarda quel secondo termine. La scelta del confronto non è una preferenza di visualizzazione applicata dopo l'analisi: è parte del risultato.

---

## 🔢 Cosa significa «relativo» {: #what-relative-means }

Data una serie di rendimenti primaria $r_p$ e una serie di confronto $r_b$ osservate nelle stesse date, LibreFolio deriva le cifre relative dalla coppia.

**Il rendimento attivo** è la differenza tra i due rendimenti del periodo di detenzione, ciascuno composto sulla finestra condivisa:

$$\text{Active} = \left[ \prod_{t=1}^{N} (1 + r_{p,t}) - 1 \right] - \left[ \prod_{t=1}^{N} (1 + r_{b,t}) - 1 \right]$$

È una differenza di rendimenti composti sulla finestra effettivamente condivisa dalle due serie — non una cifra annualizzata, e non un rapporto.

**Il beta** misura con quanta forza la serie primaria ha reagito a quella di confronto:

$$\beta = \frac{\mathrm{Cov}(r_p, r_b)}{\mathrm{Var}(r_b)}$$

Il denominatore è la chiave dell'intera pagina: il beta è la covarianza **divisa per la varianza del benchmark**. Tutto ciò che il benchmark fa — o non riesce a fare — si propaga nella cifra.

**La correlazione** è calcolata con lo stesso stimatore della [matrice di correlazione](correlation.md), e risponde alla domanda se il confronto sia anche solo pertinente: un beta misurato rispetto a qualcosa che il portafoglio non segue descrive una relazione che non esiste.

---

## 💡 Interpretazione {: #interpretation }

Le tre cifre rispondono a domande diverse e vanno lette insieme.

| Cifra | Domanda a cui risponde |
|---|---|
| Rendimento attivo | Il portafoglio ha chiuso la finestra condivisa davanti o dietro il confronto? |
| Beta | Quanto è stata amplificata la risposta del portafoglio ai movimenti del confronto? |
| Correlazione | Il confronto era un riferimento significativo? |

In pratica la correlazione viene per prima. Il rendimento attivo e il beta restano aritmeticamente ben definiti rispetto a un confronto che il portafoglio ignora completamente, e lì non hanno significato — una bassa correlazione è il segnale che il benchmark era la domanda sbagliata, non che il portafoglio era la risposta sbagliata.

### 🧭 Perché la scelta è già metà del verdetto {: #why-the-choice-is-already-half-the-verdict }

Un unico portafoglio azionario globale confrontato con un ampio indice mondiale, con un indice domestico e con un fondo obbligazionario produrrà tre rendimenti attivi diversi, tre beta diversi e tre impressioni diverse — dalle stesse posizioni nelle stesse date. Nessuno dei tre è un errore di misurazione. Rispondono a tre domande diverse, e la domanda è stata scelta nel momento in cui è stato scelto il benchmark.

La conseguenza pratica è una regola di confrontabilità: **due cifre relative possono essere confrontate tra loro solo se sono state misurate rispetto allo stesso benchmark**. Un beta non è una proprietà di un portafoglio; è una proprietà di un portafoglio *e* di un riferimento. LibreFolio registra l'asset di confronto nei metadati del risultato stesso proprio affinché una cifra non possa mai essere separata dal riferimento che l'ha prodotta.

---

## 🧮 Cosa può servire come benchmark {: #what-can-serve-as-a-benchmark }

Il confronto non è arbitrario. L'analisi prende come riferimento un **asset reale che esiste nei tuoi dati**, identificato esplicitamente, e da ciò derivano tre cose.

**Deve esistere.** Un confronto con un asset sconosciuto non viene eliminato in silenzio né sostituito da un valore predefinito: il motore analitico non restituisce alcun valore, segnalando parametri non validi e indicando l'asset che era stato richiesto.

**Deve avere uno storico dei prezzi utilizzabile.** La serie del benchmark è preparata esattamente come le posizioni in analisi, sullo stesso calendario condiviso e nella stessa valuta obiettivo. Se per esso non è possibile costruire una serie utilizzabile, il risultato è non disponibile anziché approssimato.

Il selettore del benchmark chiede al motore quali asset abbiano uno storico dei prezzi proprio utilizzabile sul periodo di analisi e nella valuta obiettivo, ed elenca gli altri a parte, in sola lettura, ciascuno con le motivazioni del motore. Un benchmark scelto in precedenza che non supera questo controllo resta scelto e mostrato nel selettore, ma rispetto a esso non viene misurato nulla. Se il controllo non può essere effettuato, nulla viene bloccato.

**Deve muoversi.** Il beta divide per la varianza della serie di confronto, quindi un riferimento che non si muove mai non ha varianza per cui dividere: il beta risulta indefinito, e così la correlazione con il benchmark, ed entrambi sollevano un avviso esplicito anziché restituire un numero. È per questo che un riferimento piatto — una costante, un ipotetico tasso di rendimento fisso — non può funzionare qui come benchmark. Il vincolo non è una regola a cui si possa derogare; è l'aritmetica del rapporto.

!!! info "Un benchmark non è una soglia"

    Il confronto risponde a «rispetto a cosa?», non a «è buono?». Un portafoglio che resta indietro rispetto a un benchmark in rialzo e uno che cade meno di un benchmark che crolla producono entrambi una cifra; nessuna delle due cifre sa se l'investitore dovrebbe essere soddisfatto. Quel giudizio richiede l'obiettivo, che vive al di fuori della metrica.

---

## 📏 La finestra condivisa {: #the-shared-window }

Due serie raramente coprono esattamente le stesse date, quindi il confronto è calcolato sull'**intersezione** dei due calendari: a ogni data condivisa, ciascuna serie contribuisce con i rendimenti maturati dalla data condivisa precedente — per la prima data condivisa, dalla data precedente della serie primaria — composti in un unico valore. Un benchmark quotato nei giorni che la serie primaria salta — un crypto-asset nel fine settimana, accanto a un portafoglio letto nei suoi [giorni di osservazione](data-quality/alignment.md#coverage) — conserva quei movimenti.

Tre conseguenze sono pubblicate insieme al risultato.

**Si applica un minimo.** Con meno di 20 osservazioni condivise il confronto non viene calcolato affatto: il risultato viene restituito come non disponibile con un motivo di storico insufficiente che riporta sia il numero di osservazioni condivise trovate sia quello richiesto. Un benchmark che si sovrappone appena al tuo storico non produce alcuna cifra invece di una cifra fragile.

**La copertura è riportata.** Il risultato registra quale frazione delle date proprie della serie primaria è sopravvissuta all'intersezione — cioè in quante delle tue date il riferimento scelto aveva un rendimento proprio. Un benchmark lanciato a metà del tuo periodo di detenzione non confronta in silenzio mezzo periodo; lo dichiara.

**Il fattore di annualizzazione è rimisurato sulla finestra condivisa.** Poiché l'intersezione è in genere più corta e più rada della finestra di analisi completa, qualsiasi grandezza annualizzata nel confronto è riscalata da un fattore misurato sul campione comune anziché ereditato dall'analisi più ampia — la stessa logica del fattore osservato descritta in [Annualizzazione osservata](observed-annualization.md), applicata alla sovrapposizione.

---

## 📈 La linea rischio/rendimento {: #the-risk-return-line }

Nella scheda **Rischio** della dashboard e della pagina di un broker, il livello **Sono pagato per questo rischio?** traccia un grafico del rischio in funzione del rendimento — volatilità annualizzata in ascissa, rendimento medio annuo in ordinata. Mostra un punto per ogni posizione, dimensionato in base al suo peso nel portafoglio; uno per il portafoglio stesso, come è composto oggi e riprodotto sulla finestra; uno per il benchmark, disegnato come un rombo; e una linea retta tratteggiata.

La linea parte sull'asse verticale dal **tasso privo di rischio usato dalla pagina** — lo stesso tasso dei suoi indici di Sharpe e Sortino, quello che imposti nel campo del tasso accanto al selettore del benchmark, 0% finché non lo imposti, condiviso da ogni pagina di rischio — e passa **per il benchmark**. In teoria questa è la linea del mercato dei capitali, che passa per il *portafoglio di mercato*; qui il benchmark è ciò che rappresenta il mercato:

$$R = R_f + \frac{R_b - R_f}{\sigma_b}\,\sigma$$

dove:

- $\sigma$ è una volatilità annualizzata, e $R$ il rendimento medio annuo che la linea raggiunge a quella volatilità;
- $R_f$ è il tasso privo di rischio usato dalla pagina;
- $R_b$ e $\sigma_b$ sono il rendimento medio annuo del benchmark — il suo rendimento medio per periodo, riscalato a un anno — e la sua volatilità annualizzata.

**Come leggerla.** La pendenza, $(R_b - R_f)/\sigma_b$, è l'[indice di Sharpe](sharpe-ratio.md) del benchmark: il suo rendimento medio in eccesso rispetto al tasso privo di rischio per unità di volatilità. Un punto sopra la linea è stato remunerato meglio per il suo rischio rispetto al benchmark — più rendimento medio in eccesso rispetto al tasso privo di rischio per unità di volatilità, un indice di Sharpe più alto. Un punto sotto di essa è stato remunerato meno. Come ogni cifra relativa di questa pagina, si tratta di un confronto con il riferimento, non di un voto.

**Scegliere il benchmark da usare per la linea.** Poiché il benchmark rappresenta «il mercato», un **ampio indice globale** — per esempio un tracker di un indice azionario mondiale — è il sostituto più significativo. Un indice domestico, un indice settoriale o un fondo obbligazionario tracciano comunque una linea, ma la trasformano in un confronto con quel riferimento più ristretto: vedi [Perché la scelta è già metà del verdetto](#why-the-choice-is-already-half-the-verdict).

**Senza alcun benchmark scelto** — o con uno che non è stato possibile misurare sulla finestra — la linea passa invece per **il tuo portafoglio**. Trovarsi sopra di essa significa allora essere stati remunerati meglio rispetto al portafoglio nel suo complesso, e la pendenza è l'indice di Sharpe del portafoglio.

**Un benchmark che possiedi** è disegnato una sola volta, non come due punti: è il punto della tua posizione, al suo peso, nello stile del benchmark, e la linea vi passa attraverso.

**Nella pagina Asset.** La sua [scheda Correlazione](../../../user/assets/correlation.md#what-did-each-pay), che confronta una selezione di asset che hai messo insieme, traccia la stessa linea quando viene scelto un benchmark e questo viene misurato sulla finestra: parte dal tasso privo di rischio applicato alle risposte — quello che imposti nel campo del tasso accanto al selettore del benchmark, 0% finché non lo imposti, come nella dashboard — e passa per il rombo del benchmark, così la sua pendenza è l'indice di Sharpe del benchmark e un punto sopra di essa è stato remunerato meglio per il suo rischio rispetto al benchmark. Un benchmark che è uno degli asset selezionati è disegnato una sola volta, come punto proprio di quell'asset nello stile del benchmark, e la linea vi passa attraverso. Senza benchmark, o con uno che non è stato possibile misurare sulla finestra, non viene tracciata alcuna linea, perché nessun portafoglio può prendere il posto del benchmark — una selezione non ha pesi e quindi nessun insieme proprio attraverso cui far passare una linea — e il grafico mostra il compromesso e lascia il giudizio a te.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="Cosa ha pagato ciascuno di questi asset per il proprio rischio? nella scheda Correlazione, con l'S&P 500 come benchmark: la tabella aperta dalla sua riga colorata, e il grafico con i cerchi degli asset, il rombo del benchmark e la linea tratteggiata dal tasso privo di rischio che lo attraversa" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "Solo prezzi, per ora"

    I rendimenti di questo grafico provengono unicamente dalle serie di prezzi: cedole e dividendi non sono ancora inclusi. Una posizione che distribuisce una quota consistente del proprio rendimento sotto forma di proventi si colloca quindi più in basso di dove la porrebbe il suo rendimento totale — e quando è il benchmark a farlo, la linea si inclina verso il basso insieme a esso.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Il benchmark è una scelta, e la scelta non è neutrale"

    Poiché sia il beta sia il segno del rendimento attivo dipendono dal riferimento, un confronto scelto dopo aver visto i risultati non è una misurazione — è una narrazione. La sequenza onesta è decidere cosa il portafoglio cerca di seguire *prima* di chiedersi come si è comportato rispetto a esso.

!!! warning "Le cifre relative non sono cumulabili"

    I beta e i rendimenti attivi misurati rispetto a riferimenti diversi appartengono a scale diverse. Confrontare il beta di un asset rispetto a un indice domestico con il beta di un altro asset rispetto a un indice mondiale produce il confronto di due numeri tra loro non legati che per caso condividono un nome.

!!! warning "I due lati non sono sempre lo stesso tipo di rendimento"

    L'asset di confronto contribuisce sempre con il rendimento della propria serie di prezzi, mentre il lato primario mantiene la base di rendimento di ciò che viene analizzato — un asset o un intero portafoglio. Il risultato registra quale base è stata usata sul lato primario, e vale la pena verificarlo prima di leggere un piccolo rendimento attivo come significativo.

!!! warning "Un calendario condiviso nasconde ciò che scarta"

    Sono confrontate solo le date presenti in entrambe le serie. Se il riferimento manca proprio durante la fase turbolenta che conta di più, il confronto vede quella fase come un unico passo composto — o non la vede affatto, prima della prima data condivisa del riferimento — anziché come si è svolta. È la cifra di copertura a rendere visibile quella perdita — leggila prima di leggere il beta.

---

## 🔗 Correlati {: #related }

- 📈 **[Beta e rendimento attivo](beta-active-return.md)** — le due cifre che questa scelta determina
- 🔗 **[Correlazione](correlation.md)** — se il riferimento scelto sia davvero pertinente
- 📅 **[Annualizzazione osservata](observed-annualization.md)** — perché il fattore è rimisurato sulla sovrapposizione
- 🧪 **[Qualità dei dati](data-quality/index.md)** — cosa scarta il calendario condiviso, e come viene riportato
- 📐 **[Indice di Sharpe](sharpe-ratio.md)** — la pendenza della linea rischio/rendimento
