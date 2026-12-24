# 🗓️ Calendario delle cedole

Quando pagano le tue obbligazioni, quanto, e i soldi sono arrivati? La scheda **Calendario delle cedole**, in fondo alla
**Panoramica** della Dashboard, riunisce le cedole di tutte le tue obbligazioni.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-months" alt="La scheda Calendario delle cedole nella vista Per mese: in alto Incassato nel periodo, Attesi nei prossimi 12 mesi e Prossima cedola, poi una barra per mese, piena per le cedole incassate, vuota per quelle attese e tratteggiata per una ancora da fissare, e la tabella dei giorni di pagamento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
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

Una barra per mese, fino all'ultima scadenza: quanto entra, e quando. Una barra piena è denaro incassato, una vuota è
denaro atteso, una tratteggiata è una cedola il cui importo è ancora da fissare. Una barra vuota in un mese passato è
una cedola che doveva arrivare e non ha un incasso registrato.

## 📏 Per obbligazione {: #by-bond }

Una linea per obbligazione, dal suo primo giorno di interessi alla scadenza: quale obbligazione paga, e da quando è tua.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="coupons-bonds" alt="La scheda Calendario delle cedole nella vista Per obbligazione: una linea per obbligazione, spessa nel tratto in cui è tua, con una tacca per cedola (incassata, attesa, non registrata, da fissare), una tacca alla scadenza e il segno di oggi, poi la tabella dei giorni di pagamento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La linea è spessa nel tratto in cui l'obbligazione è tua. Una cedola pagata fuori da quel tratto non era tua: la leggi
sulla linea, ma non ha una riga nella tabella.

---

## 📋 I giorni di pagamento {: #payment-days }

La tabella elenca ogni cedola delle tue obbligazioni dall'inizio dell'intervallo di date alla scadenza, e si apre sulla
prossima. **Nominale tuo** è quanto avevi all'inizio del giorno di pagamento; per una cedola futura, quanto hai oggi.
L'importo atteso ne deriva.

!!! example "Da 100 al tuo nominale"

    Hai 5.000 di nominale di un'obbligazione che paga 2,00 per 100, due volte l'anno. Ogni riga riporta **Atteso, lordo
    100,00 EUR**. Quando la cedola arriva con 26,00 EUR di imposta collegata, **Incassato** riporta 100,00 EUR e, sotto,
    *netto 74,00 EUR*.

Gli importi di una riga sono nella valuta dell'obbligazione. Le cifre in alto e le barre sono nella valuta della
Dashboard. Il **premio fedeltà** di un'obbligazione, pagato alla scadenza, è nella riga dell'ultima cedola. Il
rimborso del capitale non è una cedola: non è in nessuna riga e in nessun totale.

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
| *mancano: la quantità in valore nominale* | L'obbligazione non ha il prezzo per 100 (**Unità per singolo prezzo** nel [modulo dell'asset](../assets/create-edit/index.md)), quindi la sua quantità non si può leggere come nominale. Se il suo prezzo è per 100, correggi quel campo. |
| *… non ha trovato la sua cedola* | Un interesse del periodo è troppo lontano da ogni giorno di pagamento. Imposta il suo **Evento Collegato**, come sopra. |
| *Mancano i cambi …* | Le cedole che usano quei cambi restano fuori dai totali. [Sincronizza la coppia](../fx/sync.md). |

---

## 🔗 Correlati

- 👤 **[Le cedole nel profilo di un'obbligazione](../assets/detail/profile/index.md#coupons)**: il calendario per 100 di nominale, e i dati che gli servono
- 📊 **[Dashboard](index.md)**: l'intervallo di date, la valuta e il filtro broker che la scheda segue
- 💸 **[Dividendo e interesse](../../financial-theory/instruments/transaction-types/dividend-interest.md)**: la transazione che registra una cedola
