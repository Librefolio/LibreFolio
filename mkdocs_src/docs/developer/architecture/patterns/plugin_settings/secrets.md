# 🔐 Environment Variables and Secrets

How an environment variable sets and locks a field, how secret values are stored, masked and kept out
of every answer, and what the encryption protects. Part of [Plugin Settings](index.md).

---

## 🌍 Environment Variables and Locking {: #environment }

A `system` field can be set by the environment; a `user` field cannot, since a variable is one value
for the whole instance.

### 🏷️ The Variable Names

`env_name(family, plugin_code, field_key)` gives the derived name:
`LIBREFOLIO_PLUGIN_<FAMILY>_<CODE>_<FIELD>`. `<CODE>` is the plugin's `provider_code` (a Tool's tool
code); each part is put in uppercase, with every character other than a letter or a digit turned
into `_`.

```bash
# The api_key field of the asset provider my_provider
LIBREFOLIO_PLUGIN_ASSET_MY_PROVIDER_API_KEY=…
# or the path of a file holding it, such as a Docker secret
LIBREFOLIO_PLUGIN_ASSET_MY_PROVIDER_API_KEY_FILE=/run/secrets/my_provider_api_key
```

- **Alias.** A secret `system` field may also declare a name of its own in `env`, read after the
  derived one: the variable a provider reads its API key from outside the settings, so that installs
  which set it keep working. The test-only `mockprov` gives its `api_key` the alias
  `LIBREFOLIO_MOCKPROV_API_KEY`.
- **No alias on a plain field**: every signed-in user sees its value, and through an alias it could
  show a variable that is not its own.
- **What an alias may not name.** It never starts with `LIBREFOLIO_PLUGIN_`, the prefix of the derived
  names. Nor may it name a variable LibreFolio reads for itself, such as `LIBREFOLIO_INSTANCE_KEY`: the
  plugin would receive that value as its own secret. Registration cannot see this; the guard test
  `./dev.py test services plugin-settings-guards` checks the plugins in the repository.
