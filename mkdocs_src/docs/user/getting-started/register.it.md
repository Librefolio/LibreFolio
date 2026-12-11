# 📝 1. Registra il tuo account

Apri l'indirizzo di LibreFolio (ad esempio `http://localhost:6040`): compare la pagina di accesso. Fai clic su
**Registrati qui** per creare un account.

Se la pagina di accesso non mostra **Registrati qui**, il tuo amministratore consente l'accesso solo con un
link di invito, oppure ha chiuso le registrazioni: chiedi all'amministratore un invito o un account. Con un
invito, segui [Se hai ricevuto un link di invito](#invitation-link).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="02-register-empty" alt="Modulo di registrazione" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Compila i tuoi dati:

- 👤 **Nome utente** — univoco, da 3 a 50 caratteri, senza `@`: accedi con esso. Spazi, lettere accentate
  e segni come `.`, `_`, `-` o `+` sono ammessi. Quando accedi, LibreFolio interpreta
  qualsiasi cosa contenga una `@` come indirizzo email, quindi il modulo rifiuta un nome utente che la contenga: *Il nome utente non può contenere @:
  per accedere, puoi sempre usare il tuo indirizzo email.*
- 📧 **Email** — un indirizzo valido; funziona anche per l'accesso.
- 🔑 **Password** e **Conferma password** — l'indicatore di robustezza ti dice quando la password è
  abbastanza sicura.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="03-register-filled" alt="Registrazione con indicatore di robustezza della password" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! info "Primo utente = Amministratore"

    Il primissimo account a registrarsi diventa l'**amministratore**: gestisce le
    **[Impostazioni globali](../../admin/settings/index.md)** dell'istanza e ogni funzione di amministrazione.

---

## ✉️ Se hai ricevuto un link di invito {: #invitation-link }

Un amministratore può invitarti con un link personale, via messaggio o email: l'oggetto dell'email è
*Hai ricevuto un invito a LibreFolio* e il pulsante **Crea il tuo account** apre il link.

1. Apri il link. LibreFolio lo verifica, poi mostra il modulo di registrazione con una nota che hai
   ricevuto un invito; una seconda nota ti dice se l'invito ti rende amministratore.
2. Se l'amministratore ha indicato il tuo indirizzo email nell'invito, è già compilato: puoi
   modificarlo.
3. Scegli il nome utente e la password, poi fai clic su **Registrati**.
4. Torni alla pagina di accesso, con una conferma: accedi con il tuo nuovo account.

- ⏱️ Un link di invito funziona una sola volta, per 7 giorni. Se la pagina dice che il link è scaduto, è già
  stato usato, è stato revocato o non è valido, chiedi un nuovo link all'amministratore.
- 📬 Se l'istanza ti chiede di confermare il tuo indirizzo email, apri il link che ti invia via email prima di
  accedere: vedi [Se LibreFolio ti chiede di confermare la tua email](#verify-email).
- 🔒 Non appena la pagina si apre, la barra degli indirizzi perde la parte segreta del link: conserva il messaggio
  che hai ricevuto nel caso ti serva riaprire il link. Se la pagina dice che il link è incompleto,
  riaprilo da quel messaggio.
- 🚪 Se la pagina dice che la registrazione è disabilitata, l'amministratore ha chiuso le iscrizioni per ora:
  chiedi all'amministratore.

---

## 📬 Se LibreFolio ti chiede di confermare la tua email {: #verify-email }

Alcune istanze chiedono a ogni nuovo account di confermare il proprio indirizzo email prima del primo accesso. In tal caso,
dopo **Registrati**:

1. La pagina di accesso dice: *Account creato. Ti stiamo inviando un'email con un link per attivarlo:
   aprila entro 24 ore, poi accedi. Non hai ricevuto l'email dopo qualche minuto? Controlla la cartella spam, poi
   accedi con il tuo nome utente e la tua password: ti verrà offerto un nuovo link.* Non puoi ancora accedere.
2. Apri l'email *Conferma il tuo indirizzo email* e fai clic su **Conferma il mio indirizzo email**. Se il
   pulsante non funziona, copia nel browser l'indirizzo scritto sotto.
3. Il pulsante apre una pagina di LibreFolio che ti chiede di confermare. Fai clic su **Conferma il mio indirizzo email**
   lì: LibreFolio quindi conferma il tuo indirizzo e ti riporta alla pagina di accesso, con una
   conferma: accedi con il tuo nome utente e la tua password.

- 🖱️ Perché un altro clic? Alcuni servizi email aprono da soli i link di un messaggio, per verificarli:
  il clic assicura che sia tu a confermare.
- 🙋 Se non hai creato un account su questa istanza, chiudi semplicemente la pagina: non succede nulla.
- ⏱️ Il link funziona una sola volta, per 24 ore.
- 📭 Non hai ricevuto l'email? Controlla nella cartella spam. Poi, nella pagina di accesso, accedi con il tuo nome utente e
  la tua password: LibreFolio dice che il tuo indirizzo non è ancora verificato e offre **Invia di nuovo il link**
  sotto. Un nuovo link sostituisce quelli precedenti. Se chiedi troppo spesso, o dopo troppe password errate,
  la pagina ti dice tra quanti minuti puoi chiedere di nuovo.
- 🚦 Se invece la pagina di accesso dice che al momento non è stato possibile inviare l'email di attivazione, perché ci sono
  state troppe registrazioni dalla tua rete nell'ultima ora (o l'istanza ha inviato troppe
  email), nessuna email è in arrivo. Il tuo account è comunque creato: attendi i minuti indicati dalla pagina,
  poi accedi con il tuo nome utente e la tua password, e ti verrà offerto **Invia di nuovo il link**.
- ⌛ Se la pagina dice che il link è scaduto, accedi allo stesso modo: ti viene offerto un nuovo link.
  Se nel frattempo l'istanza non ha più posti liberi, chiedi al tuo amministratore.
- ✅ Se la pagina dice che il link è già stato usato, il tuo account è probabilmente già attivo:
  accedi.
- 🔒 Come con un invito, la barra degli indirizzi perde la parte segreta del link non appena la pagina
  si apre: conserva l'email finché il tuo account non è attivo.
