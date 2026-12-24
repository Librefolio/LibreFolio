# 🚪 Chi può registrarsi {: #registration }

**Dove:** **Impostazioni globali › Sicurezza › Registrazione**, oppure la scheda [Utenti](../users/places.md#registration), accanto a **Invita**: lì la modalità viene salvata subito, chiedendo prima conferma solo per **Aperta**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-registration" alt="La parte alta della scheda Utenti, con il selettore Registrazione aperto sulle sue tre modalità"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Modalità | Chi può creare un account |
|---|---|
| 🌐 **Aperta** | Chiunque raggiunga la pagina di accesso, con **Registrati qui**. |
| ✉️ **Su invito** (predefinita) | Solo le persone con un link di invito. Crea un link per persona dalla scheda [Utenti](../users/invitations.md#invitations) o dalla [riga di comando](../users/command_line/invite.md#invite), e invialo. La pagina di accesso non mostra **Registrati qui**. |
| 🔒 **Chiusa** | Nessuno, nemmeno con un link di invito. La pagina di accesso non mostra **Registrati qui**. |

- 👑 Il primo account di una nuova istanza può sempre essere creato, qualunque sia la modalità: vedi l'avviso sotto.
- 🆕 Una nuova istanza parte con **Su invito**.
- ✉️ Un link di invito funziona una sola volta, per 7 giorni, e può rendere il nuovo account amministratore. Con **Aperta**, nessuno ne ha bisogno, ma un link assegna comunque il suo ruolo.
- 💻 Qualunque sia la modalità, la [riga di comando](../cli_tools/index.md) può creare account con `user create`.
- 📏 Con un limite di utenti, nessuno può registrarsi senza invito una volta che l'istanza è piena: [Quando l'istanza è piena](../configuration_accounts/user_limit.md#user-limit).
- 🪪 Con un [provider di accesso](../configuration_accounts/sso.md#sso), la modalità vale anche per le sue persone, e il primo account di una nuova istanza può arrivare da lì. **Aperta** fa entrare chiunque abbia un account presso il provider: con uno pubblico, chiunque ([Chi entra dal provider](../configuration_accounts/sso_people.md#first-sign-in)).
- 🔒 **Nel file `.env`**, `LIBREFOLIO_REGISTRATION` fissa la modalità: il campo la mostra in entrambi i punti, non può essere modificato e dice *Impostata sul server da LIBREFOLIO_REGISTRATION: modificala lì*. **Ripristina tutti ai valori predefiniti** non la tocca. Vedi [Account e registrazioni](../configuration_accounts/sign_ups.md#accounts).

??? info "Dati da una versione precedente"

    Un'istanza aggiornata da una versione precedente mantiene la modalità che aveva, e il suo interruttore **Abilita registrazione** diventa **Aperta** se era attivo, **Chiusa** se era disattivo. Un'istanza **Aperta** resta tale finché non la modifichi (**Ripristina predefinito** propone **Su invito**): una volta che tutti hanno un account, scegli **Su invito** o **Chiusa**.

!!! warning "🆕 Una nuova istanza: crea prima il tuo account"

    Finché non esiste il primo account, chiunque raggiunga la pagina di accesso può crearlo con **Registrati qui**, qualunque sia la modalità, `LIBREFOLIO_REGISTRATION` inclusa, e quell'account diventa l'amministratore.

    Registrati appena il server è attivo, prima di renderlo raggiungibile da internet. Dal secondo account in poi, si applica la modalità: con **Su invito**, quella predefinita, la pagina di accesso non mostra più **Registrati qui**.

    Oppure crea il primo amministratore **nel terminale del server**, senza browser ([riga di comando](../cli_tools/index.md)):

    ```bash
    pipenv run ./dev.py user create <username> <email> <password>
    ```

    Con Docker: `docker compose exec librefolio python dev.py user create <username> <email> <password>`.

    Oppure imposta `LIBREFOLIO_ADMIN_EMAIL` **nel file `.env`** prima del primo avvio: LibreFolio crea da sé l'amministratore, con un link di configurazione per te, e nessuno può registrarsi al suo posto ([L'amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin)).

---

## 📢 L'avviso di registrazione aperta {: #open-registration-warning }

Mentre **Registrazione** è **Aperta**, un amministratore che apre LibreFolio a un indirizzo esterno alla rete locale legge, sopra le pagine dell'app:

*La registrazione è aperta e questa istanza è raggiungibile dall'esterno della tua rete locale: chiunque la trovi può creare un account.*

Il suo link, **Cambia chi può registrarsi**, apre **Impostazioni › Amministrazione › Impostazioni globali**. Quando `LIBREFOLIO_REGISTRATION` fissa la modalità, l'avviso indica invece quella variabile e non ha link: solo la configurazione del server (file `.env`) può cambiarla ([Account e registrazioni](../configuration_accounts/sign_ups.md#accounts)).

- 👑 Solo gli amministratori lo vedono.
- 🌐 Decide il tuo browser, in base al nome o all'indirizzo IP nella barra degli indirizzi (la porta non conta). Nulla viene inviato al server e nulla verifica se l'istanza è davvero raggiungibile da internet. Questi contano come locali, senza avviso:
    - `localhost` e ogni nome che termina in `.localhost`;
    - un nome senza punto, come `nas`, e ogni nome che termina in `.local`, `.lan`, `.home.arpa` o `.internal`;
    - gli indirizzi IPv4 di `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` e `100.64.0.0/10` (NAT carrier-grade, l'intervallo in cui Tailscale numera i suoi dispositivi);
    - l'indirizzo IPv6 `::1` e quelli di `fc00::/7` e `fe80::/10`; un indirizzo IPv4 scritto come IPv6, come `::ffff:192.168.1.10`, conta come l'indirizzo IPv4 che trasporta.

    Maiuscole e un punto finale non cambiano nulla. Ogni altro indirizzo conta come esterno, inclusi i nomi Tailscale che terminano in `.ts.net`: Tailscale Funnel può pubblicarli su internet.
- ✖️ Il pulsante di chiusura lo nasconde finché la pagina non viene caricata di nuovo.
- 🔄 Scompare non appena la modalità non è più **Aperta**: salvare **Registrazione** lo aggiorna subito.
- 🛡️ La scheda [Sicurezza](security_tab.md#security-tab) elenca lo stesso avviso tra i suoi rilevamenti finché rimane valido, anche dopo che lo hai chiuso.

Come decide, per gli sviluppatori: [L'avviso di registrazione aperta](../../developer/architecture/security/endpoints.md#open-registration-warning).
