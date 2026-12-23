# LibreFolio — i dati di $username

Scaricati il $date (UTC). Sono i tuoi dati in file che puoi aprire ovunque e reimportare in LibreFolio uno per uno, su
questa istanza o su un'altra.

## Che cosa c'è

| Cartella o file | Che cosa contiene |
|---|---|
| `account/` | Il tuo profilo, le tue impostazioni, quelle dei plugin e i dati degli asset che hai corretto a mano. Da leggere, non da reimportare. |
| `brokers/<broker>/transactions.csv` | Tutte le transazioni di un broker che puoi vedere. |
| `brokers/<broker>/reports.zip` | I report caricati su quel broker, così com'erano. Solo per i broker di cui sei proprietario. |
| `assets/<asset>/prices.csv`, `events.csv` | I prezzi e gli eventi (dividendi, frazionamenti) di ogni asset delle tue transazioni. |
| `fx/<coppia>/rates.csv` | I tassi di cambio fra le valute dei tuoi dati. |
| `files/` | I file che hai caricato. |
| `MISSING.txt` | Solo se un file è stato eliminato durante lo scaricamento: i nomi di quelli che mancano. |

Se in una cartella manca un file, non c'era niente da scrivere.

## Come reimportarli

Parti dalle transazioni: hanno bisogno del loro broker, e l'importazione ti aiuta a creare gli asset.

**Transazioni.** Crea il broker, poi apri **Transazioni**, **Importa**, scegli il suo `transactions.csv` e il plugin
**CSV generico**. Commissioni e tasse tornano collegate alla loro operazione, e i cambi di valuta tornano in coppia.
Guida: https://librefolio.github.io/LibreFolio/it/user/transactions/import/generic-csv/

> Importa il `transactions.csv` oppure i report dello stesso broker, non entrambi: contengono le stesse operazioni.

**Due asset con lo stesso codice.** Se due asset di un file hanno lo stesso ISIN o lo stesso simbolo, lo tiene il primo.
Il secondo è scritto con il codice successivo (`asset_symbol`) o con il solo nome (`asset_name`): controlla quale asset
gli propone l'importazione.

**Spostamenti fra due broker.** Un file è un solo broker, quindi ogni spostamento è diviso in due: le quote escono da un
file ed entrano in un altro come `ADJUSTMENT`, i contanti come `WITHDRAWAL` e `DEPOSIT`. Importa entrambi i broker, poi
collega le due metà con i suggerimenti del workspace bulk.
Guida: https://librefolio.github.io/LibreFolio/it/user/transactions/bulk-workspace/

**Report.** Estrai `reports.zip` e importa un report come la prima volta, con il plugin del suo broker.
Guida: https://librefolio.github.io/LibreFolio/it/user/transactions/import/

**Prezzi ed eventi.** Apri l'asset, **Modifica prezzi e eventi**, scegli la scheda, poi **Importa CSV**. Se l'asset ha un
provider, gli eventi arrivati da lì restano fuori: li riporta una sincronizzazione.
Guida: https://librefolio.github.io/LibreFolio/it/user/assets/detail/data-editor/

**Tassi di cambio.** Apri la coppia, poi il suo editor dati e **Importa CSV**.
Guida: https://librefolio.github.io/LibreFolio/it/user/fx/detail/data-editor/

**File.** Caricali di nuovo dalla pagina **File**.
Guida: https://librefolio.github.io/LibreFolio/it/user/files/

Un apostrofo davanti a un testo che comincia con `=`, `+`, `-` o `@` impedisce a un foglio di calcolo di eseguirlo come
formula. L'importazione lo toglie.

## Che cosa non c'è

- I dati delle altre persone: i loro broker, i loro file, le loro impostazioni.
- I report dei broker che puoi vedere ma di cui non sei proprietario.
- La tua password e le chiavi che hai dato ai plugin: `plugin_settings.json` dice solo se ciascuna è impostata.
- Il legame fra un dividendo e l'evento del suo asset.
- Quello che vive solo nel tuo browser, come le bozze dell'AI Export e le impostazioni dei grafici.
