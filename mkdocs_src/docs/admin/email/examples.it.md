# 💡 Esempi per server {: #examples }

**Nel `.env` di LibreFolio**, nella sezione che inizia con `# Email`: l'`.env.example` di questa versione la
contiene. Se il tuo `.env` non ha quella sezione, aggiungi in fondo il blocco dell'esempio.
Sostituisci `smtp.example.com`, gli indirizzi e la password con i tuoi, poi riavvia LibreFolio.

=== "Docker Compose + file segreto"

    La password resta fuori da `.env` e dall'ambiente del container, in un segreto Docker.

    1. **In un file accanto a `docker-compose.yml`**, come `smtp_password.txt`: salva la password. Un'interruzione
       di riga alla fine non conta; gli spazi sì.
    2. **Da terminale**, nella stessa cartella: il container vede il file con il proprietario e i permessi che ha
       sull'host, quindi rendilo leggibile all'utente che esegue LibreFolio. Con l'immagine ufficiale è `1000:1000`:

        ```bash
        sudo chown 1000:1000 smtp_password.txt
        sudo chmod 600 smtp_password.txt
        ```

        Un'immagine costruita da te può usare altri id: mettili nel comando `chown`
        ([Docker avanzato](../docker_advanced/index.md)).

    3. **In `docker-compose.yml`**: aggiungi le righe contrassegnate e lascia il resto del servizio com'è. Se il
       file ha già elenchi `secrets:`, come l'esempio `JWT_SECRET_FILE` di [Segreti](../configuration_secrets/secrets.md#secrets),
       aggiungi le nuove righe a quegli elenchi:

        ```yaml
        services:
          librefolio:
            secrets:                         # added
              - smtp_password                # added
        secrets:                             # added
          smtp_password:                     # added
            file: ./smtp_password.txt        # added
        ```

    4. **Nel `.env`**: aggiungi le variabili. Se c'è una riga `LIBREFOLIO_SMTP_PASSWORD` con un valore, rimuovila:
       avrebbe la meglio sul file.

        ```env
        LIBREFOLIO_SMTP_HOST=smtp.example.com
        LIBREFOLIO_SMTP_USER=noreply@example.com
        LIBREFOLIO_SMTP_PASSWORD_FILE=/run/secrets/smtp_password
        LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
        ```

        Nessun `LIBREFOLIO_SMTP_TLS` e nessuna porta: `starttls` sulla porta 587 è il valore predefinito.

    5. **Da terminale**: esegui `docker compose up -d`. Lo stato in
       [Impostazioni › Amministrazione › Email](email_tab.md#email-tab) indica **Pronto**.

=== "Provider di posta"

    Il tuo account sul server SMTP di un provider di posta.

    1. **Nel `.env`**, sezione `# Email`:

        ```env
        LIBREFOLIO_SMTP_HOST=smtp.example.com
        LIBREFOLIO_SMTP_USER=you@example.com
        LIBREFOLIO_SMTP_PASSWORD=your-app-password
        LIBREFOLIO_SMTP_FROM=LibreFolio <you@example.com>
        ```

        - È `starttls` sulla porta 587, i valori predefiniti. Se il provider indica la porta 465, aggiungi
          `LIBREFOLIO_SMTP_TLS=tls`: la porta segue.
        - Usa una **password per app**, non la password con cui accedi: il provider la crea per una singola
          applicazione e puoi revocarla senza toccare il tuo account.
        - Le pagine di aiuto del provider indicano nome del server, porta e crittografia, e quali indirizzi
          mittente può usare il tuo account.
        - Meglio ancora, conserva la password in un file, come nella scheda Docker Compose.

    2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`. Lo stato in
       [Impostazioni › Amministrazione › Email](email_tab.md#email-tab) indica **Pronto**.

=== "Gmail"

    Il tuo account Gmail, o di Google Workspace, tramite il server SMTP di Gmail. LibreFolio accede solo con
    utente e password, non con «Accedi con Google»: serve una **password per app**, non la password del tuo
    account Google.

    1. **Nel tuo account Google**: attiva la **Verifica in due passaggi**, se non lo è già. Le password per app
       esistono solo con essa.
    2. **Su [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)**: crea una password
       per app, con un nome come `LibreFolio`. Google la mostra come un codice di 16 caratteri, in quattro gruppi
       da quattro: copiala.

       Se la pagina non offre alcun modo per crearne una,
       [la pagina di aiuto di Google](https://support.google.com/accounts/answer/185833) spiega perché. Un account
       di lavoro o scolastico potrebbe aver bisogno del suo amministratore.
    3. **Nel `.env`**, sezione **Email**, o in fondo se il tuo `.env` non ce l'ha:

        ```env
        # =============================================================================
        # Email config gmail
        # =============================================================================
        LIBREFOLIO_SMTP_HOST=smtp.gmail.com
        LIBREFOLIO_SMTP_USER=you@gmail.com
        LIBREFOLIO_SMTP_PASSWORD=abcdefghijklmnop
        LIBREFOLIO_SMTP_FROM=LibreFolio <you@gmail.com>
        ```

        - `you@gmail.com` sta per il tuo indirizzo Gmail completo, o quello di lavoro con Google Workspace.
        - `abcdefghijklmnop` sta per la password per app: i suoi 16 caratteri **senza gli spazi**, perché LibreFolio
          usa la password esattamente come scritta, spazi inclusi. Meglio ancora, conservala in un file della
          password come nella scheda Docker Compose, anche lì senza gli spazi.
        - **Gli spazi vanno bene nel mittente, non nella password.**
        - Il mittente è lo stesso indirizzo, con o senza un nome davanti. Gmail invia solo dal tuo indirizzo, o da
          uno che hai aggiunto e confermato in **Invia messaggi come** nelle impostazioni di Gmail.
        - Nessun `LIBREFOLIO_SMTP_TLS` e nessuna porta: `starttls` sulla porta 587 è il predefinito e una delle due
          modalità di Gmail. Per l'altra, la porta 465, aggiungi `LIBREFOLIO_SMTP_TLS=tls`: la porta segue.

    4. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
    5. **In LibreFolio**, **Impostazioni › Amministrazione › Email**: lo stato indica **Pronto**. Fai clic su
       **Invia un'email di prova**: va all'indirizzo del tuo account ([L'email di prova](email_tab.md#test-email)).

    Per mantenerlo funzionante:

    - Un account Gmail personale invia circa 500 email al giorno: oltre, Gmail rifiuta per un periodo da 1 a 24
      ore. Un account Google Workspace ne ha 2.000 al giorno tramite `smtp.gmail.com`. Sono
      [i limiti di Google](https://support.google.com/mail/answer/22839), e Google può cambiarli.

      Quando Gmail
      rifiuta, l'email di prova e il log riportano il rifiuto ([Errori di invio](../email_troubleshooting/sending.md#sending-errors)).
    - Il limite di LibreFolio è di 50 email all'ora per impostazione predefinita: fino a 1.200 in un giorno. Per
      restare sotto il limite personale, **nel `.env`** aggiungi `LIBREFOLIO_SMTP_MAX_PER_HOUR=20`, cioè 480 al
      giorno, e riavvia. Il conteggio è per processo del server: [`LIBREFOLIO_SMTP_MAX_PER_HOUR`](../configuration/email.md#librefolio-smtp-max-per-hour).
    - Google revoca le password per app quando cambi la password del tuo account Google: creane una nuova,
      scrivila al posto della vecchia nel `.env` e riavvia. Anche rimuovere la password per app, nella pagina in
      cui l'hai creata, impedisce a LibreFolio di inviare.

=== "Relay locale"

    Un relay come Postfix, sulla stessa macchina o sulla tua rete, accetta posta senza login e la consegna per
    LibreFolio. Tre casi; in ognuno le variabili vanno **nel `.env`**, sezione `# Email`, poi riavvia.

    **LibreFolio sull'host, relay sulla stessa macchina:**

    ```env
    LIBREFOLIO_SMTP_HOST=localhost
    LIBREFOLIO_SMTP_TLS=none
    LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
    ```

    **LibreFolio in Docker, relay in un altro container sulla stessa rete Docker**, qui un servizio Compose
    chiamato `smtp-relay`:

    ```env
    LIBREFOLIO_SMTP_HOST=smtp-relay
    LIBREFOLIO_SMTP_TLS=none
    LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
    ```

    **LibreFolio in Docker, relay sull'host:** dentro un container, `localhost` è il container, non l'host.

    1. **In `docker-compose.yml`**: aggiungi le righe contrassegnate.

        ```yaml
        services:
          librefolio:
            extra_hosts:                                # added
              - "host.docker.internal:host-gateway"     # added
        ```

    2. **Nel `.env`**: `LIBREFOLIO_SMTP_HOST=host.docker.internal`, con `LIBREFOLIO_SMTP_TLS=none` e il mittente
       come sopra.
    3. **Nel relay**: lascia che accetti posta dalla rete Docker (in Postfix: `inet_interfaces` e `mynetworks`).

    In tutti i casi:

    - La porta 25 è la predefinita con `none`: imposta `LIBREFOLIO_SMTP_PORT` solo se il relay ascolta su un'altra.
    - Nessun utente e nessuna password: un relay senza login non li richiede.
    - Il relay consegna la posta: deve essere autorizzato a inviare per il dominio di `LIBREFOLIO_SMTP_FROM`.
    - `none` invia in chiaro: usalo solo verso la tua macchina o la tua rete. Verso qualsiasi altro server,
      Impostazioni › Amministrazione › Email e il log di avvio mostrano un [avviso](../email_troubleshooting/security.md#security).
