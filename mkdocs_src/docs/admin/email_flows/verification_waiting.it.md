# ⏳ Account in attesa {: #verification-waiting }

Un account creato dalla pagina di registrazione mentre **Richiedi verifica email** è attivo attende finché il suo proprietario non apre il link che gli è stato inviato: fino ad allora non può accedere ([chi attende](verification.md#verification)). Come diventa attivo, o come lo respingi:

**Verso Attivo:**

```mermaid
flowchart TD
    W["In attesa, link valido<br>(posto occupato)"] -->|"clic su Conferma"| A["Attivo"]
    W -->|"Riattiva, o user activate"| A
    W -->|"24 ore: il link scade"| E["In attesa, link scaduto<br>(posto libero)"]
    E -->|"Invia di nuovo il link"| W
    E -->|"Riattiva, o user activate"| A
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

**Per respingerlo:**

```mermaid
flowchart TD
    W["In attesa, link valido<br>(posto occupato)"] -->|"Elimina"| D["Eliminato"]
    E["In attesa, link scaduto<br>(posto libero)"] -->|"Elimina"| D
    W -->|"user deactivate, o<br>PATCH is_active false"| X["Disattivato:<br>link disattivati, posto libero"]
    E -->|"user deactivate, o<br>PATCH is_active false"| X
```

**Dove:** in **Impostazioni › Amministrazione › Utenti**, un account in attesa mostra il badge **In attesa di verifica**, non **Disattivato**, anche una volta scaduto il suo link.
Passa il mouse sul badge, o apri la riga, per il suggerimento: il proprietario non ha ancora aperto il link, l'accesso ne offre uno nuovo, e **Riattiva** fa entrare l'account subito.

| Passo | Fatti che il diagramma non dice |
| --- | --- |
| Il posto del limite utenti (`LIBREFOLIO_MAX_USERS`) | Occupato come se ci fosse un invito aperto. Il posto è di nuovo libero quando l'ultimo link inviato scade, 24 ore dopo; su un'istanza piena, **Invia di nuovo il link** dice al proprietario di chiedere a te. |
| **Riattiva** ([Account in attesa della loro email](../users/waiting.md#waiting)), o `user activate` sulla [riga di comando](../cli_tools/index.md) | Fa entrare l'account senza l'email: può accedere subito, e i link già inviati smettono di funzionare. Mentre il link è valido il posto è già conteggiato, quindi **Riattiva** funziona anche su un'istanza piena e `user activate` non stampa alcun avviso di limite. Una volta scaduto il link, serve un posto libero, come per qualsiasi account disattivato. |
| **Elimina** ([Eliminare un account](../users/delete.md#delete)) | Per respingerlo. La scheda Utenti stessa non offre **Disattiva** per un account che non è attivo: lì, **Elimina** è la via. |
| `user deactivate` sulla riga di comando, o l'API amministratore con `is_active: false` | Per respingerlo. Disattivato, smette di attendere: i suoi link smettono di funzionare, il suo posto è libero, la sua riga mostra **Disattivato** da quel momento in poi, e l'accesso dice al proprietario che l'account è disabilitato. |

L'endpoint dell'API amministratore:

```text
PATCH /api/v1/users/{id}
```
