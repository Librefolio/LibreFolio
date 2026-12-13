# ✉️ Inviti {: #invitations }

Un invito è un link che permette a una persona di creare il proprio account, con il nome utente, l'email e la password che sceglie. Lo crei tu e lo consegni tu.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-invite-link" alt="Un link di invito appena creato"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Invitare qualcuno {: #invite-someone }

**Dove:** **Utenti**, pulsante **Invita**. Sul server: `pipenv run ./dev.py user invite` ([riga di comando](command_line/index.md)).

1. Fai clic su **Invita**.

2. Facoltativo: scrivi il loro indirizzo in **Email (facoltativa)**.

    È solo una nota su a chi è destinato l'invito: il link funziona per chiunque lo apra. L'elenco degli inviti lo mostra, e il modulo di registrazione parte da lì, modificabile.

3. Seleziona **Amministratore** se il nuovo account deve gestire l'istanza.

4. Fai clic su **Crea il link**.

    *Condividi questo link: funziona una volta sola, per 7 giorni.* Controlla l'[indirizzo del server](share_link.md#server-address), fai clic su **Copia** e invia tu stesso il link (messaggio o email), oppure lascia che lo invii LibreFolio: [Invia via email](share_link.md#send-by-email).

5. Fai clic su **Fatto**.

    L'invito compare in [Link degli account](account_links.md#account-links). La persona apre il link e crea l'account con il nome utente, l'email e la password che sceglie: [Per iniziare](../../user/getting-started/index.md) mostra ciò che vede.

---

## 📌 Da sapere {: #invitation-rules }

- 🔗 Il link viene mostrato una sola volta, quando lo crei. Se viene perso, revoca l'invito e creane uno nuovo.
- 📏 Un invito occupa un posto da quando lo crei fino a quando viene usato, revocato o scade; l'account che crea prende poi quel posto.
- 🔤 Un indirizzo email appartiene a un solo account, qualunque sia la combinazione di maiuscole (`Anna@example.com` è `anna@example.com`), ma solo le lettere dalla A alla Z vengono confrontate in questo modo: `Émile@example.com` e `émile@example.com` sono due indirizzi diversi.
