# 🔐 Secrets {: #secrets }

Some settings are secrets, such as an API key. A secret is write-only:

- **Type it, then Save.** What you typed is sent once, then dropped from the page: from then on the setting shows
  only *Set on* with the date and time it was saved, never the secret itself, not even to you.
- The field is marked as a new password, so the browser does not fill it in with one of your saved passwords.
- **Replace** opens the field for a new value; **Cancel** keeps the saved one.
- **Clear** deletes the secret when you click **Save** (*It will be deleted when you save.*);
  **Undo** keeps it.

Users who are not administrators see a whole-instance secret as *Set on …* (*Set* when the
[server sets it](personal-and-instance.md#set-by-the-server)) or *Not set*, and nothing else. LibreFolio keeps a saved
secret encrypted: see [Saved Secrets and the Instance Key](../../../admin/configuration_secrets/plugin_settings.md#plugin-secrets).

---

## 🔗 Related {: #related }

- 🚦 **[When a Setting Has a Problem](status.md#problems)** — A saved secret the instance key cannot read
- 🔑 **[Get and Set the CoinGecko Key](../coingecko-key.md)** — An example: the key of a shared account
