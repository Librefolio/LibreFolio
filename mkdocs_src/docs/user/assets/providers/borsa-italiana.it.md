# 🇮🇹 Borsa Italiana

**Borsa Italiana** è la borsa valori di Milano, gestita da Euronext. Questo provider legge prezzi, storico dei prezzi
e dettagli degli strumenti dal suo sito web pubblico — non servono account né chiave API.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="provider-borsa-italiana" alt="La sezione Provider della finestra dell'asset con Borsa Italiana scelto"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🔍 Cosa offre

- **Prezzo corrente**: l'ultimo prezzo di mercato. Per un fondo comune, il suo NAV — solo quando riporta la data di oggi.
- **Storico**: apertura, massimo, minimo, chiusura e volume giornalieri. I fondi comuni non hanno una serie storica: ogni NAV
  viene salvato alla propria data, quindi lo storico cresce dal giorno in cui aggiungi il fondo.
- **Ricerca**: per nome o ISIN. Ogni strumento compare due volte, 🇮🇹 e 🇬🇧 — oppure solo nella tua
  [lingua preferita](#preferred-language): la bandierina imposta la lingua del suo nome e della
  descrizione. Gli indici sono esclusi, poiché non puoi acquistarli. Nessun risultato?
  LibreFolio cerca anche una pagina Borsa Italiana corrispondente sul web, a meno che il tuo amministratore
  non abbia disattivato questa opzione.
- **Dettagli**: nome, tipo e valuta; il ticker per le azioni; l'ISIN per i fondi. La descrizione,
  il settore e il paese, nonché le cedole e la scadenza di un'obbligazione, sono i
  [dati di profilo](../detail/profile/index.md) dell'asset, che l'arricchitore Borsa Italiana
  legge dalle stesse pagine.

Copre ciò che Borsa Italiana quota — azioni italiane, ETF ed ETC (ETFplus), obbligazioni (MOT,
ExtraMOT, EuroTLX) e fondi chiusi (MIV) — oltre a fondi comuni e SICAV.

## 💱 Valuta e tipo

- **Valuta**: è quella in cui Borsa Italiana quota i prezzi: EUR per gli ETF e gli ETC su ETFplus,
  anche quando il fondo stesso è denominato in USD; USD per un'obbligazione scambiata in dollari su EuroTLX. Se
  LibreFolio non riesce a leggerla, lascia la tua valuta così com'è — controllala prima di salvare.
- **Tipo**: gli ETF arrivano come semplice **ETF**, mentre gli ETC e gli ETN (l'unica etichetta "ETC/ETN" del sito)
  arrivano come **Commodity ETF**, un'approssimazione per un ETN su un indice o una valuta. Se sai
  cosa detiene il fondo, affinalo (ad esempio **Equity ETF**): un successivo
  [controllo rispetto ai dati del provider](../create-edit/provider.md#provider-data-comparison) mantiene la tua scelta.

## ✏️ Configuralo

**Cerca online** compila tutto. Per configurare il provider manualmente, apri l'asset con
**Modifica** (✏️) — oppure **+ Aggiungi asset** per uno nuovo — ed espandi **Assegnazione provider**:

1. Scegli **Borsa Italiana** come **Provider**.
2. Digita l'**ISIN** dello strumento, ad esempio `IT0003128367` (ENEL). Ogni pagina dello strumento su
   [borsaitaliana.it](https://www.borsaitaliana.it) lo mostra.
3. Scegli la **Lingua**: 🇬🇧 Inglese o 🇮🇹 Italiano.
4. Fai clic su **Verifica configurazione**, quindi salva.

**Cerca online** compila anche le altre tre impostazioni; impostale manualmente solo in questi casi.

??? note "🧾 Codice interno del fondo — per un fondo comune o una SICAV"

    I fondi comuni hanno il prezzo determinato dal codice fondo interno di Borsa Italiana, non dall'ISIN. Trova il fondo su
    [borsaitaliana.it](https://www.borsaitaliana.it/borsa/fondi/ricerca.html) e copia il codice
    dall'indirizzo della sua pagina: in `…/borsa/fondi/dettaglio/2FADB602822.html` il codice è
    `2FADB602822`. Lascia vuoto il campo in tutti gli altri casi.

??? note "🧭 MIC di mercato e piattaforma — quando la pagina dello strumento non si apre"

    Alcuni mercati devono essere indicati esplicitamente. Apri lo strumento su borsaitaliana.it: il codice dopo
    l'ISIN nell'indirizzo della pagina è il **MIC di mercato** — in `…/scheda/US912810TU25-ETLX.html` è
    `ETLX`. La **Piattaforma** serve solo su EuroTLX, dove è `TLX`.

    | Mercato | MIC di mercato | Piattaforma |
    |--------|:---:|:---:|
    | MTA (azioni italiane) | `MTAA` | — |
    | MOT (obbligazioni) | `MOTX` | — |
    | ExtraMOT (obbligazioni) | `XMOT` | — |
    | ETFplus (ETF, ETC) | `ETFP` | — |
    | MIV (fondi chiusi) | `MIVX` | — |
    | EuroTLX (obbligazioni) | `ETLX` | `TLX` |

    Ad esempio, l'obbligazione del Tesoro statunitense `US912810TU25` su EuroTLX funziona quando il **MIC di mercato** è
    `ETLX` e la **Piattaforma** è `TLX`; i suoi prezzi sono in USD.

### 🌐 La tua lingua preferita {: #preferred-language }

Scegli sempre la stessa lingua nella ricerca? Impostala una volta come **Lingua preferita**, sotto **Borsa
Italiana** in **Impostazioni › Plugin**, oppure con **Configura** accanto al provider nella finestra di dialogo dell'asset.
Le tue ricerche mostreranno quindi ogni strumento una sola volta, 🇮🇹 Italiano o 🇬🇧 Inglese. L'opzione **Entrambe le lingue**, quella predefinita, mostra entrambe le lingue, con l'italiano per primo. La ricerca sul sito web avviene allo stesso modo qualunque sia la tua scelta.

È un'impostazione personale: cambia solo le tue ricerche, mai un prezzo o un asset che possiedi già,
e la **Lingua** di un asset configurato manualmente resta a tua scelta. Vedi
[Impostazioni dei plugin](../../settings/plugins/search-preferences.md#search-preferences).

## 🧾 Fondi comuni e NAV

Il NAV di un fondo viene pubblicato una volta al giorno, con un ritardo. LibreFolio salva ogni NAV alla data a cui
si riferisce, mai come prezzo di oggi: finché non arriva il successivo, il fondo viene valutato all'ultimo
prezzo noto — quel NAV, oppure la tua operazione se è più recente.

Il codice del fondo viene conservato in **Altri identificativi**; l'ISIN reale resta l'identificatore principale quando
la pagina del fondo lo mostra.

## ⚠️ Limiti

- LibreFolio distanzia nel tempo le proprie richieste al sito web, quindi la sincronizzazione di molti asset Borsa Italiana può
  richiedere alcuni minuti.
- Un mercato che LibreFolio non è ancora in grado di leggere restituisce un errore che ti chiede di segnalare l'ISIN su
  [GitHub](https://github.com/Librefolio/LibreFolio/issues).

## 🔗 Correlati

- 📋 **[Panoramica asset](../index.md)** — Gestisci la tua libreria di asset
- 🏦 **[Provider asset](./index.md)** — Altre fonti di dati
- 📡 **[justETF](./justetf.md)** — Fonte alternativa per i dati ETF
- 🧩 **[Impostazioni dei plugin](../../settings/plugins/index.md)** — La tua lingua preferita nella ricerca
- 🛠️ **Per sviluppatori: [Provider Borsa Italiana](../../../developer/backend/assets/provider_borsa_italiana.md)** — Richieste, parsing delle pagine e mappatura dei campi
