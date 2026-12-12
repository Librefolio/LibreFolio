# <img src="https://www.boi.org.il/favicon.ico" alt="" width="32"> Bank of Israel (BOI)

Il provider **Bank of Israel (BOI)** recupera i tassi di cambio rappresentativi pubblicati dalla banca centrale israeliana, quotati rispetto al nuovo shekel (ILS), con uno storico che risale al 1986. Oltre alle principali valute, fornisce il dinaro giordano e la sterlina egiziana.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso rappresentativo giornaliero, giorni lavorativi israeliani
- ✅ **Storico**: da gennaio 1986 (EUR da gennaio 1999)
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta base**: ILS 🇮🇱
- **Frequenza di aggiornamento**: giorni lavorativi israeliani
- **Chiave API**: non richiesta

## 💰 Valute supportate

13 valute, tutte quotate rispetto all'ILS:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺
- **Nordiche**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰
- **Regionali**: JOD 🇯🇴, EGP 🇪🇬
- **Africa**: ZAR 🇿🇦

## 📝 Note importanti

- **Formato delle quotazioni**: shekel per un'unità di valuta estera (ad es. 1 USD = 3,282 ILS il 19 novembre 2026); lo yen è quotato per 100 yen. LibreFolio normalizza il tasso dietro le quinte.
- **Storico dal 1986**: le serie della banca risalgono a più indietro, ma tra il 1980 e il 1985 in molti giorni contengono valori in vecchi shekel, quindi LibreFolio parte da gennaio 1986. Possono comunque comparire alcuni singoli giorni errati (JOD il 4 marzo 1991 e il 7 ottobre 2002).
- **La sterlina libanese non è fornita**: la banca la pubblica per 10 sterline con quattro decimali, quindi il suo tasso salta di circa il 30% a ogni passo.
- **Termini**: la Bank of Israel non consente la copia o la pubblicazione dei suoi dati senza il suo consenso scritto. Il provider è pensato per la tua istanza: LibreFolio scarica i tassi solo per te. La descrizione del provider riporta la fonte: «Fonte: Bank of Israel».
