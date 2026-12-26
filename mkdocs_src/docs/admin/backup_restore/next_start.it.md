# 🔄 L'avvio dopo un ripristino {: #next-start }

Un ripristino confermato viene applicato da un avvio di LibreFolio, quello richiesto da **Ripristina e riavvia** o da `backup restore`. Quell'avvio fa prima un backup di sicurezza dei dati così come sono, poi sostituisce i dati, e conserva il ripristino solo se si completa: fino ad allora il backup di sicurezza contiene i dati precedenti.

```mermaid
flowchart LR
    A[Ripristino confermato] --> S[Avvio successivo: backup di sicurezza]
    S --> B[Dati sostituiti]
    B --> C{Il primo avvio si completa?}
    C -- sì --> D[Ripristino conservato, backup di sicurezza eliminato]
    C -- no --> E[L'avvio successivo lo rimette a posto]
```

??? info "⏰ Un ripristino confermato che è scaduto, o ha perso la sua copia"

    In entrambi i casi i dati restano come sono, e l'archivio va controllato e confermato di nuovo:

    - **Scaduto** (`stage_expired`): sono passate 24 ore dalla conferma senza che un avvio lo applicasse. Applicato più tardi, il ripristino sostituirebbe ciò che è stato inserito nel frattempo.
    - **Copia sparita** (`stage_missing`): il container è stato ricreato prima del riavvio, con `docker compose down`, una nuova immagine o un `up -d` che lo cambia. La copia controllata attende dentro il container: riavvialo, non ricrearlo mai.

---

## 🔀 Cosa cambia {: #what-changes }

