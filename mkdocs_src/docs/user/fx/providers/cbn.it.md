# <img src="https://www.cbn.gov.ng/favicon.ico" alt="" width="32"> Central Bank of Nigeria (CBN)

Il provider **Central Bank of Nigeria (CBN)** recupera i tassi di cambio centrali pubblicati dalla banca centrale della Nigeria, quotati rispetto al naira (NGN), con uno storico che risale al 2001. Fornisce il tasso ufficiale del naira rispetto al dollaro statunitense, alle principali valute e al franco CFA dell'Africa occidentale.

## 📊 Capacità

- ✅ **Prezzo corrente**: tasso centrale giornaliero, nei giorni lavorativi in Nigeria
- ✅ **Storico**: dal 10 dicembre 2001
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi di cambio)

## 🔧 Specifiche

- **Valuta di base**: NGN 🇳🇬
- **Frequenza di aggiornamento**: ogni giorno lavorativo in Nigeria
- **API Key**: non richiesta

## 💰 Valute supportate

Un elenco fisso di 12 valute, tutte quotate rispetto all'NGN:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, DKK 🇩🇰
- **Altre**: CNY 🇨🇳, ZAR 🇿🇦, SAR 🇸🇦, AED 🇦🇪 (da gennaio 2026), XOF (franco CFA dell'Africa occidentale), XDR (il diritto speciale di prelievo del FMI, che la banca chiama SDR: un'unità di conto basata su un paniere di USD, EUR, CNY, JPY e GBP)

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi in naira per un'unità della valuta estera (ad es. 1 USD = 1353.4741 NGN il 13 novembre 2026). LibreFolio normalizza il tasso dietro le quinte.
- **Quale tasso**: il tasso centrale, tra i tassi di acquisto e di vendita della banca.
- **Fonte non documentata**: i tassi provengono dai dati sottostanti la pagina web della banca, che non sono documentati e possono cambiare senza preavviso. Se cambiano, l'aggiornamento fallisce con un errore chiaro invece di memorizzare valori errati. Le route che usano CBN segnalano questo caso con una nota ⚠️.
- **Dati irregolari**: in alcuni giorni la banca elenca una valuta due volte con due tassi diversi. LibreFolio esclude quel giorno per quella valuta invece di indovinare.
- **Fonte e condizioni**: non sono state trovate condizioni d'uso sul sito della banca. LibreFolio scarica i tassi solo per la tua istanza. La descrizione del provider indica la fonte: «Fonte: Central Bank of Nigeria».
