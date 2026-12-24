# 🔑 Link di reimpostazione password {: #reset-links }

Quando qualcuno ha dimenticato la password, inviagli un link per sceglierne una nuova da solo. Con l'email, può anche richiederne uno dalla pagina di accesso: [Password dimenticate](../email_flows/forgot_password.md#forgot-password).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-reset-link" alt="La finestra del link di reimpostazione della password, con il link pronto da copiare"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Crea un link di reimpostazione {: #create-reset-link }

**Dove:** la riga dell'account, pulsante **Link di reimpostazione password**. Sul server: `pipenv run ./dev.py user reset-link <username>` ([riga di comando](command_line/index.md)).

1. Apri la riga e fai clic su **Link di reimpostazione password**.

    La finestra di dialogo spiega: *Un link monouso per impostare una nuova password, valido 30 minuti. I link creati prima per questo account smettono di funzionare.*

2. Fai clic su **Crea il link**.

3. Controlla l'[indirizzo del server](share_link.md#server-address), fai clic su **Copia** e invia il link, oppure fai clic su **Invia via email** ([Invia via email](share_link.md#send-by-email)). Poi **Fatto**.

    La persona apre il link e sceglie la password: [Per iniziare](../../user/getting-started/index.md).

---

## 🚪 Un link per rientrare {: #way-back }

Con un [provider di accesso](../configuration_accounts/sso.md#sso) impostato, il link che crei nell'app fa rientrare anche chi ha perso il suo modo di entrare: il suo utente presso il provider non c'è più, o è uno nuovo, oppure per lui la password è chiusa. Cosa offre la sua pagina:

| L'account | Nella pagina |
|---|---|
| Qui può usare una password | Scegliere una password, oppure collegare il suo utente del provider |
| Non può ([Accesso con password](../configuration_accounts/password_login.md#password-login)) | Collegare il suo utente del provider |

- 🔁 Il nuovo collegamento al provider prende il posto di quello precedente, disconnette l'account da ogni dispositivo e lascia la password com'è.
- 🏷️ Per un account che non ha una password che può usare, il pulsante si chiama **Link per rientrare**.

---

## 📌 Da sapere {: #reset-link-rules }

- ⏱️ Il link funziona una volta sola, per 30 minuti; è valido solo il link più recente di un account.
- 🔒 Smette di funzionare anche non appena la persona cambia la password o l'indirizzo email, oppure quando esegui `user reset` o `user set-email` sulla [riga di comando](command_line/index.md).
- 🚪 Creare il link non disconnette nessuno. Quando la persona imposta la nuova password, l'account viene disconnesso da ogni dispositivo.
- 🔗 Il link viene mostrato una sola volta: se viene perso, creane uno nuovo.
