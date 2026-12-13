# 👥 Personal and Whole-Instance Settings {: #personal-and-instance }

Next to its name, each setting says whose it is:

| | **Personal** | **Whole instance** |
|---|---|---|
| **Its value** | Your own: every user has theirs | One for everybody on this LibreFolio |
| **Who changes it** | You | An administrator |
| **Who sees it** | You alone: not even an administrator | Everybody; the users who are not administrators see it read-only, with *Only an administrator can change it.* Of a secret, they see only whether it is set |
| **What it changes** | What LibreFolio does for you alone: your searches, and the provider checks of the asset dialog, such as **Test Configuration** | Everything the plugin does, prices and exchange rates included |

Prices, price histories and exchange rates are shared by everybody, so they never depend on one
user's choice: for them, a personal setting always takes the plugin's default.

!!! info "🛡️ For administrators"

    You change the whole-instance settings here, like everybody else changes their personal ones. A
    whole-instance setting can also be given by the server's configuration instead: see
    [Set by the Server](#set-by-the-server), and [Plugin Settings](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)
    in the administrators' manual for the variables.

---

## 🔒 Set by the Server {: #set-by-the-server }

An administrator can also give a whole-instance setting through the server's configuration, with an
environment variable. Nobody can then change it here, not even an administrator.

The setting shows its value read-only, a secret only as *Set*, with :material-lock-outline: *Set by the server*.
Administrators also see the name of the variable, *Set by the server variable* followed by it.

To change such a setting, an administrator changes the variable and restarts LibreFolio: see
[A Variable Locks the Setting](../../../admin/configuration_secrets/plugin_settings.md#plugin-variable-lock).

---

## 🔗 Related {: #related }

- 🔐 **[Secrets](secrets.md)** — What a user who is not an administrator sees of a whole-instance secret
- 🛠️ **[Plugin Settings for administrators](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — The server variables
