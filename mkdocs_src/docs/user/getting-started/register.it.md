# 📝 1. Registra il tuo account

Il tuo account è il tuo nome utente, la tua email e la tua password: li scegli nel modulo di registrazione.

<div class="lf-screenshot-carousel" data-carousel="register-form" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="auth" data-name="02-register-empty" data-title="Modulo vuoto"
         alt="Il modulo di registrazione, vuoto: Email, Nome utente, Password e Conferma password, il pulsante Registrati e il link Accedi">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="auth" data-name="03-register-filled" data-title="Robustezza della password"
         alt="Il modulo di registrazione compilato, con la barra di robustezza su Molto forte e tutti i requisiti della password spuntati">
</div>

1. Apri il tuo indirizzo LibreFolio (ad esempio `http://localhost:6040`): si apre la pagina di accesso.
2. Clicca su **Registrati qui**.
3. Compila i tuoi dati, poi clicca su **Registrati**.

| Campo | Regola |
|---|---|
| 👤 **Nome utente** | Unico, da 3 a 50 caratteri, senza `@`: si usa per accedere. Sono ammessi spazi, lettere accentate e segni come `.`, `_`, `-` o `+` |
| 📧 **Email** | Un indirizzo valido; funziona anche per accedere |
| 🔑 **Password** e **Conferma password** | Ogni requisito dell'elenco sotto il campo; la barra di robustezza indica quando è abbastanza forte |

Un nome utente con un `@` viene rifiutato: quando accedi, LibreFolio interpreta qualsiasi cosa con un `@` come indirizzo email. Il modulo riporta *Il nome utente non può contenere @: per accedere puoi sempre usare il tuo indirizzo email.*

!!! info "Primo utente = Amministratore"

    Il primissimo account che si registra diventa l'**amministratore**: gestisce le
    **[Impostazioni globali](../../admin/settings/index.md)** a livello dell'intera istanza e ogni funzionalità di amministrazione.

??? note "Nella pagina di accesso non c'è **Registrati qui**"

    Il tuo amministratore consente l'accesso solo con un link di invito, oppure ha chiuso le registrazioni: chiedi al tuo amministratore un invito o un account. Con un invito, vedi [di seguito](#invitation-link).

---

## ✉️ Se hai ricevuto un link di invito {: #invitation-link }

Un amministratore può invitarti con un link personale, tramite messaggio o email (*Un invito per LibreFolio*, con un pulsante **Crea il tuo account**).

1. Apri il link. Il modulo di registrazione mostra una nota che segnala che hai ricevuto un invito e una seconda quando l'invito ti rende amministratore.
2. Il tuo indirizzo email è già compilato se l'amministratore lo ha scritto nell'invito: puoi cambiarlo.
3. Scegli nome utente e password, poi clicca su **Registrati**.
4. Di nuovo sulla pagina di accesso, con una conferma: accedi con il tuo nuovo account.

- ⏱️ Un link di invito funziona una sola volta, per 7 giorni. Se la pagina dice che è scaduto, è stato usato o ritirato, oppure non è valido, chiedine uno nuovo al tuo amministratore.
- 🔒 Non appena la pagina si apre, la barra degli indirizzi non mostra più la parte segreta del link. Conserva il messaggio: se la pagina dice che il link è incompleto, riaprilo da lì.
- 🚪 Se la pagina dice che la registrazione è disabilitata, l'amministratore ha chiuso le registrazioni per ora: chiedi al tuo amministratore.
- 🪪 Se la pagina ha un pulsante con il nome di un provider di accesso, premilo per usare l'account che hai lì: non scegli una password, e il tuo indirizzo email è quello del provider.
- 📬 Se l'istanza ti chiede di confermare la tua email, fallo prima di accedere ([di seguito](#verify-email)).

---

## 📬 Se LibreFolio ti chiede di confermare la tua email {: #verify-email }

Alcune istanze chiedono a ogni nuovo account di confermare la propria email prima del primo accesso. Quindi, dopo **Registrati**:

1. La pagina di accesso dice che il tuo account è stato creato e che un'email con un link valido per 24 ore è in arrivo.
   Non puoi ancora accedere.
2. Apri l'email *Conferma il tuo indirizzo email* e clicca su **Conferma il mio indirizzo email**. Se il pulsante non funziona,
   copia nel browser l'indirizzo scritto sotto di esso.
3. La pagina di LibreFolio che si apre ti chiede di confermare: clicca anche lì su **Conferma il mio indirizzo email**. Sei di nuovo
   sulla pagina di accesso, con una conferma: accedi.

Il secondo clic serve perché alcuni servizi email aprono da soli i link di un messaggio per verificarli: in questo modo si garantisce che sia tu a confermare. Se non hai creato un account su questa istanza, chiudi la pagina: non succede nulla.

### 📭 Nessuna email, o un link che non funziona {: #no-email }

Controlla prima nella cartella spam. Poi accedi con nome utente e password: LibreFolio dice che il tuo indirizzo non è ancora verificato e propone il pulsante **Rispedisci il link**.

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="login-verify-email"
         alt="La pagina di accesso dopo un tentativo di accesso con un indirizzo non ancora verificato: un avviso blu per aprire il link dell'email di attivazione o richiederne uno nuovo, con il pulsante Rispedisci il link, sopra i campi nome utente e password">
</div>

| La pagina dice | Cosa fare |
|---|---|
| Non è stato possibile inviare ora l'email di attivazione (troppe registrazioni dalla tua rete nell'ultima ora, o troppe email dall'istanza) | Il tuo account esiste, ma nessuna email ti arriverà. Attendi i minuti indicati dalla pagina, poi accedi: ti viene proposto il pulsante **Rispedisci il link** |
| Il link è scaduto | Accedi allo stesso modo: ti viene proposto un nuovo link. Se nel frattempo l'istanza non ha più posti liberi, chiedi al tuo amministratore |
| Il link è già stato usato | Il tuo account è probabilmente già attivo: accedi |
| Hai fatto troppe richieste, oppure hai sbagliato la password troppe volte | Indica tra quanti minuti puoi chiedere di nuovo |

Il link funziona una sola volta; uno nuovo sostituisce quelli precedenti. Come per un invito, non appena la pagina si apre la barra degli indirizzi non mostra più la parte segreta del link: conserva l'email finché il tuo account non è attivo.

---

## 🔗 Correlati

- ✉️ **[Inviti](../../admin/users/invitations.md)** — Come un amministratore ti invita

<nav class="lf-step-nav" markdown>
[← Per iniziare](index.md){ .lf-step-nav__prev }
[2. Accedi →](sign-in.md){ .lf-step-nav__next }
</nav>
