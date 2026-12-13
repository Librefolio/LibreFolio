# <img src="https://bank.gov.ua/frontend/icon/favicon-32x32.png" alt=""> Banca Nazionale dell'Ucraina (NBU)

Il provider **Banca Nazionale dell'Ucraina (NBU)** recupera i tassi di cambio ufficiali giornalieri della Banca Nazionale dell'Ucraina, quotati rispetto alla grivnia ucraina (UAH). Oltre alle valute principali, copre diverse valute dell'Asia centrale, del Caucaso, dell'Europa orientale, del Medio Oriente e del Nord Africa che la BCE non pubblica.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso ufficiale aggiornato ogni giorno
- ✅ **Storico**: dal 2 settembre 1996, il primo giorno della grivnia
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: UAH 🇺🇦
- **Frequenza di aggiornamento**: ogni giorno, inclusi fine settimana e giorni festivi (vedi sotto)
- **Chiave API**: non richiesta (dati aperti pubblici)

## 💰 Valute supportate

La Banca Nazionale dell'Ucraina pubblica i tassi per circa 41 valute. LibreFolio legge l'elenco dalla banca, quindi segue ciò che la banca pubblica. Tra queste:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Europee/Regionali**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰, PLN 🇵🇱, CZK 🇨🇿, HUF 🇭🇺, RON 🇷🇴, TRY 🇹🇷
- **Globali / Emergenti**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, ILS 🇮🇱, MYR 🇲🇾, THB 🇹🇭, MXN 🇲🇽, ZAR 🇿🇦, DZD 🇩🇿
- **Non pubblicate dalla BCE**: KZT 🇰🇿 (tenge kazako), GEL 🇬🇪 (lari georgiano), AZN 🇦🇿 (manat azero), MDL 🇲🇩 (leu moldavo), RSD 🇷🇸 (dinaro serbo), EGP 🇪🇬 (sterlina egiziana), LBP 🇱🇧 (sterlina libanese), TND 🇹🇳 (dinaro tunisino), SAR 🇸🇦 (riyal saudita), AED 🇦🇪 (dirham degli EAU), BDT 🇧🇩 (taka del Bangladesh), VND 🇻🇳 (dong vietnamita)

I DSP del FMI (XDR), l'unità di conto del FMI (un paniere di USD, EUR, CNY, JPY e GBP), sono offerti come qualsiasi altra valuta. Oro, argento, platino e palladio, che la banca elenca anche, non sono offerti: non sono valute.

## 📅 Un tasso per ogni giorno

La banca fissa i suoi tassi nei giorni lavorativi, e ciascun tasso è valido **dal giorno successivo**. Quindi il tasso che LibreFolio mostra per un lunedì è quello che la banca ha fissato il venerdì precedente. LibreFolio memorizza ogni tasso sotto il giorno in cui è valido, proprio come fa la banca.

Nei fine settimana e nei giorni festivi la banca non fissa un nuovo tasso: ripete l'ultimo. Il tasso fissato il venerdì è quindi valido il sabato, la domenica e il lunedì:

| Giorno in cui il tasso è valido | Giorno in cui la banca lo ha fissato |
|-----------------------|---------------------|
| Venerdì | Giovedì |
| Sabato | Venerdì |
| Domenica | Venerdì |
| Lunedì | Venerdì |
| Martedì | Lunedì |

La banca pubblica il tasso di domani già nel pomeriggio. LibreFolio non lo memorizza ancora: una sincronizzazione effettuata in quel giorno o successivamente lo legge dalla banca.

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi in UAH per unità della valuta estera. Per alcune valute la banca quota più di un'unità (ad es. 10 JPY = 2,84 UAH): LibreFolio converte le quotazioni a una sola unità e normalizza il tasso dietro le quinte.
- **Giorno di validità**: le route che utilizzano NBU mostrano la regola del giorno sopra indicata come nota ℹ️.
- **Fonte**: i termini d'uso della banca chiedono di citare la fonte dei suoi dati. La descrizione del provider lo fa: «Fonte: Banca Nazionale d'Ucraina (bank.gov.ua)».
- **Storico**: i tassi iniziano il 2 settembre 1996. I valori precedenti erano in karbovanets, la valuta precedente alla grivnia, e non vengono scaricati.
