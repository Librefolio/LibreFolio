# ![](../../../static/icons/transactions/reward.png){: width="32" style="vertical-align: middle;" } Premio

Un **Premio** registra le unità di un asset che ricevi come pagamento in natura: staking di criptovalute, un airdrop, un'azione gratuita da una
piattaforma. Non si muove denaro. Le unità arrivano, e il loro valore il giorno in cui arrivano è **reddito**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-reward" alt="Il modulo della transazione con il tipo REWARD selezionato"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔑 Proprietà principali

| Proprietà | Valore |
|----------|-------|
| **Codice** | `REWARD` |
| **Effetto sulla liquidità** | Nessuno: un premio non movimenta liquidità |
| **Effetto sull'asset** | Obbligatorio, una quantità positiva: le unità ricevute |
| **Valore al ricevimento** | Obbligatorio: il valore di **una** unità il giorno in cui è stata ricevuta, nella valuta che scegli |
| **Reddito** | Sì: quantità × valore al ricevimento |

---

## 📊 Quando usarlo

Usa un Premio quando delle unità di un asset ti arrivano senza che tu le paghi:

- **Premi di staking**: una rete proof-of-stake o un exchange ti paga nuovi token per quelli che metti in staking.
- **Airdrop**: un progetto invia token al tuo wallet.
- **Azioni promozionali**: un broker ti regala un'azione gratuita quando apri un conto.
- **Cashback della carta pagato in un token**: il cashback arriva come unità, non in contanti.

Un pagamento in **contanti** per un asset che possiedi è un [Dividendo o interesse](dividend-interest.md), non un Premio. Le unità che
arrivano senza un valore proprio — uno split, un trasferimento da un altro broker — sono una
[Rettifica](adjustment.md) o un [Trasferimento asset](transfer.md).

---

## 💰 Che cosa significa un Premio

Un Premio di $q$ unità valutate $v$ per unità si legge come **due cose che accadono nello stesso giorno**: un dividendo di valore
$V$, immediatamente reinvestito nell'acquisto delle stesse unità allo stesso valore.

$$
V = q \times v
$$

| Effetto | Valore |
|--------|-------|
| **Reddito** | $+V$, come un dividendo: conta nel reddito e nel rendimento del periodo |
| **Nuovo lotto** | $q$ unità a un costo di $V$, datate il giorno del premio |
| **Liquidità** | Invariata: il «dividendo» e l'«acquisto» si annullano |
| **Capitale investito** | Invariato: non hai immesso nuovo denaro |

Quindi un premio aumenta il valore del tuo portafoglio **per un importo pari al suo reddito**, non per un deposito: il rendimento del periodo lo include.
Quando in seguito vendi le unità, la plusvalenza o la minusvalenza è misurata rispetto a $v$, il valore al ricevimento, che diventa il loro costo.

!!! note "Il reddito è una misura del rendimento, non un dato fiscale"

    LibreFolio registra il valore al ricevimento come reddito perché è ciò che il premio ti ha fatto guadagnare. Se e come viene
    tassato dipende dal tuo Paese: in alcuni un premio è tassato quando viene ricevuto; in altri solo quando le unità sono
    vendute, oppure con un costo pari a zero. Verifica le regole che si applicano a te.

---

## 🧾 Il valore al ricevimento {: #the-value-on-receipt }

Il valore è per **singola unità**, non per il totale: LibreFolio lo moltiplica per la quantità.

- **Nel modulo della transazione**, LibreFolio lo suggerisce dalla cronologia dei prezzi memorizzata per l'asset: la chiusura del
  giorno stesso del premio, per unità, nella valuta del prezzo. Non è mai la chiusura di un altro giorno: finché lasci il suggerimento così com'è,
  esso segue la data e l'asset, e un giorno senza prezzo memorizzato svuota il campo. Puoi modificarlo ogni volta che la
  piattaforma mostra un altro valore: il tuo valore resta, e il link **Usa la chiusura del …** sotto il campo riporta la chiusura di
  quel giorno.
- **Da un'importazione**, il valore proviene dal file quando la piattaforma lo scrive (per esempio il `Subtotal` di Coinbase,
  il `Native Amount` di Crypto.com, il prezzo per azione di Freetrade). Quando il file non ha un valore (Bitvavo, CoinTracking,
  il CSV generico), ogni premio ne attende uno: nel workspace bulk, **Riempi dallo storico prezzi** scrive la chiusura di
  quello stesso giorno per tutti in una volta, e un giorno senza prezzo memorizzato viene lasciato a te.

Un valore di `0` è un valore: un airdrop senza ancora un mercato viene ricevuto a zero, e la sua vendita successiva è tutta plusvalenza.

---

## 🔬 I premi nell'analisi dei lotti

Per impostazione predefinita ogni premio apre **il proprio lotto**, datato il giorno del premio, al suo valore al ricevimento. Il reddito è
attribuito ai lotti che già possedevi il giorno prima, come quello di un dividendo.

Il pannello dei lotti offre anche una seconda vista, **Premi nei lotti** (nel selettore **Premi a parte** / **Premi nei lotti**, mostrata quando l'ambito contiene un Premio). Risponde a una domanda diversa: «quanto mi sono
davvero costate le unità che ho comprato, contando i premi che hanno prodotto?»

- Le unità di ogni premio **si uniscono ai lotti che il broker deteneva alla chiusura del giorno precedente**, in proporzione alla loro dimensione,
  senza costo e senza una data propria.
- Ogni lotto cresce e il suo costo medio per unità diminuisce; nulla viene registrato come reddito.
- Quando il broker non deteneva alcun lotto di quell'asset il giorno prima (un airdrop di un nuovo token), il premio mantiene un lotto proprio
  a costo zero, e una nota informativa lo segnala.

Le due viste non cambiano mai le tue transazioni: il selettore cambia solo come il pannello le legge, e torna alla
prima vista quando apri un altro asset o cambi i broker.

---

## 🔗 Correlati

- 💰 **[Dividendo e interesse](dividend-interest.md)** — Reddito ricevuto in contanti
- 🧮 **[Rettifica](adjustment.md)** — Unità aggiunte o rimosse senza reddito
- 🪙 **[Crypto](../asset-types/crypto.md)** — Il tipo di asset in cui i premi di staking sono più comuni
- 💰 **[Tassazione](../../fundamentals/taxation.md)** — Implicazioni fiscali delle transazioni
