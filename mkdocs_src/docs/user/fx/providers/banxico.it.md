# <img src="https://www.banxico.org.mx/favicon.ico" alt=""> Banco de México (BANXICO)

Il provider **Banco de México (BANXICO)** recupera i tassi di cambio ufficiali della banca centrale messicana, quotati rispetto al peso messicano (MXN). Il suo valore principale è il **FIX**, il tasso ufficiale dollaro USA / peso usato in Messico, con uno storico che risale al 1991. Richiede un token API gratuito della banca: [vedi sotto](#token).

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso giornaliero, aggiornato ogni giorno bancario messicano
- ✅ **Storico**: USD dal 12 novembre 1991; EUR, JPY, GBP, CNY e SDR dal 31 luglio 2018
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi FX)

## 🔧 Specifiche

- **Valuta di base**: MXN 🇲🇽
- **Frequenza di aggiornamento**: ogni giorno bancario messicano; il FIX è determinato alle 12:00 ora di Città del Messico
- **Chiave API**: necessaria (gratuita): [Ottenere il token API](#token)

## 💰 Valute supportate

Un elenco fisso di sei valute, tutte quotate rispetto a MXN:

- **USD** 🇺🇸: il **FIX** ufficiale, dal 1991
- **EUR** 🇪🇺, **JPY** 🇯🇵, **GBP** 🇬🇧, **CNY** 🇨🇳 e **XDR** (il diritto speciale di prelievo del FMI): quotazioni giornaliere, dal 2018

## 📝 Note importanti

- **Formato delle quotazioni**: i tassi sono espressi come MXN per un'unità della valuta estera. LibreFolio normalizza il tasso dietro le quinte.
- **Quale tasso del dollaro**: USD è il FIX, determinato alle 12:00 ora di Città del Messico di ogni giorno bancario e datato quel giorno, non il giorno in cui lo pubblica il Diario Oficial (DOF). Le route che usano BANXICO lo mostrano come nota ℹ️.
- **Incrementi dello JPY**: lo yen è pubblicato con quattro decimali (per esempio 0,1160 MXN), quindi il suo tasso si muove a passi di circa lo 0,1%.
- **Giorni festivi**: nessun tasso nei giorni festivi bancari messicani.
- **Fonte**: i termini d'uso della banca («Salvedad de uso») consentono di riutilizzare i suoi dati se vengono citati la fonte e l'indirizzo web della banca. La descrizione del provider lo riporta: «Fonte: Banco de México (banxico.org.mx)».

## 🔑 Ottenere il token API {: #token }

Il servizio dati della banca richiede un token, ed è gratuito.

1. Apri la pagina del token della banca: [banxico.org.mx/SieAPIRest/service/v1/token](https://www.banxico.org.mx/SieAPIRest/service/v1/token).
2. Alla voce «Solicitar token», digita il codice di sicurezza dell'immagine e richiedi il token: la pagina lo mostra, una stringa di 64 caratteri. Tienilo privato: è tuo.
3. Un **amministratore** del tuo LibreFolio lo imposta, in uno dei due modi:
    - nelle impostazioni dei plugin dell'istanza, per il provider FX **BANXICO**, il campo **Token API**;
    - oppure con la variabile d'ambiente `LIBREFOLIO_PLUGIN_FX_BANXICO_TOKEN`, che quindi **blocca** il campo.

   Come funzionano le impostazioni dei plugin e le variabili: [Impostazioni dei plugin](../../settings/plugins/index.md) (manuale utente) e [Impostazioni dei plugin](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings) (amministratore). Il token è un [segreto](../../settings/plugins/secrets.md#secrets).

Finché il token non è impostato, BANXICO è [da configurare](../../settings/plugins/status.md#configured): nella finestra della route di una coppia FX
(per esempio MXN → USD) la sua route è in grigio e, cliccandola, viene segnalato che manca il token API di Banxico; il
pulsante **Configura** disponibile lì per un amministratore apre lo stesso campo **Token API**. La sincronizzazione non chiama la banca.

La banca limita ciascun token a 200 richieste ogni 5 minuti e 10 000 al giorno; LibreFolio effettua una richiesta per aggiornamento, ben al di sotto di tale limite.
