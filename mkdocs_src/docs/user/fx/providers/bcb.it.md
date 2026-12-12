# <img src="https://www.bcb.gov.br/favicon.ico" alt=""> Banco Central do Brasil (BCB)

Il provider **Banco Central do Brasil (BCB)** recupera il bollettino di chiusura PTAX che il Banco Central do Brasil pubblica ogni giorno lavorativo brasiliano: circa 150 valute quotate rispetto al dollaro statunitense (USD) e il real brasiliano (BRL). Come la Banca d'Italia, copre quasi tutte le valute del mondo, così una valuta come la naira nigeriana o lo scellino keniota raggiunge il dollaro in un solo passaggio.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso di chiusura giornaliero, ogni giorno lavorativo brasiliano
- ✅ **Storico**: dal 1° febbraio 1999
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: USD 🇺🇸
- **Frequenza di aggiornamento**: ogni giorno lavorativo brasiliano; il bollettino di chiusura esce intorno alle 13:10 ora di Brasília
- **Chiave API**: non richiesta (dati aperti pubblici)

## 💰 Valute supportate

LibreFolio offre 152 valute dal bollettino BCB, più il dollaro statunitense e il real brasiliano. Tra queste:

- **Principali**: EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿, CNY 🇨🇳
- **America Latina e Caraibi**: BRL 🇧🇷 (real brasiliano), ARS 🇦🇷, CLP 🇨🇱, COP 🇨🇴, PEN 🇵🇪, MXN 🇲🇽, DOP 🇩🇴 (peso dominicano), VES 🇻🇪 (bolívar venezuelano)
- **Africa**: NGN 🇳🇬 (naira nigeriana), KES 🇰🇪 (scellino keniota), UGX 🇺🇬 (scellino ugandese), GHS 🇬🇭 (cedi ghanese), EGP 🇪🇬 (lira egiziana), MAD 🇲🇦, ZAR 🇿🇦, XOF e XAF (franchi CFA)
- **Asia e Medio Oriente**: VND 🇻🇳 (dong vietnamita), PKR 🇵🇰 (rupia pakistana), BDT 🇧🇩, LKR 🇱🇰, AED 🇦🇪, SAR 🇸🇦, INR 🇮🇳, IDR 🇮🇩

La naira, gli scellini, il cedi, il dong, la rupia pakistana e il peso dominicano, tra molte altre, non sono pubblicati dalla BCE.

## 📝 Note importanti

- **Formato delle quotazioni**: la banca quota la maggior parte delle valute come unità per un dollaro statunitense (ad es. 1 USD = 1348.365 NGN il 16 novembre 2026), e alcune, tra cui l'euro e la sterlina, in dollari per un'unità (1 EUR = 1.1007 USD). LibreFolio interpreta ogni quotazione nel modo corretto e normalizza il tasso dietro le quinte.
- **Acquisto e vendita**: la banca pubblica un tasso di acquisto e uno di vendita; LibreFolio ne memorizza la media.
- **Tramite il dollaro**: ogni tasso BCB è espresso rispetto al dollaro statunitense, quindi ogni percorso che usa BCB passa per USD. Il real brasiliano deriva dal tasso del dollaro della banca stessa.
- **Il leone della Sierra Leone**: la banca lo pubblica in vecchi leoni (SLL). LibreFolio lo memorizza come leone attuale (SLE), dividendo il valore per 1000.
- **Nota nei percorsi**: i percorsi che usano BCB mostrano queste informazioni in una nota ℹ️.
- **Giorni festivi**: nessun tasso viene pubblicato nei fine settimana o nei giorni festivi brasiliani.
- **Storico**: i tassi iniziano il 1° febbraio 1999; per il bolívar venezuelano (VES), dal 4 ottobre 2021, dopo la sua ridenominazione. Una prima sincronizzazione dell'intero storico richiede circa tre secondi per valuta. Se sincronizzi molte valute BCB per la prima volta contemporaneamente (oltre 35 circa), alcuni percorsi potrebbero non terminare in tempo: sincronizza di nuovo qualche minuto dopo; i tassi già scaricati vengono riutilizzati.
- **Fonte e licenza**: i tassi provengono dal dataset PTAX della banca, pubblicato con la [Open Data Commons Open Database License (ODbL)](https://dadosabertos.bcb.gov.br/dataset/taxas-de-cambio-todos-os-boletins-diarios). La descrizione del provider, mostrata nel selettore dei percorsi, indica la fonte: «Fonte: Banco Central do Brasil, PTAX, ODbL». Le parità diverse da USD/BRL provengono da Refinitiv e non sono garantite dalla banca.
