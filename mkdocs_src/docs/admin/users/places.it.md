# 📏 Posti e registrazioni {: #places }

In cima alla scheda **Utenti**, un contatore dice quanti posti sono occupati e un selettore dice chi può registrarsi.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="La scheda Utenti: posti, account e link degli account"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔢 I posti occupati {: #places-count }

L'intestazione conta i posti occupati: **3 / 10 account** con un limite utenti, **3 account** senza.

| Occupa un posto | |
|---|---|
| Account attivo | ✅ |
| Invito aperto | ✅ |
| Account [in attesa della sua email](waiting.md#waiting) | ✅ finché il suo link è attivo |
| Amministratore iniziale [in attesa del suo link di configurazione](waiting.md#pending-setup) | ✅ |
| Account disattivato | ❌ |

**Dove viene impostato il limite:** nel file `.env` di LibreFolio, con `LIBREFOLIO_MAX_USERS`: [Quando l'istanza è piena](../configuration_accounts/user_limit.md#user-limit).

---

## 🚫 Quando Invita è disattivato {: #invite-off }

| Perché | Cosa dice la scheda | Cosa puoi fare |
|---|---|---|
| 🚫 L'istanza è piena | Un banner: *L'istanza è piena: nessun nuovo invito finché non disattivi o elimini un account, oppure revochi un invito.* Non è possibile riattivare nemmeno un account disattivato, a meno che non sia [in attesa della sua email](waiting.md#waiting) con un link attivo | Disattiva o elimina un account, oppure revoca un invito |
| 🔒 L'impostazione globale **Registrazione** è **Chiusa** | Ti dice di cambiarla in [Impostazioni globali](../settings/index.md), «Chi può registrarsi» | Cambiala lì, oppure in [Chi può registrarsi](#registration) qui sotto |
| 🔒 Il server chiude la registrazione con `LIBREFOLIO_REGISTRATION` | Nomina la variabile | Solo la configurazione del server può riaprirla |

---

## 🚪 Chi può registrarsi {: #registration }

**Dove:** il selettore **Chi può registrarsi**, accanto a **Invita**. È l'impostazione globale **Registrazione**, la stessa di [Impostazioni globali](../settings/index.md) («Chi può registrarsi»).

1. Scegli **Aperta**, **Su invito** o **Chiusa**.

    La scelta viene salvata subito, senza pulsante **Salva**, e la scheda rilegge l'impostazione.

- ⚠️ Solo **Aperta** chiede prima conferma: lascia entrare chiunque raggiunga la pagina di accesso. Se annulli, la modalità resta com'era.
- 🔒 Se il server imposta la modalità con `LIBREFOLIO_REGISTRATION`, il selettore è disattivato e la scheda nomina la variabile.
