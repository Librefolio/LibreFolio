# 🖥️ Settings › Administration › Email {: #email-tab }

**In LibreFolio**: **Settings** (gear icon in the sidebar) › **Administration** › the
**Email** tab, after **Backup** (on a phone: the shield icon, then the envelope icon). Only administrators
see it. The book icon at the top opens the [Email](index.md) guide.

Whether email works, how many emails are left this hour, and a test email to yourself.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="email" alt="The Email tab with email working: the state Ready, 47 of 50 emails left this hour, and the Send a test email button"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚦 The State {: #state }

| State | What it means | What the tab shows |
| --- | --- | --- |
| **Off** | `LIBREFOLIO_SMTP_HOST` is not set: nothing is sent. This is the default. | A short explanation and a pointer to this guide. |
| **Ready** | Every variable can be used. | The emails left this hour, the notices that apply, the address the emailed links start with and [its check](#links-check), and **Send a test email**. |
| **Not working** | A variable cannot be used: email stays off until it is fixed. | The problem, with the name of the variable at fault, and a reminder to restart after the fix. |

!!! note "✅ Ready does not mean an email has already been delivered"

    **Ready** means that every variable can be used. LibreFolio does not contact the server until it sends
    an email: only a test email proves that the server takes your mail.

- **Not working** names one problem at a time, the first it finds: fix it in `.env`, restart, then
  check again. [Configuration Problems](../email_troubleshooting/configuration.md#configuration-problems) says what to
  check for each one.
- With **Ready**, the tab counts the emails left, for example **48 of 50 emails left this hour**: the last
  60 minutes, not the clock hour. When none is left, it says in how many minutes the next one can go.
  With several server processes, each one counts its own: the tab shows the count of the process
  that answered.
- The encryption warning appears when `LIBREFOLIO_SMTP_TLS=none` points to a server outside your local
  network: [Security Notes](../email_troubleshooting/security.md#security).
- A notice about `LIBREFOLIO_PUBLIC_URL` appears when it is not set (information: emails work, but no
  email with a link can go out) or cannot be used as the base of a link (warning):
  [Emails with a Link](../email_flows/public_url.md#public-url).

---

## 🧭 The Address in Emailed Links {: #links-check }

With the state **Ready** and a usable `LIBREFOLIO_PUBLIC_URL`, the tab shows *Links in emails start
with …*, followed by that address, and checks from this browser that **this** instance answers there. It is the same
signed check as the invitation and reset dialogs ([The Server Address of a Link](../users/share_link.md#server-address)).

| Message | What it means |
| --- | --- |
| *Checking from this device that this instance answers there…* | The check is running. |
| *This instance answers there, from this device.* | Fine: the links reach this LibreFolio instance, at least from here. |
| *From this device, another server answers at that address, not this instance.* … | Something answers there, but not this LibreFolio instance. |
| *This device cannot reach this instance at that address.* … | No answer that this browser could read: a wrong or closed address, a name this device does not resolve, no answer within 8 seconds, a browser that blocks a public page from reaching a local address or asks your permission first, or a LibreFolio too old to answer the check. |
| *This page uses https:// while LIBREFOLIO_PUBLIC_URL starts with http://* … | This browser cannot check an `http://` address from an `https://` page, and the links in emails would travel unencrypted: set the variable to the `https://` address. |
| *This browser cannot read LIBREFOLIO_PUBLIC_URL as an address* … | The browser reads addresses a little more strictly than the server: the links may not open. Check the value. |

!!! warning "📱 This device only"

    The check runs from the browser you are using, so it says what this device sees. A VPN,
    a direct IP address, its DNS or its network can differ from your users': after a
    warning, check from another device before changing the variable. **Check again** repeats the
    check, for example after you changed network.

- The check runs once when the tab opens, not after each test email. **Check again** appears
  with a warning.
- Nothing is checked with the state **Off** or **Not working**, nor when `LIBREFOLIO_PUBLIC_URL`
  is not set or cannot be used, which the notice above reports.

---

## ✉️ The Test Email {: #test-email }

**In LibreFolio**, **Settings › Administration › Email**, with the state **Ready**: **Send a test email**
sends an email to yourself.

- **To your address**: the email of your account, as in [Profile](../../user/settings/profile/index.md). There is no field
  to type another one.
- **In your language**: the one in your [Preferences](../../user/settings/preferences.md), otherwise the instance's
  **Default Language** ([Global Settings](../settings/index.md)), otherwise English.
- **What it says**: the subject is **LibreFolio test email** in English. The message names your instance by the
  address the browser reached it at, not by `LIBREFOLIO_PUBLIC_URL`, and says that, if you can
  read it, LibreFolio can send emails. It comes as plain text with an HTML version.
- **It counts against the hourly limit**, even when the server refuses it.

The result appears below the button. **Test email sent to your address**: the SMTP server accepted the
message; check your inbox and the spam folder. Otherwise the tab says what went wrong:
[Sending Errors](../email_troubleshooting/sending.md#sending-errors).

While LibreFolio talks to the server, the button reads **Sending…**: LibreFolio waits up to 20 seconds for each step,
so a server that does not answer takes a while to fail.
