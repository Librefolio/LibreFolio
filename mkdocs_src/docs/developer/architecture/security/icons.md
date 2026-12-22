# 🎨 Icons Served by the Instance {: #served-icons }

The icon of a broker, an asset or a data source lives on another site, often the bank's or the broker's own. A browser
that asks for it there tells that site its network address, and when its user opens LibreFolio. So the **server** fetches
the icon and keeps a copy, and the browser asks the instance.

`served_icon_url()` turns the address of an icon into a signed path of the instance,
`/api/v1/icons/<address>.<signature>`. The route behind it answers signed-in users only (`401` without a session) and is
out of the OpenAPI schema: an `<img>` reads it, never the generated client.

```mermaid
flowchart TD
    P["Page: img src"] -->|"GET /api/v1/icons/..."| R{Signature valid?}
    R -- no --> N["404: generic icon"]
    R -- yes --> C{Copy on disk?}
    C -- "yes, however old" --> I[Image]
    C -- no --> G[Fetch through the guard]
    G -- "an image" --> W[Keep a copy] --> I
    G -- "404 or 410" --> N
    G -- "any other failure" --> F["302: the browser tries the original"]
```

The server decides, not the page: only the server knows **why** an icon is missing.

---

## 🚦 What the Route Answers {: #icon-answers }

| Case | Answer | What the page shows |
|------|--------|---------------------|
| There is a copy, however old | The image | The icon |
| No copy, and the site refuses (`401`, `403`, `429`, `5xx`), does not answer, sends too much or something that is not an image | `302` to the original address | The icon if the browser can load it, otherwise the generic one |
| No copy, and the guard refuses the address (`http`, a host of the local network) | `302` to the original address | The same |
| No copy, and the site says there is no such icon (`404`, `410`) | `404` | The generic icon: the browser would get the same answer |
| The signature is not valid | `404`, with no fetch | The generic icon |
| No copy, and the address carries credentials, or is not one a browser can be sent to (`browser_address()`) | `404` | The generic icon |

**The `302` is only for an image.** A user can save any address as an icon and get it signed: without this rule, that
path would work as a link that seems to lead to the instance and lands elsewhere. A request whose `Sec-Fetch-Dest` is
not `image` gets a `404`. Without that header (an instance on plain `http`), so does one whose `Accept` holds
`text/html`.

| Answer | Headers |
|--------|---------|
| The image | `Cache-Control: private, max-age=86400`, `X-Content-Type-Options: nosniff` |
| An SVG, also | `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; sandbox`: opened as a page, it runs and loads nothing |
| The `302`, and the `404` of an icon that cannot be had | `Cache-Control: private, max-age=3600`, `Vary: Sec-Fetch-Dest, Accept` |
| The `302`, also | `Referrer-Policy: no-referrer`: the site does not learn which instance sent the browser |

---

## 🔏 Signed Addresses {: #icon-addresses }

