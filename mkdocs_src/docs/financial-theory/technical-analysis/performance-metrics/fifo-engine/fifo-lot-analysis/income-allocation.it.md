# 💸 Allocazione del Reddito tra i Lotti {: #income-allocation-across-lots }

I dividendi e gli interessi collegati a un asset (e il valore di un REWARD, reddito in natura, allocato come un dividendo) sono allocati **pro quota tra i lotti LONG ammissibili al giorno precedente la data del reddito (D-1)**, e solo tra i lotti detenuti **presso il broker pagatore**.

Regola di allocazione esatta:

$$
w_i(D) = \frac{\text{EligibleQty}_i(D)}{\sum_j \text{EligibleQty}_j(D)}, \qquad
\text{EligibleQty}_i(D) = \text{OpenQty}_i(D-1)
$$

$$
\text{Income}_i = \text{Convert}(I, ccy, D)\cdot w_i(D)
$$

Dove:

- $I$ = importo del reddito ricevuto alla data $D$
- $\text{Convert}(I, ccy, D)$ = reddito convertito nella valuta di destinazione alla data $D$
- $\text{EligibleQty}_i(D)$ = quantità del lotto $i$ aperta presso il **broker pagatore** il giorno $D-1$ (la quantità che ha lasciato quel broker in transito conta comunque come originata lì)
- solo i lotti LONG partecipano al denominatore

La regola **D-1** mantiene pulito il giorno di registrazione: un acquisto effettuato *il* giorno del reddito non guadagna quella distribuzione, e nemmeno un lotto venduto il giorno prima. I lotti ammissibili più grandi ricevono una quota maggiore; i lotti detenuti presso altri broker, o non ancora (o non più) ammissibili, non ricevono nulla.

Il reddito mantiene il suo segno: una correzione negativa di un dividendo o di un pagamento di interessi riduce il reddito del lotto, come accade nella Dashboard.

!!! warning "Modificato in FIFO v5"

    Le versioni precedenti utilizzavano la data del reddito stessa con **tutti** i broker ($\text{OpenQty}_i(t)$ su ogni lotto).
    Il motore attuale utilizza l'ammissibilità D-1 limitata al broker pagatore. Se nessun lotto è ammissibile, il reddito viene
    conservato come **reddito orfano a livello di asset** (mai scartato, mai assegnato al lotto sbagliato).

!!! tip "Regola di conservazione"

    Gli importi allocati ai lotti ricompongono esattamente il totale dell'evento di reddito convertito. Il reddito è distribuito, non creato.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="Modale di dettaglio del lotto — la riga Reddito dell'Asset mostra il dividendo/interesse pro quota allocato a questo lotto specifico, insieme al badge Stimato al Costo quando il valore corrente del lotto è stimato al costo">
</div>

La riga **Reddito dell'Asset** del modale di dettaglio del lotto è esattamente $\text{Income}_i$ della formula sopra — la quota pro rata ricevuta da questo lotto specifico. Quando il valore corrente del lotto è stimato al costo — il suo asset non ha alcun prezzo alla data finale —, lo stesso modale mostra anche il badge **Stimato al Costo** della sezione precedente.

