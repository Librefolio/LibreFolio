# 👥 Utenti e inviti {: #users-and-invitations }

Un amministratore gestisce gli account dell'istanza — chi può accedere, chi è amministratore, chi è
invitato — in un'unica scheda: **Impostazioni › Amministrazione › Utenti**. Lo stesso vale per ogni installazione.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="La scheda Utenti: posti, account e link degli account"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧭 Apri la scheda {: #open-the-tab }

1. Apri **Impostazioni** (icona a forma di ingranaggio nella barra laterale), poi **Amministrazione**, quindi la scheda **Utenti**, accanto a
   **Impostazioni globali**.

    Solo gli amministratori vedono questa scheda.

La scheda si legge dall'alto verso il basso: i posti occupati e chi può registrarsi, gli account, i link monouso. Dopo
ogni modifica ricarica i suoi elenchi: mostra sempre ciò che il server contiene.

---

## 📚 Cosa puoi fare qui

| Pagina | Di cosa tratta |
|---|---|
| 📏 **[Posti e registrazioni](places.md)** | Il conteggio in alto, il limite utenti e chi può registrarsi |
| 👤 **[Account](accounts.md)** | I badge di una riga, cosa fa ciascuna azione e perché un'azione è disattivata |
| ⏳ **[Account in attesa](waiting.md)** | Un account in attesa della sua email, o l'amministratore iniziale in attesa del suo link di configurazione |
| ✉️ **[Inviti](invitations.md)** | Un link che consente a qualcuno di creare un account |
| 🔑 **[Link di reimpostazione della password](reset_links.md)** | Un link per scegliere una nuova password |
| 🌐 **[Condividi un link](share_link.md)** | L'indirizzo del server di un link e come inviarlo via email |
| 📋 **[Link degli account](account_links.md)** | Ogni link monouso e il suo stato; revocarne uno |
| 🗑️ **[Elimina un account](delete.md)** | Cosa comporta un'eliminazione |
| 💻 **[Dalla riga di comando](command_line/index.md)** | Le stesse attività su un server senza browser, e qualcosa in più |

!!! tip "💻 Su un server senza browser"

    La riga di comando svolge la maggior parte di queste operazioni e consente anche di superare il limite utenti. Non può eliminare un account né
    revocare un invito: [Dalla riga di comando](command_line/index.md).

---

## 🔗 Correlati {: #related }

- 📝 **[Variabili d'ambiente](../configuration_accounts/sign_ups.md#accounts)** — «Account e registrazioni»: `LIBREFOLIO_MAX_USERS`, `LIBREFOLIO_REGISTRATION` e `LIBREFOLIO_PUBLIC_URL`
- ⚙️ **[Impostazioni globali](../settings/index.md)** — «Chi può registrarsi»: l'impostazione **Registrazione**
- 👤 **[Profilo](../../user/settings/profile/index.md)** — Il tuo account e come eliminarlo
- 🧑‍💻 Per gli sviluppatori: **[API amministratore](../../developer/architecture/access_control/admin_api.md#admin-user-api)** e **[Componenti delle impostazioni](../../developer/frontend/components/features/settings/users.md#userstab)**
