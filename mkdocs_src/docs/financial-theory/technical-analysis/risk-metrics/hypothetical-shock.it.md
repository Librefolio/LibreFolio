# ⚡ Shock ipotetico

Uno shock ipotetico sostituisce l'episodio storico con uno scelto, il che rende possibile testare uno scenario che la storia disponibile non ha mai contenuto.

[Replay storico](historical-replay/index.md) chiede *cosa mi farebbe quell'episodio?* — i movimenti sono reali e scegli solo le date. Uno shock ipotetico chiede *cosa succederebbe se decidessi questo?* — sei tu a scegliere i movimenti. Nessuno dei due è una previsione, e la differenza tra loro sta nella provenienza dei numeri.

---

## 🔢 Come viene calcolato lo shock {: #how-the-shock-is-computed }

Scegli una **dimensione** su cui applicare lo shock — classe di attività, settore o area geografica — e assegni un rendimento ai relativi bucket: *la tecnologia scende del 30%, l'energia sale del 5%*. L'analisi procede poi in due passaggi.

Innanzitutto, lo shock di ogni posizione viene composto a partire dalle sue esposizioni a quei bucket:

$$
s_i = \sum_b e_{ib} \cdot \text{shock}_b
$$

dove $e_{ib}$ è l'esposizione della posizione $i$ al bucket $b$. Una posizione raramente si trova *in* un unico bucket: un fondo diversificato distribuito su più settori riceve una **combinazione ponderata per l'esposizione** degli shock che hai configurato, non uno solo di essi.

In secondo luogo, l'impatto sul portafoglio è la somma ponderata di questi shock per posizione, e il contributo di ciascuna posizione è il suo termine:

$$
r_{shock} = \sum_i w_i \, s_i, \qquad \text{contribution}_i = w_i \, s_i
$$

!!! example "Un fondo diviso tra due settori"

    Un fondo detiene il 60% di tecnologia e il 40% di energia, e pesa il 25% del portafoglio. Con la tecnologia a −30% e l'energia a +5%:

    $$
    s = 0.6 \times (-30\%) + 0.4 \times 5\% = -16\%, \qquad \text{contribution} = 0.25 \times (-16\%) = -4\%
    $$

In questo calcolo non c'è alcuno storico dei rendimenti. A differenza di ogni altra analitica della sezione, uno shock ipotetico non legge una singola osservazione passata: ha bisogno dei pesi di oggi e delle classificazioni di oggi, e di nient'altro. Il risultato riporta zero osservazioni esattamente per questo motivo.

---

## 🧾 Cosa succede a ciò che non hai configurato {: #what-you-did-not-configure }

Uno scenario non è mai completo. Applichi lo shock alla tecnologia, e il portafoglio detiene anche obbligazioni, oro e un fondo a cui non hai mai pensato. Ciò che l'analisi fa con il resto è la cosa più importante di questa pagina — e **non è la stessa per ogni dimensione**.

| Dimensione | Cosa succede a ciò che non hai configurato |
|---|---|
| **Settore**, **area geografica** | Non puoi lasciarlo indefinito. Lo scenario viene **rifiutato** a meno che non includa un bucket `Other`, così il resto si muove di un importo **che hai scelto tu** |
| **Classe di attività** | Un bucket non configurato riceve uno shock **pari a zero**, e il risultato lo registra con la regola `unconfigured_zero`; l'app elenca quei bucket sotto il totale |

Il rifiuto descritto nella prima riga avviene già in ingresso: uno scenario per settore o area geografica privo di un bucket `Other` viene respinto **prima che venga calcolato qualcosa**, quindi non esiste mai un risultato parziale costruito su un residuo non dichiarato.

!!! warning "Uno shock pari a zero non è neutralità — è una previsione"

    Lasciare una posizione senza shock non la rimuove dallo scenario. Significa affermare che, mentre le azioni scendono del 30%, quella posizione **non si muove**. È un'affermazione sul mondo e, in un'ondata di vendite generalizzate, di solito è generosa.

    L'affermazione è almeno **messa per iscritto**: lo scenario registra, per ogni posizione e ogni bucket, che è stato applicato uno zero perché nulla era stato configurato. L'ipotesi resta un'ipotesi, solo non nascosta.

Su settore e area geografica sei **obbligato** a dichiarare il residuo; su classe di attività no. Quindi, se applichi lo shock per classe di attività, controlla se qualcosa è tornato come non configurato.

---

## 🖥️ Cosa mostra il risultato {: #what-the-result-shows }

Uno shock ipotetico è offerto nella scheda **Rischio** della dashboard e della pagina di un broker, come secondo strumento di **Cosa succede se…?**, e nella scheda **Rischio e scenari** della pagina di dettaglio di un asset, che ospita lo stesso pannello.

La [scheda Correlazione](../../../user/assets/correlation/what-if.md) della pagina degli asset non lo offre: una selezione non ha pesi da sottoporre a shock.

