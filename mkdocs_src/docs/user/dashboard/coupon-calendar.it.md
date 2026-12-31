# 🗓️ Calendario delle cedole

Quando pagano le tue obbligazioni, quanto, e i soldi sono arrivati? La scheda **Calendario delle cedole**, in fondo alla
**Panoramica** della Dashboard, riunisce le cedole di tutte le tue obbligazioni.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-months" alt="La scheda Calendario delle cedole nella vista Per mese: in alto Incassato nel periodo, Attesi nei prossimi 12 mesi e Prossima cedola, poi una barra per mese, piena per le cedole incassate, chiara per quelle attese, e la tabella dei giorni di pagamento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La scheda compare quando hai avuto almeno un asset di tipo **Obbligazione** tra l'inizio dell'intervallo di date e oggi.
La pagina di un broker mostra la stessa scheda per quel solo broker, con gli
[importi interi](../brokers/index.md#broker-page-is-dashboard) invece della tua quota.

---

## ▶️ Leggere le tue cedole {: #read-your-coupons }

1. Nella **Panoramica**, scorri fino a **Calendario delle cedole**.
2. Scegli **Per mese** o **Per obbligazione**. La scheda ricorda la tua scelta.
3. Clicca un mese, o una cedola sulla linea di un'obbligazione: le sue righe si evidenziano nella tabella sotto. Un
   secondo clic annulla la scelta.
4. Clicca una riga della tabella per aprire il [profilo](../assets/detail/profile/index.md#coupons) dell'obbligazione.

---

## 🔢 Le cifre in alto {: #figures }

| Cifra | Cosa ti dice |
|-------|--------------|
| **Incassato nel periodo** | Le cedole che hai incassato, prima delle imposte, tra quelle in pagamento nell'intervallo di date. Sotto, quante del periodo sono *non registrate*. |
| **Attesi nei prossimi 12 mesi, lordo** | Quanto dovrebbero pagare le tue obbligazioni nei 12 mesi dopo la fine dell'intervallo, prima delle imposte. Le cedole ancora da fissare sono contate a parte, non nell'importo. |
| **Prossima cedola** | Il primo giorno di pagamento dalla fine dell'intervallo in poi, i giorni che mancano e la sua obbligazione. |

Una cedola appartiene al suo **giorno di pagamento**, non al giorno in cui il broker la accredita: una cedola del
30 giugno accreditata il 2 luglio conta in giugno.

??? info "Un intervallo di date che finisce nel passato"

    La prossima cedola, i giorni e i 12 mesi si contano dalla fine dell'intervallo, e una riga della scheda lo dice. Gli
    stati sono sempre quelli di oggi. I 12 mesi possono allora contenere cedole che hai già ricevuto: restano
    nell'importo atteso, e *già incassati* mostra quanto ne è arrivato.

---

## 📊 Per mese {: #by-month }

Una barra per mese, fino all'ultima scadenza: quanto entra, e quando. Le sue parti dicono a
che punto è il denaro: piena è incassato, chiara è atteso, a righe con **?** è ancora da fissare, ambra con **!** doveva
arrivare e non ha un incasso registrato.

## 📏 Per obbligazione {: #by-bond }

Una linea per obbligazione, dal suo primo giorno di interessi alla scadenza: quale obbligazione paga, e da quando è tua.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-bonds" alt="La scheda Calendario delle cedole nella vista Per obbligazione: una linea per obbligazione con un binario nel tratto in cui è tua, una capsula per cedola (incassata o attesa), una bandierina alla scadenza e il segno di oggi, poi la tabella dei giorni di pagamento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Un binario segna il tratto in cui l'obbligazione è tua. Una cedola pagata fuori da lì non era tua: è un punto che puoi
leggere, e non ha una riga nella tabella.

Su una linea con le cedole troppo vicine, le capsule si stringono e perdono il segno. Ingrandisci per rivederlo.

---

## 📋 I giorni di pagamento {: #payment-days }

La tabella elenca ogni cedola delle tue obbligazioni dall'inizio dell'intervallo di date alla scadenza, e si apre sulla
prossima. **Nominale tuo** è quanto avevi all'inizio del giorno di pagamento; per una cedola futura, quanto hai oggi.
L'importo atteso ne deriva.

Le righe dell'intervallo di date hanno uno sfondo colorato, lo stesso che l'intervallo ha nel grafico **Per
obbligazione**.

!!! example "Da 100 al tuo nominale"

    Hai 5.000 di nominale di un'obbligazione che paga 2,00 per 100, due volte l'anno. Ogni riga riporta **Atteso, lordo
    100,00 EUR**. Quando la cedola arriva con 26,00 EUR di imposta collegata, **Incassato** riporta 100,00 EUR e, sotto,
    *netto 74,00 EUR*.

Un'imposta in un'altra valuta viene convertita in quella della cedola al cambio del giorno in cui la cedola è arrivata:
100,00 USD con 12,50 EUR di imposta, a 1,10, sono *netto 86,25 USD*. Senza quel cambio la riga riporta il lordo e nessun
netto.

Gli importi di una riga sono nella valuta dell'obbligazione. Le cifre in alto e le barre sono nella valuta della
Dashboard. Il rimborso del capitale non è una cedola: non è in nessuna riga e in nessun totale.

### 🎁 Il premio fedeltà {: #loyalty-bonus }

Il **premio fedeltà** di un'obbligazione, pagato alla scadenza, è nella riga dell'ultima cedola. Spetta solo a chi tiene
il titolo dall'emissione alla scadenza.

L'importo atteso per te lo conta sul nominale che hai tenuto senza interruzioni dalla data di godimento: il più basso
che avevi alla fine di un giorno. Quando non coincide con il tuo nominale di quel giorno, la riga dice qual è.

!!! example "Il premio su quello che avevi dall'inizio"

    Compri 10.000 di nominale alla data di godimento del titolo, e altri 5.000 un anno dopo. Con un premio fedeltà di
    0,80 per 100, il calendario lo conta su 10.000: 80,00 EUR.

    Le cedole pagate dopo il secondo acquisto contano su 15.000.

??? info "Un titolo ereditato, o spostato tra broker"

    Il calendario può mostrare un premio più basso di quello che ti spetta, perché vede un'interruzione: un'eredità, o
    uno spostamento tra broker con i due movimenti in giorni diversi.

    Nella pagina del broker di arrivo, e quando filtri la Dashboard su di esso, è un'interruzione anche uno spostamento
    fatto in un solo giorno.

### 🚦 Quando una cedola è incassata o attesa {: #states }

| Stato | Quando lo vedi |
|-------|----------------|
| **incassata** | Una transazione **Interesse** di quell'obbligazione corrisponde al giorno di pagamento. |
| **attesa** | Il giorno di pagamento è oggi o più avanti, hai l'obbligazione e l'importo è noto. |
| **solo la data** | Come sopra, ma l'importo è ancora da fissare, come per le prossime cedole di un'obbligazione a tasso variabile. |
| **non registrata** | Il giorno di pagamento è passato, l'obbligazione era tua e nessun interesse gli corrisponde. |

Un interesse corrisponde al giorno di pagamento più vicino, da 3 giorni prima a 15 giorni dopo. Se ha un **Evento
Collegato**, corrisponde al giorno di pagamento più vicino all'evento, per quanto tardi siano arrivati i soldi.

**Una cedola resta *non registrata*?** Aggiungi la transazione **Interesse** con l'obbligazione come asset, oppure
importa il report del broker che la contiene. Se l'interesse c'è già ma è lontano dal giorno di pagamento, aprilo e
imposta il suo [**Evento Collegato**](../transactions/form.md).

---

## 🧩 Quando manca qualcosa {: #missing }

Le righe sotto la tabella nominano ogni obbligazione che il calendario non riesce a contare del tutto:

| La scheda dice | Cosa fare |
|----------------|-----------|
| *senza calendario; mancano: …* | Al profilo dell'obbligazione manca la **Scadenza** o la **Frequenza della cedola**. Clicca **Apri il profilo** e [aggiungile](../assets/detail/profile/index.md#coupons-missing). |
| *importi per te non calcolabili; mancano: …* | Le date ci sono, gli importi no. Clicca **Apri il profilo** e [aggiungi i dati che nomina](../assets/detail/profile/index.md#coupons-missing). |
| *premio fedeltà non contato negli importi attesi: manca la data di godimento* | Le cedole sono contate, il premio no. Clicca **Apri il profilo** e aggiungi la [**Data di godimento**](../assets/detail/profile/index.md#coupons-missing). |
| *mancano: la quantità in valore nominale* | L'obbligazione non ha il prezzo per 100 (**Unità per singolo prezzo** nel [modulo dell'asset](../assets/create-edit/index.md)), quindi la sua quantità non si può leggere come nominale. Se il suo prezzo è per 100, correggi quel campo. |
| *… non ha trovato la sua cedola* | Un interesse del periodo è troppo lontano da ogni giorno di pagamento. Imposta il suo **Evento Collegato**, come sopra. |
| *Mancano i cambi …* | Le cedole che usano quei cambi restano fuori dai totali. Se manca solo il cambio di un'imposta, manca il netto. [Sincronizza la coppia](../fx/sync.md). |

---

## 🔗 Correlati

- 👤 **[Le cedole nel profilo di un'obbligazione](../assets/detail/profile/index.md#coupons)**: il calendario per 100 di nominale, e i dati che gli servono
- 📊 **[Dashboard](index.md)**: l'intervallo di date, la valuta e il filtro broker che la scheda segue
- 💸 **[Dividendo e interesse](../../financial-theory/instruments/transaction-types/dividend-interest.md)**: la transazione che registra una cedola
