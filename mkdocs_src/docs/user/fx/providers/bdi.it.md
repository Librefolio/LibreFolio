# ![](../../../static/icons/fx/bdi.png) Banca d'Italia (BDI)

Il provider **Banca d'Italia (BDI)** recupera i tassi di cambio giornalieri che la Banca d'Italia pubblica per circa 150 valute, quotati rispetto all'euro (EUR). Copre quasi tutte le valute del mondo, quindi una valuta che nessun altro provider in LibreFolio offre, come la naira nigeriana o lo scellino keniota, raggiunge l'euro in un solo passaggio.

## 📊 Funzionalità

- ✅ **Prezzo attuale**: tasso giornaliero, aggiornato ogni giorno lavorativo italiano
- ✅ **Storico**: dal 4 gennaio 1999, il primo giorno della serie dell'euro
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta base**: EUR 🇪🇺
- **Frequenza di aggiornamento**: ogni giorno lavorativo italiano
- **Chiave API**: non richiesta (dati pubblici)

## 💰 Valute supportate

La Banca d'Italia pubblica i tassi per circa 150 valute. LibreFolio legge l'elenco dalla banca, quindi segue ciò che la banca pubblica. Tra queste:

- **Principali**: USD 🇺🇸, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿, CNY 🇨🇳
- **Africa**: NGN 🇳🇬 (naira nigeriana), KES 🇰🇪 (scellino keniota), GHS 🇬🇭 (cedi ghanese), EGP 🇪🇬 (sterlina egiziana), UGX 🇺🇬 (scellino ugandese), MAD 🇲🇦, ZAR 🇿🇦, XOF e XAF (franchi CFA)
- **Asia e Medio Oriente**: VND 🇻🇳 (dong vietnamita), PKR 🇵🇰 (rupia pakistana), BDT 🇧🇩, LKR 🇱🇰, AED 🇦🇪, SAR 🇸🇦, INR 🇮🇳, IDR 🇮🇩
- **America Latina e Caraibi**: DOP 🇩🇴 (peso dominicano), PEN 🇵🇪, COP 🇨🇴, CLP 🇨🇱, ARS 🇦🇷, BRL 🇧🇷, MXN 🇲🇽

La naira, gli scellini, il cedi, il dong, la rupia pakistana e il peso dominicano, tra molte altre, non sono pubblicati dalla BCE.

Le valute il cui tasso è stato sospeso dalla banca (al 16 novembre 2026: il rublo bielorusso, il rial iraniano, il won nordcoreano e il rublo russo) non sono offerte. I SDR (XDR) del FMI, che anche la banca elenca, sono offerti come qualsiasi altra valuta: rappresentano l'unità di conto del FMI, un paniere di USD, EUR, CNY, JPY e GBP, non una materia prima.

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi come unità di valuta estera per un euro (ad es. 1 EUR = 1498.5186 NGN il 13 novembre 2026). LibreFolio normalizza il tasso dietro le quinte.
- **Tassi indicativi**: la Banca d'Italia pubblica questi tassi a titolo indicativo, non come benchmark. Per le principali valute sono i tassi di riferimento della BCE; per le altre li calcola la banca, e per alcune valute il cui tasso è fissato dal loro governo il valore può riflettere il tasso ufficiale del giorno precedente. I percorsi che usano BDI lo mostrano con una nota ⚠️.
- **Per uso personale**: i tassi vengono scaricati dalla tua istanza LibreFolio e conservati per te.
- **Festività**: non vengono pubblicati tassi nei fine settimana né nei giorni festivi italiani.
- **Storico**: i tassi partono dal 4 gennaio 1999. Una prima sincronizzazione dell'intera cronologia richiede un paio di secondi per valuta.
- **Fonte**: la descrizione del provider indica la Banca d'Italia come fonte dei suoi tassi: «Fonte: Banca d'Italia».
