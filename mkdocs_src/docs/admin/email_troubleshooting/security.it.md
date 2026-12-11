# 🔒 Note di sicurezza {: #security }

- **`starttls` non ripiega mai sul testo in chiaro.** Un server che non offre la crittografia non riceve né la password né il messaggio: l'email di prova fallisce con `TLS_FAILED`.
- **Il certificato viene sempre controllato**, con `starttls` e con `tls`: nessuna opzione lo salta.
- **`none` invia tutto in chiaro**: messaggi, collegamenti e la password SMTP. Usalo solo per un relay sulla tua macchina o rete.

    Verso qualsiasi altro server, Impostazioni › Amministrazione › Email mostra un avviso: *Le email, i loro collegamenti e la password SMTP viaggiano non crittografati verso un server fuori dalla rete locale*; anche il log di avvio ne ha uno ([Cosa dice il log](logs.md#logs)).
- **Tieni la password in un file segreto** (`LIBREFOLIO_SMTP_PASSWORD_FILE`) che solo l'utente che esegue LibreFolio può leggere, fuori da `.env` e fuori dalla cartella dei dati. Usa una password per l'app, o un account solo per LibreFolio, che puoi revocare autonomamente.
- **I collegamenti provengono solo da `LIBREFOLIO_PUBLIC_URL`**, mai da una richiesta: nessuno può far sì che LibreFolio invii a uno dei tuoi utenti un collegamento a un sito di terzi ([Email con un collegamento](../email_flows/public_url.md#public-url)).
- **Un collegamento di verifica va solo all'indirizzo dell'account**, e nessuno lo vede, amministratore incluso. **Invia di nuovo il collegamento** chiede la password dell'account, come il login, e un nuovo collegamento disabilita i precedenti.
- **I nomi restano su una sola riga.** Nome utente, nome dell'invitante e nome dell'istanza finiscono in un'email su una sola riga: i caratteri di controllo e le interruzioni di riga diventano spazi, i controlli bidirezionali vengono rimossi. Un nome utente costruito ad arte non può né aggiungere righe a un'email né mascherare il suo testo.
- **Nessuna parola di uno sconosciuto in un'email.** La reimpostazione della password, la verifica dell'email e le due email di un cambio di indirizzo possono essere inviate, da chi non è amministratore, a un indirizzo di sua scelta. Queste email si aprono con un semplice «Salve,», senza il nome utente.

    L'avviso non mostra alcuna parte del nuovo indirizzo, e la conferma al nuovo indirizzo nessuna del vecchio: LibreFolio non risolve i domini, quindi anche la fine di un indirizzo è scelta liberamente.

    Un collegamento di reimpostazione che invii per email è scritto allo stesso modo; il nome utente appare una volta aperto il collegamento. Solo l'email di prova e il collegamento di configurazione dell'amministratore iniziale salutano per nome: li invii tu, o chi gestisce il server.
- **Le password dimenticate non dicono a nessuno quali account esistono**: la stessa risposta per tutti, la ricerca dopo la risposta, e limiti per indirizzo, per nome utente o indirizzo email, per casella e per account ([Password dimenticate](../email_flows/forgot_password.md#forgot-password)).
- **Cambiare l'indirizzo email di un account richiede la sua password attuale.** Senza di essa, basterebbe un momento dentro la sessione di qualcuno (un cookie di sessione rubato, un computer lasciato sbloccato) per mettere il proprio indirizzo sull'account e poi reimpostarne la password.

    La reimpostazione via email esiste solo insieme a questa regola. Quando l'email funziona, anche il vecchio indirizzo riceve un avviso, e il nuovo una conferma ([Cambi di indirizzo email](../email_flows/email_change.md#email-change-notice)).
- **Il limite orario** limita ciò che l'istanza può inviare, qualunque cosa accada: alzalo solo quanto ti serve.

??? info "🏠 Cosa si intende per la tua rete locale — quando appare l'avviso"

    LibreFolio giudica `LIBREFOLIO_SMTP_HOST` così com'è scritto, senza risolvere il nome. Per locale si intende:

    - `localhost`, o un nome senza punto, come un servizio Docker Compose (`smtp-relay`) o una
      macchina della tua LAN;
    - un nome che termina in `.local`, `.lan`, `.home.arpa`, `.internal` o `.localhost`;
    - un indirizzo di loopback, privato o link-local, come `127.0.0.1`, `192.168.1.10` o
      `fd00::25`, o un indirizzo Tailscale (`100.64.0.0/10`, `fd7a:115c:a1e0::/48`).

    Qualsiasi altro server riceve l'avviso, anche uno sulla tua rete conosciuto con un nome completo come
    `relay.example.com`. Anche un nome Tailscale come `relay.tailnet.ts.net` lo riceve, mentre il suo
    indirizzo `100.x` no.
