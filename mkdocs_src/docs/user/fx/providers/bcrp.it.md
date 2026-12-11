# <img src="https://estadisticas.bcrp.gob.pe/favicon.ico" alt="" width="32"> Banco Central de Reserva del Perú (BCRP)

Il provider **Banco Central de Reserva del Perú (BCRP)** recupera il tasso di cambio interbancario del dollaro statunitense pubblicato dalla banca centrale del Perù, quotato contro il sol peruviano (PEN), con una cronologia che risale al 1997.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso giornaliero, pubblicato con un ritardo compreso tra uno e tre giorni
- ✅ **Cronologia**: dal 2 gennaio 1997
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: PEN 🇵🇪
- **Frequenza di aggiornamento**: ogni giorno lavorativo in Perù, con un ritardo di pubblicazione compreso tra uno e tre giorni
- **Chiave API**: non richiesta

## 💰 Valute supportate

- **USD** 🇺🇸 soltanto: il tasso interbancario, lato vendita

La banca pubblica anche un tasso di cambio sull'euro, che LibreFolio non utilizza: non segue i tassi di riferimento (tra il 5 e il 12 novembre 2026 era superiore del 2%-6% rispetto a dollaro USA × EUR/USD).

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi in sol per un dollaro statunitense (ad es. 1 USD = 3.4162 PEN il 10 novembre 2026). LibreFolio normalizza il tasso dietro le quinte.
- **Quale tasso**: la media delle vendite interbancarie di dollari USA della giornata. Le route che utilizzano BCRP lo mostrano con una nota ℹ️.
- **Ritardo**: la banca pubblica il valore di ogni giornata con un ritardo compreso tra uno e tre giorni. Fino ad allora per quella giornata non è disponibile alcun valore; il valore arriva con un aggiornamento successivo.
- **Giorni festivi**: nessun tasso nei giorni festivi peruviani.
- **Fonte**: le condizioni d'uso della banca consentono di riutilizzare le sue statistiche se si cita la fonte. La descrizione del provider lo fa: «Fonte: BCRP (BCRPData)».
