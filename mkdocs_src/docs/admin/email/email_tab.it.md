# 🖥️ Impostazioni › Amministrazione › Email {: #email-tab }

**In LibreFolio**: **Impostazioni** (icona dell'ingranaggio nella barra laterale) › **Amministrazione** › scheda
**Email**, dopo **Backup** (su un telefono: icona dello scudo, poi icona della busta). Solo gli amministratori la
vedono. L'icona del libro in alto apre la guida [Email](index.md).

Se l'email funziona, quante email restano in quest'ora e un'email di prova a te stesso.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="email" alt="La scheda Email con l'email funzionante: lo stato Pronto, 47 di 50 email rimaste in quest'ora e il pulsante Invia un'email di prova"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚦 Lo stato {: #state }

| Stato | Cosa significa | Cosa mostra la scheda |
| --- | --- | --- |
| **Disattivato** | `LIBREFOLIO_SMTP_HOST` non è impostata: non viene inviato nulla. È l'impostazione predefinita. | Una breve spiegazione e un rimando a questa guida. |
| **Pronto** | Ogni variabile è utilizzabile. | Le email rimaste in quest'ora, gli avvisi applicabili, l'indirizzo con cui iniziano i link inviati via email e [il relativo controllo](#links-check), e **Invia un'email di prova**. |
| **Non funzionante** | Una variabile non è utilizzabile: l'email resta disattivata finché non viene corretta. | Il problema, con il nome della variabile responsabile, e un promemoria a riavviare dopo la correzione. |

!!! note "✅ Pronto non significa che un'email sia già stata consegnata"

    **Pronto** significa che ogni variabile è utilizzabile. LibreFolio non contatta il server finché non invia
    un'email: solo un'email di prova dimostra che il server accetta la tua posta.

- **Non funzionante** indica un problema alla volta, il primo che trova: correggilo nel `.env`, riavvia, poi
  controlla di nuovo. [Problemi di configurazione](../email_troubleshooting/configuration.md#configuration-problems) dice cosa
  verificare per ciascuno.
- Con **Pronto**, la scheda conta le email rimaste, per esempio **48 di 50 email rimaste in quest'ora**: gli ultimi
  60 minuti, non l'ora di orologio. Quando non ne resta nessuna, indica tra quanti minuti può partire la
  successiva. Con più processi del server, ciascuno conta le proprie: la scheda mostra il conteggio del processo
  che ha risposto.
- L'avviso sulla crittografia compare quando `LIBREFOLIO_SMTP_TLS=none` punta a un server fuori dalla tua rete
  locale: [Note di sicurezza](../email_troubleshooting/security.md#security).
- Un avviso su `LIBREFOLIO_PUBLIC_URL` compare quando non è impostata (informazione: le email funzionano, ma non
  può partire nessuna email con un link) o non può essere usata come base di un link (avviso):
  [Email con un link](../email_flows/public_url.md#public-url).

---

## 🧭 L'indirizzo nei link inviati via email {: #links-check }

Con lo stato **Pronto** e una `LIBREFOLIO_PUBLIC_URL` utilizzabile, la scheda mostra *I link nelle email iniziano
con …*, seguito da quell'indirizzo, e verifica da questo browser che **questa** istanza risponda lì. È lo stesso
controllo firmato dei dialoghi di invito e di reimpostazione ([L'indirizzo del server di un link](../users/share_link.md#server-address)).

| Messaggio | Cosa significa |
| --- | --- |
| *Controllo in corso da questo dispositivo per verificare che questa istanza risponda lì…* | La verifica è in corso. |
| *Questa istanza risponde lì, da questo dispositivo.* | Bene: i link raggiungono questa istanza di LibreFolio, almeno da qui. |
| *Da questo dispositivo, a quell'indirizzo risponde un altro server, non questa istanza.* … | Qualcosa risponde lì, ma non questa istanza di LibreFolio. |
| *Questo dispositivo non riesce a raggiungere questa istanza a quell'indirizzo.* … | Nessuna risposta che questo browser potesse leggere: un indirizzo sbagliato o chiuso, un nome che questo dispositivo non risolve, nessuna risposta entro 8 secondi, un browser che impedisce a una pagina pubblica di raggiungere un indirizzo locale o che chiede prima il tuo permesso, oppure una versione precedente di LibreFolio che non può rispondere al controllo. |
| *Questa pagina usa https:// mentre LIBREFOLIO_PUBLIC_URL inizia con http://* … | Questo browser non può controllare un indirizzo `http://` da una pagina `https://`, e i link nelle email viaggerebbero non crittografati: imposta la variabile sull'indirizzo `https://`. |
| *Questo browser non riesce a leggere LIBREFOLIO_PUBLIC_URL come indirizzo* … | Il browser legge gli indirizzi con un po' più di severità del server: i link potrebbero non aprirsi. Controlla il valore. |

!!! warning "📱 Solo questo dispositivo"

    Il controllo viene eseguito dal browser che stai usando, quindi dice ciò che vede questo dispositivo. Una VPN,
    un indirizzo IP diretto, il suo DNS o la sua rete possono essere diversi da quelli dei tuoi utenti: dopo un
    avviso, controlla da un altro dispositivo prima di cambiare la variabile. **Controlla di nuovo** ripete il
    controllo, per esempio dopo che hai cambiato rete.

- Il controllo viene eseguito una volta all'apertura della scheda, non dopo ogni email di prova. **Controlla di
  nuovo** compare con un avviso.
- Non viene controllato nulla con lo stato **Disattivato** o **Non funzionante**, né quando `LIBREFOLIO_PUBLIC_URL`
  non è impostata o non può essere usata, cosa che segnala l'avviso sopra.

---

## ✉️ L'email di prova {: #test-email }

**In LibreFolio**, **Impostazioni › Amministrazione › Email**, con lo stato **Pronto**: **Invia un'email di prova**
invia un'email a te stesso.

- **Al tuo indirizzo**: l'email del tuo account, come in [Profilo](../../user/settings/profile/index.md). Non c'è un campo
  per digitarne un altro.
- **Nella tua lingua**: quella nelle tue [Preferenze](../../user/settings/preferences.md), altrimenti la **Lingua
  predefinita** dell'istanza ([Impostazioni globali](../settings/index.md)), altrimenti l'inglese.
- **Cosa dice**: l'oggetto è **LibreFolio test email** in inglese. Il messaggio nomina la tua istanza con
  l'indirizzo tramite cui il browser l'ha raggiunta, non con `LIBREFOLIO_PUBLIC_URL`, e dice che, se riesci a
  leggerlo, LibreFolio può inviare email. Arriva come testo semplice con una versione HTML.
- **Concorre al limite orario**, anche quando il server la rifiuta.

Il risultato compare sotto il pulsante. **Email di prova inviata al tuo indirizzo**: il server SMTP ha accettato il
messaggio; controlla la posta in arrivo e la cartella spam. Altrimenti la scheda dice cosa è andato storto:
[Errori di invio](../email_troubleshooting/sending.md#sending-errors).

Mentre LibreFolio comunica con il server, il pulsante
indica **Invio in corso…**: LibreFolio attende fino a 20 secondi per ogni passaggio, quindi un server che non
risponde impiega un po' prima di fallire.
