# ✉️ Inviare di nuovo il link del proprietario {: #owner-link }

```bash
pipenv run ./dev.py user owner-link
```

Su un'istanza `managed` il proprietario riceve due link solo per email: quello che conferma un nuovo indirizzo dopo un cambio di `LIBREFOLIO_ADMIN_EMAIL`, e quello per scegliere una password dopo un ripristino che ha chiuso la sua. Se quell'email non è partita, o il link è scaduto, questo comando ne invia uno nuovo, senza riavvio.

1. Leggi nel log perché l'email non è partita: `The instance owner's link was not sent`, con un `reason`.
2. Ripara l'email ([Configurazione dell'email](../../configuration/email.md)).
3. Esegui il comando.

- ⏱️ Il nuovo link funziona una sola volta, per 7 giorni. Quello precedente smette di funzionare.
- 📬 Va all'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`. Se entrambi i link sono in attesa, viene inviato quello per il nuovo indirizzo.
- 🔒 Il link non viene mai stampato né scritto nel log: chi lo apre può prendersi l'account del proprietario.
- 🙋 Un link chiesto con **Password dimenticata?** non conta: il proprietario ne chiede un altro dalla pagina di accesso.

## 📊 Che cosa vede il pannello di hosting {: #owner-link-panel }

`GET /api/v1/panel/status` dà lo stato del link in `owner_link`, oppure `null` quando nessun link è in attesa.

- **`null` dopo un ripristino non significa che il proprietario sia rientrato.** Una richiesta di **Password dimenticata?**, da parte di chiunque conosca l'indirizzo del proprietario, annulla il link del ripristino, scaduto o no. `owner_link` non mostra mai il link di quella richiesta.
- **Un ripristino che tiene [la password del backup](../../backup_restore/restore_app.md#restore-owner) non invia nessun link**: `owner_link` è `null`, e questo comando risponde `no_pending_link`.
- **Se l'email di quella richiesta non parte, anche il suo link viene annullato.** Il proprietario non ha né link né password, e questo comando risponde `no_pending_link`. Quando l'email funziona, il proprietario usa di nuovo **Password dimenticata?**.

??? info "`sent` è `false`, ma l'email è partita"

    Un link creato prima di LibreFolio 1.5 non ha traccia della sua email: `sent` resta `false` finché il link non viene usato o sostituito. Questo comando lo sostituisce.

### 📬 Il proprietario ha confermato l'indirizzo? {: #owner-email-confirmed }

Nella stessa risposta, `owner_email_confirmed` dice se il proprietario legge la casella di `LIBREFOLIO_ADMIN_EMAIL`:

| Valore | Significato |
| --- | --- |
| `true` | Ha usato un link inviato per email a quell'indirizzo: la conferma di un nuovo indirizzo, il link per la password di un ripristino, o quello chiesto con **Password dimenticata?** |
| `false` | L'indirizzo è richiesto, o è già il suo, ma il proprietario non ha usato nessun link di questo tipo |
| `null` | Non si può dire nulla: l'indirizzo non è mai cambiato e il proprietario non ha usato nessun link di questo tipo, nessuno è registrato come proprietario, oppure i dati ripristinati aspettano ancora il loro proprietario |

- **Conta solo un link che LibreFolio invia per email per quell'indirizzo.** Un link stampato dalla riga di comando, o creato da un amministratore, non cambia la risposta.
- **Un link chiesto con Password dimenticata? conta quando viene usato.** Chiederlo non basta: può farlo chiunque conosca l'indirizzo.
- **Un nuovo valore di `LIBREFOLIO_ADMIN_EMAIL` riparte da `false`**, anche quando il proprietario aveva già confermato quell'indirizzo in passato.
- **Dopo un ripristino che riconsegna l'account al proprietario, vale `false`**, anche se aveva confermato l'indirizzo prima del backup. Diventa `true` quando il proprietario apre il link che ha ricevuto, o uno chiesto con **Password dimenticata?**.
- **Un proprietario che ha tenuto la password del backup non ha ricevuto nessun link**: la risposta resta `false` finché non usa **Password dimenticata?**.
- **Un ripristino dal pannello di hosting che lascia al proprietario la sua password lascia anche la risposta che aveva il backup.** Non invia nessun nuovo link.

??? info "Un indirizzo confermato prima di LibreFolio 1.5"

    Un link creato prima di LibreFolio 1.5 non ha traccia della sua email. Un indirizzo confermato con uno di questi link dà `null`.

## 🤖 La risposta per uno script {: #owner-link-json }

Il comando scrive una riga JSON su stdout. Tutto il resto, righe di log comprese, va su stderr.

```json
{"owner_link":"sent"}
{"owner_link":"not_sent","reason":"email_off"}
```

Il codice di uscita dice che fine ha fatto il link precedente:

| Uscita | Il link precedente | `reason` |
| --- | --- | --- |
| `0` | Sostituito: quello nuovo è stato inviato per email | nessuno |
| `1` | Non si sa: un errore imprevisto, con il suo tipo su stderr | `internal_error` |
| `2` | Non toccato: un errore d'uso | non viene scritta alcuna riga |
| `3` | Non toccato: niente da inviare, o l'email non può partire | `not_managed`, `no_owner`, `no_pending_link`, `instance_blocked`, `email_off`, `no_public_url`, `rate_limited` |
| `5` | Annullato, e quello nuovo non è partito: rimuovi la causa ed esegui di nuovo il comando | `smtp_refused`, `recipient_refused`, `rate_limited` |

| `reason` | Che cosa fare |
| --- | --- |
| `not_managed` | Niente: il comando è solo per le istanze `managed` (`LIBREFOLIO_PROFILE`) |
| `no_owner` | Nessun account è registrato come proprietario: indicane uno con [`user reassign-owner`](reassign_owner.md#reassign-owner) |
| `no_pending_link` | Niente è in attesa del proprietario. Lo stesso quando un altro account ha già il nuovo indirizzo: liberalo, poi riavvia |
| `instance_blocked` | Il fornitore di hosting blocca l'istanza: esegui di nuovo il comando quando sarà sbloccata |
| `email_off` | L'email è disattivata, o la sua configurazione non è utilizzabile |
| `no_public_url` | `LIBREFOLIO_PUBLIC_URL` manca o non è utilizzabile |
| `rate_limited` | Il limite orario di email è raggiunto: riprova più tardi |
| `smtp_refused` | Il server SMTP non è raggiungibile, o ha rifiutato l'email: la riga di log `Email not sent` dice perché |
| `recipient_refused` | Il server SMTP ha rifiutato l'indirizzo del proprietario: controlla `LIBREFOLIO_ADMIN_EMAIL` |
