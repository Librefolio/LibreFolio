# <img src="https://www.norges-bank.no/Static/Favicons/favicon-32x32.png" alt=""> Norges Bank (NORGES)

Il provider **Norges Bank (NORGES)** recupera i tassi di cambio giornalieri della Norges Bank, la banca centrale norvegese, quotati contro la corona norvegese (NOK). Oltre alle principali valute, copre diverse valute asiatiche ed emergenti che la BCE non pubblica.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso di riferimento aggiornato quotidianamente
- ✅ **Storico**: dal 1980 per le valute con lo storico più lungo (come USD e JPY), dal 1999 per l'euro, più tardi per le altre
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta base**: NOK 🇳🇴
- **Frequenza di aggiornamento**: ogni giorno lavorativo norvegese, intorno alle 16:00 CET
- **Chiave API**: non richiesta (dati aperti pubblici)

## 💰 Valute supportate

Norges Bank pubblica i tassi per circa 35 valute. LibreFolio legge l'elenco dalla banca, quindi segue ciò che la banca pubblica. Tra queste:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Europee/Regionali**: SEK 🇸🇪, DKK 🇩🇰, ISK 🇮🇸, PLN 🇵🇱, CZK 🇨🇿, HUF 🇭🇺, RON 🇷🇴, TRY 🇹🇷
- **Globali / Emergenti**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, KRW 🇰🇷, INR 🇮🇳, IDR 🇮🇩, TWD 🇹🇼, ILS 🇮🇱, MYR 🇲🇾, PHP 🇵🇭, THB 🇹🇭, BRL 🇧🇷, MXN 🇲🇽, ZAR 🇿🇦
- **Non pubblicate dalla BCE**: BDT 🇧🇩 (taka bengalese), BYN 🇧🇾 (rublo bielorusso), MMK 🇲🇲 (kyat birmano), PKR 🇵🇰 (rupia pakistana), VND 🇻🇳 (dong vietnamita)

Le valute che la banca non pubblica più (come il rublo russo, la kuna croata e il lev bulgaro) non sono disponibili.

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi in NOK per unità di valuta estera. Per alcune valute la banca quota 100 unità (ad es. 100 JPY = 5.98 NOK): LibreFolio converte le quotazioni a una singola unità e normalizza il tasso dietro le quinte.
- **Tassi indicativi**: Norges Bank pubblica i tassi medi solo a titolo indicativo. I percorsi che utilizzano NORGES lo mostrano con una nota ℹ️.
- **Licenza**: Norges Bank pubblica i propri dati aperti con la Norwegian Licence for Open Government Data (NLOD 2.0), che ne consente il libero riutilizzo con attribuzione.
- **Giorni festivi**: nessun tasso viene pubblicato nei fine settimana o nei giorni festivi norvegesi.
