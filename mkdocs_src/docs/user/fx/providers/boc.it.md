# <img src="https://www.bankofcanada.ca/wp-content/themes/ews-build-2024/img/favicon/favicon-32x32.png" alt=""> Bank of Canada (BOC)

Il provider **Bank of Canada (BOC)** recupera i tassi di cambio medi giornalieri della Bank of Canada, quotati rispetto al dollaro canadese (CAD). Oltre alle valute principali, è un'utile fonte secondaria per le valute latinoamericane e asiatiche come il peso messicano, il real brasiliano, la rupia indiana e il nuovo dollaro taiwanese, e copre il sol peruviano, che la BCE non pubblica.

## 📊 Capacità

- ✅ **Prezzo attuale**: tasso medio giornaliero, aggiornato ogni giorno lavorativo canadese
- ✅ **Storico**: dal 3 gennaio 2017
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: CAD 🇨🇦
- **Frequenza di aggiornamento**: ogni giorno lavorativo canadese, entro le 16:30 ET
- **Chiave API**: non richiesta (dati aperti pubblici)

## 💰 Valute supportate

La Bank of Canada pubblica i tassi per circa 24 valute. LibreFolio legge l'elenco dalla banca, quindi segue ciò che la banca pubblica. Tra queste:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, AUD 🇦🇺, NZD 🇳🇿
- **Europee/Regionali**: SEK 🇸🇪, NOK 🇳🇴, PLN 🇵🇱, TRY 🇹🇷
- **Globali / Emergenti**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, TWD 🇹🇼, MYR 🇲🇾, THB 🇹🇭, BRL 🇧🇷, MXN 🇲🇽, ZAR 🇿🇦
- **Non pubblicate dalla BCE**: PEN 🇵🇪 (sol peruviano)

Le valute che la banca non pubblica più (come il dong vietnamita, il rublo russo e il riyal saudita) non vengono offerte.

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi in CAD per un'unità di valuta estera (ad es. 1 USD = 1.4257 CAD il 13 novembre 2026). LibreFolio normalizza il tasso dietro le quinte.
- **Tassi indicativi**: la Bank of Canada pubblica le medie giornaliere a titolo indicativo, non come benchmark per le transazioni. Le route che utilizzano BOC lo indicano con una nota ⚠️, insieme all'arrotondamento di IDR e KRW descritto di seguito.
- **Poche cifre per alcune valute**: la banca pubblica la rupia indonesiana e il won sudcoreano con poche cifre (1 IDR = 0.000078 CAD). I loro tassi BOC sono quindi arrotondati, fino a circa l'1% per la rupia.
- **Giorni festivi**: non vengono pubblicati tassi nei fine settimana né nei giorni festivi canadesi (ad esempio l'11 novembre, il Remembrance Day).
- **Storico**: i tassi iniziano il 3 gennaio 2017. I vecchi tassi delle ore 12 della banca sono una serie diversa, calcolata in un altro modo, e non vengono scaricati.
- **Fonte**: le condizioni d'uso della banca chiedono di citare la Bank of Canada come fonte dei suoi dati. La descrizione del provider lo fa: «Fonte: Bank of Canada».
