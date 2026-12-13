# ![](../../../static/icons/asset-types/crypto.png){: width="32" style="vertical-align: middle;" } Criptovalute

Le **criptovalute** sono asset digitali che utilizzano la tecnologia crittografica per transazioni sicure su reti blockchain decentralizzate. Operano indipendentemente dai sistemi bancari tradizionali.

---

## 🔑 Caratteristiche principali

| Proprietà | Dettaglio |
|----------|--------|
| **Codice in LibreFolio** | `CRYPTO` |
| **Quotazione** | Negoziazione 24/7 sugli exchange crypto (Binance, Coinbase, Kraken, ecc.) |
| **Valuta** | Tipicamente quotate in USD, ma negoziabili contro molte coppie fiat e crypto |
| **Dividendi** | Nessuno per la maggior parte; i token proof-of-stake pagano ricompense di staking in natura, registrate come [Ricompense](../transaction-types/reward.md) |
| **Volatilità** | Significativamente superiore a quella degli asset tradizionali |
| **Provider tipici** | [CoinGecko](../../../user/assets/providers/coingecko.md) (prezzi tramite ID CoinGecko, richiede la chiave API dell'istanza), Yahoo Finance (es. `BTC-USD`), oppure prezzi inseriti manualmente nell'[editor dati](../../../user/assets/detail/data-editor.md) |

---

## 📊 Concetti chiave

### 🔐 Decentralizzazione

A differenza di azioni o obbligazioni, le criptovalute non hanno un emittente centrale. Il valore è determinato esclusivamente dalla domanda e dall'offerta sugli exchange globali.

### 📈 Capitalizzazione di mercato

$$
\text{Capitalizzazione di mercato} = \text{Prezzo attuale} \times \text{Offerta circolante}
$$

La capitalizzazione di mercato è la metrica principale per confrontare gli asset crypto. Bitcoin rappresenta tipicamente il 40-60% della capitalizzazione totale del mercato crypto.

### 🔄 Coppie di negoziazione

Gli asset crypto vengono negoziati in **coppie** (es. BTC/USD, ETH/BTC). LibreFolio traccia ogni crypto come un singolo asset con una valuta di riferimento, usando i [tassi di cambio](../../../user/fx/index.md) per la conversione.

### ⚡ Staking

Alcune criptovalute proof-of-stake (PoS) consentono ai detentori di "fare staking" dei propri token per ottenere ricompense — funzionalmente simili all'[interesse](../asset-events/interest.md) sulle obbligazioni, ma pagate in nuovi token invece che in contanti.

In LibreFolio ogni pagamento è una [**Ricompensa**](../transaction-types/reward.md): i token ricevuti, senza contanti, valorizzati il
giorno in cui arrivano. Quel valore è reddito e diventa il costo dei nuovi token. Gli importatori Coinbase, Crypto.com, Bitvavo e
CoinTracking registrano lo staking in questo modo; quando il file non fornisce alcun valore, il workspace bulk lo ricava dallo
storico dei prezzi del token.

---

## ⚠️ Considerazioni

- **Elevata volatilità**: oscillazioni giornaliere del 5-10% sono comuni
- **Rischio normativo**: le regole variano ampiamente da giurisdizione a giurisdizione e si evolvono rapidamente
- **Trattamento fiscale**: molti Paesi trattano le crypto diversamente dagli asset tradizionali — vedi [Fiscalità](../../fundamentals/taxation.md)
- **Mercati 24/7**: a differenza delle azioni, le crypto non smettono mai di essere negoziate

---

## 🔗 Correlati

- 📈 **[Rendimenti e tassi di crescita](../../fundamentals/returns.md)** — Misurare la performance delle crypto
- 💰 **[Fiscalità](../../fundamentals/taxation.md)** — Considerazioni fiscali specifiche per le crypto
- 📊 **[Volatilità](../../technical-analysis/risk-metrics/volatility.md)** — Misurare il rischio negli asset volatili
