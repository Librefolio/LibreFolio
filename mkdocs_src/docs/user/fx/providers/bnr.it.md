# <img src="https://www.bnr.ro/favicon.ico" alt="" width="32"> Banca Nazionale della Romania (BNR)

Il provider **Banca Nazionale della Romania (BNR)** recupera i tassi di riferimento giornalieri pubblicati dalla banca centrale rumena, quotati rispetto al leu rumeno (RON), con uno storico che risale al 2005. Oltre alle principali valute, fornisce diverse valute dell'Europa orientale e del Medio Oriente: il leu moldavo, la grivna ucraina, il dinaro serbo, la lira egiziana e il dirham degli Emirati Arabi Uniti.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso di riferimento giornaliero, nei giorni lavorativi rumeni
- ✅ **Storico**: da gennaio 2005 (alcune valute iniziano più tardi)
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi di cambio)

## 🔧 Specifiche

- **Valuta base**: RON 🇷🇴
- **Frequenza di aggiornamento**: ogni giorno lavorativo rumeno
- **Chiave API**: non richiesta

## 💰 Valute supportate

39 valute, tutte quotate rispetto al RON:

- **Principali**: EUR 🇪🇺, USD 🇺🇸, GBP 🇬🇧, CHF 🇨🇭, JPY 🇯🇵, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Europa**: PLN 🇵🇱, HUF 🇭🇺, CZK 🇨🇿, DKK 🇩🇰, SEK 🇸🇪, NOK 🇳🇴, ISK 🇮🇸, RSD 🇷🇸, MDL 🇲🇩, UAH 🇺🇦, TRY 🇹🇷, RUB 🇷🇺
- **Valute non più in uso**: BGN 🇧🇬 (fino al 2025), HRK 🇭🇷 (fino al 2022), SKK 🇸🇰 (2007–2008)
- **Asia, Medio Oriente e Africa**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, INR 🇮🇳, IDR 🇮🇩, KRW 🇰🇷, MYR 🇲🇾, PHP 🇵🇭, THB 🇹🇭, ILS 🇮🇱, AED 🇦🇪, EGP 🇪🇬, ZAR 🇿🇦
- **Americhe**: BRL 🇧🇷, MXN 🇲🇽

## 📝 Note importanti

- **Formato delle quotazioni**: lei per un'unità della valuta estera (ad es. 1 EUR = 5.3442 RON il 19 novembre 2026); il fiorino, lo yen, il won, la rupia e la corona islandese sono quotati per 100 unità. LibreFolio normalizza il tasso dietro le quinte.
- **Date di inizio successive**: AED, BRL, CNY e altre iniziano nel 2009; HKD, IDR, ILS e altre a settembre 2024.
- **Rublo russo**: il tasso RUB è quello pubblicato dalla Banca Nazionale della Romania, non quello della Banca Centrale della Russia.
- **Il diritto speciale di prelievo (XDR) del FMI**: viene fornito come una valuta. È l'unità di conto del FMI, un paniere di USD, EUR, CNY, JPY e GBP.
- **Non disponibile**: oro (XAU).
- **Fonte e condizioni**: non è stato possibile leggere le condizioni d'uso sul sito della banca. LibreFolio scarica i tassi solo per la tua istanza. La descrizione del provider indica la fonte: «Fonte: National Bank of Romania».
