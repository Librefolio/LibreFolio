# 🧾 Un plugin, un modulo {: #form }

Ogni plugin ha un modulo proprio: la sua icona e il suo nome (un pezzo di puzzle quando il plugin non ha un'icona), un
[badge](status.md#configured) che dice se può funzionare, poi le sue impostazioni. Ogni impostazione mostra il suo nome,
un **\*** rosso quando è obbligatoria, di chi è — **Personale** o **Intera istanza** — e cosa
fa.

- Modifica ciò che ti serve, poi clicca **Salva** in fondo al modulo di quel plugin: ogni plugin viene
  salvato per conto suo. **Scarta** elimina le modifiche che non hai salvato.
- **Salva** conserva tutte le modifiche del plugin, o nessuna: quando una viene rifiutata, non viene salvato nulla, e l'impostazione in errore dice perché.
- Prima di salvare, LibreFolio verifica ciò che hai digitato in base alle regole del plugin — un numero, un numero
  intero, un minimo o un massimo, una lunghezza, una delle opzioni — e indica sotto l'impostazione cosa non
  va, ad esempio *Almeno 8 caratteri*. **Salva** resta disabilitato finché non viene corretto.
- Una modifica salvata si vede nell'impostazione stessa, senza alcun messaggio. Un plugin le cui impostazioni non puoi
  modificare non ha pulsanti.

??? note "💬 Quando un salvataggio non va a buon fine"

    | Messaggio | Cos'è successo |
    |---|---|
    | *Non è stato salvato nulla: controlla le impostazioni qui sotto.* | Un'impostazione è stata rifiutata. Sotto di essa: *Il valore non è valido per questa impostazione.*, *Solo un amministratore può modificare questa impostazione.*, *Una variabile del server la imposta: non può essere modificata qui.* oppure *Questa impostazione non esiste più: ricarica la pagina.* |
    | *Queste impostazioni sono cambiate nel frattempo: sono state ricaricate, salva di nuovo.* | Qualcuno ha salvato le stesse impostazioni nello stesso momento: non è stato salvato nulla di tuo. Controlla i valori mostrati, poi salva di nuovo. |
    | *Impossibile salvare i segreti: la chiave di questa istanza non può essere usata (vedi i controlli di configurazione).* | Non è stato salvato nulla: un segreto non può essere cifrato. Un amministratore trova la causa nei [controlli all'avvio](../../../admin/configuration_security/startup_checks.md#startup-checks). |
    | *Impossibile salvare le impostazioni.* | Nessuna risposta dal server: riprova. |

---

## ↩️ Ritorno al valore predefinito {: #use-the-default }

Una volta salvato un valore tuo in un'impostazione che puoi modificare, sotto di essa compare **Usa il valore predefinito**.
Elimina il valore salvato quando clicchi **Salva**, e l'impostazione torna al
valore predefinito del plugin: *Il valore salvato sarà eliminato al salvataggio: si applica il valore predefinito.*, con
**Annulla**. Svuotare un campo di testo che mostra un valore salvato fa lo stesso. Un segreto non ha un valore predefinito:
**Cancella** lo elimina ([Segreti](secrets.md#secrets)).
