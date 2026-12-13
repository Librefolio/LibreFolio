# <img src="https://nbp.pl/favicon.ico" alt="" width="32"> Narodowy Bank Polski (NBP)

Il provider **Narodowy Bank Polski (NBP)** recupera i tassi di cambio medi pubblicati dalla banca centrale polacca, quotati rispetto allo złoty (PLN), con uno storico che risale al 2002. Copre 148 valute: 32 ogni giorno lavorativo e 116 più rare una volta a settimana, tra cui la maggior parte delle valute di Africa, Asia e America Latina.

## 📊 Capacità

- ✅ **Prezzo corrente**: tasso medio giornaliero per 32 valute, settimanale per 116
- ✅ **Storico**: dal 2 gennaio 2002
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi di cambio)

## 🔧 Specifiche

- **Valuta base**: PLN 🇵🇱
- **Frequenza di aggiornamento**: ogni giorno lavorativo in Polonia (tabella A); una volta a settimana, di solito il mercoledì (tabella B)
- **Chiave API**: non richiesta

## 💰 Valute supportate

- **Giornaliere (tabella A, 32)**: USD, EUR, GBP, CHF, JPY, CAD, AUD, NZD, SEK, NOK, DKK, ISK, CZK, HUF, RON, TRY, UAH, ILS, ZAR, BRL, MXN, CLP, CNY, HKD, SGD, INR, IDR, KRW, MYR, PHP, THB, XDR
- **Settimanali (tabella B, 116)**: quasi tutte le altre valute del mondo, ad esempio NGN, KES, EGP, MAD, SAR, AED, KZT, VND, PKR, ARS, COP, PEN, RUB

## 📝 Note importanti

- **Formato delle quotazioni**: złoty per un'unità della valuta estera (ad es. 1 USD = 4.0176 PLN il 19 novembre 2026). LibreFolio normalizza il tasso dietro le quinte.
- **Valute settimanali**: le 116 valute della tabella B hanno un tasso a settimana. Tra due pubblicazioni, l'ultimo tasso è l'unico disponibile. Alcune valute che oggi sono giornaliere (CNY, BRL, INR e altre) erano settimanali prima del 2008 o del 2011.
- **Salti reali**: alcuni tassi subiscono variazioni improvvise quando la NBP è passata da una parità ufficiale a un tasso di mercato (il dollaro liberiano e il dinaro iracheno nel 2004, il rial iraniano nel 2026).
- **Modifiche alle valute**: il bolívar venezuelano in uso prima di ottobre 2021 viene convertito nel nuovo bolívar (1 nuovo = 1 000 000 vecchi); la lira siriana inizia a gennaio 2026, quando è cambiata la scala di denominazione.
- **Rublo russo**: il tasso RUB è quello pubblicato dalla NBP, non quello della Banca Centrale della Russia.
- **Il diritto speciale di prelievo (XDR) del FMI**: incluso tra le valute giornaliere. È l'unità di conto del FMI, un paniere di USD, EUR, CNY, JPY e GBP.
- **Fonte e condizioni**: la documentazione API della NBP afferma «All rights reserved». LibreFolio scarica i tassi solo per la tua istanza. La descrizione del provider indica la fonte: «Fonte: Narodowy Bank Polski».
- **Il download dello storico completo richiede circa 40 secondi** la prima volta.
