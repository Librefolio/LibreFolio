# 💱 Codici valuta che non sono codici ISO {: #currency-codes }

LibreFolio salva una valuta solo come codice alfabetico ISO 4217 (`EUR`, `USD`). Un database di una versione precedente può contenere anche un nome o un codice numerico, salvato così come scritto: `Euro`, `978`.

Un valore del genere si legge ancora, ma una modifica che risalva la sua riga viene rifiutata finché il codice non è corretto, e i suoi importi non vengono sommati con quelli del codice ISO: `978` e `EUR` formano due saldi. Un backup ripristinato può riportare indietro tali valori.

Poco dopo ogni avvio, il log avvisa quando il database ne contiene alcuni; LibreFolio non li cambia da solo:

```text
Stored currency codes that are not ISO 4217 codes: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them)
```

**Sull'host** o **in Docker con il server in esecuzione** (`docker compose exec librefolio python dev.py db currencies`):

```bash
# Dove è memorizzato ogni valore, quante righe lo contengono e il codice ISO che rappresenta
pipenv run ./dev.py db currencies

# Un altro file di database, ad esempio una copia
pipenv run ./dev.py db currencies /path/to/copy/app.db
```

Il comando elenca i valori senza cambiare nulla.

- 🔎 Ogni riga indica il punto (`transactions.currency`, `assets.currency`, i passaggi di un percorso FX, le impostazioni di un provider, la valuta di base di un utente…), il valore, quante righe lo contengono e il codice ISO che rappresenta: `978` è `EUR`, `US DOLLAR` è `USD`.
- ➖ Un trattino: nessun codice univoco. Un nome condiviso da due valute (`Bolívar Soberano`: `VED` o `VES`), un valore che non è una valuta, o un codice che conta centesimi anziché unità (`GBX`, `ZAC`, `ILA`), che non va mai semplicemente rinominato.
- 🔤 Viene elencato anche un codice in minuscolo o con spazi (`eur`): la valuta giusta, in una forma che i confronti esatti non trovano.
- 🧱 Un valore salvato come byte grezzi o come testo non UTF-8 valido, che solo un database danneggiato o fatto a mano contiene, appare nella notazione di SQLite (`X'455552'`) con un trattino: non è mai un codice.
- 🚦 Uscita `0` quando ogni codice è ISO, `1` quando ne elenca alcuni, `2` quando non riesce a leggere il database.