- 🛟 **Prima un backup di sicurezza.** Prima di rimuovere qualunque cosa, l'avvio fa un normale backup dei dati così come sono, senza password, e lo verifica. Compare tra i [backup sul server](kept.md#kept-backups) come **Prima di un ripristino**. Una cartella dati che non ha mai contenuto dati, o un'istanza che attende il primo ripristino senza account, non ha nulla da proteggere: nessun backup di sicurezza.
- 🔀 **I dati sostituiti.** Il database e le tre cartelle di file vengono sostituiti dalla copia verificata, uno dopo l'altro. `secrets/`, `logs/`, `scheduler_state.json` e `backups/` restano come sono: l'installazione mantiene la propria chiave dell'istanza, e le chiavi dei provider di dati sono già state ricifrate con essa sulla copia.
- 🚪 **Ogni sessione termina.** Tutti accedono di nuovo, su ogni dispositivo, con un account del backup e la password che aveva allora.
- 🪪 **Il provider di accesso è quello di questo server**, non quello del backup. Gli account collegati a un altro, e senza password, restano fuori finché non dai loro un [link per rientrare](../configuration_accounts/sso_people.md#change-provider). Un **Accesso con password** salvato su **Nessuno** resta così: [Rientrare](../configuration_accounts/password_login.md#way-out).
- 🔗 **I link monouso vengono revocati.** Nessun link di invito, reimpostazione password o verifica email inviato prima funziona più, nemmeno quelli nel backup: inviane di nuovi.
- ✅ **Il primo avvio deve completarsi.** Se fallisce (migrazione fallita, file danneggiato) o viene interrotto, l'avvio successivo rimette da solo i dati precedenti dal backup di sicurezza. `backup pending`, come la scheda in Impostazioni › Amministrazione › Backup, dice che il rollback è stato eseguito, con il motivo.
- 🗑️ **Il backup di sicurezza viene eliminato** quando il ripristino è concluso: quando viene conservato, e dopo un rollback una volta che i dati sono tornati. Per conservare i dati di prima, [fai un backup](create_app.md#settings-backup) prima di confermare.

!!! example "Lo spazio che richiede un ripristino"

    I dati occupano 400 MB e, una volta verificato l'archivio, il disco ha 600 MB liberi. L'avvio richiede spazio per il backup di sicurezza, al massimo 400 MB, più i 64 MB che LibreFolio tiene sempre liberi: 464 MB, che bastano. Con 400 MB liberi non basterebbero, e la verifica blocca il ripristino ([La riserva del disco](space.md#disk-reserve)).

??? info "👤 Un account in attesa della verifica email"

    Smette di attendere: quando il suo proprietario chiede alla pagina di accesso un nuovo link, la pagina risponde che l'account è disabilitato. Un amministratore lo riattiva con **Riattiva** ([Cosa fa ogni azione](../users/accounts.md#actions)) o lo elimina ([Eliminare un account](../users/delete.md#delete)) così che il suo proprietario si registri di nuovo.

---

## 🧹 Quando il backup di sicurezza non ha spazio {: #safety-room }

Su un disco quasi pieno, i [backup conservati sul server](kept.md#kept-backups) possono cedere il loro spazio al backup di sicurezza. L'avvio elimina solo quelli che servono, prima quelli con il database danneggiato, poi dal più vecchio, e nessuno se non basterebbe:

1. **I backup che la [pulizia automatica](kept.md#backup-cleanup) eliminerebbe comunque** vengono rimossi senza chiedere.
2. **Ogni altro viene rimosso solo con il tuo permesso**, compreso l'ultimo. Lo dai prima del ripristino, su un elenco da cui puoi scaricare: nella [finestra di conferma](restore_app.md#allow-removing), o digitando `delete` per [`backup restore`](../cli_backup/restore.md#restore-allow).

Non vengono mai eliminati: il backup che stai ripristinando, e uno creato dopo che hai dato il permesso.

| All'avvio | Cosa succede |
| --- | --- |
| Nessun permesso, e serve più spazio | Non viene eliminato nulla e il ripristino attende (`no_space`): libera spazio e riavvia LibreFolio, oppure dai il permesso adesso, [nella scheda del ripristino](restore_app.md#restore-waiting-room) o [dalla riga di comando](../cli_backup/pending.md#pending-allow) |
| Con il permesso, i backup elencati bastano | Vengono rimossi i più vecchi, quanti ne servono, e il ripristino prosegue |
| Con il permesso, non bastano nemmeno tutti, o uno non si può eliminare | Il ripristino si annulla da solo (`allowed_backups_not_enough`): i dati restano come sono |

!!! warning "Potresti restare senza backup"

    Dopo un ripristino che li ha eliminati, **Impostazioni › Amministrazione › Backup** ti dice che sul server non resta alcun backup, o nessuno integro: creane subito uno nuovo.

!!! example "Due vecchi backup per un ripristino"

    Il backup di sicurezza pesa 400 MB e il disco ha 200 MB liberi; 64 MB devono restare liberi. Tre backup conservati pesano 150 MB ciascuno, e hai consentito di eliminarli. L'avvio elimina i due più vecchi: 500 MB sono liberi, abbastanza per 464. Il terzo resta.

---

## 🔌 Chi riavvia LibreFolio {: #supervisors }

**Ripristina e riavvia**, in Impostazioni › Amministrazione › Backup, e [`backup restore`](../cli_backup/restore.md#backup-restore) dalla riga di comando riavviano LibreFolio da soli, nell'immagine Docker e con `dev.py server`: lo stesso processo riparte, e il container non viene riavviato.

Un primo avvio che fallisce termina LibreFolio: ciò che lo supervisiona lo avvia di nuovo, e quell'avvio rimette i dati precedenti.

| Supervisore | Avvia di nuovo LibreFolio dopo un avvio fallito |
| --- | --- |
| Docker Compose | Sì, con `restart: unless-stopped`, in entrambi i file compose forniti con LibreFolio |
| systemd | Con `Restart=always` |
| Nessuno | No: avvia LibreFolio tu stesso, e il ritorno allo stato precedente avviene a quell'avvio |

!!! warning "🔁 Un server avviato direttamente con uvicorn"

    Un server che avvii tu stesso con `uvicorn`, non tramite l'immagine, si limita a fermarsi con **Ripristina e riavvia** o `backup restore`. Il suo supervisore deve avviarlo anche dopo un arresto pulito: `on-failure` no.

---

<nav class="lf-step-nav" markdown>
[← 2. Verificare un backup](check.md){ .lf-step-nav__prev }
[Cosa comporta →](index.md#what-follows){ .lf-step-nav__next }
</nav>
