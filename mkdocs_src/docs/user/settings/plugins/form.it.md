# 🧾 Un plugin, un modulo {: #form }

Ogni plugin ha un modulo proprio, salvato per conto suo: modifica ciò che ti serve, poi clicca **Salva** in fondo a quel
modulo.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko"
         alt="Il modulo dell'account CoinGecko: la sua icona e il suo nome, un badge Da configurare, un campo Chiave API contrassegnato come obbligatorio e Intera istanza, un elenco Piano su Demo (gratuito), il blocco Chiamate con cinque caselle e i pulsanti Scarta e Salva">
</div>

Accanto al nome, il [badge](status.md) dice se il plugin può funzionare. Ogni impostazione dice se è obbligatoria
(un **\*** rosso) e [di chi è](personal-and-instance.md), **Personale** o **Intera istanza**; un plugin senza icona
mostra un pezzo di puzzle.

---

## 💾 Salva o scarta {: #save }

- **Salva** conserva tutte le modifiche del plugin, o nessuna: quando una viene rifiutata, non viene salvato nulla, e l'impostazione in errore dice perché.
- **Scarta** elimina le modifiche che non hai salvato.
- Prima di salvare, LibreFolio verifica ogni valore in base alle regole del plugin (un numero, un minimo, una lunghezza, una delle opzioni) e indica sotto l'impostazione cosa non va, ad esempio *Almeno 8 caratteri*. **Salva** resta disabilitato finché non viene corretto.
- Una modifica salvata si vede nell'impostazione stessa, senza alcun messaggio. Un plugin le cui impostazioni non puoi modificare non ha pulsanti.

??? note "💬 Quando un salvataggio non va a buon fine"

    | Messaggio | Cos'è successo |
    |---|---|
    | *Non è stato salvato nulla: controlla le impostazioni qui sotto.* | Un'impostazione è stata rifiutata. Sotto di essa: *Il valore non è valido per questa impostazione.*, *Solo un amministratore può modificare questa impostazione.*, *Una variabile del server la imposta: non può essere modificata qui.* oppure *Questa impostazione non esiste più: ricarica la pagina.* |
    | *Queste impostazioni sono cambiate nel frattempo: sono state ricaricate, salva di nuovo.* | Qualcuno ha salvato le stesse impostazioni nello stesso momento: non è stato salvato nulla di tuo. Controlla i valori mostrati, poi salva di nuovo. |
    | *Impossibile salvare i segreti: la chiave di questa istanza non può essere usata (vedi i controlli di configurazione).* | Non è stato salvato nulla: un segreto non può essere cifrato. Un amministratore trova la causa nei [controlli all'avvio](../../../admin/configuration_security/startup_checks.md#startup-checks). |
    | *Impossibile salvare le impostazioni.* | Nessuna risposta dal server: riprova. |

---

## ↩️ Ritorno al valore predefinito {: #use-the-default }

Una volta salvato un valore tuo, sotto l'impostazione compare **Usa il valore predefinito**:

1. Clicca **Usa il valore predefinito**. L'impostazione dice *Il valore salvato sarà eliminato al salvataggio: si applica il valore predefinito.*; **Annulla** mantiene il tuo valore.
2. Clicca **Salva**: il valore salvato viene eliminato e si applica il valore predefinito del plugin.

Svuotare un campo di testo che mostra un valore salvato fa lo stesso. Un segreto non ha un valore predefinito: **Cancella** lo elimina ([Segreti](secrets.md)).

---

## 🔗 Voci correlate {: #related }

- 🧩 **[Impostazioni dei plugin](index.md)** — La scheda, il suo menu e la sua ricerca
- 🚦 **[Configurato o da configurare](status.md)** — Il badge, e cosa dice un'impostazione con un problema
