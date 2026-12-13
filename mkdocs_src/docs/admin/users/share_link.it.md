# 🌐 Condividere un link

Un link di invito o di reimpostazione password, una volta creato, compare nello stesso pannello: controlli da dove parte, poi lo copi o lasci che sia LibreFolio a inviarlo per email.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-invite-link" alt="L'indirizzo del server, il link e le sue azioni"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🌐 L'indirizzo del server di un link {: #server-address }

I link di invito e di reimpostazione password compaiono nello stesso pannello:

- **Indirizzo del server**: da dove inizia il link. Compilato con `LIBREFOLIO_PUBLIC_URL` quando è il server a impostarlo, altrimenti con l'indirizzo che il browser sta usando ora. *Cambialo se i tuoi utenti raggiungono LibreFolio a un altro indirizzo*: per esempio tu sei su `http://192.168.1.10:6040` a casa, i tuoi utenti passano da `https://librefolio.example.com`.
- **Link**: l'indirizzo del server seguito dal percorso del link. **Copia** lo mette negli appunti; se il browser rifiuta, il link viene selezionato così puoi copiarlo a mano. *Valido fino a …* ne indica la scadenza.

Quando cambi l'indirizzo, mezzo secondo dopo che smetti di digitare il browser verifica che **questa** istanza risponda lì, e non un server qualsiasi: carica `<address>/api/v1/auth/address-probe.png?nonce=…`. L'indirizzo inserito in sé non viene verificato.

| Messaggio | Cosa significa |
|---|---|
| *Si sta verificando che questa istanza di LibreFolio risponda a questo indirizzo…* | La verifica è in corso |
| *Questa istanza risponde a questo indirizzo.* | Il link raggiunge questa istanza di LibreFolio |
| *Qualcosa risponde a questo indirizzo, ma non questa istanza: controlla prima di condividere.* | Un'altra istanza di LibreFolio risponde lì: probabilmente non è l'indirizzo che intendevi |
| *Non è stato possibile verificare questo indirizzo da questo browser: puoi comunque condividere il link.* | Il browser non ha caricato l'immagine ([perché](#probe-unverifiable)) |
| *Inserisci un indirizzo che inizi con http:// o https://, senza ? o #.* | Non è un indirizzo: **Copia** resta disattivato finché non lo correggi |

Qualunque sia il risultato, tranne per un indirizzo che non è tale, puoi copiare il link: la verifica è solo un consiglio. Tornando all'indirizzo inserito, il messaggio scompare. Come funziona: [Sonda dell'indirizzo](../../developer/architecture/security/address-probe.md#address-probe), per gli sviluppatori.

### ❓ Perché un indirizzo non può essere verificato {: #probe-unverifiable }

- Lì non risponde nulla: un indirizzo errato o chiuso, oppure nessuna risposta entro 8 secondi.
- Una pagina `https://` verifica un indirizzo `http://`, cosa che il browser blocca.
- Una pagina su un indirizzo pubblico verifica un indirizzo locale, che alcuni browser bloccano o consentono solo dopo aver chiesto il tuo permesso.
- Un'istanza bloccata non serve l'immagine, e una versione più vecchia di LibreFolio non può essere verificata.

!!! tip "🌐 Imposta l'indirizzo una volta"

    **Dove:** nel file `.env` di LibreFolio, l'indirizzo che i tuoi utenti aprono:

    ```bash
    LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
    ```

    Il pannello parte da lì: [Account e registrazioni](../configuration_accounts/sign_ups.md#accounts). Anche la [riga di comando](command_line/index.md) lo antepone ai link che stampa.

---

## 📧 Invia via email {: #send-by-email }

Condizione: email **Pronta** e `LIBREFOLIO_PUBLIC_URL` impostato su un indirizzo che LibreFolio può usare ([Email con un link](../email_flows/public_url.md#public-url)). Allora entrambe le finestre di dialogo dei link hanno **Invia via email** sotto il link. Senza email il pulsante non c'è: copia il link.

| | Invito | Link di reimpostazione password |
|---|---|---|
| **Destinatario** | **Invia a** parte dall'indirizzo scritto nell'invito; puoi cambiarlo. Se il campo è vuoto, l'email va all'indirizzo dell'invito; se questo non c'è, la finestra di dialogo chiede un indirizzo | Nessun campo: va all'indirizzo dell'account, e solo mentre l'account è attivo |
| **Lingua** | **Lingua dell'email**: la **Lingua predefinita** dell'istanza, a meno che tu non ne scelga un'altra | La lingua dell'account |

- 🌐 **Il link nell'email inizia con `LIBREFOLIO_PUBLIC_URL`**, qualunque cosa mostri l'**Indirizzo del server** sopra: la finestra di dialogo lo dice.
- 📨 **Il risultato** è nella finestra di dialogo: *Inviato a …* con l'indirizzo e la lingua dell'email, e un promemoria che il destinatario dovrebbe controllare anche la cartella spam se non arriva; oppure il motivo per cui l'email non è partita ([Errori di invio](../email_troubleshooting/sending.md#sending-errors)).

Regole e limiti: [Link inviati da un amministratore](../email_flows/admin_links.md#admin-links).
