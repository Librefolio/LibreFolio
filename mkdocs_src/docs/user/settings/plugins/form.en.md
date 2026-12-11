# 🧾 One Plugin, One Form {: #form }

Each plugin has a form of its own, saved on its own: change what you need, then click **Save** at the bottom of that
form.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko"
         alt="The CoinGecko account form: its icon and name, a To configure badge, an API key field marked required and Whole instance, a Plan list on Demo (free), the Calls block with five boxes, and the Discard and Save buttons">
</div>

Next to its name, the [badge](status.md) says whether the plugin can work. Each setting says whether it is required
(a red **\***) and [whose it is](personal-and-instance.md), **Personal** or **Whole instance**; a plugin without an
icon shows a puzzle piece.

---

## 💾 Save or Discard {: #save }

- **Save** keeps all the changes of the plugin, or none of them: when one is refused, nothing is saved, and the
  setting at fault says why.
- **Discard** drops the changes you have not saved.
- Before you save, LibreFolio checks each value against the plugin's rules (a number, a minimum, a length, one of the
  options) and says under the setting what is wrong, such as *At least 8 characters*. **Save** stays disabled until
  it is fixed.
- A saved change shows in the setting itself, with no message. A plugin whose settings you cannot change has no
  buttons.

??? note "💬 When a save does not go through"

    | Message | What happened |
    |---|---|
    | *Nothing was saved: check the settings below.* | A setting was refused. Under it: *The value is not valid for this setting.*, *Only an administrator can change this setting.*, *A server variable sets it: it cannot be changed here.* or *This setting no longer exists: reload the page.* |
    | *These settings changed meanwhile: they have been reloaded, save again.* | Someone saved the same settings at the same moment: nothing of yours was saved. Check the values shown, then save again. |
    | *Secrets cannot be saved: this instance's key cannot be used (see the configuration checks).* | Nothing was saved: a secret cannot be encrypted. An administrator finds the cause in the [startup checks](../../../admin/configuration_security/startup_checks.md#startup-checks). |
    | *The settings could not be saved.* | No answer from the server: try again. |

---

## ↩️ Back to the Default {: #use-the-default }

Once you have saved a value of your own, **Use the default** appears under the setting:

1. Click **Use the default**. The setting says *The saved value will be deleted when you save: the default
   applies.*; **Undo** keeps your value.
2. Click **Save**: the saved value is deleted, and the plugin's default applies.

Emptying a text field that shows a saved value does the same. A secret has no default: **Clear** deletes it
([Secrets](secrets.md)).

---

## 🔗 Related {: #related }

- 🧩 **[Plugin Settings](index.md)** — The tab, its menu and its search
- 🚦 **[Configured or To Configure](status.md)** — The badge, and what a setting with a problem says
