# 💱 Currency Codes That Are Not ISO Codes {: #currency-codes }

LibreFolio saves a currency only as an ISO 4217 alphabetic code (`EUR`, `USD`). A database from an earlier version can also hold a name or a numeric code, saved as written: `Euro`, `978`.

Such a value still reads, but an edit that saves its row again is refused until the code is corrected, and its amounts are not summed with those of the ISO code: `978` and `EUR` make two balances. A restored backup can bring such values back.

Shortly after every start, the log warns when the database holds some; LibreFolio does not change them by itself:

```text
Stored currency codes that are not ISO 4217 codes: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them)
```

**On the host** or **in Docker with the server running** (`docker compose exec librefolio python dev.py db currencies`):

```bash
# Where each value is stored, how many rows hold it, and the ISO code it stands for
pipenv run ./dev.py db currencies

# Another database file, such as a copy
pipenv run ./dev.py db currencies /path/to/copy/app.db
```

The command lists the values without changing anything.

- 🔎 Each line names the place (`transactions.currency`, `assets.currency`, the steps of an FX route, a provider's settings, a user's base currency…), the value, how many rows hold it and the ISO code it stands for: `978` is `EUR`, `US DOLLAR` is `USD`.
- ➖ A dash: no single code. A name two currencies share (`Bolívar Soberano`: `VED` or `VES`), a value that is not a currency, or a code that counts cents rather than units (`GBX`, `ZAC`, `ILA`), never to be simply renamed.
- 🔤 A code in lower case or with spaces (`eur`) is listed too: the right currency, in a form that exact comparisons miss.
- 🧱 A value saved as raw bytes or as text that is not valid UTF-8, which only a damaged or hand-made database holds, appears in SQLite's notation (`X'455552'`) with a dash: it is never a code.
- 🚦 Exit `0` when every code is ISO, `1` when it lists some, `2` when it cannot read the database.
