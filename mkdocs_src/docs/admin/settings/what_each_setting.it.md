# 📋 Cosa fa ogni impostazione {: #what-each-setting-does }

**Dove:** la categoria indicata nella scheda **Impostazioni globali**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Impostazioni globali, scheda bloccata: le categorie a sinistra, ogni impostazione con il suo valore, poi lo stato dello scheduler, la sua pianificazione e le cache del server"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Nel file `.env`**, due variabili decidono, se impostate, solo finché non salvi l'impostazione per la prima volta: dal primo salvataggio, il tuo valore ha la precedenza, anche quando è di nuovo quello predefinito (`EUR`, `en`). Vedi [Variabili d'ambiente](../configuration_accounts/sign_ups.md#accounts).

```env
LIBREFOLIO_DEFAULT_CURRENCY=EUR
LIBREFOLIO_DEFAULT_LANGUAGE=en
```

I nuovi utenti partono dai tre valori predefiniti: la [Configurazione iniziale](../../user/getting-started/welcome.md#welcome-setup) mostra lingua e valuta già precompilate. Modificare in seguito un valore predefinito non tocca le [Preferenze](../../user/settings/preferences.md) degli utenti esistenti.

## ⏳ Durata della sessione {: #setting-session-duration }

Per quanto tempo gli utenti restano connessi. Accorciala sui dispositivi condivisi. Un nuovo valore si applica dal successivo accesso di ogni utente. Chi entra da un [provider](../configuration_accounts/sso.md#sso) resta connesso per 24 ore al massimo.

**Dove**: ⏳ Sessione · **Predefinito**: 24 ore.

## 🛡️ Registrazione {: #setting-registration }

Chi può creare un account: **Aperta**, **Su invito** o **Chiusa**. **Aperta** consente l'accesso a chiunque raggiunga la pagina di accesso: evitala se l'istanza è raggiungibile da internet. Modalità, avviso e `LIBREFOLIO_REGISTRATION`: [Chi può registrarsi](registration.md#registration).

**Dove**: 🛡️ Sicurezza · **Predefinito**: Su invito.

## 🛡️ Accesso con password {: #setting-password-sign-in }

Chi può entrare con una password di LibreFolio: **Tutti**, **Solo amministratori** o **Nessuno**. Si vede solo con un provider di accesso impostato. Cosa costa ogni scelta, e come rientrare: [Riservare o spegnere la password](../configuration_accounts/password_login.md#password-login).

**Dove**: 🛡️ Sicurezza · **Predefinito**: Tutti.

## 🛡️ Richiedi verifica email {: #setting-require-email-verification }

I nuovi account devono aprire un link inviato al loro indirizzo prima di poter accedere; il primo account non attende mai e gli account esistenti non sono interessati. Si attiva solo mentre l'email funziona e `LIBREFOLIO_PUBLIC_URL` può essere usato: fino ad allora l'interruttore è disabilitato. Vedi [Verifica email](../email_flows/verification.md#verification).

**Dove**: 🛡️ Sicurezza · **Predefinito**: Disattivata.

## 🔄 Scheduler abilitato {: #setting-scheduler-enabled }

Attiva o disattiva gli aggiornamenti automatici dei prezzi e dei tassi di cambio, e la lettura settimanale del profilo degli asset: [Scheduler dei dati di mercato](scheduler.md#market-data-scheduler).

**Dove**: 🔄 Job di aggiornamento · **Predefinito**: Attivato.

## 🔄 Controlla se c'è una nuova versione {: #setting-check-for-a-new-version }

Quando un amministratore apre LibreFolio, il server chiede a GitHub l'ultima versione e conserva la risposta per un'ora. Se è disattivata, non viene chiesto nulla finché un amministratore non clicca **Verifica aggiornamenti** nelle note di rilascio. Vedi [Notifiche di aggiornamento](../index.md#update-notifications).

Su un'istanza `managed` è disattivata e bloccata: agli aggiornamenti pensa il provider di hosting.

**Dove**: 🔄 Job di aggiornamento · **Predefinito**: Attivato.

## 🧠 Dimensione massima del file caricabile {: #setting-max-file-upload-size }

Il file più grande che gli utenti possono caricare, inclusi i report del broker. Aumentala se un'esportazione di grandi dimensioni viene rifiutata.

**Dove**: 🧠 Memoria · **Predefinito**: 10 MB.

## 🧠 Spazio totale di LibreFolio (MB) {: #setting-librefolio-total-space-mb }

Il numero massimo di megabyte che l'istanza può occupare: è la linea rispetto alla quale viene disegnata la barra dello spazio di **File**. `0` significa nessun limite: la barra mostra quindi il disco. Lo stesso campo si trova sotto quella barra, in **Avanzate**.

`LIBREFOLIO_STORAGE_LIMIT_MB`, quando impostata, ha la precedenza e la blocca: il campo è di sola lettura e indica che è chi ospita l'istanza a impostarla ([Variabili d'ambiente](../configuration/backup_space.md#librefolio-storage-limit-mb)).

**Apri le impostazioni**, in caso di rifiuto del limite, apre questa scheda con la riga evidenziata; la scheda resta bloccata. Vedi [La barra dello spazio](../backup_restore/space.md#space-used).

**Dove**: 🧠 Memoria · **Predefinito**: `0`, nessun limite.

## 🌍 Valuta predefinita {: #setting-default-currency }

La valuta in cui i nuovi utenti registrano i dati. Prima del primo salvataggio, decide `LIBREFOLIO_DEFAULT_CURRENCY` (sopra).

**Dove**: 🌍 Valori predefiniti · **Predefinito**: `EUR`.

## 🌍 Lingua predefinita {: #setting-default-language }

🇬🇧 `en`, 🇮🇹 `it`, 🇫🇷 `fr` o 🇪🇸 `es`. È anche la lingua delle email inviate a chi non ha ancora un account. Prima del primo salvataggio, decide `LIBREFOLIO_DEFAULT_LANGUAGE` (sopra).

**Dove**: 🌍 Valori predefiniti · **Predefinito**: `en`.

## 🌍 Tema predefinito {: #setting-default-theme }

☀️ `light`, 🌙 `dark` o 🖥️ `auto`, che segue il dispositivo. Si applica a ogni utente che non ha scelto un tema proprio, non solo ai nuovi utenti; una modifica li raggiunge al loro successivo accesso.

**Dove**: 🌍 Valori predefiniti · **Predefinito**: `auto`.

## 🌍 Forma predefinita delle linee dei grafici {: #setting-default-chart-line-shape }

`segments`, `steps` o `spline` (curva morbida). Si applica a ogni utente che non ha scelto una forma delle linee propria; una modifica li raggiunge al successivo caricamento della pagina.

**Dove**: 🌍 Valori predefiniti · **Predefinito**: `segments`.
