# <img src="https://www.bcra.gob.ar/wp-content/uploads/cropped-favicon-bcra-192x192.png" alt="" width="32"> Banco Central de la República Argentina (BCRA)

Il provider **Banco Central de la República Argentina (BCRA)** recupera i tassi di cambio giornalieri pubblicati dalla banca centrale argentina, quotati rispetto al peso argentino (ARS), con una cronologia che risale al 2002. Per il dollaro statunitense utilizza il tasso di riferimento ufficiale della «Comunicación A 3500».

## 📊 Capacità

- ✅ **Prezzo corrente**: tasso giornaliero, giorni lavorativi argentini
- ✅ **Cronologia**: dal 4 marzo 2002 (alcune valute iniziano più tardi)
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: ARS 🇦🇷
- **Frequenza di aggiornamento**: ogni giorno lavorativo argentino
- **Chiave API**: non richiesta

## 💰 Valute supportate

Un elenco fisso di 33 valute, tutte rispetto all'ARS:

- **Americhe**: USD 🇺🇸, BRL 🇧🇷, CLP 🇨🇱, UYU 🇺🇾, PYG 🇵🇾, BOB 🇧🇴, PEN 🇵🇪, COP 🇨🇴, MXN 🇲🇽, CAD 🇨🇦, NIO 🇳🇮, AWG 🇦🇼
- **Europa**: EUR 🇪🇺, GBP 🇬🇧, CHF 🇨🇭, SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰, CZK 🇨🇿, RSD 🇷🇸, RUB 🇷🇺, TRY 🇹🇷
- **Asia e Oceania**: JPY 🇯🇵, CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, INR 🇮🇳, VND 🇻🇳, ILS 🇮🇱, AUD 🇦🇺, NZD 🇳🇿
- **Africa**: ZAR 🇿🇦
- **Internazionale**: XDR, il diritto speciale di prelievo (SDR) del FMI, un'unità di conto basata su un paniere di USD, EUR, CNY, JPY e GBP

## 📝 Note importanti

- **Formato delle quotazioni**: pesos per un'unità della valuta estera (ad es. 1 USD = 1562.99 ARS il 19 novembre 2026). LibreFolio normalizza il tasso dietro le quinte.
- **Per il dollaro statunitense, il tasso di riferimento è quello della «Comunicación A 3500»**, il cui metodo è cambiato il 1º gennaio 2026 (medie ponderate delle negoziazioni effettive).
- **I tassi delle altre valute sono quelli propri della banca**, calcolati a partire da un altro tasso del dollaro pubblicato dalla banca. Nella maggior parte degli anni i due tassi del dollaro differiscono di meno dell'1%, ma possono scostarsi di alcuni punti percentuali (fino al 15% nel 2002 e al 6% nel 2018).
- **Termini**: il BCRA consente l'uso dei propri dati per scopi informativi, educativi o accademici, citando la banca, e non per uso commerciale senza autorizzazione. Il provider è pensato per la tua istanza: LibreFolio scarica i tassi solo per te. La descrizione del provider cita la fonte: «Fonte: Banco Central de la República Argentina».
- **Rublo russo**: il tasso RUB è quello pubblicato dal BCRA, non quello della Banca centrale russa.
- **Dati non uniformi**: in alcuni giorni la banca elenca una valuta due volte con due tassi diversi. LibreFolio esclude quel giorno per quella valuta invece di tirare a indovinare.
- **Il primo download della cronologia completa richiede circa 12 secondi per valuta.**
