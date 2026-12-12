# 🔁 Storia rimescolata (bootstrap a blocchi) {: #block-bootstrap }

La modalità predefinita non stima nulla. Prende i rendimenti semplici delle posizioni sulle osservazioni più recenti della [finestra propria](index.md#why-beta) della simulazione che vi rientrano, allineate su un unico calendario condiviso — una riga per data di osservazione, una colonna per posizione — li trasforma in rendimenti logaritmici $x_{s,i} = \ln(1 + r_{s,i})$, e costruisce ogni futuro con **blocchi** di righe consecutive di quella matrice.

---

## 🧱 Come viene assemblato un percorso {: #how-a-path-is-assembled }

Con $n$ osservazioni nella finestra e blocchi di $b$ osservazioni, un percorso di $H$ passi è assemblato da $\lceil H/b \rceil$ blocchi:

```mermaid
flowchart LR
    W["la finestra:<br/>n righe × posizioni"] --> D["estrai una riga iniziale<br/>uniformemente tra le n"]
    D --> B["prendi b righe da essa,<br/>ricominciando dopo l'ultima"]
    B --> J{"raggiunti<br/>H passi?"}
    J -->|no| D
    J -->|sì| C["taglia a H passi"]
```

I blocchi sono disposti uno dopo l'altro. La posizione $i$ cresce lungo il percorso secondo la somma composta dei suoi rendimenti logaritmici estratti, e il portafoglio è la composizione odierna mantenuta senza ribilanciamento, con la sua quota di liquidità $c$ che non rende nulla:

$$
G_i(s) = \exp\Big(\sum_{u=1}^{s} x_{u,i}\Big), \qquad R(s) = c + \sum_i w_i \, G_i(s) - 1
$$

dove $w_i$ sono i pesi odierni e $R(s)$ è il rendimento del portafoglio dopo $s$ passi. Ne derivano tre proprietà:

- **Vengono estratte righe intere.** Il rendimento di una data di ciascuna posizione viaggia con il rendimento della stessa data di ogni altra posizione, quindi il loro comovimento è trasportato per costruzione: nessuna covarianza viene stimata, invertita o verificata, e nessuna può fallire.
- **I rendimenti consecutivi restano insieme all'interno di un blocco.** La dipendenza a breve raggio — una settimana turbolenta, una serie di giorni tranquilli — sopravvive all'interno di ogni blocco, e si spezza solo nelle giunzioni.
- **Senza un regime, ogni passo è accaduto.** Le code sono quelle della finestra, non quelle di una curva a campana: un singolo passo non può muoversi più della maggiore variazione registrata nella finestra.

---

## 📏 Giorni di calendario e passi {: #calendar-days-and-steps }

L'orizzonte è espresso in giorni di calendario, ma la storia è una sequenza di osservazioni: una serie quotata nei giorni di negoziazione ne contiene circa 252 all'anno, non 365. Un orizzonte di $D$ giorni di calendario viene quindi convertito alla frequenza osservata della finestra $f$, il numero di osservazioni che essa contiene per anno (vedi [Annualizzazione osservata](../observed-annualization.md)):

$$
H = \max\Big(1,\ \operatorname{round}\Big(\frac{D \, f}{365}\Big)\Big)
$$

I $H$ passi vengono simulati e poi riletti un punto per giorno di calendario: il giorno $d$ mostra il passo $\lfloor d \, H / D \rfloor$.
Un giorno che cade tra due passi ripete quello precedente — nessuna negoziazione, nessun movimento.

!!! example "Un orizzonte di un anno nei giorni di negoziazione"

    $D = 365$ e $f = 252$ danno $H = 252$ passi. Il giorno 100 del cono mostra il passo $\lfloor 100 \times 252 / 365 \rfloor = 69$.

---

## 🧱 La lunghezza del blocco {: #block-length }

Se non viene richiesta una lunghezza del blocco, questa segue la regola empirica del blocco mobile, proporzionale alla radice cubica del campione:

$$
b = \max\big(2,\ \min(n,\ \operatorname{round}(n^{1/3}))\big)
$$

Questo dà 6 osservazioni per un anno di giorni di negoziazione, e 9 per tre anni: abbastanza lungo da trasportare il raggruppamento della volatilità attraverso alcuni giorni consecutivi, abbastanza corto da lasciare molti blocchi distinti da cui estrarre. Il risultato riporta la lunghezza usata, riconvertita in giorni di calendario, come *Lunghezza del blocco*.

??? info "Una lunghezza del blocco inviata direttamente all'analisi"

    L'analisi accetta anche una lunghezza richiesta, `block_length_days`, da 1 a 5 000 giorni di calendario, convertita in osservazioni alla stessa frequenza $f$. Il passaggio **Cosa succede se…?** non la offre e usa sempre la regola sopra, quindi solo una richiesta inviata direttamente all'analisi può impostarla — e solo una tale richiesta può incontrare il rifiuto descritto in [Rifiuti e limiti di dimensione](limits.md#limits).
