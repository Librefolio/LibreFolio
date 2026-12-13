# 🔄 L'avvio dopo un ripristino {: #next-start }

Un ripristino confermato attende il prossimo avvio di LibreFolio, dall'app come dalla riga di comando. Quell'avvio scambia i dati e conserva lo scambio solo se si completa: fino ad allora i dati precedenti sono ancora lì.

```mermaid
flowchart LR
    A[Ripristino confermato] --> B[Avvio successivo: scambio]
    B --> C{Il primo avvio si completa?}
    C -- sì --> D[Ripristino conservato, dati precedenti rimossi]
    C -- no --> E[L'avvio successivo rimette i dati precedenti]
```

---

## 🔀 Cosa cambia {: #what-changes }

- 🔀 **Lo scambio.** Il database e le tre cartelle di file cambiano posto con la copia verificata, in un istante qualunque sia la dimensione. `secrets/`, `logs/`, `scheduler_state.json` e `backups/` restano come sono: l'installazione mantiene la propria chiave dell'istanza, e le chiavi dei provider di dati sono già state ricifrate con essa sulla copia.
- 🚪 **Ogni sessione termina.** Tutti accedono di nuovo, su ogni dispositivo, con un account del backup e la password che aveva allora.
- 🔗 **I link monouso vengono revocati.** Nessun link di invito, reimpostazione password o verifica email inviato prima funziona più, nemmeno quelli nel backup: inviane di nuovi.
- ✅ **Il primo avvio deve completarsi.** Se fallisce (migrazione fallita, file danneggiato), l'avvio successivo rimette da solo i dati precedenti, e `backup pending`, come la scheda in Impostazioni › Amministrazione › Backup, dice che il rollback è stato eseguito, con il motivo.

??? info "👤 Un account in attesa della verifica email"

    Smette di attendere: quando il suo proprietario chiede alla pagina di accesso un nuovo link, la pagina risponde che l'account è disabilitato. Un amministratore lo riattiva con **Riattiva** ([Cosa fa ogni azione](../users/accounts.md#actions)) o lo elimina ([Eliminare un account](../users/delete.md#delete)) così che il suo proprietario si registri di nuovo.

---

## 🔌 Chi riavvia LibreFolio {: #supervisors }

Avvii tu il ripristino: con il riavvio della riga di comando, o con **Ripristina e riavvia** in Impostazioni › Amministrazione › Backup, che arresta LibreFolio. Nulla in LibreFolio riavvia il server: lo fa ciò che lo supervisiona, dopo quell'arresto e dopo un primo avvio che fallisce.

| Supervisore | Riavvia LibreFolio da solo |
| --- | --- |
| Docker Compose | Con `restart: unless-stopped`, in entrambi i file compose forniti con LibreFolio |
| systemd | Con `Restart=always` |
| Nessuno | No: avvia LibreFolio tu stesso, e il ripristino, o il ritorno allo stato precedente, avviene a quell'avvio |

!!! warning "🔁 Una policy che riavvia solo dopo un errore"

    **Ripristina e riavvia** arresta LibreFolio in modo pulito: una policy come `on-failure` non lo avvia dopo quell'arresto.

---

<nav class="lf-step-nav" markdown>
[← 2. Verificare un backup](check.md){ .lf-step-nav__prev }
[Cosa comporta →](index.md#what-follows){ .lf-step-nav__next }
</nav>
