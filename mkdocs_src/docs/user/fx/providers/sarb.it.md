# <img src="https://www.resbank.co.za/favicon.ico" alt="" width="32"> South African Reserve Bank (SARB)

Il provider **South African Reserve Bank (SARB)** recupera i tassi di cambio giornalieri della banca centrale sudafricana, quotati rispetto al rand sudafricano (ZAR). Oltre alle principali valute, è una fonte giornaliera per le valute dell'Africa meridionale e orientale, come il pula del Botswana, lo scellino keniota, il kwacha malawiano e zambiano e il metical mozambicano.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso giornaliero, aggiornato ogni giorno lavorativo sudafricano
- ✅ **Storico**: dal 2010
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta base**: ZAR 🇿🇦
- **Frequenza di aggiornamento**: ogni giorno lavorativo sudafricano, dopo le 10:30 circa, ora sudafricana
- **Chiave API**: non richiesta

## 💰 Valute supportate

Un elenco fisso di 25 valute, tutte rispetto allo ZAR:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, AUD 🇦🇺, CAD 🇨🇦, NZD 🇳🇿
- **Europee**: DKK 🇩🇰, NOK 🇳🇴, SEK 🇸🇪
- **Asia e Medio Oriente**: CNY 🇨🇳, HKD 🇭🇰, INR 🇮🇳, ILS 🇮🇱, KRW 🇰🇷, TWD 🇹🇼, THB 🇹🇭
- **Africa e America Latina**: BWP 🇧🇼, KES 🇰🇪, MWK 🇲🇼, MZN 🇲🇿, ZMW 🇿🇲, BRL 🇧🇷
- **Altre**: RUB 🇷🇺 (il tasso pubblicato dalla SARB, rubli per rand)

## 📝 Note importanti

- **Formato delle quotazioni**: la banca pubblica USD, GBP ed EUR come rand per un'unità (1 USD = 17,2532 ZAR il 19 novembre 2026), e le altre valute come unità per un rand (1 ZAR = 0,0488 CHF). LibreFolio normalizza il tasso dietro le quinte.
- **Arrotondamento**: la banca pubblica quattro decimali, quindi i piccoli valori «per rand» sono arrotondati, fino a circa lo 0,1% per il franco svizzero. Le route che usano SARB lo segnalano con una nota ⚠️.
- **Tipo di tasso**: la media ponderata dei tassi delle banche rilevati alle 10:30 circa, ora sudafricana, con un tasso per ogni giorno lavorativo. Nessun tasso nei fine settimana e nei giorni festivi sudafricani.
- **Storico**: LibreFolio scarica i tassi dal 2010, in modo che un primo aggiornamento di molte valute rimanga entro il limite di tempo. Lo storico del rand più datato è disponibile presso i provider ECB e Banca d'Italia.
- **Fonte e termini**: i termini della banca non consentono di copiare o ridistribuire il suo materiale senza il suo consenso scritto. LibreFolio scarica i tassi solo per la tua istanza. La descrizione del provider indica la fonte: «Fonte: South African Reserve Bank».
