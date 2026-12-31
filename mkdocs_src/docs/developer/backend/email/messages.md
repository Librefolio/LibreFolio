# ✉️ Email Messages (`messages.py` and `templates/`) {: #messages }

`services/email/messages.py` writes every email: one keyword-only builder per kind returns its subject, plain text and
HTML in one of four languages, and `compose_message()` adds the headers. Its texts live in `templates/`. Nothing here
sends, reads the configuration or logs: [`send_email()`](delivery.md#send-email) does.

---

## 🗂️ The Kinds {: #kinds }

Each builder returns an `EmailContent`, a frozen dataclass with `kind`, `language`, `subject`, `text` (the plain-text
part) and `html`:

| `EmailKind` | Builder | Arguments | Greeting | Link | Caller |
|-------------|---------|-----------|----------|------|--------|
| `password_reset` | `build_password_reset()` | `language`, `link`, `ttl`, `instance` | Anonymous | Yes | [`send_link_email()`](flows.md#flow-link), [`forgotten_password_work()`](flows.md#flow-forgot) |
| `password_reset` | `build_password_reset_after_restore()` | `language`, `link`, `ttl`, `instance` | Anonymous | Yes | `instance_owner.assign_owner_and_send_reset()`, `instance_owner.create_owner_and_send_reset()`, `instance_owner.resend_owner_link()` |
| `instance_restored` | `build_instance_restored()` | `language`, `instance` | Anonymous | No | `instance_owner.assign_owner_keeping_password()` |
| `invite` | `build_invite()` | `language`, `link`, `ttl`, `instance`, `inviter=None`, `grants_admin=False` | Anonymous | Yes | [`send_link_email()`](flows.md#flow-link) |
| `email_verification` | `build_verification()` | `language`, `link`, `ttl`, `instance` | Anonymous | Yes | [`_issue_and_send()`](verification-links.md#verification-email) |
| `admin_setup` | `build_admin_setup()` | `language`, `username`, `link`, `ttl`, `instance` | By username | Yes | `bootstrap_admin_service.deliver_setup_link()` |
| `email_change_confirmation` | `build_email_change_confirmation()` | `language`, `username`, `link`, `ttl`, `instance` | By username | Yes | `instance_owner.deliver_owner_change_link()`, `instance_owner.resend_owner_link()` |
| `test` | `build_test_message()` | `language`, `username`, `instance` | By username | No | [`send_test_email()`](flows.md#flows) |
| `email_changed` | `build_email_changed()` | `language`, `instance`, `by_host=False` | Anonymous | No | [`email_changed_work()`](email-change.md#flow-email-changed) |
| `email_changed` | `build_email_changed_new_address()` | `language`, `instance`, `by_host=False` | Anonymous | No | [`email_changed_work()`](email-change.md#flow-email-changed) |
| `email_change_request` | `build_email_change_request_confirmation()` | `language`, `link`, `ttl`, `instance` | Anonymous | Yes | [`email_change.request_change()`, `resend()`](email-change.md#flow-profile-email-change) |
| `email_change_request` | `build_email_change_requested()` | `language`, `instance` | Anonymous | No | [`email_change_requested_work()`](email-change.md#flow-profile-email-change) |
| `provider_sign_in` | `build_provider_sign_in()` | `language`, `provider`, `link`, `instance` | Anonymous | The instance's address | [`forgotten_password_work()`](flows.md#flow-forgot) |
| `provider_linked` | `build_provider_linked()` | `language`, `provider`, `instance` | Anonymous | No | [`provider_linked_work()`](flows.md#flow-provider-linked) |
| `provider_email_changed` | `build_provider_email_changed()` | `language`, `provider`, `instance` | Anonymous | No | [`email_changed_work()`](email-change.md#flow-email-changed) |
| `no_way_in` | `build_no_way_in()` | `language`, `instance` | Anonymous | No | [`forgotten_password_work()`](flows.md#flow-forgot-provider) |

- **The restore reset** is `password_reset` with other words (the `restore_*` keys). It tells the owner of an instance
  restored from a backup that the password was revoked after the restore, and points to «Forgot Password?» for when
  the link expires. It does not say who restored the backup, and shows no address and no name.
- **The notice of a restore** (`instance_restored`) goes to the owner's address when the restore keeps their password. It
  says that the account signs in with the password it had in the backup, and points to «Forgot Password?» for whoever
  did not ask for it. It has no link of its own.
- **The greeting** is the catalogue's `common.greeting_anonymous`, «Hello,», or `common.greeting`,
  «Hello $username,», for the three kinds whose sender is trusted ([No Stranger's Text](#no-strangers-text)).
- **The link kinds** share their values with the purposes of the
  [single-use account tokens](../../architecture/security/account-tokens.md#account-tokens), but the builders issue no token: the
  caller passes the finished link and its lifetime (`ttl`).
- **A link** must start with `http://` or `https://` and hold no whitespace (`_checked_link()`); anything else
  (`javascript:`, `data:`, `mailto:`, a relative path) is a `ValueError`. Plain `http://` is accepted for an instance
  on a home network.
- **An invitation** opens without a name (the account does not exist yet), names the inviter only when `inviter` is
  given, and adds one sentence when `grants_admin` is true.
- **The notice of an email change** goes to the old address, carries no link and says only that the address changed.
  The confirmation to the new address says that it is now the account's address, with nothing of the old one. With
  `by_host`, the host of a managed instance decided the change, and the advice is to ask the host.
- **`provider`** is the name of the sign-in provider, as its button writes it (`LIBREFOLIO_OIDC_BUTTON_LABEL`). The
  emails that take it say nothing of the person there: no name, no address.
- **`instance`** names the instance in the body and in the footer. The test email passes the host the request was sent
  to ([`POST /email/test`](api.md#api-test)); an email with a link passes the host of `LIBREFOLIO_PUBLIC_URL`, port
  included ([`LinksState.instance`](flows.md#links)). An email without a link passes that host too when the variable
  is usable, else `INSTANCE_FALLBACK`, «LibreFolio».

A token from the hosting panel is the panel's to deliver: `deliver_setup_link()` sends `build_admin_setup()` only for a
link the instance generated itself.

---

## 🚫 No Stranger's Text {: #no-strangers-text }

Some emails go to an address chosen by someone who is neither an administrator nor the operator: a password reset, an
email verification, the two emails of a completed email change, the two emails of a change asked from Profile, and the two
about the sign-in provider.
None of them carries text that person chose:

- **No username.** Their builders take no `username` and open with `common.greeting_anonymous`, as the invitation does.
  A reset link an administrator emails ([A Link an Administrator Emails](flows.md#flow-link)) shares the builder, so it
  greets nobody by name either.
- **Nothing of the other address.** `build_email_changed()` takes neither a `username` nor the new address, and
  `email_changed.intro` has no `$address`. No mask would do: nothing looks the domain up in the DNS, so even its last
  label is free text, which mail clients turn into a link.
- **Nothing of the backup.** The two emails of a restore go to the host's own address, but the username in a backup was
  written by whoever prepared it: neither builder takes one.
- **Pinned by tests**: a username or a new address cannot even be passed to these builders (a `TypeError`), and no text
  of their catalogue sections holds `$username`.

`build_admin_setup()`, `build_email_change_confirmation()` and `build_test_message()` greet by username: their sender is
trusted, the operator, the host or an administrator writing to themselves.

The username shows once a link is opened, on pages of the instance: the reset page names the account from the
`username` of `POST /auth/tokens/inspect`, and the sign-in names it after a verification, from the `username` of
[`POST /email/verification/confirm`](api.md#api-verification-confirm). The log's own mask of an address an SMTP server
quotes, `_redacted()`, is a different matter ([What Is Logged](delivery.md#logs)).

---

## 🌍 Languages

`EMAIL_LANGUAGES` is `("en", "it", "fr", "es")`, exactly the choices of the `default_language` setting (a test compares
the two), so no account can pick a language its emails lack.

`email_language(tag)` lowercases the tag, keeps its primary subtag and falls back to English: `it-IT`, `it_IT` and `IT`
give `it`; `de`, an empty tag or `None` give `en`. Every builder passes its `language` through it.
`supported_email_language()` is the same with `None` instead of the English fallback.

---

## 🛡️ Rendering Rules

- **Placeholders**: the texts use `string.Template` placeholders — `$username` (in `common.greeting` alone),
  `$instance`, `$inviter`, `$provider`, `$duration` — filled with `substitute()`.
- **One line per value**: before they fill a placeholder, `_render()` puts every value on one line (`_one_line()`).
  Control characters (Unicode category `Cc`) and line and paragraph separators (`Zl`, `Zp`) become spaces; the
  bidirectional embeddings, overrides and isolates (U+202A to U+202E, U+2066 to U+2069) are removed.
- **Why one line**: a username may hold any character. Without this it could add lines of its own to the plain-text
  part, or reorder the text around it.
- **Marks in a text**: a catalogue text may break its lines (`\n`) and mark a phrase that matters (`**…**`). The plain
  text keeps the breaks and drops the marks; the HTML turns them into `<br>` and `<strong>`.
- **Escaping**: the HTML part escapes the catalogue text, then fills it with values escaped too (`html.escape`). A
  value from a person — a user name, the name of the instance, the inviter — stays text, never markup, and a value's
  `**` stays as written. The link is escaped in its `href` and in the visible fallback address.
- **Subjects**: the subject is the catalogue's text, never filled: no user value and no link reaches it, and it stays
  on one line. Every relay and every notification sees it.
- **Durations**: `$duration` is `babel.dates.format_timedelta(ttl, locale=language)`, Babel's default wording.
- **The two parts**: the plain text holds the greeting, the body lines, for a link kind the action followed by the
  link verbatim on its own line, the closing lines, then a `-- ` signature line and the footer.
- **The HTML part** fills `templates/layout.html` (`$lang`, `$subject`, `$body`, `$footer`, `$logo_cid`): a
  table-based layout with inline styles, a button for the link and, below it, the address to copy
  (`common.button_fallback`); `<html lang="…">` declares the language.
- The catalogues, the layout and the logo are read once, when `messages.py` is imported.

!!! example "Durations in two languages"

    A reset link of 30 minutes reads «30 minuti» in Italian; an invitation of 7 days reads "1 week" in English;
    72 hours in Italian read «3 giorni».

---

## 📚 The Catalogue {: #catalogue }

`templates/en.json`, `it.json`, `fr.json` and `es.json` share one structure: a `common` section (`greeting`,
`greeting_anonymous`, `button_fallback`, `footer`) and one section per `EmailKind` value.

| Section | Keys |
|---------|------|
| Every link kind | `subject`, `intro`, `action`, `expiry`, `ignore` |
| `password_reset` | adds `restore_subject`, `restore_intro`, `restore_note`, `restore_fallback`, `restore_unexpected` |
| `instance_restored` | `subject`, `reason`, `remedy` |
| `invite` | adds `intro_anonymous`, `admin_role` |
| `test` | `subject`, `intro`, `outro` |
| `email_changed` | `subject`, `intro`, `advice`, `intro_host`, `advice_host`, and `new_subject`, `new_intro`, `new_advice`, `new_intro_host`, `new_advice_host` for the email to the new address |
| `email_change_request` | adds `signin`, and `requested_subject`, `requested_intro`, `requested_advice` for the notice to the current address |

`./dev.py test services email-messages` guards the catalogue:

- the four JSON files and `layout.html` exist in `templates/`, beside `messages.py`;
- each file parses as UTF-8 JSON, with an object at its root;
- every file has exactly the nested keys of `en.json`: a text missing in one language is a gap, an extra one is dead;
- every leaf is a non-empty string;
- for each key, the `$placeholders` are the same set as in English: a translation neither drops a value nor invents
  one;
- every text is valid `string.Template` syntax: no stray `$` (write `$$` for a literal dollar sign).

These texts are the backend's own catalogue: the frontend i18n sources and the `dev.py i18n` commands do not include
them.

---

## ➕ Adding a Text or a Kind {: #adding-a-text-or-a-kind }

**A text**: add the key to the same section of the four JSON files in one change, with the same `$placeholders` in
every language, then list it in the builder (the `before` or `after` keys that `_render()` assembles).

**A kind**:

1. a value in `EmailKind`, which is also the name of its catalogue section;
2. that section in the four JSON files, with a `subject` free of placeholders;
3. a keyword-only `build_*` builder that passes the language through `email_language()`, the link through
   `_checked_link()` and the lifetime through `_duration()`, and puts user values only into body placeholders — none
   at all when someone other than an administrator or the operator can choose its recipient
   ([No Stranger's Text](#no-strangers-text));
4. the tests of `backend/test_scripts/test_services/test_email_messages.py`, which pin every kind and the signature of
   each builder.

---

## 📬 Composing the Message {: #composing }

`compose_message(content, *, to, sender, reply_to=None, now=None)` returns the `EmailMessage` to send:

| Header | Value |
|--------|-------|
| `Subject` | `content.subject` |
| `From` | `sender`, a `(display name, address)` tuple; a non-ASCII name is encoded as RFC 2047 words |
| `To` | `to`, exactly one bare address |
| `Reply-To` | Only when `reply_to` is given |
| `Date` | `now`, or the current time, in GMT |
| `Message-ID` | `make_msgid()` in the domain of the sender's address, never the name of the machine |
| `Auto-Submitted` | `auto-generated`: auto-responders do not answer (RFC 3834) |
| `X-Auto-Response-Suppress` | `All`: Exchange and Outlook send no automatic reply |
| `Content-Language` | `content.language` |

- **The body** is `multipart/alternative`, the plain text first and the HTML last: a client shows the last alternative
  it can display.
- **`Content-Language`** is set **after** the body, because `set_content()` clears every `Content-*` header, and
  turning the message into a multipart moves them into its first part.
- **The logo**: the HTML alternative is itself a `multipart/related`. The logo (`templates/logo.png`, content id
  `LOGO_CONTENT_ID`) travels inside the message as an inline image that the HTML names with `cid:`, because Gmail
  blocks a `data:` image and a link to the site would need `LIBREFOLIO_PUBLIC_URL`. A client that shows only the plain
  text never sees it.
- **One recipient**: `to` must be exactly one bare address — one `@` with something on both sides, and no whitespace
  (not even a trailing line break: nothing is trimmed), comma, `<`, `>` or `"`. Anything else is an
  `EmailRecipientError` (a `ValueError`), so no message is composed for a second, hidden recipient.
