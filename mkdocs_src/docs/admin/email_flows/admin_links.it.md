# 📨 Link inviati da un amministratore {: #admin-links }

Un link di invito o di reimpostazione della password creato da un amministratore può essere inviato per email, invece di essere copiato a mano.

Condizione: email **Pronta** e un `LIBREFOLIO_PUBLIC_URL` utilizzabile ([Email con un link](public_url.md#public-url)).
Allora le finestre di invito e di reimpostazione della password di [Utenti e inviti](../users/share_link.md#send-by-email) mostrano **Invia per email** sotto il link.

```mermaid
---
config:
  sequence:
    actorMargin: 20
    width: 120
    messageMargin: 20
---
sequenceDiagram
    participant A as Amministratore
    participant F as Finestra
    participant L as LibreFolio
    A->>F: Invita, o<br>link di reimpostazione password
    F-->>A: Link + Invia per email
    A->>F: Invia per email
    F->>L: Solo la parte segreta
    Note over L: Email: link da<br>LIBREFOLIO_PUBLIC_URL
    L-->>F: Esito
    F-->>A: Esito
```

**L'esito**, mostrato nella finestra:

```mermaid
flowchart TD
    S["Invia per email"] --> V{"Link valido?"}
    V -->|"scaduto, usato<br>o revocato"| NO["Rifiutato:<br>creane uno nuovo"]
    V -->|"sì"| P{"Email partita?"}
    P -->|"no"| ERR["Il motivo<br>(Errori di invio)"]
    P -->|"sì"| OK["Inviata a …<br>indirizzo e lingua"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NO,ERR no
    class OK ok
```

| | Invito | Link di reimpostazione password |
| --- | --- | --- |
| **Invia a** | Inizia con l'indirizzo scritto nell'invito; puoi cambiarlo. | Nessun campo: va all'indirizzo del suo account. |
| **Lingua dell'email** | Scelta nella finestra (tabella sotto); senza scelta, la **Lingua predefinita** dell'istanza. | La lingua del suo account. |
| Contenuto | Ti nomina come la persona che invita e dice, quando è il caso, che il nuovo account sarà un amministratore. | — |
| Condizione | — | Solo finché l'account è attivo. |

| Scelta della lingua | Effetto |
| --- | --- |
| **La lingua dell'istanza** | L'email è nella **Lingua predefinita** dell'istanza ([Impostazioni globali](../settings/index.md)). |
| English, Italiano, Français, Español | Per qualcuno che ne legge un'altra. |

La lingua dell'email riguarda solo l'email: non diventa la lingua dell'account che l'invito crea.

Per impostare la **Lingua predefinita** prima che un amministratore l'abbia salvata, **nel file `.env`** (`en`, `it`, `fr` o `es`):

```bash
LIBREFOLIO_DEFAULT_LANGUAGE=it
```

Vedi [Variabili d'ambiente](../configuration_accounts/sign_ups.md#accounts).

- **Il link nell'email inizia con `LIBREFOLIO_PUBLIC_URL`**, qualunque **Indirizzo del server** mostri la finestra: solo la parte segreta del link viene inviata dalla finestra. La finestra lo dice sopra il pulsante.
- Con un provider di accesso, la pagina del link di reimpostazione della password può anche collegare l'utente che la persona ha lì ([Un link per rientrare](../users/reset_links.md#way-back)).
- Perché un'email non è partita: [Errori di invio](../email_troubleshooting/sending.md#sending-errors).
- Ogni email conta ai fini del limite orario.
