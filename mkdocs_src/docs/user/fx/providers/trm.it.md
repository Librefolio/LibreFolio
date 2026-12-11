# <img src="https://www.superfinanciera.gov.co/info/superfinancierav8/web/portal/img/favicon.png" alt="" width="32"> TRM Colombia (TRM)

Il provider **TRM** recupera la «Tasa de Cambio Representativa del Mercado», il tasso di cambio ufficiale colombiano del dollaro statunitense rispetto al peso colombiano (COP), certificato dalla Superintendencia Financiera de Colombia, con una cronologia che risale al 1991.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: un valore per ogni giorno, pubblicato il giorno precedente
- ✅ **Cronologia**: dal 2 dicembre 1991
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: COP 🇨🇴
- **Frequenza di aggiornamento**: ogni giorno bancario colombiano, per il giorno successivo
- **API Key**: non richiesta

## 💰 Valute supportate

- **USD** 🇺🇸 soltanto

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi in pesos per un dollaro statunitense (ad es. 1 USD = 3316.70 COP il 14 novembre 2026). LibreFolio normalizza il tasso dietro le quinte.
- **Come viene calcolata**: la TRM valida in un giorno deriva dalle negoziazioni spot del precedente giorno bancario colombiano ed è pubblicata il giorno prima.
- **Ogni giorno ha un valore**: i fine settimana e i giorni festivi riportano la TRM che la Superintendencia dichiara valida per tali giorni, quella calcolata nell'ultimo giorno bancario precedente. LibreFolio la memorizza in ciascuno di quei giorni. I percorsi che utilizzano la TRM lo indicano con una nota ℹ️.
- **Fonte e licenza**: i dati provengono dal portale open data colombiano (datos.gov.co) con licenza Creative Commons Attribution-ShareAlike 4.0. La descrizione del provider indica la fonte: «Fonte: Superintendencia Financiera de Colombia».
