# <img src="https://www.cnb.cz/export/system/modules/org.opencms.apollo/resources/img/favicon_120.png" alt="" width="32"> Banca Nazionale Ceca (CNB)

Il provider **Banca Nazionale Ceca (CNB)** recupera il fixing dei tassi di cambio della banca centrale, quotati rispetto alla corona ceca (CZK). Oltre alle principali valute, è una fonte quotidiana per le valute dell'Europa centrale, come il fiorino ungherese, lo zloty polacco e il leu rumeno, con uno storico che risale al 1991.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: fixing quotidiano, aggiornato ogni giorno lavorativo ceco
- ✅ **Storico**: dal 1991
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: CZK 🇨🇿
- **Frequenza di aggiornamento**: ogni giorno lavorativo ceco, intorno alle 14:30 ora di Praga
- **Chiave API**: non richiesta (file pubblici)

## 💰 Valute supportate

La CNB fissa circa 30 valute. LibreFolio legge l'elenco dalla banca, quindi segue ciò che la banca pubblica. Tra queste:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, AUD 🇦🇺, CAD 🇨🇦, NZD 🇳🇿
- **Europee/Regionali**: HUF 🇭🇺, PLN 🇵🇱, RON 🇷🇴, DKK 🇩🇰, SEK 🇸🇪, NOK 🇳🇴, ISK 🇮🇸, TRY 🇹🇷
- **Globali / Emergenti**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, MYR 🇲🇾, PHP 🇵🇭, THB 🇹🇭, ILS 🇮🇱, BRL 🇧🇷, MXN 🇲🇽, ZAR 🇿🇦
- **Altre**: XDR (il diritto speciale di prelievo del FMI)

Le «altre valute» della banca, pubblicate una volta al mese, non vengono offerte: la Banca d'Italia (BDI) le pubblica ogni giorno.

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi in CZK per un'unità di valuta estera (ad es. 1 USD = 22,219 CZK il 19 novembre 2026). La banca quota alcune valute per 100 o 1000 unità; LibreFolio esegue la divisione per te.
- **Solo giorni di fixing**: il fixing viene dichiarato nei giorni lavorativi cechi e resta valido fino al giorno lavorativo successivo. LibreFolio memorizza solo i giorni di fixing, come li elenca la banca. Le route che utilizzano la CNB lo segnalano con una nota ℹ️.
- **Unità minori**: alcune valute hanno tre decimali per 100 o 1000 unità (1000 IDR = 1,218 CZK), quindi i loro tassi si muovono a scatti fino a circa lo 0,1%.
- **Prima del 1993**: fino all'8 febbraio 1993 i tassi sono quelli della corona cecoslovacca, che la corona ceca ha sostituito alla pari: lo storico prosegue senza interruzioni.
- **Storico per valuta**: ogni valuta inizia quando la CNB ha cominciato a fissarla (ad esempio il fiorino nel 1997).
- **Fonte**: i termini d'uso della banca consentono il riutilizzo dei suoi dati e chiedono di indicare la CNB come fonte. La descrizione del provider lo riporta: «Fonte: la CNB».
