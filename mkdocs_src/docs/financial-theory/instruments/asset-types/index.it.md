# 📊 Tipi di asset

Gli strumenti differiscono nel mondo reale — come sono prezzati, se generano reddito, come sono
tassati — e le pagine di dettaglio qui sotto coprono queste differenze. In LibreFolio ogni asset porta
esattamente un **tipo di asset**, e il tipo è una **classificazione** letta in tre punti: sceglie
l'icona e l'etichetta che vedi, decide dove l'asset viene conteggiato nei grafici di
[allocazione](../../portfolio-theory/asset-allocation.md), e dà il nome al bucket in cui l'asset
ricade quando uno [scenario di stress](../../technical-analysis/risk-metrics/hypothetical-shock.md)
sottopone il portafoglio a shock per classe di asset. `INDEX` è, inoltre, l'unico tipo che non accetta
transazioni.

La tassonomia ha **due livelli**. La maggior parte dei tipi è autosufficiente; due di essi — **ETF** e
**Crowdfunding** — sono **famiglie**, i cui membri dichiarano anche cosa *contiene* lo strumento.

---

## 📋 Tipi di base {: #base-types }

| | Tipo | Codice | Descrizione | |
|:---:|:---|:---|---|:---:|
| ![](../../../static/icons/asset-types/stock.png){: width="32" } | **Azione** | `STOCK` | Azioni di una singola società. I prezzi sono in genere ottenuti dalle borse pubbliche. | [📖](stocks.md) |
| ![](../../../static/icons/asset-types/etf.png){: width="32" } | **ETF** | `ETF` | Exchange Traded Fund a contenuto misto o non dichiarato (bilanciato, multi-asset) — il membro generico della [famiglia ETF](#etf-family). | [📖](etfs.md) |
| ![](../../../static/icons/asset-types/bond.png){: width="32" } | **Obbligazione** | `BOND` | Titoli a reddito fisso che rappresentano un prestito a un mutuatario (governativo o societario). | [📖](bonds.md) |
| ![](../../../static/icons/asset-types/crypto.png){: width="32" } | **Cripto** | `CRYPTO` | Valute digitali e token (Bitcoin, Ethereum, ecc.). | [📖](crypto.md) |
| ![](../../../static/icons/asset-types/fund.png){: width="32" } | **Fondo** | `FUND` | Fondi comuni di investimento e altri fondi di investimento a gestione professionale. | [📖](mutual-fund.md) |
| ![](../../../static/icons/asset-types/crowdfunding.png){: width="32" } | **Crowdfund** | `CROWDFUND` | Prestiti peer-to-peer e di crowdfunding business, spesso valutati tramite pagamenti di interessi programmati — il membro generico della [famiglia Crowdfunding](#crowdfunding-family). | [📖](real-estate.md) |
| ![](../../../static/icons/asset-types/hold.png){: width="32" } | **Asset detenuto** | `HOLD` | Asset senza valorizzazione automatica di mercato: arte, oggetti da collezione, quote di società non quotate. | — |
| ![](../../../static/icons/asset-types/commodity.png){: width="32" } | **Materie prime** | `COMMODITY` | Beni fisici e le loro esposizioni dirette: oro, petrolio, prodotti agricoli. | [📖](commodities.md) |
| ![](../../../static/icons/asset-types/real-estate.png){: width="32" } | **Immobiliare** | `REAL_ESTATE` | Esposizione immobiliare: REIT e altri veicoli immobiliari quotati. | [📖](real-estate.md#three-ways-to-hold-property) |
| ![](../../../static/icons/asset-types/index.png){: width="32" } | **Indice** | `INDEX` | Indici di mercato (S&amp;P 500, MSCI World) usati come benchmark di riferimento — non direttamente negoziabili, quindi non sono ammesse transazioni. | [📖](index-benchmark.md) |
| ![](../../../static/icons/asset-types/other.png){: width="32" } | **Altro** | `OTHER` | Qualsiasi asset non descritto dai tipi precedenti. | [📖](other.md) |

Un tipo è **un'etichetta per asset**: un ETF bilanciato è conteggiato per intero sotto `ETF`, mai
suddiviso nelle sue componenti azionarie e obbligazionarie. Guardare *attraverso* uno strumento è
compito delle sue distribuzioni settoriali e geografiche, non del suo tipo.

---

## 🧬 Famiglie e sottotipi {: #families-and-subtypes }

Un sottotipo risponde a una sola domanda: **quale tipo di base contiene questo strumento?** Il secondo
livello quindi non è una tassonomia parallela — *è* l'insieme dei tipi di base, visto attraverso un
wrapper. Il membro generico di ogni famiglia (`ETF`, `CROWDFUND`) resta una scelta valida a sé stante:
è il residuo per contenuti misti o non dichiarati, e il menu dei tipi lo elenca per primo nella sua
famiglia, con un suggerimento che lo spiega.

L'icona di un sottotipo è l'icona della sua famiglia con un piccolo disco nell'angolo — una
**pastiglia** — che ne mostra il contenuto: il contenitore dice cosa lo strumento *è*, la pastiglia
cosa *contiene*. La pastiglia è l'icona del tipo di base contenuto nel sottotipo; l'ETF monetario, che
non contiene alcun tipo di base, prende in prestito l'icona della liquidità. Ovunque LibreFolio disegni
l'icona del tipo, un sottotipo mostra la sua icona composta — un asset con un'icona personalizzata
mantiene la propria.

### ![](../../../static/icons/asset-types/etf.png){: width="24" style="vertical-align: middle;" } Famiglia ETF {: #etf-family }

| | Tipo | Codice | Contiene | Confluisce in |
|:---:|:---|:---|:---|:---|
| ![](../../../static/icons/asset-types/etf.png){: width="32" } | **ETF** | `ETF` | Contenuto misto o non dichiarato — il membro generico | `ETF` (se stesso) |
| ![](../../../static/icons/asset-types/etf-stock.png){: width="32" } | **ETF azionario** | `ETF_STOCK` | Azioni | `STOCK` |
| ![](../../../static/icons/asset-types/etf-bond.png){: width="32" } | **ETF obbligazionario** | `ETF_BOND` | Obbligazioni | `BOND` |
| ![](../../../static/icons/asset-types/etf-commodity.png){: width="32" } | **ETF su materie prime** | `ETF_COMMODITY` | Materie prime | `COMMODITY` |
| ![](../../../static/icons/asset-types/etf-real-estate.png){: width="32" } | **ETF immobiliare** | `ETF_REAL_ESTATE` | Immobiliare | `REAL_ESTATE` |
| ![](../../../static/icons/asset-types/etf-crypto.png){: width="32" } | **ETF cripto** | `ETF_CRYPTO` | Asset cripto | `CRYPTO` |
| ![](../../../static/icons/asset-types/etf-liquidity.png){: width="32" } | **ETF monetario** | `ETF_MONETARY` | Strumenti del mercato monetario | `ETF_MONETARY` (se stesso — vedi [sotto](#two-views-of-one-instrument)) |

Lo strumento in sé è descritto nella pagina [ETF](etfs.md).

### ![](../../../static/icons/asset-types/crowdfunding.png){: width="24" style="vertical-align: middle;" } Famiglia Crowdfunding {: #crowdfunding-family }

| | Tipo | Codice | Contiene | Confluisce in |
|:---:|:---|:---|:---|:---|
| ![](../../../static/icons/asset-types/crowdfunding.png){: width="32" } | **Crowdfund** | `CROWDFUND` | Prestiti P2P e business — il membro generico | `CROWDFUND` (se stesso) |
| ![](../../../static/icons/asset-types/crowdfunding-real-estate.png){: width="32" } | **Crowdfunding immobiliare** | `CROWDFUND_REAL_ESTATE` | Prestiti garantiti da progetti immobiliari | `REAL_ESTATE` |

Entrambi sono descritti nella pagina [P2P / Crowdfunding](real-estate.md).

---

## ⚖️ Due viste di un solo strumento {: #two-views-of-one-instrument }

I due livelli rispondono a due domande diverse, e LibreFolio li tiene separati.

- **La vista del contenitore** — *che tipo di strumento è?* — è la famiglia. Il menu dei tipi
  raggruppa per famiglia, l'icona mantiene la forma della famiglia, e l'etichetta dice *ETF
  azionario*: quello è lo strumento che possiedi davvero.
- **La vista del contenuto** — *a cosa sono esposto?* — è la confluenza verso il tipo di base: un
  sottotipo appartiene al tipo di base che contiene. Un ETF azionario e un'azione sono entrambi
  esposizione azionaria, e alla domanda *sono diversificato quanto credo?* il wrapper non dice nulla.

Formalmente, sia $c$ la mappa che porta ogni sottotipo al tipo di base che contiene, e ogni altro
tipo — membri generici e `ETF_MONETARY` inclusi — in se stesso. Il peso di una classe di contenuto $k$
è allora

$$
W_k = \sum_{i \,:\, c(\tau_i) = k} w_i
$$

dove $\tau_i$ è il tipo della posizione $i$ e $w_i$ il suo peso nel portafoglio. La stessa somma
calcolata sulla mappa delle famiglie invece che su $c$ — ogni sottotipo ETF in `ETF`,
`CROWDFUND_REAL_ESTATE` in `CROWDFUND`, ogni altro tipo in se stesso — dà il peso di ciascuna
famiglia, la controparte nella vista del contenitore.
Il badge del tipo segue la famiglia, non il contenuto: un badge *ETF azionario* ha il blu della
famiglia ETF, e un piccolo punto al suo interno mostra cosa contiene il fondo. Come la
dashboard presenta l'allocazione per tipo è descritto nel
[Pannello di allocazione](../../../user/dashboard/charts/allocation-panel.md).

Due eccezioni meritano ciascuna una frase:

- **`ETF_MONETARY` confluisce in se stesso.** Un fondo del mercato monetario non ha un tipo di base in
  cui confluire: la cassa è un saldo di conto, non un asset che viene acquistato, quindi non è un
  tipo di asset. `ETF` seppellirebbe il fondo tra i fondi misti, e *Liquidità* non è affatto un tipo
  di asset — è il bucket di allocazione in cui LibreFolio conteggia separatamente il tuo saldo di
  cassa. Nella vista del contenuto l'ETF monetario è quindi una classe a sé; il suo badge mantiene il
  colore della famiglia ETF, e il suo punto ha il colore della liquidità.
- **`CROWDFUND_REAL_ESTATE` ha due risposte.** Nella vista del contenuto contiene attività immobiliari
  e appartiene alla classe Immobiliare; negli scenari di stress subisce lo shock come il prestito che è.

---

## 🌪️ I tipi negli scenari di stress {: #types-in-stress-scenarios }

Uno scenario di stress che sottopone il portafoglio a shock per classe di asset tratta ogni codice come
un **bucket a sé** — lì un sottotipo non viene mai accorpato alla sua classe di contenuto. Nei valori
predefiniti dei due scenari integrati per classe di asset, *Equity crash* e *Global risk-off*, ogni
sottotipo ETF porta esattamente lo shock del tipo di base che contiene, mentre il generico `ETF`
mantiene uno shock misto proprio, perché il suo contenuto non è dichiarato; `ETF_MONETARY` non subisce
shock.

L'unica deviazione deliberata è `CROWDFUND_REAL_ESTATE`, che si muove come `CROWDFUND` e non come
`REAL_ESTATE`: un prestito di crowdfunding è illiquido e non è mark-to-market, e il suo rischio è un
default che arriva in ritardo. Il ragionamento, e il suo limite noto, sono nella pagina
[P2P / Crowdfunding](real-estate.md#in-stress-scenarios).

Ogni shock di bucket di questi scenari è modificabile, e un bucket lasciato non configurato subisce
uno shock pari a zero — vedi [Shock ipotetico](../../technical-analysis/risk-metrics/hypothetical-shock.md#what-you-did-not-configure).

---

## 🔗 Correlati

- 💸 **[Tipi di transazione](../transaction-types/index.md)** — Operazioni che influenzano il tuo portafoglio
- 📅 **[Eventi sugli asset](../asset-events/index.md)** — Azioni societarie che influenzano i prezzi degli asset
- 💰 **[Tassazione](../../fundamentals/taxation.md)** — Implicazioni fiscali per classe di asset
- 🧭 **[Allocazione degli asset](../../portfolio-theory/asset-allocation.md)** — Distribuire il capitale tra le classi di asset
- ⚡ **[Shock ipotetico](../../technical-analysis/risk-metrics/hypothetical-shock.md)** — Come vengono applicati gli shock ai bucket per classe di asset
