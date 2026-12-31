# 🗝️ Give a Managed Instance Back to Its Owner {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

For a `managed` instance whose owner address was confirmed by mistake, or that was taken over: the account `<username>` becomes the owner, with the address of `LIBREFOLIO_ADMIN_EMAIL`. It is the same treatment a restore gives the owner's account when it closes the password.

- 👑 The account takes the address of `LIBREFOLIO_ADMIN_EMAIL`, becomes an active administrator and the only owner: any other account's owner mark is cleared.
- 🔑 Its password stops working and its sessions end; every link of the account is cancelled, [reset links](reset_link.md#reset-link) included.
- 🪪 Its links to the [sign-in provider](../../configuration_accounts/sso.md#sso) are deleted: whoever came in that way stays out. The owner can link their own user again from the Profile.
- 📧 One password-reset link is emailed to that address: the owner opens it and chooses a password. The command never prints the link.

  If the email cannot go, the warning on the terminal says why, without the link: repair the email, then send a new link with [`user owner-link`](owner_link.md#owner-link).
- 🔓 When a restore could not give the owner an account, the command settles that too: LibreFolio serves again once you restart it.
- ❌ Refused, with exit `1` and changing nothing:
    - an instance that is not `managed`: `This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`;
    - `LIBREFOLIO_ADMIN_EMAIL` not set: `LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`;
    - an unknown username: `User '<username>' not found`;
    - another account that already has that address, or has it as its username: `Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`. Free it with [`user set-email`](set_email.md#set-email) first.
    - the owner is being set at that moment, by a start or by another command (`restore_in_use`): run the command again.
    - another restore, confirmed over the one that waits for its owner, has not ended (`restore_already_pending`; `restore_in_use` when a start died half way): do what the command says, then run it again.
