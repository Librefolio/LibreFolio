# 👤 Profilo

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile" alt="Profilo">
</div>

La scheda **Profilo** gestisce la tua **identità** in LibreFolio — chi sei e come accedi. Le scelte di visualizzazione (lingua, valuta, tema) si trovano invece in **[Preferenze](../preferences.md)**; le opzioni valide per l'intera istanza si trovano in **[Impostazioni › Amministrazione › Impostazioni globali](../../../admin/settings/index.md)**.

---

## 🔒 Blocco delle modifiche

La scheda si apre **bloccata**: i campi sono di sola lettura finché non fai clic sul ✏️ **pulsante matita** nell'intestazione. Questo evita modifiche accidentali. Se blocchi di nuovo la scheda mentre ci sono modifiche non salvate, una finestra di conferma chiede se scartarle.

Quando è sbloccata, ogni campo modificato mostra i propri pulsanti **salva** / **annulla**, e l'intestazione offre **salva tutto** e **annulla tutto** per le azioni in blocco.

---

## 🖼️ Avatar

Passa il mouse sul tuo avatar (quando la scheda è sbloccata) e fai clic sull'icona sovrapposta 📷 della fotocamera per aprire il selettore di immagini: scegli un'immagine esistente dalla [Libreria file](../../files/index.md), una condivisa o una delle tue, oppure caricane una nuova. I caricamenti passano attraverso lo **[strumento di ritaglio immagini](../../misc/image-crop.md)** con il preset *avatar* (ritaglio quadrato, anteprima circolare).

L'avatar viene salvato immediatamente ed è usato in tutta l'app dove viene mostrata la tua identità — barra laterale, condivisione dei broker ed elenchi dei collaboratori. Gli amministratori lo vedono anche in **[Impostazioni › Amministrazione › Utenti](../../../admin/users/accounts.md#accounts)**, accanto al tuo nome utente.

Poiché gli altri utenti vedono il tuo avatar, la sua immagine è **condivisa**: un'immagine che carichi qui viene memorizzata come condivisa, e una delle tue immagini personali diventa condivisa quando la scegli, con un avviso (vedi [Condivisa o personale](../../files/index.md#visibility)).

!!! note "Impostabile anche dalla pagina di benvenuto"

    Gli account appena creati possono scegliere la stessa immagine una volta, durante la **[configurazione iniziale al primo accesso](../../getting-started/welcome.md#welcome-setup)** — è lo stesso selettore, raggiunto solo da una schermata diversa. Saltare quel passaggio lascia le tue iniziali come avatar; puoi sempre aggiungere o cambiare un'immagine più tardi da qui.

---

## ✏️ Nome utente, Email, Account creato

- **Nome utente** ed **Email** sono modificabili (serve la scheda sbloccata). Un nuovo nome utente si applica subito alle tue credenziali di accesso. Una nuova email richiede anche la tua password attuale e, quando la tua istanza può inviare email, attende che tu la confermi dal nuovo indirizzo: vedi [Cambiare la tua email](email-change.md#email-change) qui sotto.
- **Account creato** è un campo di sola lettura che mostra la data della tua registrazione.

Cambiare solo il nome utente non richiede password e non disconnette nessun dispositivo. Il nuovo nome utente non può contenere `@`, perché all'accesso LibreFolio interpreta qualsiasi cosa con un `@` come indirizzo email: la scheda dice *Il nome utente non può contenere @: per accedere, puoi sempre usare il tuo indirizzo email.*, e il tuo nome utente attuale torna al suo posto. Spazi, lettere accentate e segni come `.`, `_`, `-` o `+` vanno bene.

---

## 🔐 Sicurezza

- **[📧 Cambiare la tua email](email-change.md){: #email-change }** — [✅ Confermare il nuovo indirizzo](email-change.md#email-change-verified){: #email-change-verified }
- **[🔑 Cambia password](password.md){: #change-password }**
- **[🗑️ Elimina account](delete-account.md){: #delete-account }**

---

## 🔗 Correlati

- 🎛️ **[Preferenze utente](../preferences.md)** — Lingua, valuta di base e tema
- ⚙️ **[Panoramica delle impostazioni](../index.md)** — Riepilogo delle impostazioni generali
- ℹ️ **[Informazioni](../about/index.md)** — Info sulla versione, plugin e changelog
- 🛡️ **[Impostazioni globali](../../../admin/settings/index.md)** — Opzioni valide per l'intera istanza (amministratore)
