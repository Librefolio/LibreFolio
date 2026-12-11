# 🔕 Deferred popups {: #deferred-popups }

Popups nobody asked for wait until no guide runs and no modal is open. Frontend paths are relative to
`frontend/src/`.

```mermaid
flowchart LR
    G{"guide active<br>or modal open?"} -->|"yes"| H["hold"]
    G -->|"no"| W["What's new"]
    W -->|"closed"| D["Donation prompt"]
    D -->|"closed"| U["Update available"]
```

## 🪟 How popups are held {: #popup-queue }

The layout mounts `DeferredAppPopups.svelte`, which shows the automatic popups one at a time, in this order:
[What's new](#whats-new), the donation prompt, the update-available modal. It holds them while a guide is active or a
modal is open; `data-active-popup` says which one shows (`whats-new`, `donation`, `update` or `none`).

A prompt the user asked for — a manual update check, `updateAvailable.show(release, {requested: true})` — appears at
once, above a guide or a modal.

### 💝 The donation prompt

The backend decides it at sign-in: `record_login_and_maybe_show_popup()`
(`backend/app/services/accounts/donation_popup_service.py`) counts the login and sets `show_donation_popup` in the
login response (`login()` and `setup_admin()` in `backend/app/api/v1/auth.py`).

Counting from the last prompt, or from the account's creation, it fires after
`MAX_DAYS_WITHOUT_PROMPT` (60) days, or after `MIN_LOGINS_BETWEEN_PROMPTS` (10) sign-ins once
`MIN_DAYS_BETWEEN_PROMPTS` (7) days have passed.

On a managed instance it never fires (`is_donation_popup_disabled()` is true with `LIBREFOLIO_PROFILE=managed`), while
the login counters still advance (`./dev.py test services donation-managed`). Nor does the update-available modal:
the check at an administrator's sign-in probes only a self-hosted instance
([Container Image Check](../../architecture/security/deployment.md#container-image-check)).

`DonationPopupModal.svelte` has no close button and ignores backdrop clicks and <kbd>Esc</kbd>
(`closeOnBackdropClick={false}`, `closeOnEscape={false}`): only **Buy Me a Coffee** and **Maybe later** dismiss it,
and a share button opens the share dialog above it.

## ✨ What's new since your last version {: #whats-new }

After an update, each user sees once the changelog chapters released since the last version they saw. Both profiles
have it; on a managed instance, with no update check, it is how users hear of an update. The user's side:
[Changelog Modal](../../../user/settings/about/changelog.md#changelog-modal).

### 🗄️ The backend says whether, and from which release

`users.last_seen_version` holds a base release `X.Y.Z` ([`USER`](../../architecture/database/users_access.md#user)).
`whats_new_service.pending_for(user)` (`backend/app/services/accounts/whats_new_service.py`) compares it with
`current_release()`, the base release of `config.get_version()`.

`release_of()` reads `v1.3.0-7-gabc1234` and `1.3.0-rc1` as `1.3.0`, and `1.3` as `1.3.0`. It finds no release in
`unknown`, `dev`, a bare hash or a base of `0.0.0`, which is how `get_git_version()` reports a checkout with no tag
(`v0.0.0-g<hash>`).

So a pre-release counts as its release: an account that closed the window on `1.3.0-rc1` does not see the `1.3.0`
chapter again at the final release, even if it grew in between, an accepted cost for instances that run release
candidates.

**Where it travels.** Every answer carrying the user (`POST /auth/login`, `GET /auth/me`, `POST /auth/register`,
`PUT /auth/profile`, `POST /auth/setup`) puts it in `user.whats_new` (`WhatsNewRead`, `{since, release}`),
through `_auth_user()` in `backend/app/api/v1/auth.py`.

`user.whats_new` is null when:

- nothing is newer than what the user saw (a downgrade included);
- the running version names no release (an untagged checkout, where `create_user()` writes nothing either);
- `whats_new_disabled()` says so: `LIBREFOLIO_DISABLE_WHATS_NEW`, a hidden switch like the donation prompt's, which
  the test lanes turn on ([Automated Setup](../../test-walkthrough/front-overview.md#automated-setup)).

**A new account has nothing to catch up on.** `user_service.create_user()` writes the running release into
`last_seen_version`.

**Closing the window records it.** `POST /api/v1/auth/whats-new/seen` (`204`, a session required, idempotent) calls
`mark_seen()`: it writes the server's running release, never a client value, and logs *What's new seen* (`user_id`,
`release`) when the column changes; with the running release unknown it writes nothing.

It never goes backwards: it rereads the account under SQLite's write lock, and keeps a stored release as new as the
running one or newer (a downgrade, an older worker of a rolling update).

??? info "Data from an earlier version"

    An account created before `last_seen_version` existed has it `NULL`: `since` is null, and it sees the running
    `release` chapter alone, once.

### 🖥️ The app picks the chapters and shows them

**The chapters.** `whatsNewChapters(chapters, whatsNew)` (`lib/features/changelog/whatsNew.ts`) keeps the released
chapters of the bundled changelog with `since < version ≤ release`, or the `release` chapter alone when `since` is
null; never `[Unreleased]`; newest first. Versions compare as numbers (`compareVersions()` of the update check).

!!! example "Which chapters show"

    The user last saw `1.1.0`; the server runs `1.3.0`. `whats_new` is `{since: "1.1.0", release: "1.3.0"}`, and the
    window shows the `1.3.0` and `1.2.0` chapters, newest first.

**The store.** `whatsNew` (`lib/features/changelog/whatsNewStore.svelte.ts`) reads `user.whats_new` from the auth
store. `shouldShow` holds while a user is signed in, the window was not closed on this page load, and a chapter matches (a
`whats_new` naming no bundled chapter shows and records nothing).

`dismiss()` hides the window and posts; a failed `POST` is only logged, and the window comes back at the next page
load. The closed flag is reset when the client session ends
(`registerClientSessionReset`).

**The window**, `WhatsNewModal.svelte` (`whats-new-modal`):

| Part | Detail |
|---|---|
| Title | `changelog.whatsNew.title` |
| Intro | `changelog.whatsNew.intro`, or `changelog.whatsNew.introRelease` with the version when `since` is null |
| Chapters | One `whats-new-chapter` each, its version in `data-version`; in the interface language when the bundle translates it (`localizedChangelog`, loaded as `ChangelogModal` loads it), in English otherwise with the pill `changelog.notTranslated` (`whats-new-not-translated`) |
| Body | Markdown rendered by `marked`, passed through `sanitizeHtml()` at the `{@html}` sink itself, as the [`htmlSink` gate](../../architecture/security/logs-and-output.md#output-escaping) requires |
| Links | `whats-new-full-changelog` (`changelog.whatsNew.fullChangelog`): the changelog on GitHub in a new tab, `rel="noopener noreferrer"` |
| Close | `whats-new-close` (`changelog.whatsNew.close`, *Got it*) |

Every close — the button, <kbd>Esc</kbd>, the backdrop — calls `dismiss()`.

### 🧪 Tests {: #whats-new-tests }

| Command | File | Case ids |
|---|---|---|
| `./dev.py test services whats-new` | `test_services/test_whats_new_service.py`: the base release, the switch, `pending_for()`, `create_user()`, `mark_seen()` | WN-001 to WN-010, WN-MONO-01 to WN-MONO-06 |
| `./dev.py test api whats-new` | `test_api/test_whats_new_api.py`, in-process: `user.whats_new` in the answers, the `POST` | WN-API-01 to WN-API-07, WNAPI-MONO-01 to WNAPI-MONO-03 |
| `./dev.py test front-utility core-unit` | `whatsNew.test.ts`, `whatsNewStore.test.ts` | WN-01 to WN-11, WNS-00 to WNS-12 |
| `./dev.py test front-utility component-unit` | `WhatsNewModal.test.ts` | WNM-01 to WNM-10 |
| `./dev.py test front-utility onboarding-component-unit` | `DeferredAppPopups.test.ts`: first of the three, then the next once closed; held by a guide or a modal; under a requested update, interrupted and not dismissed | DAP-WN-01 to DAP-WN-05 |
| `./dev.py test front-utility whats-new` | `frontend/e2e/layout/whats-new.spec.ts`, both profiles | WNE-01 to WNE-06 |

The E2E spec serves `GET /auth/me` with `user.whats_new` replaced and answers `POST /auth/whats-new/seen` itself, so
it never writes a shared test user.
