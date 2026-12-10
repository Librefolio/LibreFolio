# 🔗 Instance links: support, terms of service, privacy {: #instance-links }

**The three addresses are public**: anyone who can reach the server can read them at `/api/v1/system/instance`.

## `LIBREFOLIO_SUPPORT_URL` {: #librefolio-support-url }

Where the users of the instance ask for help: a page with `http://` or `https://`, or an email address such as `mailto:help@example.org`.

**Default**: _not set_.

For example for an asset the search does not find ([Let us know](../../user/assets/create-edit/index.md#let-us-know), under the search results):

- **An email address**: the user's email app opens a message with the details of the search.
- **A page**: it opens in a new tab and receives the report in the `title` and `body` query parameters, like a prefilled GitHub issue, so that a support form can fill itself in. The details are copied too, to paste there.
- **Not set**: on an install of your own (the `selfhosted` profile), a new public issue on LibreFolio's GitHub opens with the details, for the user to review before sending it.

Any other value is ignored, as if it were not set, and the server logs it once ([A Value That Cannot Be Used](#unusable-instance-link)). A page whose address holds a user name or a password counts as not set too.

## `LIBREFOLIO_TOS_URL` {: #librefolio-tos-url }

The terms of service of the instance: a page with `http://` or `https://`, linked from the **Terms of service** link of the legal notice.

**Default**: _not set_.

The legal notice that every user sees (Settings › About, the Welcome page, under the card of every sign-in page, at the foot of the sidebar) points to the terms with the **Terms of service** link, opened in a new tab. Not set: no link, the notice alone. Unlike `LIBREFOLIO_SUPPORT_URL`, no `mailto:`.

## `LIBREFOLIO_PRIVACY_URL` {: #librefolio-privacy-url }

The privacy policy of the instance, linked as **Privacy policy** next to the terms of service: same rules as `LIBREFOLIO_TOS_URL`.

**Default**: _not set_.

## ⚠️ A Value That Cannot Be Used {: #unusable-instance-link }

A value that cannot be used in `LIBREFOLIO_TOS_URL` or `LIBREFOLIO_PRIVACY_URL`, an address with a user name or a password included, never stops the server: that link stays hidden and the legal notice is shown without it.

The log has an error, `Invalid instance link`, the first time each server process answers `/api/v1/system/instance` (the app reads it as soon as it opens):

- `problem`: the variable and its value. A value with an `@` is not shown: it may hold a user name or a password.
- `consequence`: what it costs until you fix it, for example `the terms of service link stays hidden until it is fixed: the legal notice shows without it`.

A `LIBREFOLIO_SUPPORT_URL` that cannot be used logs the same error too, with its own `consequence`. Fix the value, then restart.
