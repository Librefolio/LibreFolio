# 🚦 Configured or To Configure {: #configured }

The badge next to each plugin's name says whether it can work:

- **Configured**: every required setting has a value LibreFolio can use.
- **To configure**: a required setting has no usable value — never set, or a secret that can no
  longer be read — or a server variable that sets one of its settings is invalid.

LibreFolio does not call a plugin that is **To configure**:

- its prices or exchange rates are not updated;
- a search says that it must be configured, with a [Configure](configure.md) button;
- **Test Configuration** fails with ❌ *This provider must be configured before use*.

Some plugins shipped with LibreFolio need no setting and are always **Configured**, such as **JustETF** and
**Borsa Italiana**. Others stay **To configure** until their key is set: **CoinGecko** (the account's API key),
**Banxico** (the token) and **BOK** (the API key).

---

## ⚠️ When a Setting Has a Problem {: #problems }

| The setting says | What happened | What to do |
|---|---|---|
| *The server variable … is invalid: the plugin stays unconfigured until it is fixed.* | The variable that sets it holds a value the setting refuses, or names a file that cannot be read. LibreFolio never falls back to a saved value or to the default. Administrators see the variable's name | An administrator fixes the variable and restarts LibreFolio |
| *The saved value is no longer valid: the default applies.* | The plugin no longer accepts the value saved earlier, after an update for example | Choose a value again and save it, or leave it: the default applies meanwhile |
| *Saved, but this instance's key cannot read it. If an administrator can put the old key back, that comes first; otherwise enter it again.* | A saved secret can no longer be read, because the instance's encryption key has changed. LibreFolio keeps it, but never uses it | If an administrator can still put the old instance key back, that comes first ([why](../../../admin/configuration_secrets/instance_key.md#instance-key)). Otherwise, type the secret again and save it; for a whole-instance secret, an administrator does |

---

## 🔗 Related {: #related }

- 🔐 **[Secrets](secrets.md)** — A key typed again after the instance key changed
- 🔒 **[Set by the Server](personal-and-instance.md#set-by-the-server)** — A setting an administrator gives with a variable