Uno scenario è un clic. Ogni scenario con nome — *Risk-off globale*, *Crollo azionario*, *Crisi bancaria*, *Shock dell'Unione europea* — viene eseguito appena lo si sceglie, lungo la dimensione per cui è scritto.

- **Mostra lo shock per bucket** apre i suoi bucket, ciascuno con il proprio shock in percentuale intera.
- Modificarne uno accantona lo scenario con nome, poiché i bucket sullo schermo ne descrivono allora un altro.
- **Esegui scenario** esegue quello modificato.

Il risultato riporta:

- il totale, $r_{shock}$, come *Questo scenario sposterebbe il perimetro di …*, con l'importo che rappresenta;
- una tabella con **una riga per bucket dello scenario**, non una per posizione, dal peggiore in poi:

    | Colonna | Cosa contiene |
    |---|---|
    | **Rendimento** | Lo shock applicato al bucket |
    | **Contributo** | Il peso di ciascuna posizione moltiplicato per la parte del suo shock fornita da questo bucket, sommato su tutte le posizioni — le righe si sommano al totale |
    | **Effetto** | Una barra di quel contributo, su un'unica scala condivisa da tutte le righe |

- quando un bucket detenuto è stato escluso dallo scenario, una nota che lo nomina: *Non in questo scenario, quindi shock pari a 0*, con il totale che lo conta come non toccato;
- quando non tutte le posizioni hanno potuto essere classificate, una nota che indica la quota classificata — vedi [Quando la classificazione manca](#when-the-classification-is-missing).

La dimensione è quella per cui è scritto lo scenario con nome scelto; non c'è un selettore di dimensione separato. Su un singolo asset gli scenari per classe di attività non sono offerti, dato che un singolo asset non ha una miscela di classi da sottoporre a shock. La vista posizione per posizione, con la regola dietro ogni shock applicato, è l'audit qui sotto, che l'app non mostra.

---

## 🔍 Leggere l'audit {: #reading-the-audit }

L'app non disegna l'audit, ma l'analisi lo restituisce insieme al risultato (il `bucket_audit` di ogni posizione nell'output dell'API), ed è lì che uno scenario smette di essere qualcosa in cui credi e diventa qualcosa che verifichi. L'app lo legge solo per costruire le righe per bucket e per nominare i bucket non configurati. Ogni riga dell'audit riporta:

| Colonna | Cosa ti dice |
|---|---|
| Bucket di esposizione | A quale bucket della dimensione scelta si riferisce questa riga |
| Esposizione | Quanta parte della posizione si trova in quel bucket |
| Bucket applicato | Lo shock di quale bucket è stato effettivamente usato — spesso, ma non sempre, lo stesso bucket |
| Shock | Il rendimento applicato |
| Contributo | Quello shock scalato per l'esposizione |
| Regola | **Come** è stato scelto il bucket applicato |

L'ultima colonna è quella da leggere per prima: due posizioni possono mostrare lo stesso shock per ragioni del tutto diverse e solo la regola le distingue. Esistono sei regole, nominate come le restituisce l'API. Sulla dimensione geografica formano una cascata tentata in sequenza:

```mermaid
flowchart TD
    H["Esposizione per paese di una posizione"] --> M{"Classificazione<br/>disponibile?"}
    M -- "no" --> MO["missing_metadata_other:<br/>Other 100%"]
    M -- "sì" --> C{"Quel paese<br/>configurato?"}
    C -- "sì" --> CO["country"]
    C -- "no" --> G{"Un gruppo configurato<br/>lo contiene?"}
    G -- "sì, uno" --> GG["geography_group"]
    G -- "sì, due o più" --> X["Rifiutato: il conflitto viene segnalato"]
    G -- "no" --> O["other: il residuo"]
```

| Regola | Quando una riga la riporta |
|---|---|
| `direct` | Il bucket della posizione stessa è uno che hai configurato — il caso ordinario per classe di attività e settore |
| `country` | Geografia, primo passo: hai configurato **quel paese** stesso |
| `geography_group` | Geografia, secondo passo: non il paese, ma un **gruppo che lo contiene**, come un bucket regionale |
| `other` | Geografia, ultimo passo — e l'equivalente per il settore: nulla di quanto sopra corrispondeva, quindi si è applicato il residuo obbligatorio |
| `missing_metadata_other` | La classificazione della posizione non era disponibile, quindi è stata trattata come `Other` al 100% |
| `unconfigured_zero` | Solo classe di attività: il bucket non è mai stato configurato, ed è stato applicato zero |

Leggere quella lista dall'alto verso il basso ti dice quanto lontano dalla tua intenzione è arrivato uno shock prima di essere applicato:

- una riga `country` è lo scenario che hai scritto;
- una riga `other` è il residuo che intercetta qualcosa che non hai nominato;
- una riga `missing_metadata_other` è un problema di classificazione vestito allo stesso modo.

!!! info "L'ambiguità viene rifiutata, non risolta"

    Un paese può appartenere a più di un gruppo che hai configurato: una posizione in un paese coperto da due bucket regionali sovrapposti non ha un unico shock corretto. Invece di sceglierne uno, l'analisi **si ferma e segnala il conflitto**, nominando il paese e i gruppi che si sono scontrati. Dove lo scenario è davvero indeterminato, la risposta non è un valore.

---

## 🏷️ Quando la classificazione manca {: #when-the-classification-is-missing }

Gli shock per settore e area geografica dipendono dal sapere a cosa è esposta ogni posizione. Quando quei metadati non sono disponibili, la posizione non viene scartata né se ne indovina la classificazione: viene trattata come **`Other` al 100%**, ed è per questo che quelle due dimensioni richiedono il bucket `Other`. La posizione viene segnalata, così il fallback è visibile dove è avvenuto.

!!! info "La cifra di copertura su questa analitica non riguarda la densità dei dati"

    Altrove nella sezione, la copertura descrive quanto densamente è stato campionato un periodo — vedi [Qualità dei dati](data-quality/index.md). Uno shock ipotetico non legge alcuno storico, quindi qui la cifra di copertura è la quota del perimetro classificata sulla base di **metadati reali** invece di ricorrere al fallback su `Other`.

    Una cifra bassa non significa dati di prezzo radi: significa che gran parte dello scenario è finita sul bucket residuo invece che sui bucket che hai configurato.

---

## 💡 Interpretazione {: #interpretation }

Il risultato è un'affermazione lineare su un singolo periodo: *se questi movimenti accadessero, tutti insieme, a un portafoglio composto com'è oggi, l'impatto sarebbe questo.*

Ogni parola di quella frase è essenziale.

- **Singolo periodo.** Non c'è un percorso. L'aritmetica fornisce un punto di arrivo, non una sequenza, quindi dal risultato non si può leggere nulla del tragitto per arrivarci — nessun drawdown lungo il cammino, nessun [tempo di recupero](max-drawdown.md#recovery-time), nessun ordine degli eventi.
- **Lineare.** L'impatto è esattamente la somma ponderata di ciò che hai specificato. Non ci sono effetti di secondo ordine, né retroazioni, né contagio da un bucket a un altro.
- **Nessuna correlazione.** Questa è la differenza più netta rispetto al resto della sezione. [La correlazione](correlation.md) e [il contributo al rischio](risk-contribution.md) derivano dalla storia come le posizioni si muovono insieme; uno shock ipotetico non la consulta. Se configuri la tecnologia in calo e le obbligazioni invariate, fanno esattamente questo: i co-movimenti nello scenario sono quelli che hai affermato **tu**.

La quota di liquidità non è sottoposta a shock: non contribuisce in alcun modo all'impatto, quindi un portafoglio che detiene liquidità vede il risultato ridimensionato solo dalla frazione investita. Per la liquidità si tratta di un'ipotesi molto più piccola che per una posizione non configurata — ma il meccanismo è lo stesso.

Usato bene, questo è lo strumento per una domanda a cui la storia non può rispondere, perché lo scenario che vuoi testare non è mai accaduto. Usato con leggerezza, dà qualsiasi numero: nulla nell'aritmetica ti dirà che uno scenario è implausibile.

---

## ⚠️ Limitazioni {: #limitations }

!!! warning "Non può contraddirti"

    Ogni altra metrica di questa sezione è vincolata dai dati. Questa è vincolata solo dal tuo giudizio: calcolerà fedelmente l'impatto di uno scenario internamente incoerente — uno in cui asset correlati si muovono in direzioni opposte, o in cui uno shock è ben oltre qualsiasi cosa sia mai accaduta — senza alcun segnale che qualcosa non vada.

!!! warning "Non dice nulla sulla probabilità"

    L'impatto è condizionato al fatto che lo scenario accada esattamente come specificato. L'analisi non gli assegna alcuna probabilità, e un impatto maggiore da uno scenario più estremo non è prova che lo scenario sia più probabile. Confrontare due shock significa confrontare due ipotesi, non due rischi.

!!! warning "La composizione è quella di oggi"

    Come [il replay storico](historical-replay/index.md), lo shock viene applicato al portafoglio così com'è ora. È un'affermazione sull'esposizione attuale, non su qualcosa che è stato detenuto in passato.

---

## 🔗 Correlati {: #related }

- ⏮️ **[Replay storico](historical-replay/index.md)** — la stessa struttura con un episodio reale invece che scelto
- 🧩 **[Contributo al rischio](risk-contribution.md)** — quali posizioni portano il rischio, derivato dalla storia anziché affermato
- 🔗 **[Correlazione](correlation.md)** — i co-movimenti che uno shock ipotetico deliberatamente non usa
- 📉 **[Drawdown massimo](max-drawdown.md)** — la prospettiva che tiene conto del percorso, che uno shock su un singolo periodo non può produrre
- 🧪 **[Qualità dei dati](data-quality/index.md)** — cosa significa la copertura nelle analitiche che leggono davvero la storia
