# <img src="https://www.bog.gov.gh/wp-content/uploads/2020/08/logo-150x150.png" alt="" width="32"> Bank of Ghana (BOG)

Il provider **Bank of Ghana (BOG)** recupera i tassi di cambio interbancari giornalieri pubblicati dalla banca centrale del Ghana, quotati contro il cedi (GHS). Oltre alle valute principali, fornisce le valute dei Paesi vicini del Ghana in Africa occidentale: la naira, il franco CFA dell'Africa occidentale, il dalasi e il leone.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso medio giornaliero, nei giorni lavorativi ghanesi
- ✅ **Storico**: da gennaio 2020
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: GHS 🇬🇭
- **Frequenza di aggiornamento**: ogni giorno lavorativo ghanese
- **Chiave API**: non richiesta

## 💰 Valute supportate

Un elenco fisso di 17 valute, tutte contro GHS:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺, NZD 🇳🇿
- **Nordiche**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰
- **Altre**: CNY 🇨🇳, ZAR 🇿🇦
- **Africa occidentale**: NGN 🇳🇬, XOF (franco CFA dell'Africa occidentale), GMD 🇬🇲, SLE 🇸🇱

## 📝 Note importanti

- **Formato delle quotazioni**: la maggior parte dei tassi è espressa in cedi per un'unità di valuta estera (ad es. 1 USD = 11,77 GHS il 19 novembre 2026); la naira, il franco CFA, il dalasi e il leone sono quotati nel senso opposto, unità per un cedi (1 GHS = 117,50 NGN). LibreFolio normalizza il tasso dietro le quinte.
- **Quale tasso**: il tasso medio, tra il tasso di acquisto e quello di vendita della banca.
- **Storico dal 2020**: la tabella della banca risale al 1996, ma i primi anni della tabella contengono vecchi cedi (prima della ridenominazione del 2007) e molti giorni con il valore di un'altra valuta. LibreFolio parte da gennaio 2020. Un singolo giorno errato può comunque comparire (CNY il 28 febbraio 2025).
- **Il leone**: fino al 10 settembre 2026 la banca quota vecchi leoni; LibreFolio li converte in nuovi leoni (SLE, 1 SLE = 1.000 vecchi leoni).
- **Lo yen** ha quattro decimali (0,0736 GHS), quindi il suo tasso si muove a scatti di circa lo 0,14%.
- **Non supportate**: l'ouguiya mauritana, il cui tasso nella tabella della banca è una parità fissa anziché un tasso di mercato, e l'unità di conto dell'ECOWAS.
- **Fonte non documentata**: i tassi provengono dai dati alla base della pagina web della banca; tali dati non sono documentati e possono cambiare senza preavviso. Se cambiano, l'aggiornamento fallisce con un errore chiaro invece di memorizzare valori errati. Le route che usano BOG lo mostrano come una nota ⚠️.
- **Fonte e termini**: la banca fornisce le informazioni a titolo di riferimento generale. LibreFolio scarica i tassi solo per la tua istanza. La descrizione del provider indica la fonte: «Fonte: Bank of Ghana».
