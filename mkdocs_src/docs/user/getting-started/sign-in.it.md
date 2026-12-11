# 🔐 2. Accedi

Dopo la registrazione, torni alla pagina di accesso. Accedi con il tuo nome utente (o email) e la tua
password. Digita il nome utente esattamente come l'hai scelto, maiuscole comprese. Se il tuo nome utente contiene
una `@`, accedi invece con il tuo indirizzo email.
Se LibreFolio ti ha chiesto di confermare il tuo indirizzo email, apri prima il link che ti ha inviato via email:
vedi [Se LibreFolio ti chiede di confermare la tua email](register.md#verify-email).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="01-login" alt="Pagina di accesso" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Sotto la scheda, come in ogni pagina di accesso, una riga contiene le [note legali](../settings/about/index.md#legal-notice)
della tua istanza.

!!! note "Troppi tentativi di accesso"

    Dopo 10 password errate in 15 minuti per lo stesso nome utente o indirizzo email da un indirizzo IP,
    o 50 da quell'indirizzo IP, la pagina di accesso da lì dice *Troppi tentativi di accesso: attendi qualche minuto e riprova.*
    Finché l'attesa non è terminata, anche la password corretta viene rifiutata: attendi fino a 15 minuti, poi
    accedi. Il tuo amministratore può anche farti entrare subito, riavviando LibreFolio.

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
