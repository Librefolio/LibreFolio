# 🔌 Provider: ordine nella ricerca e provider attivi

## 🥇 L'ordine dei provider di prezzi nella ricerca {: #provider-order }

Quando crei un asset, la ricerca interroga tutti i provider di prezzi contemporaneamente ed elenca i risultati provider per
provider. Ogni provider dichiara il proprio livello, **premium** (una fonte per cui un'istanza si fa garante, come dati
con licenza) o **community** (il predefinito), e la propria priorità all'interno del livello. I risultati dei provider premium
vengono per primi. Nessuno dei provider forniti con LibreFolio è premium, quindi, senza un provider premium, la ricerca mantiene il suo ordine.

**Dove**: nel `.env` di LibreFolio. Riavvia LibreFolio dopo una modifica: il server riceve le variabili di `.env` quando
si avvia e le applica dalla ricerca successiva.

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_PREMIUM` | _non impostato_ | I provider da considerare premium, per codice, separati da virgole, come `yfinance,justetf`: esattamente questi, qualunque cosa dichiarino. Non impostato: ciò che dichiara ciascun provider. |
| `LIBREFOLIO_ASSET_PROVIDERS_ORDER` | _non impostato_ | I provider da elencare per primi, in questo ordine, per codice, separati da virgole; gli altri seguono nell'ordine dichiarato. I provider premium vengono comunque prima degli altri. Non impostato: ciò che dichiara ciascun provider. |

- I codici dei provider forniti con LibreFolio sono `yfinance`, `justetf`, `borsa_italiana`, `coingecko`, `css_scraper`
  e `scheduled_investment`; un provider che aggiungi ha i propri codici. Maiuscole/minuscole e spazi attorno ai codici non
  contano.
- Un codice che nessun provider ha viene ignorato, e il server lo registra una volta.

---

## 🔌 I provider attivi {: #enabled-providers }

Per impostazione predefinita è attivo ogni provider di prezzi, ogni provider di tassi di cambio e ogni arricchitore (una fonte del profilo dell'asset)
fornito con LibreFolio, o aggiunto ad esso.
Un'istanza può mantenerne solo alcuni: gli altri allora non esistono per essa. Non vengono elencati, non vengono cercati, non
vengono offerti quando assegni un provider a un asset o a una rotta dei tassi di cambio, e le loro impostazioni non vengono mostrate. Un
provider che arriva con un aggiornamento resta disattivato finché non lo elenchi.

**Dove**: nel `.env` di LibreFolio. Riavvia LibreFolio dopo una modifica: il server riceve le variabili di `.env` quando
si avvia.

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` | _non impostato_ | I provider di prezzi da mantenere, per codice, separati da virgole, come `yfinance,justetf`. Non impostato: tutti. |
| `LIBREFOLIO_FX_PROVIDERS_ENABLED` | _non impostato_ | I provider di tassi di cambio da mantenere, per codice, separati da virgole, come `ecb,fed`. Non impostato: tutti. I tassi inseriti manualmente (`MANUAL`) restano sempre. |
| `LIBREFOLIO_ENRICHERS_ENABLED` | _non impostato_ | Gli arricchitori da mantenere, le fonti del profilo dell'asset, per codice, separati da virgole, come `justetf`. Non impostato: tutti. Un asset collegato a uno escluso mantiene il suo collegamento e il suo profilo, e non viene più letto da esso. |

- Maiuscole/minuscole e spazi attorno ai codici non contano. Un codice che nessun provider ha viene ignorato, e il server lo registra una volta.
  Un elenco composto solo da tali codici non lascia alcun provider attivo (tranne `MANUAL`): controlla il log dopo una modifica.
- Nulla viene eliminato. Un asset già assegnato a un provider che escludi mantiene la sua assegnazione e i suoi prezzi
  salvati, e non ne riceve di nuovi. A un provider escluso non vengono mai chiesti tassi di cambio: una coppia prende i suoi tassi dalla sua
  rotta successiva, e questi vengono salvati sotto il nome del provider che li ha forniti.
- Le impostazioni condivise da più provider o arricchitori (come una chiave API) scompaiono con l'ultimo che le legge.
