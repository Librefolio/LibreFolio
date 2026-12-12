# <img src="https://ecos.bok.or.kr/favicon.ico" alt="" width="32"> Banca di Corea (BOK)

Il provider **Banca di Corea (BOK)** recupera i tassi di cambio giornalieri pubblicati dalla banca centrale coreana, quotati rispetto al won (KRW): i tassi di base del dollaro statunitense e dello yuan, e i tassi di altre 41 valute, molte dell'Asia e del Medio Oriente. Richiede una chiave API gratuita dalla banca: [vedi sotto](#key).

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso giornaliero, giorni lavorativi coreani
- ✅ **Storico**: USD dal 1964; la maggior parte delle valute principali dagli anni '70 agli anni '90; 22 valute dal 2015; CNY dal 2016
- ❌ **Ricerca**: Nessuna ricerca di asset (solo tassi di cambio)

## 🔧 Specifiche

- **Valuta di base**: KRW 🇰🇷
- **Frequenza di aggiornamento**: ogni giorno lavorativo coreano
- **Chiave API**: Obbligatoria (gratuita): [Come ottenere la chiave API](#key)

## 💰 Valute supportate

43 valute, tutte quotate rispetto al KRW:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, JPY 🇯🇵, GBP 🇬🇧, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿, CNY 🇨🇳, HKD 🇭🇰
- **Asia**: TWD 🇹🇼, SGD 🇸🇬, THB 🇹🇭, MYR 🇲🇾, IDR 🇮🇩, PHP 🇵🇭, VND 🇻🇳, BND 🇧🇳, INR 🇮🇳, PKR 🇵🇰, BDT 🇧🇩, MNT 🇲🇳, KZT 🇰🇿
- **Europa**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰, HUF 🇭🇺, PLN 🇵🇱, CZK 🇨🇿, RUB 🇷🇺, TRY 🇹🇷
- **Medio Oriente e Africa**: SAR 🇸🇦, QAR 🇶🇦, AED 🇦🇪, KWD 🇰🇼, BHD 🇧🇭, JOD 🇯🇴, ILS 🇮🇱, EGP 🇪🇬, ZAR 🇿🇦
- **Americhe**: MXN 🇲🇽, BRL 🇧🇷, ARS 🇦🇷

## 📝 Note importanti

- **Formato delle quotazioni**: won per un'unità della valuta estera (ad es. 1 USD = 1331,1 KRW il 19 novembre 2026); lo yen, la rupiah e il dong sono quotati per 100 unità. LibreFolio normalizza il tasso dietro le quinte.
- **Quali tassi**: USD e CNY sono i tassi di base della banca; gli altri sono tassi di arbitraggio che la banca costruisce a partire da essi.
- **Due decimali**: le valute di valore unitario basso si muovono a scatti ampi: il tögrög mongolo (0,37 KRW) si muove di circa il 3%, mentre il peso argentino si muove di circa l'1%.
- **Rublo russo**: il tasso RUB è quello pubblicato dalla Banca di Corea, non quello della Banca centrale russa.
- **Fonte e condizioni**: le condizioni d'uso vengono accettate quando si richiede la chiave e non è stato possibile leggerle in anticipo. LibreFolio scarica i tassi solo per la tua istanza. La descrizione del provider indica la fonte: «Fonte: Bank of Korea (ECOS)».

## 🔑 Come ottenere la chiave API {: #key }

Il servizio dati della banca, ECOS, richiede una chiave, che è gratuita.

1. Apri il sito ECOS Open API: [ecos.bok.or.kr/api](https://ecos.bok.or.kr/api/), e registrati per richiedere una chiave di autenticazione. Mantienila privata: è tua.
2. Un **amministratore** del tuo LibreFolio la imposta, in uno dei due modi:
    - nelle impostazioni dei plugin dell'istanza, per il provider FX **BOK**, nel campo **Chiave API**;
    - oppure con la variabile d'ambiente `LIBREFOLIO_PLUGIN_FX_BOK_API_KEY`, che quindi **blocca** il campo.

   Come funzionano le impostazioni dei plugin e le variabili: [Impostazioni dei plugin](../../settings/plugins/index.md) (manuale utente) e [Impostazioni dei plugin](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings) (amministratore). La chiave è un [segreto](../../settings/plugins/secrets.md#secrets).

Finché la chiave non viene impostata, BOK è [da configurare](../../settings/plugins/status.md#configured): nella finestra del percorso di una coppia
(ad esempio KRW → USD), il percorso è in grigio, e cliccandolo viene indicato che manca la chiave API ECOS della Banca di Corea;
il pulsante **Configura** disponibile per l'amministratore apre, in quella finestra, lo stesso campo **Chiave API**. La sincronizzazione non chiama la banca.
