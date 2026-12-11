# 🗝️ Give a Managed Instance Back to Its Owner {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

For a `managed` instance whose owner address was confirmed by mistake, or that was taken over: the account `<username>` becomes the owner, with the address of `LIBREFOLIO_ADMIN_EMAIL`. It is the same treatment a restore gives the owner's account.

- 👑 The account takes the address of `LIBREFOLIO_ADMIN_EMAIL`, becomes an active administrator and the only owner: any other account's owner mark is cleared.
- 🔑 Its password stops working and its sessions end; every link of the account is cancelled, [reset links](reset_link.md#reset-link) included.
- 📧 One password-reset link is emailed to that address: the owner opens it and chooses a password. The command never prints the link.

  If the email cannot go, the link is only in the warning *Password-reset link for the instance owner* that the command writes to its terminal; pass it to the owner, or print another with [`user reset-link`](reset_link.md#reset-link).
- ❌ Refused, with exit `1` and changing nothing:
    - an instance that is not `managed`: `This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`;
    - `LIBREFOLIO_ADMIN_EMAIL` not set: `LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`;
    - an unknown username: `User '<username>' not found`;
    - another account that already has that address, or has it as its username: `Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`. Free it with [`user set-email`](set_email.md#set-email) first.