The signature stops a caller from choosing what the server fetches. It is an HMAC-SHA256 of the address, under the key
`derive_key()` gives the purpose `icons.v1` ([Instance Key](secrets.md#instance-key)), read once per process. There is no
table: the address is read back from the path itself, in base64url.

- **What passes unchanged**: an empty value, a `data:` image, and a path of the instance (an upload, a file of the app, an
  address already served).
- **A signed address is never stored.** Only the key that signed it accepts it: in a backup restored on another instance
  it would be dead.
- **The way back is `original_icon_url()`.** It gives the address to store, without the instance's origin or the query a
  page adds (`?img_preview=48x48`), even when the address was signed twice. It does not check the signature: whoever
  sends the value may write any address anyway.
- **When the instance key cannot be used**, a random key signs until the process ends, with one warning in the log.

---

## 📤 Icons in the API {: #icon-fields }

A schema field that holds the address of an icon or an avatar has the type `IconAddress`
(`backend/app/schemas/common.py`), which signs and turns back by itself:

| Where | What it holds |
|-------|---------------|
| In the process, and in `model_dump()` | The original address |
| In the JSON of an answer | The signed address |
| Read from a request | The original, also when the browser sends back the signed one |

`StoredIconAddress` is the same type with a limit of 500 characters. The limit counts the original, because the signed
address is longer.

!!! warning "JSON that is saved"

    `model_dump(mode="json")` and `model_dump_json()` hold the **signed** address. Take a value to store from the model's
    own field, as `_prepare_patch_payloads()` does for an asset.

- **The scheduler's job log** stores the original. The `SchedulerLog…Item` schemas sign it when the log is read.
- **JSON written without a model**, such as the events of the asset search, calls `served_icon_url()` itself.
- **The answer to an asset's patch** lists the old and the new icon in `updated_fields` as they are stored: a record of
  the change, never shown as an image.
- **`portal_icon_url`** is the icon of a broker's portal: `/favicon.ico` at the origin of `portal_url`, or null without a
  usable one. `BRReadItem` and `PortfolioPlannerSourceBroker` compute it with `favicon_address()`; `BrokerService` does
  for the results of a create or an update.
- **A test guards the rule** (`schemas icon-address`). A model field with `icon`, `avatar`, `logo` or `favicon` in its
  name must behave as an `IconAddress`, or be listed in `NOT_ADDRESSES` with the reason, such as the name of a drawing.
  A tool's input and output hold no icon address at all.

---

## 🛡️ What the Guard Allows {: #icon-guard }

The address comes from a user or from an outside source, and the server asks from inside its host's network. So neither
the address nor the answer is trusted.

| Rule | Detail |
|------|--------|
| **Address** | `https` on port 443, no credentials, at most 2048 characters |
| **Every IP is public** | The name is resolved once, and a single IP that is not public refuses it: private, loopback, link-local, multicast, cloud metadata, an IPv4 carried inside an IPv6 |
| **The checked IP is the one used** | The connection goes to an address already checked, so a name that changes its answer afterwards (DNS rebinding) changes nothing. The certificate is still checked against the name |
| **Redirects** | At most 3, each through the same checks |
| **Time** | 5 seconds for the whole fetch: name, redirects and body |
| **Size** | 512 KB, counted while the body is decompressed |
| **Type** | Read from the bytes, never from `Content-Type`: PNG, JPEG, GIF, WebP, ICO, or an SVG without `DOCTYPE` or entities |
| **In parallel** | 4 fetches at a time; waiting for a place does not count in the 5 seconds |

The log gets the site's name and the reason, never the address.

---

## 🗃️ The Copies on Disk {: #icon-cache }

The copies are in `<cache>/icons/`, in the [cache folder](../database/data_directory.md#icon-cache). Each icon is two
files named after the sha256 of its address: `.img` holds the bytes, `.json` their type, their sha256 and when to ask the
site again. A failure is a `.json` alone.

| What | How long |
|------|----------|
| A copy is served without asking the site | 7 days |
| A failure is remembered, and its answer repeated without a fetch | 24 hours |
| The same, when the site's name does not resolve | 10 minutes: the fault may be in the network here |

- **Renewal.** A copy past its 7 days is served at once and renewed afterwards. A renewal that fails keeps the copy,
  even when the site says `404`, and waits as long as a failure does.
- **It never keeps a machine awake.** The renewal is a detached task, not a background task of the response nor a
  `busy()` reason: the idle monitor counts both as work in progress. The shutdown cancels it.
- **One fetch per address**, however many requests wait for it. At most two renewals run together, so they leave
  places to the icons a page waits for.
- **20 MB at most**, failures included: past that, the entries used least recently go.
- **A folder that cannot be used** breaks no page. It is logged, and nothing is fetched for 10 minutes: an icon without
  a copy gets the `302`.

---

## 🧪 Test Mode {: #icon-test-mode }

In test mode the route uses neither the network nor the cache, and never answers `302`. `PlaceholderIcons` draws a plain
square PNG whose colour depends on the address. A host ending in `.invalid` answers `404`, so a test can check the
generic icon.

| Test | What it covers |
|------|----------------|
| `./dev.py test services icon-fetch` | The guard, the fetch, the types |
| `./dev.py test services icon-signing` | The signed address and the way back |
| `./dev.py test services icon-cache` | The copies, the renewal, the route's answers |
| `./dev.py test services icons-not-stored` | No signed address in the database or in a file, after every write that sends one back |
| `./dev.py test schemas icon-address` | The two types, and every field that must use one |
| `./dev.py test api icons` | The route on a test server, and the icons in the answers of brokers, assets, settings and users |

---

## 🗂️ Where in the Code {: #icon-code }

| File | What it holds |
|------|---------------|
| `backend/app/api/v1/icons.py` | The route: which answer, with which headers |
| `backend/app/schemas/common.py` | `IconAddress`, `StoredIconAddress` |
| `backend/app/utils/runtime/origins.py` | `favicon_address()` |
| `backend/app/services/icons/signing.py` | `served_icon_url()`, `original_icon_url()`, `address_of_token()` |
| `backend/app/services/icons/service.py` | `IconService` (copy, fetch or renewal), `PlaceholderIcons`, `browser_address()` |
| `backend/app/services/icons/cache.py` | `IconCache`: the files, the durations, the 20 MB |
| `backend/app/services/icons/fetch.py` | `IconFetcher`: redirects, time, size |
| `backend/app/services/icons/guard.py` | `parse_icon_url()`, `public_addresses()` |
| `backend/app/services/icons/image_type.py` | `image_type()`: the type read from the bytes |
