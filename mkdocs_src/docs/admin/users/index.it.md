# 👥 Utenti e inviti

Un amministratore gestisce gli account dell'istanza — chi può accedere, chi è amministratore, chi è invitato — in un'unica scheda.

**Dove:** **Impostazioni › Amministrazione › Utenti**. Lo stesso su ogni installazione.

---

## 🧭 Apri la scheda {: #open-the-tab }

1. Apri **Impostazioni** (icona a forma di ingranaggio nella barra laterale), poi **Amministrazione**, quindi la scheda **Utenti**, accanto a **Impostazioni globali**.

    Solo gli amministratori vedono questa scheda.

La scheda ha tre parti: i **posti** occupati, in alto; gli **Account**; i **Link degli account**. Dopo ogni modifica ricarica i suoi elenchi: mostra sempre ciò che contiene il server.

!!! tip "💻 Su un server senza browser"

    La [riga di comando](../cli_tools/index.md) esegue la maggior parte di queste operazioni, sul server, nella cartella di LibreFolio:

    ```bash
    pipenv run ./dev.py user invite
    pipenv run ./dev.py user reset-link <username>
    pipenv run ./dev.py user deactivate <username>
    pipenv run ./dev.py user activate <username>
    pipenv run ./dev.py user promote <username>
    pipenv run ./dev.py user demote <username>
    pipenv run ./dev.py user reset-onboarding <username>
    ```

    Con Docker, il comando va nel container: «Dove eseguire i comandi» in [Strumenti da riga di comando](../cli_tools/index.md).
    La riga di comando supera anche il limite utenti. Non può eliminare un account né revocare un invito.

---

## 🔗 Correlati {: #related }

- 📝 **[Variabili d'ambiente](../configuration_accounts/sign_ups.md#accounts)** — «Account e registrazioni»: `LIBREFOLIO_MAX_USERS`, `LIBREFOLIO_REGISTRATION` e `LIBREFOLIO_PUBLIC_URL`
- ⚙️ **[Impostazioni globali](../settings/index.md)** — «Chi può registrarsi»: l'impostazione **Registrazione**
- 🛠️ **[Strumenti da riga di comando](../cli_tools/index.md)** — «Gestisci utenti»: la maggior parte di queste operazioni, senza browser
- 👤 **[Profilo](../../user/settings/profile/index.md)** — Il tuo account e come eliminarlo
- 🧑‍💻 Per gli sviluppatori: **[API amministratore](../../developer/architecture/access_control/admin_api.md#admin-user-api)** e **[Componenti delle impostazioni](../../developer/frontend/components/features/settings/users.md#userstab)**
