# 📧 Cambiare la tua email {: #email-change }

La tua email è il mezzo con cui è possibile recuperare il tuo account, quindi per un nuovo indirizzo serve la tua password attuale. Quando la tua istanza può inviare email con link, attende anche che sia tu a confermarlo dal nuovo indirizzo.

??? info "Entri solo da un provider"

    Senza una password di LibreFolio, la tua email arriva dal provider: la cambi lì ([Account SSO](sso.md#email-and-password)).

---

## 🔑 Digita il nuovo indirizzo e la tua password {: #type-password }

1. Sblocca la scheda [Profilo](index.md) e digita il nuovo indirizzo in **Email**.
2. Sotto di essa compare un campo **Password attuale**: *Per cambiare l'email inserisci la password attuale. Gli altri dispositivi verranno disconnessi.* Digita la tua password; fino ad allora il pulsante di salvataggio del campo Email e **salva tutto** restano disabilitati.
3. Salva.

| La scheda dice | Cosa fare |
|---|---|
| *La password attuale non è corretta* | La tua nuova email resta nel suo campo e la password viene svuotata: digita di nuovo la password, poi salva |
| *Troppe password sbagliate: aspetta qualche minuto e riprova.* | Le password errate inserite qui e gli accessi non riusciti con il tuo nome utente dallo stesso indirizzo vengono conteggiati insieme: dopo 10 tentativi in 15 minuti, sia le password errate sia gli accessi non riusciti vengono rifiutati per un massimo di 15 minuti. Entrambi i campi mantengono quanto hai digitato: salva di nuovo al termine dell'attesa |
| Un altro motivo, ad esempio un indirizzo già usato da un altro account (come sua email o suo nome utente, indipendentemente dalle maiuscole e minuscole) | Il campo torna a mostrare la tua email attuale |

??? info "Sono cambiate solo le maiuscole"

    `Anna@example.com` al posto di `anna@example.com` è comunque il tuo indirizzo: non serve la password: la modifica viene salvata subito, nessun dispositivo viene disconnesso e l'indirizzo resta verificato. Solo per le lettere da A a Z vale questa equivalenza: `Émile@example.com` e `émile@example.com` sono due indirizzi diversi.

---

## ✅ Confermare il nuovo indirizzo {: #email-change-verified }

Quando la tua istanza può inviare email con link, un nuovo indirizzo **non viene usato finché non lo confermi**: deve essere raggiungibile e devi essere tu ad aprire il link che ricevi.

1. Salva il nuovo indirizzo con la tua password attuale. Il tuo account mantiene la sua email attuale e rimani connesso ovunque. Un riquadro blu sotto **Email** mostra l'indirizzo in attesa, **scritto per intero** così che un errore di battitura si noti, la scadenza del suo link, **Invia di nuovo** e **Annulla la richiesta**.
2. LibreFolio invia via email un link, valido **24 ore**, al **nuovo** indirizzo. L'indirizzo che hai ora riceve un avviso che è stata richiesta una modifica, senza alcun riferimento al nuovo indirizzo, e il consiglio di cambiare la password se non sei stato tu.
3. Apri il link e premi **Conferma il nuovo indirizzo**. LibreFolio apre il tuo Profilo con il nuovo indirizzo, già verificato. Rimani connesso su quel browser; ogni altro dispositivo viene disconnesso.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile-email-pending"
         alt="La scheda Profilo con una modifica di indirizzo in attesa: sotto Email, l'indirizzo attuale e un riquadro blu In attesa di conferma con il nuovo indirizzo per intero, la scadenza del suo link e i pulsanti Invia di nuovo e Annulla la richiesta">
</div>

### 🔗 Cosa mostra la pagina del link {: #link-page }

Il link conferma solo dall'interno del tuo account. Non appena si apre, prima di qualsiasi clic, la pagina controlla il link senza usarlo:

| In quel browser | La pagina mostra |
|---|---|
| L'account che ha richiesto la modifica è connesso | **Conferma il nuovo indirizzo**: basta un clic |
| Nessuno è connesso (una finestra privata, un altro browser) | Un pulsante per accedere con quell'account; torni alla pagina, dove un clic conferma |
| Un altro account è connesso | Che il link appartiene a un altro account, ma mai quale. Il suo pulsante disconnette quell'account e apre la pagina di accesso |
| Il link non funziona più: annullato, sostituito, usato, scaduto o incompleto | Che non funziona, con il link per tornare alla pagina di accesso. Nulla è cambiato: richiedi di nuovo dal tuo Profilo |

Quindi chi riceve il link per errore non può farne nulla, e il link resta valido per te. Anche un programma di posta che apre i link da solo non conferma nulla: solo il clic su **Conferma il nuovo indirizzo** lo fa.

### ⏳ Mentre l'indirizzo è in attesa {: #while-waiting }

- **Invia di nuovo**: un nuovo link, con una nuova scadenza; quello precedente smette di funzionare una volta inviata la nuova email. Tra un invio e l'altro devono passare almeno 60 secondi, con un massimo di 5 email di conferma all'ora.
- **Annulla la richiesta**: il link smette di funzionare e il tuo indirizzo resta.
- La richiesta viene annullata anche quando cambi o reimposti la password, disattivi l'account o chiedi un altro indirizzo, e quando un amministratore revoca il link dalla scheda Utenti.
- **Se l'email non parte**: la scheda spiega perché (*Non è stato possibile inviare l'email*, l'email non è disponibile al momento, ne sono state richieste troppe). Il tuo indirizzo è invariato e nulla resta in attesa: LibreFolio non lo cambia mai senza la conferma.
- **Se nel frattempo l'indirizzo viene occupato**: *Questo link non funziona più* viene mostrato quando premi **Conferma il nuovo indirizzo**.

---

## 📬 Dopo che l'indirizzo è cambiato {: #changed }

Senza link via email, l'indirizzo cambia non appena salvi; con i link, quando confermi. Poi:

- rimani connesso sul dispositivo da cui l'hai fatto; ogni altro dispositivo viene disconnesso;
- qualsiasi link di reimpostazione password inviato prima della modifica smette di funzionare, anche uno ancora in attesa nella tua vecchia casella di posta;
- quando la tua istanza può inviare email, il vecchio indirizzo riceve un avviso della modifica, senza alcun riferimento al nuovo indirizzo, con l'indicazione di cosa fare se non sei stato tu; il nuovo indirizzo riceve una conferma che ora è l'indirizzo del tuo account, senza alcun riferimento a quello vecchio. Se uno dei due non arriva, controlla anche la cartella spam.

!!! info "Perché la tua password"

    Un link di reimpostazione password inviato al tuo indirizzo consente a chiunque lo legga di scegliere una nuova password. Senza questo controllo, chiunque abbia anche solo un attimo di accesso alla tua sessione aperta (un computer lasciato sbloccato, un cookie di sessione rubato) potrebbe inserire il proprio indirizzo sul tuo account e tenerlo per sempre.

---

## 🔗 Correlati

- 🔑 **[Cambiare la password](password.md)** — Lo stesso limite sulle password errate
- 📬 **[Se LibreFolio ti chiede di confermare la tua email](../../getting-started/register.md#verify-email)** — Confermare un indirizzo in fase di registrazione
