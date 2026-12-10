# 🔗 Account Links: Invitations, Reset Links and LinkShare

How the [Users tab](users.md#userstab) creates a link and hands it over: two dialogs, the `LinkShare` panel they share,
and the registry of extra actions shown beside a link. All files are in `lib/features/settings/users/`.

```mermaid
flowchart LR
    I["InviteDialog"] --> S["LinkShare"]
    R["ResetLinkDialog"] --> S
    S --> P["checkAddress()"]
    S --> A["LINK_SHARE_ACTIONS"]
```

---

## ✉️ Invitations and Reset Links {: #invite-dialogs }

**`InviteDialog.svelte`**: props `open`, `onClose`, `onCreated?(response)`.

- A `ModalBase` (`testId="users-invite-dialog"`, `trapFocus`) whose form starts empty at every opening:
  `users-invite-email` (sent trimmed, and only when not blank), `users-invite-admin` (`grants_admin`),
  `users-invite-create`, `users-invite-cancel`.
- A success shows `LinkShare` with `purpose="invite"`, the response's `path` and `url`, `expiresAt` from the invitation
  and `context: {email}`; `users-invite-done` calls `onClose`, then `onCreated`.
- A refusal stays on the form: `users-invite-error`, with `data-error-code`.

**`ResetLinkDialog.svelte`**: props `open`, `account: {id, username}`, `onClose`.

- It opens on its explanation (`settings.usersTab.reset.message`) with `users-reset-create` and `users-reset-cancel`.
- A success shows `LinkShare` with `purpose="password_reset"` and `context: {username, userId}`, closed by
  `users-reset-close`.
- A failure shows `users-reset-error`, with `data-error-code`.

---

## 📤 LinkShare {: #linkshare }

`lib/features/settings/users/LinkShare.svelte`: the panel both dialogs share a link through. The root is `link-share`, with `data-purpose`. Props:

| Prop | Role |
|---|---|
| `purpose` | `LinkPurpose`; the dialogs pass `invite` or `password_reset` |
| `path` | The page with the token in the fragment, as the backend's `token_path()` builds it |
| `url` | `LIBREFOLIO_PUBLIC_URL` followed by `path`, or `null` |
| `expiresAt` | The link's expiry |
| `context?` | `{username?, email?, userId?}` |

**What it shows:**

- **Address**: `link-share-address`, editable, starts from `initialBase(url, path, window.location.origin)`
  (`users/linkShare.ts`).
- That is the part of `url` before `path` when `url` ends with it — the public address, with the path prefix of a
  reverse proxy — otherwise the browser's origin; trailing slashes removed either way.
- **Link**: `link-share-link`, read-only, is `composeLink(address, path)`: the normalized address followed by `path`,
  character for character. Not a URL resolution, which would drop a path prefix, and no re-encoding of the token.
- **Expiry**: `link-share-expires`, with `data-expires-at`.
- **Check**: `link-share-probe`, whose `data-state` is one of:

| `data-state` | When |
|---|---|
| `idle` | The address, once normalized, is the starting one: no check |
| `checking` | 500 ms after the last keystroke on a changed address, while `checkAddress()` runs |
| `match`, `mismatch`, `unverifiable` | The verdict of the check |
| `invalid` | `normalizeBase()` refuses the address: not an absolute `http:` or `https:` URL, or with credentials, a `?` or a `#`. No check runs, and `link-share-copy` is turned off |

A newer edit outruns an older check: each run takes a generation number, and the verdict of a stale one is dropped.
Each verdict is notified as `accounts.address.checked`, without a toast.

- **Copy**: `link-share-copy` writes the link with `writeTextToClipboard()` (`$lib/utils/clipboard`: the Clipboard
  API, then the legacy copy) and notifies `accounts.link.copied` with a success toast (`settings.linkShare.copied`).
- When neither transport works, the link input is focused and selected, for a copy by hand. The button is turned off
  only in `invalid`.
- **Extra actions**: `link-share-actions` draws the [registered actions](#link-share-actions).

### 🛰️ The address check {: #address-check }

`checkAddress(base, {issueNonce, loadImage?, timeoutMs?})` (`users/addressProbe.ts`) never throws.

1. The nonce comes from the Zodios client (`issue_address_probe_api_v1_users_address_probe_post`,
   `POST /users/address-probe`).
2. Then `<base>/api/v1/auth/address-probe.png?nonce=…` (`probeImageUrl()`) is loaded as an image, not fetched.

It is an image because the Content-Security-Policy limits `connect-src` to the instance's own origins, while images
stay free, and a browser reads the natural size of an image from any origin without CORS.

The loader is `loadImage` (or the `loadImage` option): an `Image` with `referrerPolicy = 'no-referrer'` and no
`crossOrigin`. It resolves with the natural size on `load`, rejects on `error`, and on abort clears its `src`.

| Image | Verdict |
|---|---|
| 1×1 | `match`: the instance that issued the nonce |
| 2×1 | `mismatch`: any other instance |
| Anything else | `unverifiable` |

`unverifiable` covers the nonce refused, an image that does not load (mixed content, a local-network permission
denied, an address that does not answer, a `401`), any other size, or `PROBE_TIMEOUT_MS` (8 s) passed, when the load
is aborted. The server's half: [Address Probe](../../../../architecture/security/address-probe.md#address-probe).

---

## 🧩 Link-Share Actions Registry {: #link-share-actions }

`lib/features/settings/users/linkShareActions.ts` holds `LINK_SHARE_ACTIONS: LinkShareAction[]`, with one entry,
`{id: 'send-by-email', component: SendLinkByEmail, visible: () => sendByEmailVisible()}`: «Send by email», shown while
`email.links` is true ([Send by Email](../../../../backend/email/frontend.md#send-by-email)).

- An entry is `{id, component, visible?}`: `component` receives `{link, purpose, context}` (`LinkShareActionProps`),
  and `visible({purpose, context})` filters it; without `visible` the action is always shown.
- `visibleLinkShareActions(purpose, context)` returns the visible ones in registry order, and `LinkShare` draws each in
  `link-share-actions`.

Adding an action is one line in the list, as «Send by email» shows; the dialogs do not change:

```ts
// `MyAction` stands for your own component
export const LINK_SHARE_ACTIONS: LinkShareAction[] = [
    {id: 'my-action', component: MyAction, visible: ({purpose}) => purpose === 'invite'},
];
```
