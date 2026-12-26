# 📏 Quando l'istanza è piena {: #user-limit }

Quando gli account attivi, gli inviti in sospeso, gli account in attesa della verifica email e un
[amministratore iniziale](initial_admin.md#initial-admin) in attesa della sua configurazione raggiungono `LIBREFOLIO_MAX_USERS`:

- nessuno può registrarsi senza un invito, qualunque sia la modalità [Registrazione](../settings/registration.md);
- un link di invito già inviato funziona ancora: il suo posto è stato contato quando è stato creato;
- gli amministratori non possono creare inviti o riattivare account, tranne dalla
  [riga di comando](../users/command_line/index.md): `user create`, `user invite` e `user activate` stampano un avviso,
  poi procedono.

    `user activate` non ne stampa nessuno per un account che ha già il suo posto: uno
    in attesa della verifica email finché il suo link è valido, o l'amministratore iniziale in attesa
    della sua configurazione.

Un posto si libera quando un account viene disattivato o eliminato, quando un invito viene revocato o
scade, oppure quando scade il link di un account in attesa della verifica email (vedi
[Verifica email](../email_flows/verification.md#verification)). Il primo account di una nuova istanza può sempre essere
creato.

---

## 📉 Quando il piano si riduce {: #user-limit-over }

Se gli account **attivi** superano `LIBREFOLIO_MAX_USERS` — hai abbassato il limite e riavviato, oppure hai
ripristinato un backup con più utenti di quanti il limite consenta — l'istanza è *oltre il limite*. LibreFolio
non elimina nessuno: chiede a un amministratore di scegliere.

- **Chi è interessato**: solo `active > limit`. Con esattamente tanti account attivi quanti il limite, non succede
  nulla. Gli inviti e gli account in attesa della verifica occupano posti ma non avviano mai questo stato.
- **Ciò che vedono tutti gli altri** finché non viene fatta la scelta: un messaggio che un amministratore deve scegliere chi
  mantiene l'accesso. Nessuno tranne un amministratore entra, e gli amministratori non vedono altro che questa
  scelta.
- **Con un [provider di accesso](sso.md#sso)**, il suo pulsante funziona per chi ha già un account collegato, con la
  stessa regola; nessuno riceve un nuovo account o un nuovo collegamento finché non viene fatta la scelta ([Su un'istanza bloccata o piena](sso_people.md#closed)).
- **Un limite che LibreFolio non riesce a leggere** (`LIBREFOLIO_MAX_USERS=abc`, `0`) non avvia mai questo stato: il server
  non parte finché non correggi il valore, quindi un refuso non può impedire a tutti l'accesso.

**Dove**: nell'app, come amministratore.

1. Accedi. Prima di qualsiasi altra pagina, compare l'elenco degli account attivi, con un contatore degli account scelti
   rispetto a quelli che il limite consente. Il tuo è selezionato e non può essere deselezionato.

    Ogni riga indica quanti broker l'account possiede **da solo**: quei broker restano, ma nessun altro può raggiungerli
    finché l'account non viene riattivato.
2. Prima di tutto, crea il backup completo: la stessa pagina lo offre, così i dati possono essere portati via prima che qualcuno
   venga disattivato.
3. Scegli chi mantiene l'accesso, poi **Disattiva gli altri e continua**. La pagina indica quanti
   inviti annullerà prima che tu confermi.

   Risultato: gli account non scelti vengono **disattivati**, non eliminati: vengono disconnessi, non possono accedere e
   conservano tutti i loro dati; puoi riattivarne uno quando si libera un posto
   ([Quando l'istanza è piena](#user-limit)). Gli inviti in sospeso vengono annullati, a partire dai più recenti, solo nella misura
   necessaria a liberare i posti per gli account scelti.

Nessun passaggio speciale è necessario dopo un ripristino: gli account ripristinati vengono contati allo stesso modo.
