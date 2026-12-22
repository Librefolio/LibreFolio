# 🛡️ Sicurezza {: #security-tab }

**Dove:** **Impostazioni › Amministrazione › Sicurezza**. Solo gli amministratori hanno la scheda. Controlla come è configurata l'istanza ed elenca per prime le cose che richiedono la tua attenzione.
Non è la categoria 🛡️ **Sicurezza** delle Impostazioni globali, che contiene **Registrazione** e **Richiedi verifica email**.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="La scheda Sicurezza: i rilevamenti, poi i controlli superati"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚦 Cosa elenca {: #security-findings }

Ogni rilevamento indica cosa non va, con un'icona e un colore: ❌ un **errore**, ⚠️ un **avviso** o ℹ️ un'**informazione**. Prima gli errori, poi gli avvisi, poi le informazioni; a parità di gravità, l'ordine di questa tabella.

| Controllo | Quando genera un rilevamento | Il suo link |
|---|---|---|
| Chiave di firma della sessione | ℹ️ La chiave è casuale: ogni riavvio disconnette tutti; imposta `JWT_SECRET` per restare connesso. ⚠️ La chiave è più corta di 32 caratteri. ❌ Il suo `JWT_SECRET_FILE` non può essere letto | — |
| Segreti impostati due volte | ⚠️ Un segreto è impostato sia direttamente sia tramite la sua variabile `_FILE`: vince il valore diretto | — |
| Chiave dell'istanza | ❌ Non può essere usata. ⚠️ La sua cartella o il suo file è accessibile ad altri utenti | — |
| Cookie di sessione | ⚠️ `SESSION_COOKIE_SECURE=never`: il cookie viaggia anche su HTTP semplice | — |
| Indirizzo del visitatore | ⚠️ Dall'avvio, le richieste sono arrivate tramite un reverse proxy di cui LibreFolio non si fida: i limiti per indirizzo del visitatore non si applicano. ℹ️ Dall'avvio, le intestazioni di inoltro da un indirizzo pubblico sono state ignorate. Cosa fare: [L'indirizzo del visitatore](../connection_proxy/visitor_address.md#client-address) | — |
| Protezione dei frame | ℹ️ `LIBREFOLIO_FRAME_PROTECTION=false`: qualunque sito può mostrare LibreFolio in un frame. ⚠️ Lo stesso quando `LIBREFOLIO_FRAME_ANCESTORS` elenca delle pagine: l'elenco non ha effetto | — |
| Livello di log | ℹ️ `DEBUG` o `TRACE` | — |
| Modalità test | ❌ `LIBREFOLIO_TEST_MODE` è attiva al di fuori delle esecuzioni di test di LibreFolio: vengono serviti provider di dati che esistono solo per i test e i dati vengono conservati nella cartella dei dati di test | — |
| Limite di caricamento di un ripristino | ❌ `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` non può essere usato (un numero intero di megabyte, `0` per nessun limite): i caricamenti di ripristino vengono rifiutati finché non viene corretto. Il controllo è superato con un limite, ad esempio *Un ripristino accetta archivi fino a 500 MB.*, oppure senza alcun limite | — |
| Dimensione decompressa di un ripristino | ❌ `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` non può essere usato (un numero intero di megabyte, `0` per nessun limite): i controlli di ripristino vengono rifiutati finché non viene corretto. Il controllo è superato con un limite, ad esempio *Un controllo di ripristino accetta archivi che si decomprimono fino a 4000 MB.*, oppure senza alcun limite | — |
| Accessi non riusciti | ⚠️ Il limite è disattivato: `LIBREFOLIO_LOGIN_LIMIT=off` | — |
| Server email | ❌ Un valore `LIBREFOLIO_SMTP_*` non può essere usato: l'email resta disattivata finché non viene corretto | **Apri la scheda Email** |
| Crittografia email | ⚠️ Le email, i loro link e la password SMTP viaggiano non crittografati verso un server esterno alla tua rete locale | **Apri la scheda Email** |
| Link nelle email | ℹ️ L'email funziona, ma `LIBREFOLIO_PUBLIC_URL` non è impostata. ⚠️ `LIBREFOLIO_PUBLIC_URL` non può essere usata all'inizio di un link | **Apri la scheda Email** |
| Segreti dei plugin | ❌ I segreti dei plugin a livello di istanza non possono essere letti con la chiave dell'istanza | **Apri le impostazioni dei plugin**, in **Impostazioni › Plugin** |
| Controllo della chiave | ❌ La chiave dell'istanza non è quella con cui sono stati scritti i dati di questa istanza: rimetti la chiave giusta, oppure accetta quella nuova di proposito ([Il controllo della chiave](../configuration_secrets/instance_key.md#instance-key-check)) | **Apri le impostazioni dei plugin**, in **Impostazioni › Plugin** |
| Registrazione aperta, controllata dal tuo browser | ⚠️ **Registrazione** è **Aperta** e hai raggiunto LibreFolio a un indirizzo esterno alla tua rete locale, come per [l'avviso sopra le pagine](registration.md#open-registration-warning) | **Cambia chi può registrarsi**, in **Impostazioni globali**. Nessun link quando `LIBREFOLIO_REGISTRATION` imposta la modalità: il rilevamento indica invece quella variabile |
| Uno script bloccato, controllato dal tuo browser | ⚠️ Uno script che LibreFolio non ha inviato, aggiunto da un proxy, una CDN o un'estensione del browser, è stato bloccato in questa scheda del browser: il rilevamento ne indica le fonti. Scompare quando chiudi la scheda del browser. Non si corregge sul server, ma nel proxy, nella CDN o nell'estensione: [Uno script che non hai inviato](../configuration_security/csp.md#csp-blocked-script) | — |

Ogni riga ha un pulsante di aiuto, scelto in base a chi può risolvere il controllo:

- 📖 **Guida**: puoi risolverlo da solo, sul server. Il pulsante, mostrato anche sui controlli superati, apre la pagina di questa guida che spiega quel controllo, in una nuova scheda e nella tua lingua quando è tradotta.

Un controllo senza una pagina propria e senza supporto non ha pulsante.

I rilevamenti senza link si correggono nella configurazione del server (**file `.env`**) e richiedono un riavvio: cosa fare per ciascuno è nella tabella dei [Controlli all'avvio](../configuration_security/startup_checks.md#startup-checks), dove il log del server riporta gli stessi controlli.

---

## 🔢 Il numero sulla scheda {: #security-badge }

**Sicurezza** mostra quanti errori e avvisi elenca; **Amministrazione** mostra lo stesso numero, visibile da ogni scheda delle Impostazioni. Le informazioni vengono elencate ma mai conteggiate: con sole informazioni non c'è alcun numero, e la scheda non dice *Nulla richiede la tua attenzione.* neppure.

Fuori dalle Impostazioni, lo stesso conteggio ti segue in ogni pagina, come un punto sulla riga di connessione in fondo alla barra laterale: rosso con almeno un errore, ambra con soli avvisi, nessuno con sole informazioni.

Fai clic sulla riga: dopo il suo motivo, i dettagli rimandano a questa scheda con il conteggio, ad esempio **2 avvisi di sicurezza**, errori inclusi. Su un telefono, anche il pulsante del menu porta il punto. Come appare: [Avvisi di sicurezza per gli amministratori](../../user/connection-security.md#security-warnings).

---

## 🔄 Quando controlla {: #security-refresh }

LibreFolio legge i controlli una volta, appena si apre nel tuo browser, qualunque sia la pagina: è la riga di connessione della barra laterale a richiederli, così il punto e il numero sulla scheda ci sono già quando apri **Impostazioni**. Se quella lettura non riesce, aprire **Impostazioni** riprova.

I controlli restano gli stessi mentre usi l'app: dopo aver modificato la configurazione del server (file `.env`) e riavviato, fai clic su **Controlla di nuovo**, in cima alla scheda, oppure ricarica la pagina.

Il rilevamento della registrazione aperta segue subito **Registrazione**: salvarla nelle Impostazioni globali aggiorna l'elenco, il numero e il punto.

- ⏳ Fino alla prima risposta, la scheda mostra righe segnaposto.
- ⚠️ Quando i controlli non possono essere letti, la scheda dice *Impossibile caricare i controlli di sicurezza.*, con **Riprova**. Dopo un **Controlla di nuovo** non riuscito, gli ultimi risultati restano elencati sotto.

---

## ✅ Controlli superati {: #security-passed }

Senza rilevamenti, la scheda dice *Nulla richiede la tua attenzione.*

Sotto i rilevamenti, una sezione compressa, **N controlli superati**, elenca i controlli superati, ciascuno con la propria frase (ad esempio *Le sessioni sono firmate con una chiave impostata dall'amministratore.*): fai clic per espanderla. L'email disattivata, o inviata non crittografata a un server della tua rete, conta come superata e lo dice lì.
