# 💰 Dividendo

Un **dividendo** è una distribuzione in contanti pagata da una società (o da un fondo) ai propri azionisti, che rappresenta una quota degli utili della società.

---

## 📖 Definizione

I dividendi sono pagamenti periodici effettuati con gli utili di una società ai suoi azionisti. In genere vengono pagati trimestralmente (comune negli Stati Uniti) oppure semestralmente/annualmente (comune in Europa). Anche gli ETF distribuiscono i dividendi raccolti dalle loro posizioni sottostanti.

**Date chiave** nel ciclo di vita del dividendo:

| Data | Significato |
|------|---------|
| **Data&nbsp;di&nbsp;dichiarazione** | Il consiglio di amministrazione annuncia l'importo del dividendo e le date |
| **Data&nbsp;ex-dividendo** | Primo giorno di negoziazione in cui gli acquirenti NON ricevono il dividendo. Il prezzo delle azioni tende a scendere dell'importo del dividendo all'apertura del mercato. |
| **Data&nbsp;di&nbsp;registrazione** | La società verifica chi possiede le azioni (di solito 1-2 giorni dopo la data ex-dividendo) |
| **Data&nbsp;di&nbsp;pagamento** | La liquidità viene accreditata sui conti degli azionisti |

---

## 📉 Impatto sul prezzo di mercato

Alla **data ex-dividendo**, il prezzo delle azioni teoricamente scende dell'**importo esatto del dividendo**. Ciò avviene perché i nuovi acquirenti in tale data non riceveranno il pagamento imminente.

!!! example "Esempio"

    Il titolo **Apple (AAPL)** viene scambiato a $180,00. Il titolo va ex-dividendo con un dividendo trimestrale di $0,25.

    - **Alla chiusura precedente alla data ex-dividendo**: $180,00
    - **Apertura alla data ex-dividendo** (teorica): $179,75
    - **Differenza**: −$0,25 (= importo del dividendo)

    In pratica, le forze di mercato possono far sì che il prezzo di apertura effettivo sia diverso da quello teorico, ma la borsa **rettifica al ribasso il prezzo di riferimento di esattamente $0,25**.

---

## 📊 Effetto sul rendimento totale

Sebbene il prezzo scenda dell'importo del dividendo, il **rendimento totale** (variazione di prezzo + dividendi ricevuti) rimane neutro al momento del pagamento. Nel tempo, i dividendi reinvestiti generano un effetto composto significativo.

$$
\text{Total Return} = \frac{P_{\text{end}} - P_{\text{start}} + \sum D_i}{P_{\text{start}}}
$$

Dove $D_i$ rappresenta ciascun pagamento di dividendo ricevuto durante il periodo di detenzione.

---

## 🔢 Rendimento da dividendi

Il **rendimento da dividendi** esprime il dividendo annuale come percentuale del prezzo corrente delle azioni:

$$
\text{Dividend Yield} = \frac{\text{Annual Dividends per Share}}{\text{Current Price per Share}} \times 100\%
$$

!!! tip "Intervalli tipici"

    - Azioni di crescita: 0–1%
    - Società mature: 2–4%
    - Alto rendimento / REIT: 4–8%+

---

## 🧮 Come LibreFolio gestisce i dividendi

LibreFolio conserva due record correlati per un dividendo:

- **L'evento dell'asset `DIVIDEND`** (ciò che l'asset ha pagato): **Data** (la data dell'evento, normalmente la data ex-dividendo), **Valore** = il pagamento in contanti per azione, nella sua **valuta** di pagamento (ad es., USD, EUR).
- **La transazione di portafoglio `DIVIDEND`** (ciò che hai ricevuto): **Data** = la data di negoziazione (il giorno in cui è stata effettuata l'operazione), **Importo in contanti** = il totale ricevuto (sempre positivo), nella valuta di pagamento, e `quantity = 0`. Richiede un asset.

Una transazione può essere collegata all'evento dell'asset tramite `asset_event_id`. Il collegamento non viene mai creato automaticamente: una transazione e un evento corrispondono quando hanno lo stesso asset e la stessa data, e l'elenco di riconciliazione degli eventi mostra le transazioni non collegate con i relativi eventi candidati.

### La differenza contabile: dividendo vs. interesse
È fondamentale distinguere tra una transazione di **Dividendo** e una di **Interesse** a livello di database:

1. **Dividendo (basato su azioni)**: Nel monitoraggio del portafoglio a partita doppia, un dividendo rappresenta un afflusso di cassa (`cash.amount > 0`) generato dal possesso di azioni di uno specifico asset azionario. Il numero di azioni possedute alla data ex-dividendo è costante — nessuna nuova azione viene aggiunta o rimossa durante questo pagamento in contanti. Pertanto, la transazione nel database richiede `quantity = 0` per evitare doppi conteggi o per non gonfiare il saldo azionario. Il numero di azioni che ha generato il pagamento non viene memorizzato: un importatore che trova una quantità diversa da zero su una riga di dividendo la scarta e genera un avviso. La descrizione è costituita solo da note in testo libero.
2. **Interesse (basato su debito/rendimento)**: Un pagamento di interessi rappresenta il rendimento su debito o depositi in contanti (ad es., conti di risparmio o cedole obbligazionarie). A differenza dei dividendi, gli interessi non richiedono strettamente l'esistenza di un asset azionario sottostante (l'asset è facoltativo).

Per gli **asset con prezzo di mercato** (Yahoo Finance, justETF), gli eventi di dividendo sono informativi — spiegano il gap di prezzo alla data ex-dividendo ma non modificano il prezzo scaricato. Per gli asset di **investimento programmato**, il ruolo equivalente è svolto dagli **eventi di interesse (cedola)**, che il motore genera automaticamente a ogni data di scadenza e che sono parte integrante del modello di prezzo; il provider di **investimento programmato** non genera mai eventi di dividendo.

---

## 🔗 Correlati

- 📅 **[Panoramica degli eventi dell'asset](index.md)** — Tutti i tipi di evento
- 💸 **[Tipi di transazione](../transaction-types/index.md)** — Come i dividendi compaiono nelle transazioni di portafoglio
- 📈 **[Rendimenti e tassi di crescita](../../fundamentals/returns.md)** — Rendimento totale inclusi i dividendi
