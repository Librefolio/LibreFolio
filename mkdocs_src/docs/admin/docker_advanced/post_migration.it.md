# 🩹 Correzioni post-migrazione {: #post-migration-fixes }

A ogni avvio, subito dopo le migrazioni in sospeso, il server esegue le **correzioni post-migrazione**: riparazioni che una migrazione non può fare. Cosa riparano e cosa dice il log: [Strumenti da riga di comando → Correzioni post-migrazione](../cli_tools/post_migration_fixes.md#post-migration-fixes). In Docker:

- il log è l'output del container (`./dev.py docker logs` o `docker compose logs`), salvato anche in `LibreFolio-data/logs/`;
- la copia conservata da una correzione fallita sta accanto al database, in `LibreFolio-data/sqlite/`, per esempio `app.db.pre-autoincrement-20261008T101500Z.bak`.

---

## ⏹️ Eseguire le correzioni con il server fermo {: #running-the-fixes-with-the-server-stopped }

Per vedere in anteprima le correzioni, o riprovarne una fallita all'avvio e leggerne l'errore.
`docker exec` richiede il container in esecuzione: `docker compose run` sostituisce invece il server con il tuo comando, in un container usa e getta.

**Dove: cartella di `docker-compose.yml`.** Prima sempre l'anteprima con `--dry-run`:

```bash
docker compose stop librefolio
docker compose run --rm librefolio python -m backend.app.db.post_migration --dry-run   # preview: changes nothing
docker compose run --rm librefolio python -m backend.app.db.post_migration             # apply the fixes
docker compose start librefolio
```

Risultato: lo script lavora sullo stesso database e directory dei dati del server e riporta ciò che trova:

```text
Database: /app/backend/data/prod-docker/sqlite/app.db
Integrity check: ok
Fix autoincrement: would_apply
Orphan broker folder: broker_reports/uploaded/broker_7
```

Ogni correzione è `clean` (niente da fare), `would_apply` (dry run), `applied` o `failed`; elenca anche un backup conservato, gli errori e ogni trasferimento di titoli inviato a un broker eliminato, con il costo che comporta o il motivo per cui resta com'è ([dettagli](../cli_tools/post_migration_fixes.md#post-migration-fixes)).

Codice di uscita `0` quando nulla è fallito, dry run incluso; `1` se è fallita una correzione, il controllo di integrità o la conversione di quei trasferimenti.
