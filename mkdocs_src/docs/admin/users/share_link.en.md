# 🌐 Share a Link

An invitation or a password-reset link, once created, shows in the same panel: you check where it starts, then
copy it or let LibreFolio email it.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-invite-link" alt="The server address, the link and its actions"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🌐 The Server Address of a Link {: #server-address }

Invitation and password-reset links show in the same panel:

- **Server address**: where the link starts. Filled in with `LIBREFOLIO_PUBLIC_URL` when the server sets it, otherwise with the address your browser is using now. *Change it if your users reach LibreFolio at another address*: for example you are on `http://192.168.1.10:6040` at home, your users go through `https://librefolio.example.com`.
- **Link**: the server address followed by the link's path. **Copy** puts it on the clipboard; if the browser refuses, the link is selected so that you can copy it by hand. *Valid until …* gives its expiry.

When you change the address, half a second after you stop typing the browser checks that **this** instance answers there, and not just any server: it loads `<address>/api/v1/auth/address-probe.png?nonce=…`. The filled-in address itself is not checked.

| Message | What it means |
|---|---|
| *Checking that this LibreFolio answers at this address…* | The check is running |
| *This instance answers at this address.* | The link reaches this LibreFolio |
| *Something answers at this address, but not this instance: check it before sharing.* | Another LibreFolio answers there: probably not the address you meant |
| *This address could not be checked from this browser: you can still share the link.* | The browser did not load the image ([why](#probe-unverifiable)) |
| *Enter an address that starts with http:// or https://, without ? or #.* | Not an address: **Copy** stays off until you fix it |

Whatever the result, except an address that is not one, you can copy the link: the check is only advice. Back on the filled-in address, the message goes away. How it works: [Address Probe](../../developer/architecture/security/address-probe.md#address-probe), for developers.

### ❓ Why an Address Cannot Be Checked {: #probe-unverifiable }

- Nothing answers there: a wrong or closed address, or no answer within 8 seconds.
- An `https://` page checks an `http://` address, which the browser blocks.
- A page on a public address checks a local address, which some browsers block or allow only after asking your
  permission.
- A blocked instance does not serve the image, and an older LibreFolio cannot be checked.

!!! tip "🌐 Set the address once"

    **Where:** in LibreFolio's `.env`, the address your users open:

    ```bash
    LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
    ```

    The panel starts from there: «Accounts and Sign-ups» in [Environment Variables](../configuration_accounts/sign_ups.md#accounts). The [command line](command_line.md) puts it in front of the links it prints, too.

---

## 📧 Send by Email {: #send-by-email }

Condition: email **Ready** and `LIBREFOLIO_PUBLIC_URL` set to an address LibreFolio can use ([Emails with a Link](../email_flows/public_url.md#public-url)). Then both link dialogs have **Send by email** under the link. Without email the button is not there: copy the link.

| | Invitation | Password-reset link |
|---|---|---|
| **Recipient** | **Send to** starts from the address written in the invitation; you can change it. Empty, the email goes to the invitation's address; if there is none, the dialog asks for an address | No field: it goes to the account's address, and only while the account is active |
| **Language** | **Language of the email**: the instance's **Default Language**, unless you pick another | The account's language |

- 🌐 **The link in the email starts with `LIBREFOLIO_PUBLIC_URL`**, whatever the **Server address** above shows: the dialog says so.
- 📨 **The result** is in the dialog: *Sent to …* with the address and the language of the email, and a reminder that the recipient should check the spam folder too if it does not arrive; or why the email did not go out ([Sending Errors](../email_troubleshooting/sending.md#sending-errors)).

Rules and limits: [Links Sent by an Administrator](../email_flows/admin_links.md#admin-links).
