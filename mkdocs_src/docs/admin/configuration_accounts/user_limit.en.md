# 📏 When the Instance Is Full {: #user-limit }

When the active accounts, the pending invitations, the accounts waiting for their email verification and an
[initial administrator](initial_admin.md#initial-admin) waiting for its setup reach `LIBREFOLIO_MAX_USERS`:

- nobody can sign up without an invitation, whatever the [Registration](../settings/registration.md) mode;
- an invitation link already sent still works: its place was counted when it was created;
- administrators cannot create invitations or reactivate accounts, except from the
  [command line](../users/command_line/index.md): `user create`, `user invite` and `user activate` print a warning,
  then go ahead.

    `user activate` prints none for an account that already holds its place: one waiting for its email verification
    while its link is live, or the initial administrator waiting for its setup.

A place frees up when an account is deactivated or deleted, when an invitation is revoked or
expires, or when the link of an account waiting for its email verification expires
([Email Verification](../email_flows/verification.md#verification)). The first account of a new instance can always
be created.

---

## 📉 When the Plan Gets Smaller {: #user-limit-over }

If the **active** accounts outnumber `LIBREFOLIO_MAX_USERS` — you lowered the limit and restarted, or you
restored a backup with more users than the limit allows — the instance is *over the limit*. LibreFolio
does not delete anybody: it asks an administrator to choose.

- **Who is concerned**: only `active > limit`. With exactly as many active accounts as the limit, nothing
  happens. Invitations and accounts waiting for their verification take places but never start this state.
- **What everybody else sees** until the choice is made: a message that an administrator has to choose who
  keeps the access. Nobody but an administrator enters, and the administrators see nothing but this
  choice.
- **With a [sign-in provider](sso.md#sso)**, its button works for who already has a linked account, under the same
  rule; nobody gets a new account or a new link until the choice is made ([On a Blocked or Full Instance](sso_people.md#closed)).
- **A limit LibreFolio cannot read** (`LIBREFOLIO_MAX_USERS=abc`, `0`) never starts this state: the server
  does not start until you fix the value, so a typo cannot lock everybody out.

**Where**: in the app, as an administrator.

1. Sign in. Before any other page, the list of the active accounts appears, with a counter of the accounts chosen
   against those the limit allows. You are checked and cannot be unchecked.

    Each row says how many brokers the account owns **alone**: those brokers stay, but nobody else can reach them
    until the account is reactivated.
2. First of all, make the full backup: the same page offers it, so the data can be taken away before anybody
   is deactivated.
3. Choose who keeps the access, then **Deactivate the others and continue**. The page says how many
   invitations it will cancel before you confirm.

   Result: the accounts not chosen are **deactivated**, not deleted: they are signed out, cannot sign in and
   keep all their data; you can reactivate one when a place frees up
   ([When the Instance Is Full](#user-limit)). Pending invitations are cancelled, newest first, only as far
   as the chosen accounts need their places.

No special step is needed after a restore: the restored accounts are counted the same way.
