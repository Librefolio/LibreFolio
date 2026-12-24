# 🔑 Cambia password

Il pulsante **Cambia password** della scheda [Profilo](index.md) non richiede lo sblocco. Entri solo da un provider? Allora potresti non avere una password da cambiare: [Account SSO](sso.md#email-and-password).

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal"
         alt="La finestra di dialogo Cambia password sovrapposta alla scheda Profilo: i campi Password attuale, Nuova password e Conferma nuova password, e i pulsanti Annulla e Salva">
</div>

1. Digita la tua **password attuale**.
2. Digita una **nuova password** che rispetti ogni regola dell'elenco di controllo sotto il campo: almeno 8 caratteri, una
   lettera maiuscola, una lettera minuscola, un numero e un carattere speciale. Deve essere diversa da quella attuale.
3. Digitala di nuovo in **Conferma nuova password** e fai clic su **Salva**.

Qui la sessione resta attiva. Tutti gli altri dispositivi su cui hai eseguito l'accesso al tuo account vengono disconnessi e qualsiasi link
di reimpostazione della password ricevuto prima della modifica smette di funzionare.

---

## ✅ L'elenco di controllo {: #checklist }

L'elenco di controllo segue ciò che digiti, e il server applica esattamente le stesse regole.

- Valgono le lettere di qualsiasi alfabeto: `É` è una lettera maiuscola, `é` una minuscola.
- Un carattere speciale è qualsiasi carattere che non sia una lettera, un numero o uno spazio, come `!`, `_` o `€`.
- Se il server rifiuta comunque la nuova password, la finestra di dialogo mostra *La password non soddisfa i requisiti
  di sicurezza* e l'elenco di controllo indica quali regole non sono rispettate.

---

## ⏳ Troppe password errate {: #too-many }

I tentativi con password attuale errata e gli accessi falliti con il tuo nome utente dallo stesso indirizzo si contano insieme, come
per [l'email](email-change.md#type-password). Dopo 10 tentativi in 15 minuti, sia la modifica sia l'accesso con il tuo
nome utente da quell'indirizzo vengono rifiutati per un massimo di 15 minuti, anche con la password corretta.

La finestra di dialogo mostra quindi *Troppe password sbagliate: aspetta qualche minuto e riprova.* Mantiene quanto hai
digitato nei tre campi: riprova al termine dell'attesa.

---

## 🔗 Correlati

- 📧 **[Cambiare la tua email](email-change.md)** — L'indirizzo a cui arriva il link di reimpostazione della password
- 📧 **[Se hai dimenticato la password](../../getting-started/sign-in.md#forgot-password)** — Reimpostala dalla pagina di accesso
