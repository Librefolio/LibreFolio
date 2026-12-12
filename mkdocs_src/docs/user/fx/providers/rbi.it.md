# <img src="https://www.rbi.org.in/favicon.ico" alt="" width="32"> Reserve Bank of India (RBI)

Il provider **Reserve Bank of India (RBI)** recupera il tasso di riferimento della rupia indiana (INR) dall'archivio della RBI. Da luglio 2018 il tasso di riferimento è calcolato da FBIL (Financial Benchmarks India) ed è il tasso utilizzato per la contabilità e le dichiarazioni fiscali indiane.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso di riferimento giornaliero, giorni lavorativi di Mumbai
- ✅ **Storico**: dal 25 agosto 1998, con una lacuna da luglio 2018 ad aprile 2022
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: INR 🇮🇳
- **Frequenza di aggiornamento**: ogni giorno lavorativo di Mumbai
- **Chiave API**: non richiesta

## 💰 Valute supportate

7 valute, tutte quotate rispetto all'INR:

- USD 🇺🇸, GBP 🇬🇧, EUR 🇪🇺 (da gennaio 1999), JPY 🇯🇵
- AED 🇦🇪 e IDR 🇮🇩 (da gennaio 2026), RUB 🇷🇺 (da settembre 2026)

## 📝 Note importanti

- **Formato delle quotazioni**: rupie per un'unità della valuta estera (ad es. 1 USD = 93.3461 INR il 19 novembre 2026); lo yen è quotato per 100 yen e la rupiah per 10 000 rupiah. LibreFolio normalizza il tasso dietro le quinte.
- **La lacuna**: l'archivio della RBI non contiene tassi dal 25 luglio 2018 all'11 aprile 2022, né dal 10 al 23 luglio 2018. La RBI non dispone di un tasso per quei giorni: un altro provider per la stessa coppia FX può coprire quei giorni.
- **Modulo della pagina web**: i tassi vengono letti da un modulo sul sito web della RBI, che può cambiare senza preavviso. Se cambia, l'aggiornamento fallisce con un errore chiaro invece di memorizzare valori errati. Le route che utilizzano RBI lo segnalano con una nota ⚠️.
- **Termini**: FBIL non consente l'uso commerciale dei propri dati senza autorizzazione scritta. Il provider è pensato per la tua istanza: LibreFolio scarica i tassi solo per te. La descrizione del provider indica la fonte: «Fonte: Reserve Bank of India (tasso di riferimento FBIL)».
- **Rublo russo**: il tasso RUB è quello pubblicato dalla RBI, non quello della Banca centrale russa.
- **Lo storico completo richiede circa un minuto** per il primo scaricamento (una richiesta per anno).
