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

**Pagato dopo la chiusura della posizione.** Il diritto a un dividendo spetta a chi possiede l'asset alla data di
stacco, che viene prima del pagamento. Quando nessun lotto è ammissibile a D-1, un dividendo o un interesse va ai lotti
che il broker pagatore deteneva alla fine dell'**ultimo giorno in cui ne aveva**, con gli stessi pesi, se il pagamento
arriva al massimo 90 giorni dopo quel giorno. Più indietro si tratta più spesso di un errore nei dati, come un asset
sbagliato, che di un pagamento in ritardo.

!!! example "Un dividendo pagato dopo la vendita"

    Stacco il 10 marzo, tutto venduto il 20 marzo, 40,00 € pagati il 5 aprile. Il 4 aprile non c'è nessun lotto. Alla
    fine del 19 marzo il lotto A aveva 10 quote e il lotto B 30: ad A vanno 10,00 €, a B 30,00 €.

!!! info "Nessun lotto ammissibile"

    Se nessun lotto è ammissibile a D-1 presso il broker pagatore, né in un giorno dei 90 prima del pagamento, il reddito viene conservato come **reddito orfano a livello di asset**: mai scartato, mai assegnato al lotto sbagliato.

!!! tip "Regola di conservazione"

    Gli importi allocati ai lotti ricompongono esattamente il totale dell'evento di reddito convertito. Il reddito è distribuito, non creato.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="Modale di dettaglio del lotto — la riga Reddito dell'Asset mostra il dividendo/interesse pro quota allocato a questo lotto specifico, insieme al badge Stimato al Costo quando il valore corrente del lotto è stimato al costo">
</div>

La riga **Reddito dell'Asset** del modale di dettaglio del lotto è esattamente $\text{Income}_i$ della formula sopra — la quota pro rata ricevuta da questo lotto specifico. Quando il valore corrente del lotto è stimato al costo — il suo asset non ha alcun prezzo alla data finale —, lo stesso modale mostra anche il badge **Stimato al Costo** della sezione precedente.

