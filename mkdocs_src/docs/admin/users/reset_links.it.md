# 🔑 Link di reimpostazione password {: #reset-links }

Quando qualcuno ha dimenticato la password, inviagli un link per sceglierne una nuova da solo. Con l'email, può anche richiederne uno dalla pagina di accesso: [Password dimenticate](../email_flows/forgot_password.md#forgot-password).

**Dove:** la riga dell'account, pulsante **Link di reimpostazione password**. Sul server: `pipenv run ./dev.py user reset-link <username>` ([riga di comando](command_line/index.md)).

1. Apri la riga e fai clic su **Link di reimpostazione password**.

    La finestra di dialogo spiega: *Un link monouso per impostare una nuova password, valido 30 minuti. I link creati prima per questo account smettono di funzionare.*

2. Fai clic su **Crea il link**.

3. Controlla l'[indirizzo del server](share_link.md#server-address), fai clic su **Copia** e invia il link, oppure fai clic su **Invia via email** ([Invia via email](share_link.md#send-by-email)). Poi **Fatto**.

    La persona apre il link e sceglie la password: [Per iniziare](../../user/getting-started/index.md).

- ⏱️ Il link funziona una volta sola, per 30 minuti; è valido solo il link più recente di un account.
- 🔒 Smette di funzionare anche non appena la persona cambia la password o l'indirizzo email, oppure quando esegui `user reset` o `user set-email` sulla [riga di comando](command_line/index.md).
- 🚪 Creare il link non disconnette nessuno. Quando la persona imposta la nuova password, l'account viene disconnesso da ogni dispositivo.
- 🔗 Il link viene mostrato una sola volta: se viene perso, creane uno nuovo.
