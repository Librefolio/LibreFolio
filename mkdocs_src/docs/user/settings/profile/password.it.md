# 🔑 Cambia password

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal" alt="Cambia password">
</div>

Il pulsante **Cambia password** (sempre disponibile, non serve sbloccare) apre una modale che richiede:

1. La tua **password attuale** (per la verifica)
2. Una **nuova password** che rispetti ogni regola dell'elenco sotto il campo: almeno 8 caratteri, una lettera maiuscola, una lettera minuscola, un numero e un carattere speciale — e deve essere diversa da quella attuale
3. La **conferma** della nuova password

L'elenco segue ciò che digiti, e il server applica esattamente le stesse regole. Contano lettere e cifre di qualsiasi alfabeto: `É` è una lettera maiuscola, `é` una minuscola. Un carattere speciale è qualsiasi cosa che non sia una lettera, un numero o uno spazio, come `!`, `_` o `€`. Se il server rifiuta comunque la nuova password, la modale dice *La password non soddisfa i requisiti di sicurezza*, e l'elenco mostra quali regole mancano.

Le password attuali errate e gli accessi falliti con il tuo nome utente dallo stesso indirizzo si contano insieme, come per [l'email](email-change.md#email-change): dopo 10 tentativi in 15 minuti, il cambio viene rifiutato anche con la password attuale giusta, e anche l'accesso con il tuo nome utente da quell'indirizzo viene rifiutato, per un massimo di 15 minuti. La modale dice allora *Troppe password errate: attendi qualche minuto e riprova.*, e conserva ciò che hai digitato nei suoi tre campi: riprova quando l'attesa è terminata.

Dopo la conferma, la tua sessione resta attiva — non devi accedere di nuovo. Ogni altro dispositivo connesso al tuo account viene disconnesso. Qualsiasi link di reimpostazione password inviatoti prima del cambio smette di funzionare.
