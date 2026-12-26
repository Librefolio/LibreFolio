# 🪟 Email Rate Limits

Every email that someone outside the instance can trigger is bounded several ways: per client address, per identifier,
per account, per recipient mailbox, and by the hourly budget of the instance. This page holds the three pieces they
share: the key of a mailbox, the address a client is counted by, and the sliding-window limiter that counts.

| Limiter | Where | Counts | Limit |
|---------|-------|--------|-------|
| `INSTANCE_BUDGET` | `delivery.py` | Every email of the process | `LIBREFOLIO_SMTP_MAX_PER_HOUR` ([The Hourly Budget](delivery.md#hourly-budget)) |
| `ADDRESS_BUDGET` | `delivery.py` | Registrations, «send the link again», «forgot password», by client address | `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` an hour |
| `FORGOT_BY_IDENTIFIER`, `FORGOT_BY_MAILBOX` | `flows.py` | «Forgot password» requests | 3 an hour ([A Forgotten Password](flows.md#flow-forgot-limits)) |
| `EMAIL_CHANGE_NOTICES_BY_ACCOUNT`, `EMAIL_CHANGE_NOTICES_BY_MAILBOX` | `flows.py` | The emails of a completed change | 3 an hour ([An Email Address Changes](email-change.md#flow-email-changed)) |
| `EMAIL_CHANGE_LINKS_BY_MAILBOX`, `EMAIL_CHANGE_REQUESTED_BY_MAILBOX` | `accounts/email_change.py` | The emails of a change asked from Profile | 3 an hour ([A Change Asked from Profile](email-change.md#flow-profile-email-change)) |
| `LINK_NOTICES_BY_MAILBOX` | `flows.py` | The notices of a link to the sign-in provider | 3 an hour ([An Account Is Linked](flows.md#flow-provider-linked)) |
| `VERIFICATION_BY_MAILBOX` | `verification.py` | Verification emails | 3 an hour ([Sending the Link Again](verification-links.md#verification-resend)) |

The per-account limits (reset links, verification links, Profile change links) count rows in the database instead, so
they hold across processes.

---

## 🏷️ The Key of a Mailbox {: #mailbox-key }

`mailbox_budget_key(address)` (in `delivery.py`) is the key of the six per-mailbox limiters, each 3 emails an hour:
`FORGOT_BY_MAILBOX`, `EMAIL_CHANGE_NOTICES_BY_MAILBOX`, `EMAIL_CHANGE_LINKS_BY_MAILBOX`,
`EMAIL_CHANGE_REQUESTED_BY_MAILBOX`, `LINK_NOTICES_BY_MAILBOX` and `VERIFICATION_BY_MAILBOX`. The aliases of one
mailbox give one key, so they share its budget:

1. The address stripped and case-folded. A value without `@` stops here.
2. Split at the last `@`, the local part cut at its first `+`, on every domain, unless nothing would be left before it.
3. For Gmail, `googlemail.com` becomes `gmail.com`, and every dot of the local part goes.

| Address | Key |
|---------|-----|
| `Victim.Name+News@GoogleMail.com` | `victimname@gmail.com` |
| `first.last+x@example.org` | `first.last@example.org` |
| `first.last@outlook.com` | `first.last@outlook.com`: outside Gmail a dot is part of the mailbox |
| `a.b@mail.gmail.com` | `a.b@mail.gmail.com`: a subdomain of Gmail is not Gmail |
| `+tag@example.org` | `+tag@example.org`: nothing before the `+` |

- **Only a key.** It is never stored, logged or shown, and the email still goes to the address as stored, tag and dots
  included.
- **No IDNA.** A domain beyond ASCII is case-folded, never encoded.
- **The other limits keep their own keys**: per account, per client address and per identifier.
  `FORGOT_BY_IDENTIFIER` counts the identifier as typed, stripped and case-folded: it limits whoever asks, while the
  mailbox's key protects whoever receives.

### 🔭 Aliases It Cannot See {: #coming-next }

A catch-all domain, or Fastmail-style subdomain addresses (`anything@user.fastmail.com`), give a new key for each local
part. Only the hourly budget of the instance bounds them.

---

## 🌐 The Client's Address {: #client-address-key }

The per-address limits — `ADDRESS_BUDGET` and the limit on failed sign-ins that «send the link again» consults — count
a request by `rate_limit_address(request)` of `backend/app/services/platform/client_address.py`, through its key
`client_rate_key()`. The details are in [The Client's Address](../../architecture/security/deployment.md#client-address).

- **The key**: an IPv4 address as it is, an IPv4-mapped IPv6 address as its IPv4 form, an IPv6 client by its /64,
  which one subscriber usually holds whole. `client_rate_key()` is the one rule for every per-client limit.
- **No count** (`None`) behind a reverse proxy LibreFolio does not trust, on a local address
  (`forwarded_by_untrusted_proxy()`): an `X-Forwarded-For`, `Forwarded` or `X-Real-IP` header from a loopback,
  private, link-local, unique-local or CGNAT peer, when neither `LIBREFOLIO_CLIENT_IP_HEADER` nor uvicorn gave the
  visitor's address. Every visitor shares that proxy's address, and one count would let anyone block the feature for
  everyone.
- **No count** for a request without an address (a unix socket), for the same reason.
- **Otherwise** it is `client_address(request)`: the address in the header a trusted proxy sets, when
  `LIBREFOLIO_CLIENT_IP_HEADER` names it (`Fly-Client-IP` on Fly.io, `X-Real-IP` from Nginx); else the connection's
  address as uvicorn gives it, which follows `X-Forwarded-For` only from the proxies listed in `FORWARDED_ALLOW_IPS`
  (`127.0.0.1` by default).

So a client cannot get a fresh key, and a fresh limit, by forging a header at every request, as long as the variable is
set only where every request crosses that proxy.

!!! warning "`FORWARDED_ALLOW_IPS` names the proxy, never `*`"

    With `*`, uvicorn takes the left-most `X-Forwarded-For` value, which the client controls.

- **Without a per-address count** the limits per identifier, per account and per mailbox, and the hourly budget,
  still hold. Behind a proxy on a public address (a CDN) every client shares the proxy's address and one count.
- **Not a key**: `client_address(forwarded_for, peer)` of `backend/app/utils/runtime/network.py` takes the last
  `X-Forwarded-For` value whoever sent it. It is advice for the connection indicator, never a key for a limit.

---

## 🪟 The Sliding-Window Limiter {: #rate-window }

`backend/app/utils/runtime/rate_window.py` is the one primitive for every limit that counts events in a moving window:
a new limit of this kind uses it instead of a counter of its own. The hourly email budget, the per-address and
per-mailbox limits above and the [limit on failed sign-ins](../../architecture/security/passwords.md#login-limit) use
its [stored form](#attempt-store); the hosting panel's attempts, the provider probes and the exports of
one's data count in the memory of each process.

| Member | Contract |
|--------|----------|
| `SlidingWindowLimiter(limit, window_seconds, *, max_keys=10_000, clock=time.time)` | `ValueError` when `limit < 1`, `window_seconds <= 0` or `max_keys < 1`; `limit` and `window_seconds` are properties |
| `peek(key=None, *, limit=None)` | The `RateDecision` a hit would get now; counts nothing and never creates a key |
| `hit(key=None, *, limit=None)` | The same decision; records the hit only when it is allowed, its moment in `counted_at` |
| `take_back(key, counted_at)` | Removes the one hit counted at that moment; nothing when it already left |
| `count(key=None)` | How many hits of `key` are in the window now |
| `reset(key=None)`, `clear()` | Forget one key, or every key |
| `len(limiter)` | The number of keys holding a hit still in the window |
| `RateDecision(allowed, remaining, retry_after, counted_at=None)` | Frozen; `counted_at` is no part of its equality |

### 📏 How It Counts

- **The window**: a hit at `t` counts while `clock() - t < window_seconds`; exactly `window_seconds` later it does not.
- **Allowed** while the count is below the limit: `remaining` is `limit - count` for a peek and `limit - (count + 1)`
  after an allowed hit; `retry_after` is 0.
- **Refused**: `remaining` is 0 and `retry_after = ts[count - limit] + window_seconds - now`, where `ts` are the live
  hits, oldest first: the wait until enough of them leave.
- **A refused hit is not recorded**: a caller that keeps knocking does not push its own unlock further away.
- **Per-call limit**: `limit=` replaces the default for that call only (below 1, a `ValueError`); lowered below the
  count, the wait is for enough hits to expire.
- **Keys** are any hashable value, and `None`, the default, is a key like any other.
- **Injectable clock**: tests move a fake clock instead of waiting.
- **Thread-safe**: one lock; threads hitting a key with a limit of N get exactly N hits allowed.
- **By the date** (`time.time`), so the time a machine sleeps counts: the monotonic clock stops meanwhile.
- **A date set back** cannot lengthen a wait beyond one window. When the clock reads earlier than at the last call, every
  hit left in the future takes the date of that moment (`pulled_back()`).
- **Per process**, in memory: with N worker processes a limit is N times the configured one, and a restart forgets
  every count. A limit that must outlive the process is a `StoredWindowLimiter`.

!!! example "A wait"

    A limit of 3 in a 60 s window, with hits at 1000, 1001 and 1002: a fourth at 1003 waits 57 s, until the hit of
    1000 leaves.

### 🧹 Bounded Memory

- **At most `max_keys` keys**, always, and a new key is never refused for want of room.
- **Eviction**: a new key beyond them evicts the key with the fewest hits still in the window at that moment, and
  among those the one used or regrouped longest ago. A key goes to the end of its group when it is peeked, hit or
  counted, and when one of its hits leaves the window. No limit, the limiter's own or a call's, enters the choice.
- The new key is never the one evicted, and an evicted key's hits are forgotten with it.
- Only an allowed hit creates a key, and a key whose hits have all left the window is dropped at the next call, read or
  not.

**Why the fewest hits go**: a key sprayed to make room holds one hit, so a spray of fresh keys never frees a key that
holds more, locked or not. To free a key with n hits, every other key must hold n hits too.

!!! example "The cost of an attack on the sign-in limit"

    The limit on failed sign-ins per identifier and address allows 10 in 15 minutes over 10,000 keys: about 90,000
    failures within the window buy 9 more guesses.

    Measured on the limiter, the cheapest attack costs about 10,000 requests per extra
    guess. Evicting the first key not full among the 32 least recently used costs about 1,100, no better than plain
    least-recently-used eviction: an identifier stopped one failure short of the lock is never full, so a spray of
    10,000 fresh ones frees it.

- **Exact expiry**: a heap holds, for each key, when its oldest hit leaves the window, and every call first takes the
  hits that have left out of their keys. With expiry only on reading, a crowd of keys kept at a count they no longer
  hold would let a key with fewer hits go for one request each.
- **No search**: the keys are grouped by count, each group oldest first, so a new key costs the same however many keys
  there are: about 30 µs for a new key and its 10 hits beside 10,000 full keys, where a walk of every key costs about
  7 ms. The «forgot password» limits are hit at every request, so a walk would make a cheap request a CPU amplifier.
- **A bounded heap**: it keeps at most two entries per key plus 64, and is rebuilt from the keys past that, so memory
  stays bounded whatever the rate of requests.

---

## 💾 The Stored Limiter {: #attempt-store }

`backend/app/services/platform/attempt_store.py` keeps the hits of a limiter in `attempt_limits.sqlite3`, in the data
directory. `StoredWindowLimiter(name, limit, window_seconds, …)` is a `SlidingWindowLimiter` with the same calls and the
same answers; `name` is the limiter's own, never reused.

```mermaid
flowchart LR
    R[Route] -->|asyncio.to_thread| D["one_decision(work)"]
    D --> U{File usable?}
    U -- yes --> T["One transaction:<br/>ask, count, commit"]
    U -- no --> M["Counts in memory,<br/>one warning,<br/>a new try after 60 s"]
```

- **One decision, one transaction.** Each `peek` and `hit` is atomic (`BEGIN IMMEDIATE`). A decision that asks several
  limiters, or asks and then counts, goes inside `one_decision(work)`. `work` may run twice, so it only asks and counts.
- **Never on the event loop.** The calls block. Async code runs the whole decision in one `asyncio.to_thread()`.
- **The rows.** One per limiter and key, with the dates of the hits still in the window. The key is an HMAC under a key
  derived from the [instance key](../../architecture/security/secrets.md#instance-key): never an email or an address, nor
  a plain hash, since every IPv4 address can be tried. A row goes when its last hit leaves the window.
- **The date set back** is corrected in the file too, on a refusal as well: a refused key gets nothing but refusals, and
  an unwritten correction would move with every call.
- **The size.** At most `max_keys` rows per limiter, evicted as in memory, except that a read does not make a key recent.

**When the file cannot be used**:

| What happens | What the store does |
|--------------|---------------------|
| A full disk, a read-only folder, a link or a folder in its place, a lock held for over 2 s | The counts go on in the memory of the process, with one warning. The file is tried again every 60 s; what was refused in memory stays refused |
| A damaged file, found when it is opened | An empty file takes its place, with a warning: it held only recent attempts |

WAL with `synchronous=NORMAL` does not wait for the disk at each attempt: a power cut may lose the last hits, never the
file. The processes open the file in turn, under `.attempt_limits.lock`.
