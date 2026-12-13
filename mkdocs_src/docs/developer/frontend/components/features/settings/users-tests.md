# 🧪 Users Tab and Account Deletion Tests {: #users-tests }

The tests of the [Users tab](users.md#userstab), its [dialogs and link panel](account-links.md), and the
[account deletion dialog](account-deletion.md#accountdeletiondialog). Paths are under `lib/features/settings/` unless
written in full.

---

## 🔹 Unit tests (`core-unit`)

`./dev.py test front-utility core-unit` runs:

- `users/linkShare.test.ts`: `initialBase`, `composeLink`.
- `users/addressProbe.test.ts`: `normalizeBase`, `probeImageUrl`, and `checkAddress`: the request options key by key,
  every verdict, the deadline on fake timers, never the network.
- `users/accountErrors.test.ts`: every code of `ACCOUNT_ERROR_CODES`, `PENDING_SETUP` included, the answers read from
  the status, and each key a sentence in the four catalogues.
    - AERR-13 and AERR-14: the `409` `SETUP_COMPLETED` worded by its key, never the server's sentence.
    - AERR-15 to AERR-19: the `400` `LAST_ADMIN` of a deletion worded by `LAST_ADMIN_DELETION`, the `409`
      `LAST_ADMIN` of the other actions keeping `LAST_ADMIN`.
- the `users` row of `settingsTabs.test.ts`.

## 🔸 Component tests (`component-unit`)

`./dev.py test front-utility component-unit` runs:

- `tabs/UsersTab.test.ts`: the tab against a mocked server that changes as the backend would.
    - UTAB-55 to UTAB-60: the cancellation of a setup link confirmed as danger, its one `PATCH`, event and toast; a
      dismissed confirmation that sends nothing; a stale demotion's `PENDING_SETUP`; the keys in the four catalogues.
    - UTAB-61 and UTAB-62: the cancellation's body exactly `{is_active: false, cancel_setup: true}`, and a `409`
      `SETUP_COMPLETED` worded by its key, with no success, the row reloaded active.
- `users/LinkShare.component.test.ts`: not `LinkShare.test.ts`, because `linkShare.test.ts` is in the same folder and
  macOS volumes ignore case.
- `users/InviteDialog.test.ts`, `users/ResetLinkDialog.test.ts`.
- `users/UserRow.pendingSetup.test.ts`: the row of an account waiting for its setup — the badge, `data-pending-setup`,
  no **Reactivate** and no `limit` reason, the hint.
    - UPS-12 to UPS-23: `users-action-cancel-setup` in its place, turned off with `protected` on a protected account
      (UPS-23), `users-action-demote` off with `pending-setup`, `users-action-delete` enabled; every other row
      unchanged.
- `users/UserRow.verification.test.ts`:
    - UVR-01 to UVR-03: **Reactivate** on a full instance usable with `holds_place`, off with `limit` without it.
    - UVR-04 to UVR-11: the badge `users-badge-pending-verification` with its information icon in place of
      `users-badge-inactive`, for a live link, an expired one and `holds_place` absent alike.
    - They also check `data-pending-verification` as the derived state, and an inactive account without the flag
      keeping **Deactivated**.
    - Then the tooltip with the hint (click, touch; the panel does not repeat it), **Reactivate** still offered and
      usable on a full instance only with a live link, `pending_setup` winning over the flag, and an active account
      with the flag drawn with no badge.
- `users/UserRow.avatar.test.ts`: URA-01 to URA-04 — the avatar in the toggle, between the chevron and the username, an
  uploaded image asked for as its 48×48 preview, an address as it is, the initial without one, and the toggle still
  opening its panel.
- `AccountDeletionDialog.test.ts`: both modes.
    - ADEL-28 and ADEL-29: a refused own deletion worded in the interface language, the `400` `LAST_ADMIN` as
      `LAST_ADMIN_DELETION` with the dialog left open, the `500` as `DELETION_FAILED`.
- `tabs/ProfileTab.test.ts`.

## 🌐 End-to-end tests

`./dev.py test front-utility admin-users` (`frontend/e2e/settings/admin-users.spec.ts`) runs the tab on the test
server's real backend, `e2e_test_admin` acting on disposable accounts only:

- only an administrator has the tab, and the own row has no action;
- deactivate and reactivate, promote and demote;
- a reset link and an invitation, each token inspected live, the invitation then revoked;
- the address check: `match` on the test server's other loopback origin, through the real CORS path, `unverifiable`
  on a closed port, `invalid` for `ftp://`, `mismatch` from a stubbed stranger, back to `idle`;
- a deletion with its preview; sign out everywhere; the guides restarted.

The deletion of one's own account through the Profile tab is `./dev.py test front-user account-deletion`
(`frontend/e2e/brokers/account-deletion.spec.ts`).
