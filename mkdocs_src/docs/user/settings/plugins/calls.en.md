# 📊 Calls and Their Limits {: #calls }

Every plugin that calls an outside service has a **Calls** block in its form, after its own settings: how many calls
this LibreFolio has made to that service, and how many it may make.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko"
         alt="The CoinGecko account card seen by an administrator: under its API key and Plan, the Calls block with the Minute, Hour, Day, Week and Month boxes, each with 0 calls and an editable No limit field">
</div>

Each box counts the calls of its current window, next to its limit: *412 / 2,000*, or the calls alone and
*No limit*.

---

## 🕛 Calendar Windows, in UTC {: #windows }

The day starts again at 00:00 UTC, the week on Monday, the month on the 1st: a window is a calendar day, not the
last 24 hours. The counts are read when the page opens and after a save: reload the page to see newer ones.

---

## ✏️ Set a Limit {: #set-a-limit }

The limits are whole-instance settings: only an administrator changes them. The other users see them read-only, with
*Only an administrator can change the limits.*

1. Type a whole number in a box. An empty box means no limit; **0** stops the plugin, and no call goes out until an
   administrator changes it.
2. Click the form's **Save**.

!!! example "A daily limit"

    You set **Day** to *2,000*. On the 2,000th call of the day the box turns amber, with *Daily limit reached: 2,000
    of 2,000. Resumes on 18 November at 00:00 UTC.* No call goes to that service until midnight UTC; then the calls
    start again by themselves.

    The lines of the minute and the hour name only the time.

---

## 🔒 Limits Set Elsewhere {: #limits-elsewhere }

- **Set by the server**: the box shows its value with a lock, and under the boxes, *Month — Set by the server*
  ([Set by the Server](personal-and-instance.md#set-by-the-server)).
- **A server variable with an invalid value** stops the plugin: the form says so at its top, in red, and the box says
  *invalid value*. The variable needs a whole number of 0 or more, or nothing: an administrator fixes it on the
  server.
- **A hosted service** may set the limits itself: the block then shows the counts alone, and *Instance limit reached:
  resumes …* when a window is full.

---

## 🤝 An Account Shared by Several Plugins {: #shared-account }

The calls of every plugin that uses a shared account, such as CoinGecko's, count on the account. So the **Calls**
block is on the account's card, under **Shared**. Each plugin's form says *Its calls count on CoinGecko: the counter
and the limits are there.*, and **Open** brings that card into view.

---

## 🔗 Related {: #related }

- 🔑 **[Get and Set the CoinGecko Key](../coingecko-key.md)** — The shared account and its plan
- 🛠️ **[Plugin Settings for administrators](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — The variables that set the limits
