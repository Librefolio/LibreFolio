# 🔐 2. Accedi

Dopo la registrazione, torni alla pagina di accesso.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="01-login"
         alt="La scheda di accesso: il campo Nome utente o Email, il campo Password, Password dimenticata?, il pulsante Accedi e il link Registrati qui">
</div>

1. Digita il tuo nome utente esattamente come l'hai scelto, maiuscole comprese, oppure il tuo indirizzo email.
2. Digita la tua password e fai clic su **Accedi**.

Se LibreFolio ti ha chiesto di confermare il tuo indirizzo email, apri prima il link che ti ha inviato via email:
vedi [Se LibreFolio ti chiede di confermare la tua email](register.md#verify-email). Sotto la scheda, come in ogni pagina
di accesso, una riga contiene le [note legali](../settings/about/index.md#legal-notice) della tua istanza.

!!! note "Troppi tentativi di accesso"

    Dopo 10 password errate in 15 minuti per lo stesso nome utente o indirizzo email da un indirizzo IP, o 50 da quell'indirizzo IP, la pagina dice *Troppi tentativi di accesso: attendi qualche minuto e riprova.* Anche la password corretta viene allora rifiutata per un massimo di 15 minuti.

    Il tuo amministratore può anche farti entrare subito, riavviando LibreFolio.

??? info "Dati di una versione precedente"

    Un account può avere un nome utente con una `@`, come `anna@example.com`. Accedi invece con il tuo indirizzo email.

---

## 🪪 Se c'è un pulsante «Accedi con …» {: #provider }

Il tuo amministratore ha collegato LibreFolio a un provider di accesso: con quel pulsante entri con l'account che hai lì, senza una password di LibreFolio. Se nella pagina c'è solo quello, è l'unico modo di entrare.

- ⏳ Resti dentro per 24 ore al massimo, poi premi di nuovo il pulsante.
- 🔗 **Hai già un account qui?** Entra una volta con la password, poi collegalo dal tuo Profilo: [Account SSO](../settings/profile/sso.md#link).
- 🆘 **Non ti fa entrare?** La pagina dice perché e a chi chiedere. Se lì non hai più un utente, o ne hai uno nuovo, un amministratore di LibreFolio ti dà un [link per rientrare](#password-reset-link): i tuoi dati sono ancora qui.

---

## 📧 Se hai dimenticato la password {: #forgot-password }

Nella pagina di accesso, fai clic su **Password dimenticata?**. Quando la tua istanza può inviare email, la pagina ha un
modulo in alto:

1. Digita il tuo nome utente o il tuo indirizzo email, poi fai clic su **Inviami un link per reimpostare la password**.
2. La pagina risponde *Email inviata: controlla anche lo spam.*, allo stesso modo indipendentemente dal fatto che un account corrisponda o meno: controlla la posta in arrivo e la
   cartella spam.
3. Apri l'email *Reimposta la password di LibreFolio* e fai clic su **Scegli una nuova password**. La pagina
   che si apre è quella di un link inviato da un amministratore: segui
   [Se un amministratore ti ha inviato un link per reimpostare la password](#password-reset-link) dal passaggio 2.

- ⏱️ Il link funziona una sola volta, per 30 minuti.
- 📭 Non hai ricevuto l'email dopo qualche minuto? L'account potrebbe essere disattivato o registrato con un altro
  indirizzo, oppure le richieste sono arrivate troppo ravvicinate: riprova più tardi o chiedi al tuo amministratore.
- ⏳ Dopo una richiesta, il pulsante conta alla rovescia 5 minuti prima che tu possa chiedere di nuovo: il server invia
  al massimo un'email ogni 5 minuti per lo stesso account. Ricaricare la pagina mantiene il conto alla rovescia.
- 💻 Quando la tua istanza non può inviare email, la pagina mostra invece il comando che il tuo amministratore esegue
  sul server per reimpostare una password: chiedi a lui.

---

## 🔑 Se un amministratore ti ha inviato un link per reimpostare la password {: #password-reset-link }

Il tuo amministratore può anche inviarti un link per scegliere tu stesso una nuova password, via messaggio o
email.

1. Apri il link: la pagina mostra l'account a cui appartiene.
2. Digita due volte la nuova password: deve rispettare le regole mostrate sotto il campo.
3. Fai clic su **Imposta la nuova password**. Torni alla pagina di accesso, con una conferma: accedi con
   la nuova password.

- ⏱️ Il link funziona una sola volta, per 30 minuti. Se la pagina dice che è scaduto, è già stato usato o
  è stato revocato, chiedine uno nuovo: ogni nuovo link revoca quelli inviati prima.
- 🚪 Impostare la nuova password disconnette il tuo account da ogni dispositivo: accedi di nuovo con la nuova
  password su ciascuno di essi.
- 🪪 Se la pagina si chiama **Rientra in LibreFolio**, puoi anche collegare il tuo utente del provider con il suo pulsante,
  o soltanto quello: allora non serve una password.

---

## 🔗 Voci correlate

- 🔑 **[Cambia password](../settings/profile/password.md)** — Cambiala dal tuo Profilo una volta effettuato l'accesso

<nav class="lf-step-nav" markdown>
[← 1. Registra il tuo account](register.md){ .lf-step-nav__prev }
[3. Configurazione iniziale e tour rapido →](welcome.md){ .lf-step-nav__next }
</nav>
