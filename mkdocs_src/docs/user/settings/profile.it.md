# 👤 Profilo

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile" alt="Profilo">
</div>

La scheda **Profilo** gestisce la tua **identità** in LibreFolio — chi sei e come accedi. Le scelte di visualizzazione (lingua, valuta, tema) si trovano invece in **[Preferenze](preferences.md)**; le opzioni valide per l'intera istanza si trovano in **[Impostazioni › Amministrazione › Impostazioni globali](../../admin/settings/index.md)**.

## 🔒 Blocco delle modifiche

La scheda si apre **bloccata**: i campi sono di sola lettura finché non fai clic sul ✏️ **pulsante matita** nell'intestazione. Questo evita modifiche accidentali. Se blocchi di nuovo la scheda mentre ci sono modifiche non salvate, una finestra di conferma chiede se scartarle.

Quando è sbloccata, ogni campo modificato mostra i propri pulsanti **salva** / **annulla**, e l'intestazione offre **salva tutto** e **annulla tutto** per le azioni in blocco.

## 🖼️ Avatar

Passa il mouse sul tuo avatar (quando la scheda è sbloccata) e fai clic sull'icona sovrapposta 📷 della fotocamera per aprire il selettore di immagini: scegli un'immagine esistente dalla [Libreria file](../files/index.md), una condivisa o una delle tue, oppure caricane una nuova. I caricamenti passano attraverso lo **[strumento di ritaglio immagini](../misc/image-crop.md)** con il preset *avatar* (ritaglio quadrato, anteprima circolare).