- **`_FILE`.** Every variable, secret or not, is read by `plugin_setting_env()` with `env_secret()`:
  `NAME`, otherwise the content of the file `NAME_FILE` names, with the rules of
  [Secrets from Files](../../security/secrets.md#secrets-from-files) (blank counts as unset, `NAME` wins).
  The first variable set among `DERIVED`, `DERIVED_FILE`, `ALIAS`, `ALIAS_FILE` gives the value.
- **Process environment only**, never `.env` directly: `./dev.py` and Docker Compose put the values
  of `.env` there.
- **Documented.** A plugin shipped with LibreFolio (not `test_only`) lists every variable of its
  `system` fields, the derived name and the alias, as a commented line in the «Plugins» section of
  `.env.example`: the same guard test fails otherwise.

### 🥇 Which Value Wins

Field by field, the value comes from the first source that has one: the variable, then the saved row
(the instance's for a `system` field, the user's for a `user` field), then the declared default.

!!! example "A region set three ways"

    `my_provider` declares `region` with the default `eu`. An administrator saves `us`, and the server
    starts with `LIBREFOLIO_PLUGIN_ASSET_MY_PROVIDER_REGION=eu`. Every call gets `eu`, and the field is
    locked. Remove the variable and restart: the calls get `us`. Clear the saved value too: `eu` again,
    from the default.

### 🧷 One Owner per Variable {: #one-owner-per-variable }

Every variable, derived or alias, belongs to exactly one field of one plugin, so two plugins never
share a value through the environment. Right before storing a plugin, the registry reserves its
variables with `claim_env_variables()`; a plugin whose variable another plugin already reads is
refused, like an invalid declaration.

Derived names can meet: the field `baz` of the asset provider `foo_bar` and the field `bar_baz` of the
asset provider `foo` both give `LIBREFOLIO_PLUGIN_ASSET_FOO_BAR_BAZ`, so the second of the two to
register is refused.

### 🔒 A Set Variable Locks the Field

**A set variable wins and locks the field, even when its value is invalid.**

- In the catalogue the field has `source: env`, `locked: true` and `editable: false`; administrators
  also see the variable in `env_variable`.
- A write or a clear is refused with `LOCKED_BY_ENV`, and the message names the variable, never its
  value.
- `plugin_setting_env_origin()` tells the write path that a variable is set without reading its file.

**An invalid variable makes the plugin not configured.**

- A value the field refuses, or a `_FILE` that cannot give its content, leaves the field without a
  value, with the problem `invalid_env`: the core never falls back to the saved row or to the default.
- The field joins `settings.missing` even when it is optional, so every call to the plugin is refused
  with [`NOT_CONFIGURED`](runtime.md#not-configured) until the variable is fixed.
- The log warns once per process for each such variable,
  `Plugin setting variable invalid: the plugin is not configured until it is fixed`, with the
  variable, the plugin, the field and the reason (`too short: at least 8 characters`, or the `_FILE`
  error, which names the path), never the value.

**Managed profile.** With `LIBREFOLIO_PROFILE=managed`, a field a variable sets is left out of the
catalogue (a plugin left without fields is not listed at all), and a write to it is refused with
`UNKNOWN_FIELD`, as if it did not exist. The hosting provider sets it; the instance's administrators
and users never see it.

---

## 🔐 Secrets {: #secrets }

A secret is a `string` field with `secret=True` and no `default`. It accepts at least 8 characters;
`min_length` may raise that minimum, never lower it. Masking replaces a secret wherever its text
appears: a short one would hide ordinary text and, in a call that echoes what a user sent (the probe
of a configuration), would let that user test guesses of it.

## ✍️ Write-Only

- No read schema has a field for a secret's value: the catalogue gives only `is_set`, `source`,
  `locked` and `problem`, and leaves `value` and `default` empty.
- A write sends it in `secret_value` (a `SecretStr`, `format: password`), and no response or
  validation message repeats it.
- The router drops the `input` that FastAPI echoes in a 422 (`NoInputEchoRoute`,
  `backend/app/api/no_echo.py`, shared with the backup routes that receive a password), so even a
  malformed request does not send the secret back.
- The log records who wrote which fields, never a value.

## 🗄️ Stored Encrypted

In `crypto.py`:

- AES-256-GCM, with a subkey derived from the [instance key](../../security/secrets.md#instance-key):
  `derive_key("plugins.settings.v1", 32)`. The stored blob is a format byte, a random 96-bit nonce,
  then the ciphertext and its 16-byte tag.
- The associated data binds the ciphertext to its row (family, plugin, field, scope and user id):
  copied to another row, or to another user's, it does not decrypt.
- Each row records `key_id`, the first 16 bytes of an HMAC-SHA256 of a fixed label under the subkey,
  in hex: it names the key that encrypted the row without revealing it.
- The catalogue judges a secret by its `key_id`, without decrypting it. Only a call decrypts, in the
  worker thread that resolves the values; the plaintext is never cached.
- A write that has a secret to encrypt answers `503` when the instance key cannot be used.

## 🔑 A Changed Instance Key

If the instance key changes (a lost `instance.key` replaced by a new one, another
`LIBREFOLIO_INSTANCE_KEY`), the stored secrets cannot be decrypted:

- They stay, reported with the problem `unreadable`: set, but to be entered again; never deleted,
  never a wrong value.
- A call gets no value for the field, so a required one makes the plugin
  [not configured](runtime.md#not-configured).
- The first failure logs one warning per process and field: `Plugin setting unreadable: it must be entered again`.

**Counting them.** `plugin_secrets_key_status(session)` counts by `key_id`, without decrypting, the
stored secrets of each scope that the current key did not encrypt, or all of them when the key cannot
be used. Without stored secrets it reads no key, so it never creates the key file.

**At every start**, the step `plugin-secrets-check` calls it and logs an error when stored `system`
secrets are unreadable, with their count alone; the `user` secrets are left to their users
([Plugin Secrets Check](../../security/configuration-checks.md#plugin-secrets-check)).

## 🚧 An Unusable Instance Key

A configured key (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) that cannot be used stops
the server at startup. A generated key file gone bad (damaged, unreadable, out of reach) does not: the
server starts, with the error of the startup check in the log, and every derivation from the key
fails. The plugin settings carry on without the stored secrets:

- the catalogue reports every stored secret as `unreadable`, with no error;
- calls run without them, and a required one makes the plugin [not configured](runtime.md#not-configured);
- secrets from environment variables still reach the calls;
- a write that has a secret to encrypt answers `503`;
- the log has one error per process, the first time a stored secret is needed: `Plugin secrets unreadable: the instance key cannot be used (see the configuration checks)`.

Nothing is rewritten: once the key file is fixed or restored, the stored secrets decrypt again. A new
key leaves them `unreadable`: they must be entered again.

## 📜 Rules for Plugin Authors {: #secret-rules }

- Never return a secret in a result: return values are not masked, and results are cached, stored
  and sent to clients.
- Never log a secret, never put it in a URL you log, never put it in an exception message.
- Never put a secret in `get_asset_url()` or in `cooldown_scope()`. An asset URL is shown to the user
  (the **Provider URL** of the asset dialog comes from the probe). A pause scope is computed before the
  call, outside the masking, then keys the pause registry and appears in its log lines.
- Never send a secret in a request whose host comes from the `identifier` or the `provider_params`.
  Any signed-in user can probe a provider with any identifier and any parameters
  (`POST /api/v1/assets/provider/probe`), on an instance that carries the instance's secrets: a host
  taken from them is the caller's to choose, and the secret would travel there.

**The core's last line of defence for the asset URL.** The probe passes the plugin's URL through
`core.public_asset_url()`, which withholds a URL that shows one of the provider's secrets:

- the probe then answers `provider_url: null`, and the log has a warning naming the provider,
  `Provider asset URL withheld: it shows a secret`;
- the URL is hidden whole, never masked: a masked URL would tell the caller where a value they chose
  occurs;
- the other paths that compute an asset URL (search results, the assignments read) call
  `get_asset_url()` on an instance the core did not configure, which holds no secret.

## 🎭 Masking, the Safety Net {: #masking }

Masking catches mistakes; it is not a feature to rely on. During a call through the boundary, the
plugin's secrets are in flight (`secrets_in_flight()`, a `ContextVar`):

- **Log lines.** Every line logged in that context, the provider's thread included
  (`asyncio.to_thread` copies the context), is masked: by the structlog processor `mask_event_dict`
  and, for the libraries that log through the standard `logging` module, by the `SecretMaskingFilter`
  of the console and file handlers.
- **The exception** the call raises is masked in place, along its `__cause__` and `__context__` chain
  and through the members of an exception group: its arguments, its attributes (`message` and
  `details`, and those of a plugin's own exception class), its notes, and an `OSError`'s text and
  file names.
- Its type and traceback stay, so the callers' `except` clauses behave as without masking.
- **A value is judged by the text it shows**: strings are masked; dicts, lists, tuples and sets are
  copied with their keys and items masked; any other value whose `str()` or `repr()` shows a secret
  (a URL object, bytes, an exception kept in `details`) becomes its masked text.
- **A secret, and its URL-encoded forms, become `***`.** `mask_text()` finds every occurrence of every
  form in the original text at once, then turns each run of occurrences that overlap or touch into a
  single `***`: no part of a secret survives beside another one that overlaps it.

!!! example "Two secrets that overlap"

    A plugin holds the secrets `s3cretKEY` and `KEY12345`, and an error reads
    `token=s3cretKEY12345 refused`. The two occurrences overlap on `KEY`, so the text becomes
    `token=*** refused`, never `token=***12345` or `token=s3cret***`.

**What masking does not reach**: threads a library starts by itself (they do not inherit the
`ContextVar`), return values, and a secret transformed in another way: in base64 in a Basic
`Authorization` header, hashed, or cut.

## 🙈 A Secret the Caller Chose {: #user-secret-errors }

A `user` secret holds whatever its user typed. When a call carries one
(`settings.carries_user_secrets`), `call_provider()` hides whole every text of the exception that
shows any secret, the caller's or the instance's. Each argument, attribute, note or `details` item
that shows one becomes `***` entirely, along the cause and context chain
(`mask_exception(..., whole=True)`).

- The exception's type and its `error_code` stay, so the callers and the localized messages still
  work.
- **Why.** Masked in place, the text would tell whether the value the caller chose occurs in it, and
  where: next to an instance secret, guess after guess, that is enough to read the instance secret.
  Hidden whole, a wrong guess and the right one raise the same error.
- The log lines keep the precise masking, and so does every call that carries only instance secrets,
  as an FX call always does: an FX provider has no `user` fields.

## 🔁 An Error That Still Shows a Secret

An error whose own `__str__` builds the text from state that masking cannot reach can still show a
secret after masking. The boundary replaces it, and raises the replacement with no link to the
original error:

| Original error | Replaced by | Message |
|----------------|-------------|---------|
| Any error of an asset provider | `AssetSourceError`, `error_code="PROVIDER_ERROR"` | `Provider <code> failed: <type>: <masked text>` |
| Any error of an FX provider | `FXServiceError` | `Provider <code> failed: <type>: <masked text>` |
| A refusal for too many requests | `AssetRateLimitedError` or `FXRateLimitedError`, keeping its `retry_after` | `Provider <code> refused for too many requests: …` |

- When the call carries a `user` secret, the message ends in `<type>: ***`.
- The asset error also carries that description, `<type>: …`, in `details["detail"]`. The probe
  returns it in `error_details.detail`, and **Test Configuration** shows it through
  `providerErrors.PROVIDER_ERROR`, *The provider failed: {detail}*, so the cause (a 401 on a wrong key,
  say) stays visible.

---

## 🛡️ Security Model and Risks {: #security-model }

What the encryption protects, and what it does not:

| Scenario | Secrets protected | Why |
|----------|:-----------------:|-----|
| A copy of the database alone: a dump, a replica, the file sent for support | ✅ | The key is not in the database |
| SQL access to the tables, or an export of them | ✅ | Only ciphertexts |
| A ciphertext copied to another row, or to another user's | ✅ | The associated data binds it to its row |
| The API, the log, error messages | ✅ | Write-only, no echo, messages without values; masking as the last line of defence |
| The whole data directory, or any copy holding both `sqlite/app.db` and `secrets/instance.key` | ❌ | The ciphertexts and the key travel together |
| Two instances that share one instance key | ❌ | Same subkeys: a ciphertext copied to the same row of the other instance decrypts there |
| The running process: remote code execution, a memory dump, a malicious plugin | ❌ | A secret is in clear in memory during a call; a plugin runs in the process and can read the database and the key |
| An operator with a shell on the host, the container or the volume | ❌ | The declared trust boundary: whoever runs the instance can read everything |

### 🧱 What the Code Does About It

- Secrets are write-only, and no message, response or log line contains a value.
- Secrets of at least 8 characters, so that masking neither hides ordinary text nor lets a user test
  short guesses through a call that echoes their input.
- A user's values are never shown to anyone else, administrators included.
- Every environment variable belongs to one field of one plugin, and only a secret field may have an
  alias: no plugin receives a value through another plugin's variable, and no plain field can show a
  variable that is not its own.
- Encryption under a subkey of its own, bound to the row; a `key_id` on every row, so a changed key
  shows as `unreadable`, never as a wrong value.
- Values resolved again for every use on a new instance, never cached in clear.
- Masking by value in log lines and exceptions while a call runs, overlapping occurrences masked as
  one, and an error that would still show a secret replaced at the boundary.
- When a call carries a `user` secret, every error text that shows a secret is hidden whole
  ([A Secret the Caller Chose](#user-secret-errors)).
- The probe withholds an asset URL that shows a secret (`core.public_asset_url()`).
- Cache keys with fingerprints, HMAC-keyed when secrets are bound ([Caching](runtime.md#caching)).
- AI Export never reads the plugin settings: no module under `services/ai_export/` may import them or
  name their tables, and a guard test keeps it so.
- In the managed profile, the fields set by the hosting provider's variables are invisible.

### ⚠️ Residual Risks

- **The key next to the database.** The generated key lives in `secrets/instance.key`, in the same
  data directory as the database. Protect the directory and its copies; better, give the key from a
  secret store with `LIBREFOLIO_INSTANCE_KEY_FILE` or `LIBREFOLIO_INSTANCE_KEY`, so that it is never
  written there ([Configuration](../../../../admin/configuration/index.md), section «Plugin Settings»).
- **HKDF has no work factor.** The subkeys are only as strong as the instance key, which must be
  random, never a passphrase; the generated one is 32 random bytes. With a random key, the `key_id`
  gives nothing away: it lets whoever holds the database test a candidate key, just as the GCM tag
  already does.
- **Masking has limits**: threads a library starts, return values, transformed values
  ([Masking](#masking)). Never put a secret in a result, in a URL you log, or in a message.
- **A secret sent where the caller points.** A plugin that sends a secret in a request whose host
  comes from the `identifier` or the `provider_params` hands it to whoever probes with a host of
  their own: the secret leaves over the network, where no masking reaches. Only the plugin can avoid
  it ([Rules for plugin authors](#secret-rules)).
- **Plugins are trusted code.** Each one receives only its own settings, but it runs in the LibreFolio
  process.

---

## 🔗 Related

- 🎛️ [Plugin Settings](index.md) — The overview and how a call gets its settings
- 🧾 [Declaring Fields](declaring.md) — Field attributes, scopes, types
- 🔐 [Security → Instance Key](../../security/secrets.md#instance-key) — Where the key comes from
