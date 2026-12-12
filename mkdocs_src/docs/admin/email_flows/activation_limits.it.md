# 🚦 Limiti sulle email di attivazione e reimpostazione password {: #activation-limits }

Le email che attivano un account e quelle che reimpostano una password sono trattenute da **due contatori**, gli stessi per ogni modo di richiederle.
Ognuno conta sugli ultimi 60 minuti, nella memoria di ciascun processo del server.

| Contatore | Variabile | Predefinito | Cosa conta |
| --- | --- | --- | --- |
| **Per indirizzo** | `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | 20 all'ora | Le email che partono per un indirizzo client (un indirizzo IPv6 per il suo /64), in un unico conteggio: le registrazioni, ogni **Invia di nuovo il link** con la password corretta e ogni **Password dimenticata?** per un account che esiste. I tentativi non contano (diagramma sotto). |
| **Per istanza** | `LIBREFOLIO_SMTP_MAX_PER_HOUR` | 50 all'ora | Ogni email che l'istanza invia: attivazioni, reimpostazioni, inviti, avvisi. |

**Il contatore per indirizzo conta le email che partono, non i tentativi:**

```mermaid
flowchart TD
    REQ["Registrazione, Invia di nuovo il link,<br>Password dimenticata?"] --> FULL{"Contatore per<br>indirizzo pieno?"}
    FULL -->|"sì, registrazione"| HELD["Account creato,<br>email trattenuta"]
    FULL -->|"sì, gli altri due"| REJ["Rifiutato subito,<br>prima della password"]
    FULL -->|"no"| NEXT["Gli altri controlli<br>(diagramma sotto)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REJ no
```

**Quando il contatore non è pieno**, il posto viene consumato solo se gli altri controlli passano:

```mermaid
flowchart TD
    OTHER{"Gli altri controlli: password,<br>nome esistente, account, casella, istanza"} -->|"rifiutato"| FREE["Nessun posto consumato"]
    OTHER -->|"superato"| SEND["Consuma un posto, ora"]
    SEND --> SMTP{"Il server SMTP<br>lo accetta?"}
    SMTP -->|"no"| CNT["Resta conteggiata:<br>è stata tentata"]
    SMTP -->|"sì"| OK["Inviata"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class OK ok
```

Non costano nulla al contatore:

- una password errata: ha il proprio limite;
- una richiesta per un nome che nessun account ha (per **Password dimenticata?**, la risposta è la stessa che un account corrisponda o no);
- una richiesta rifiutata da un altro limite, come un **Invia di nuovo il link** rifiutato dal limite per account o per casella.

Altri tre limiti restano come sono. Non sono contatori di email di attivazione, e raramente contano per un account la cui email è stata trattenuta: nulla ha ancora raggiunto la sua casella.

| Limite | Si applica a |
| --- | --- |
| Il limite dell'accesso sulle **password errate** ([Accessi falliti](../configuration_accounts/login_limit.md#login-limit)) | **Invia di nuovo il link**, che lo condivide con la pagina di accesso. |
| **3 email all'ora alla stessa casella** | LibreFolio non può essere usato per inondare l'indirizzo di qualcun altro. |
| **1 email ogni 5 minuti, e 3 all'ora, per lo stesso account** | **Invia di nuovo il link**. |

**Quanto attendere.** La risposta dice quanti secondi attendere, e quel tempo è esatto: il **più lungo** delle attese dei contatori che hanno trattenuto la richiesta.
La stessa richiesta fatta in quel momento passa, a meno che altri dalla stessa rete non abbiano usato il posto nel frattempo: la risposta allora dice il nuovo tempo.

**Un esempio.** Un ufficio con un indirizzo internet e un limite di 20.

| Ora | Cosa succede |
| --- | --- |
| 9:00 – 9:40 | Venti colleghi si registrano: le loro venti email partono. |
| 9:45 | Il ventunesimo, Mario, si registra. Il suo account è creato, ma la sua email è trattenuta: la pagina gli dice di riprovare tra circa 15 minuti, il tempo finché l'email delle 9:00 non esce dal conteggio alle 10:00. |
| 9:46 | Mario accede e chiede di nuovo il link: lo stesso contatore lo rifiuta, per 14 minuti. |
| 10:00 | Chiede di nuovo con nome utente e password: il link parte. |

Il contatore per indirizzo è condiviso di proposito, con una conseguenza da sapere: quando una rete ha esaurito il suo conteggio con le registrazioni, anche **Password dimenticata?** da quella rete attende, finché un posto non si libera.

Per una rete in cui molte persone si registrano insieme, come una scuola o un ufficio, alza `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` **nel file `.env`**.
Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
