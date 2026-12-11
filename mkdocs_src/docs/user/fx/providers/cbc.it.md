# <img src="https://cpx.cbc.gov.tw/favicon.ico" alt="" width="32"> Banca centrale della Repubblica di Cina (Taiwan) (CBC)

Il provider **Banca centrale della Repubblica di Cina (Taiwan) (CBC)** recupera il tasso di chiusura interbancario del dollaro statunitense rispetto al nuovo dollaro taiwanese (TWD), pubblicato dalla banca centrale di Taiwan lo stesso giorno, con uno storico che risale al 2008.

## 📊 Funzionalità

- ✅ **Prezzo attuale**: tasso giornaliero, pubblicato lo stesso pomeriggio
- ✅ **Storico**: dal 2 gennaio 2008
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: TWD 🇹🇼
- **Frequenza di aggiornamento**: ogni giorno lavorativo taiwanese, tra le 16:00 e le 17:00 ora di Taiwan
- **Chiave API**: non richiesta (dati aperti pubblici)

## 💰 Valute supportate

- Solo **USD** 🇺🇸

La tabella delle altre valute pubblicata dalla banca centrale arriva con circa due settimane di ritardo, quindi LibreFolio non la utilizza: la Banca d'Italia (BDI) pubblica quelle valute ogni giorno.

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi in nuovi dollari taiwanesi per un dollaro statunitense (ad es. 1 USD = 32,942 TWD il 19 novembre 2026). LibreFolio normalizza il tasso dietro le quinte.
- **Quale tasso**: il tasso di chiusura interbancario del giorno, fornito da Taipei Forex Inc. Le route che utilizzano CBC lo mostrano come nota ℹ️.
- **Giorni festivi**: nessun tasso nei fine settimana e nei giorni festivi taiwanesi.
- **Fonte e licenza**: i dati sono aperti, con la licenza Open Government Data di Taiwan, che richiede di citare la fonte. La descrizione del provider cita la fonte: «Fonte: Central Bank of the Republic of China (Taiwan)».