L'avatar viene salvato immediatamente ed è usato in tutta l'app dove viene mostrata la tua identità — barra laterale, condivisione dei broker ed elenchi dei collaboratori. Gli amministratori lo vedono anche in **[Impostazioni › Amministrazione › Utenti](../../admin/users/accounts.md#accounts)**, accanto al tuo nome utente.

Poiché gli altri utenti vedono il tuo avatar, la sua immagine è **condivisa**: un'immagine che carichi qui viene memorizzata come condivisa, e una delle tue immagini personali diventa condivisa quando la scegli, con un avviso (vedi [Condivisa o personale](../files/index.md#visibility)).

!!! note "Impostabile anche dalla pagina di benvenuto"

    Gli account appena creati possono scegliere la stessa immagine una volta, durante la **[configurazione iniziale al primo accesso](../getting-started.md#welcome-setup)** — è lo stesso selettore, raggiunto solo da una schermata diversa. Saltare quel passaggio lascia le tue iniziali come avatar; puoi sempre aggiungere o cambiare un'immagine più tardi da qui.

## ✏️ Nome utente, Email, Account creato

- **Nome utente** ed **Email** sono modificabili (serve la scheda sbloccata). Un nuovo nome utente si applica subito alle tue credenziali di accesso. Una nuova email richiede anche la tua password attuale e, quando la tua istanza può inviare email, attende che tu la confermi dal nuovo indirizzo: vedi [Cambiare la tua email](#email-change) qui sotto.
- **Account creato** è un campo di sola lettura che mostra la data della tua registrazione.

### 📧 Cambiare la tua email {: #email-change }

Non appena l'email nel campo è un indirizzo diverso da quello attuale, un campo **Password attuale** compare subito sotto il campo email, con un promemoria: *Per cambiare la tua email, inserisci la tua password attuale. Gli altri tuoi dispositivi verranno disconnessi.* Il pulsante di salvataggio dell'email, e **salva tutto**, restano disabilitati finché non digiti la password.

- **Password errata**: la scheda dice *La password attuale non è corretta*. La tua nuova email resta nel suo campo e viene svuotata solo la password: digitala di nuovo, poi salva.
- **Password errata, ancora e ancora**: le password errate inserite qui e gli accessi falliti con il tuo nome utente dallo stesso indirizzo si contano insieme. Dopo 10 tentativi in 15 minuti, il cambio viene rifiutato anche con la password giusta, e lo stesso vale per l'accesso con il tuo nome utente da quell'indirizzo, per un massimo di 15 minuti. La scheda dice allora *Troppe password errate: attendi qualche minuto e riprova.*, e conserva sia la tua nuova email sia la password che hai digitato: salva di nuovo quando l'attesa è terminata.
- **Email rifiutata per un altro motivo**, per esempio perché un altro account la usa già, come sua email o come suo nome utente, anche con altre maiuscole: la scheda mostra il motivo e la tua email attuale torna al suo posto.
- **Email salvata** (su un'istanza che non può inviare email con link: quando può, vedi [Confermare il nuovo indirizzo](#email-change-verified) qui sotto, dove l'indirizzo attende la tua conferma): resti connesso su questo dispositivo. Ogni altro dispositivo connesso al tuo account viene disconnesso e deve accedere di nuovo. Qualsiasi link di reimpostazione password inviatoti prima del cambio smette di funzionare, anche uno ancora in attesa nella tua vecchia casella di posta.
- **Un'email a ciascun indirizzo**: quando la tua istanza può inviare email, LibreFolio scrive all'indirizzo che avevi prima, per informarti del cambio, e al tuo nuovo indirizzo, per confermare che ora è quello del tuo account. La prima non mostra nulla del nuovo indirizzo e dice cosa fare se non hai effettuato il cambio; la seconda non mostra nulla del vecchio. Se una non arriva, controlla anche la cartella spam.
- **Sono cambiate solo le maiuscole**, come `Anna@example.com` per `anna@example.com`: è sempre il tuo indirizzo, quindi la scheda non chiede alcuna password, salvi subito, nessun dispositivo viene disconnesso e l'indirizzo resta verificato. Solo le lettere dalla A alla Z vengono confrontate in questo modo, le lettere accentate no: `Émile@example.com` e `émile@example.com` sono due indirizzi diversi.

#### ✅ Confermare il nuovo indirizzo {: #email-change-verified }

Quando la tua istanza può inviare email con link, un nuovo indirizzo **non viene usato finché non lo confermi**: chiunque digiti un indirizzo, questo deve essere raggiungibile, e devi essere tu ad aprirlo. (Senza email configurata, l'indirizzo cambia subito, come descritto sopra.)

1. Salva il nuovo indirizzo con la tua password attuale, come sopra. Il tuo account mantiene la sua email attuale e tu resti connesso su ogni dispositivo. Un riquadro blu compare sotto la riga **Email** con l'indirizzo in attesa, **scritto per intero** (così un errore di battitura si vede), la scadenza del suo link e due pulsanti: **Invia di nuovo** e **Annulla la richiesta**. Un messaggio toast dice dove è finito il link.
2. LibreFolio invia via email un link, valido **24 ore**, al **nuovo** indirizzo, e un avviso all'indirizzo che hai ora che è stato richiesto un cambio. L'avviso non dice nulla del nuovo indirizzo e indica di cambiare la password se non sei stato tu.
3. Apri il link e premi **Conferma il nuovo indirizzo**. L'indirizzo diventa quello a cui è andato il link, già verificato. **Resti connesso nel browser in cui hai confermato**: LibreFolio apre il tuo Profilo, con un messaggio che l'indirizzo è cambiato. Ogni altro dispositivo connesso al tuo account viene disconnesso e accede di nuovo con il nuovo indirizzo.

**Il link conferma solo dall'interno del tuo account.** Non appena si apre, prima di qualsiasi clic, la pagina controlla il link senza usarlo e mostra cosa può fare quel browser con esso:

- **Connesso con l'account che ha richiesto il cambio**: il pulsante **Conferma il nuovo indirizzo**, e un clic è sufficiente.
- **Non connesso** (una finestra privata, un altro browser): la pagina ti chiede di accedere con l'account che ha richiesto il cambio, e il suo pulsante apre la pagina di accesso. Una volta connesso torni alla pagina, dove un clic conferma.
- **Un altro account connesso in quel browser**: la pagina dice che il link appartiene a un altro account, mai quale, e che nulla è cambiato. Il suo pulsante disconnette quell'account e apre la pagina di accesso, così l'account giusto può accedere e tornare.
- **Un link che non funziona più** (la richiesta è stata annullata o sostituita, il link è già stato usato o è scaduto, oppure è incompleto): la pagina lo dice subito, senza pulsante **Conferma il nuovo indirizzo** e con la via per tornare all'accesso. Nulla è cambiato: richiedi di nuovo il cambio dal tuo Profilo.

Chi riceve il link per errore non può farci nulla: senza il tuo account non conferma niente, e il link resta valido per te. Nemmeno un programma di posta che apre da solo i link di un messaggio conferma qualcosa: solo il clic su **Conferma il nuovo indirizzo** lo fa.

- **Invia di nuovo**: un nuovo link allo stesso indirizzo, con una nuova scadenza; il link precedente smette di funzionare una volta inviata la nuova email. Con almeno 60 secondi di distanza, e al massimo 5 email di conferma all'ora.
- **Annulla la richiesta**: il link smette di funzionare e il tuo indirizzo resta com'è. La richiesta viene annullata anche cambiando o reimpostando la password, disattivando l'account, chiedendo un altro indirizzo e quando un amministratore revoca il link dalla scheda Utenti.
- **Se l'invio non riesce**: la scheda lo dice (*Impossibile inviare l'email*, oppure che l'istanza al momento non può inviare email, oppure che ne sono state chieste troppe) e il tuo indirizzo resta invariato, senza nulla in attesa. LibreFolio non usa mai un fallback che cambi l'indirizzo senza la conferma.
- **Se nel frattempo l'indirizzo è stato occupato**: il link smette di funzionare, e *Questo link non funziona più* compare quando premi **Conferma il nuovo indirizzo**.

Cambiare solo il nome utente non richiede password e non disconnette nessun dispositivo. Il nuovo nome utente non può contenere `@`, perché all'accesso LibreFolio interpreta qualsiasi cosa con un `@` come indirizzo email: la scheda dice *Il nome utente non può contenere @: per accedere, puoi sempre usare il tuo indirizzo email.*, e il tuo nome utente attuale torna al suo posto. Spazi, lettere accentate e segni come `.`, `_`, `-` o `+` vanno bene.

!!! info "Perché la tua password"

    Il tuo indirizzo email è il modo in cui il tuo account può essere recuperato: un link di reimpostazione password inviato lì permette a chiunque lo legga di scegliere una nuova password. Senza questo controllo, qualcuno che avesse anche solo un attimo di accesso alla tua sessione aperta (un computer lasciato sbloccato, un cookie di sessione rubato) potrebbe inserire il proprio indirizzo sul tuo account e tenersi l'account per sempre. Senza la tua password, non può cambiare l'indirizzo.

## 🔐 Sicurezza

### 🔑 Cambia password

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal" alt="Cambia password">
</div>

Il pulsante **Cambia password** (sempre disponibile, non serve sbloccare) apre una modale che richiede:

1. La tua **password attuale** (per la verifica)
2. Una **nuova password** che rispetti ogni regola dell'elenco sotto il campo: almeno 8 caratteri, una lettera maiuscola, una lettera minuscola, un numero e un carattere speciale — e deve essere diversa da quella attuale
3. La **conferma** della nuova password

L'elenco segue ciò che digiti, e il server applica esattamente le stesse regole. Contano lettere e cifre di qualsiasi alfabeto: `É` è una lettera maiuscola, `é` una minuscola. Un carattere speciale è qualsiasi cosa che non sia una lettera, un numero o uno spazio, come `!`, `_` o `€`. Se il server rifiuta comunque la nuova password, la modale dice *La password non soddisfa i requisiti di sicurezza*, e l'elenco mostra quali regole mancano.

Le password attuali errate e gli accessi falliti con il tuo nome utente dallo stesso indirizzo si contano insieme, come per [l'email](#email-change): dopo 10 tentativi in 15 minuti, il cambio viene rifiutato anche con la password attuale giusta, e anche l'accesso con il tuo nome utente da quell'indirizzo viene rifiutato, per un massimo di 15 minuti. La modale dice allora *Troppe password errate: attendi qualche minuto e riprova.*, e conserva ciò che hai digitato nei suoi tre campi: riprova quando l'attesa è terminata.

Dopo la conferma, la tua sessione resta attiva — non devi accedere di nuovo. Ogni altro dispositivo connesso al tuo account viene disconnesso. Qualsiasi link di reimpostazione password inviatoti prima del cambio smette di funzionare.

### 🗑️ Elimina account

Il pulsante **Elimina account** rimuove definitivamente il tuo account e le sue impostazioni. La sua finestra mostra prima cosa porterebbe via la tua eliminazione, poi ti chiede di digitare il tuo **nome utente**. **Elimina definitivamente** agisce subito: vieni disconnesso e riportato alla pagina di accesso.

I tuoi broker seguono la stessa regola di [lasciare un broker condiviso](../brokers/sharing.md), e la finestra li elenca prima che tu confermi:

- **Eliminati, con tutte le loro transazioni e i loro file**: i broker di cui sei l'**unico proprietario**, ciascuno con il suo numero di transazioni. Anche i loro file di report importati vengono eliminati, e scompaiono anche per gli utenti con cui li avevi condivisi. Se non ce ne sono, la finestra dice *Nessun broker viene eliminato*;
- **Broker condivisi che restano (se ne va solo l'accesso)**: ogni altro broker che puoi aprire, con il tuo ruolo su di esso. Resta per i suoi altri utenti: viene rimosso solo il tuo accesso;
- un avviso quando le transazioni su altri broker sono metà di trasferimenti con i broker che se ne vanno: restano, senza la loro altra metà. Un trasferimento ricevuto diventa una rettifica al suo costo, e un trasferimento inviato a uno di quei broker diventa una rettifica che toglie gli asset dal broker che li ha inviati, senza un valore: il costo degli asset conta lì come una perdita realizzata (vedi [Modificare o eliminare un broker](../brokers/index.md)).

Se la finestra non riesce a caricare quell'elenco, non ti permette di eliminare: chiudila e riprova. Se l'eliminazione fallisce per un motivo tecnico, non viene eliminato nulla.

!!! warning "Irreversibile"

    L'eliminazione del tuo account non può essere annullata. Se sei l'**unico amministratore attivo** dell'istanza, l'eliminazione viene rifiutata: rendi prima amministratore un altro account, dalla scheda [Utenti](../../admin/users/index.md).

---

## 🔗 Correlati

- 🎛️ **[Preferenze utente](preferences.md)** — Lingua, valuta di base e tema
- ⚙️ **[Panoramica delle impostazioni](index.md)** — Riepilogo delle impostazioni generali
- ℹ️ **[Informazioni](about.md)** — Info sulla versione, plugin e changelog
- 🛡️ **[Impostazioni globali](../../admin/settings/index.md)** — Opzioni valide per l'intera istanza (amministratore)
