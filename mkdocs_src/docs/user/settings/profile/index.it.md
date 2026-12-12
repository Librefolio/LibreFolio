# 👤 Profilo

La scheda **Profilo** gestisce la tua **identità** in LibreFolio: chi sei e come accedi.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile"
         alt="La scheda Profilo, bloccata: le icone matita e libro in alto a destra, l'avatar, i campi Nome utente ed Email, la data di creazione account e il blocco Sicurezza con i pulsanti Cambia password ed Elimina account">
</div>

Le scelte di visualizzazione (lingua, valuta, tema) si trovano in **[Preferenze](../preferences.md)**; le opzioni
valide per l'intera istanza in **[Impostazioni › Amministrazione › Impostazioni globali](../../../admin/settings/index.md)**.

---

## 🔒 Blocco delle modifiche

La scheda si apre **bloccata**, così nulla cambia per errore.

1. Fai clic sul ✏️ **pulsante matita** nell'intestazione: i campi diventano modificabili.
2. Modifica un campo: mostra i propri pulsanti **salva** e **annulla**. L'intestazione offre **salva tutto** e **annulla tutto**.

Se blocchi di nuovo la scheda con modifiche non salvate, una finestra di dialogo chiede se scartarle.

---

## 🖼️ Avatar

1. Sblocca la scheda, passa il puntatore sull'avatar e fai clic sull'icona della fotocamera 📷 sovrapposta all'avatar.
2. Scegli un'immagine dalla [libreria dei file](../../files/index.md), una condivisa o una tua, oppure caricane una nuova.
   Il caricamento passa dallo **[strumento Ritaglia immagine](../../misc/image-crop.md)**, che ritaglia in forma quadrata e mostra un'anteprima rotonda.

L'avatar viene salvato subito e compare ovunque appaia la tua identità: la barra laterale, la condivisione con i broker,
gli elenchi dei collaboratori. Gli amministratori lo vedono anche in **[Impostazioni › Amministrazione › Utenti](../../../admin/users/accounts.md#accounts)**.

Poiché lo vedono altri utenti, l'immagine è **condivisa**: un caricamento viene memorizzato come condiviso, e un'immagine personale
che scegli diventa condivisa, con un avviso ([Condiviso o personale](../../files/index.md#visibility)).

!!! note "Anche dalla pagina di benvenuto"

    Un nuovo account può scegliere la stessa immagine una volta, nella
    **[configurazione iniziale al primo accesso](../../getting-started/welcome.md#welcome-setup)**, con lo stesso selettore. Saltare quel
    passaggio lascia le tue iniziali come avatar.

---

## ✏️ Nome utente, Email, Account Creato

- **Nome utente** ed **Email** cambiano una volta sbloccata la scheda. Un nuovo nome utente ha effetto immediato sull'accesso.
- Una nuova **Email** richiede la tua password attuale e, quando la tua istanza può inviare email, attende la tua
  conferma dal nuovo indirizzo: vedi [Modifica della tua email](email-change.md).
- **Account Creato** mostra la data di registrazione, in sola lettura.

Modificare solo il nome utente non richiede alcuna password e non disconnette alcun dispositivo. Il nuovo nome utente non può contenere `@`:
LibreFolio interpreta qualsiasi cosa con un `@` come indirizzo email quando accedi. La scheda mostra allora *Il nome utente non può contenere @: per accedere, puoi sempre usare il tuo indirizzo email.*, e il tuo nome utente attuale viene ripristinato.

Spazi, lettere accentate e simboli come `.`, `_`, `-` o `+` sono consentiti.

---

## 🔐 Sicurezza

- **[📧 Modifica della tua email](email-change.md){: #email-change }** — la password richiesta e
  [✅ Conferma del nuovo indirizzo](email-change.md#email-change-verified){: #email-change-verified } tramite il link
  che LibreFolio invia via email
- **[🔑 Cambia password](password.md){: #change-password }** — sempre disponibile, non serve sbloccare
- **[🗑️ Elimina account](delete-account.md){: #delete-account }** — cosa viene eliminato insieme al tuo account e cosa resta

---

## 🔗 Correlati

- 🎛️ **[Preferenze utente](../preferences.md)** — Lingua, valuta di base e tema
- ⚙️ **[Panoramica impostazioni](../index.md)** — Riepilogo delle impostazioni generali
- ℹ️ **[Informazioni](../about/index.md)** — Informazioni sulla versione, plugin e changelog
- 🛡️ **[Impostazioni globali](../../../admin/settings/index.md)** — Opzioni valide per l'intera istanza (amministratore)
