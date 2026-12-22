# 💻 Users from the Command Line {: #manage-users }

The `user` commands of `dev.py` manage accounts and invitations on the server: for a server without a browser, or to
go past the [user limit](../../configuration_accounts/user_limit.md#user-limit). In the app, the same work is in
**Settings › Administration › Users** ([Users & Invitations](../index.md)).

**Where:** on the host, or in Docker with the server running: the first or the second form of
[Where to run the commands](../../cli_tools/index.md). These commands write straight to the database, so they also work while
the server is running.

| Command | What it does |
|---|---|
| `user create`, `user list` | [Create an account, list the accounts](create.md#create-and-list-users) |
| `user invite` | [Print an invitation link](invite.md#invite) |
| `user reset`, `user deactivate`, `user activate` | [Set a password, lock an account out or let it back in](reset_lock.md#reset-a-password-or-lock-an-account) |
| `user reset-link` | [Print a password-reset link](reset_link.md#reset-link) |
| `user setup-link` | [A new setup link for the initial administrator](setup_link.md#setup-link) |
| `user owner-link` | [Send the owner of a managed instance their link again](owner_link.md#owner-link) |
| `user set-email` | [Change the email address of an account](set_email.md#set-email) |
| `user reassign-owner` | [Give a managed instance back to its owner](reassign_owner.md#reassign-owner) |
| `user promote`, `user demote` | [Grant or remove administrator rights](admin_rights.md#grant-or-remove-administrator-rights) |
| `user reset-onboarding` | [Restart the guides of a user](reset_onboarding.md#reset-onboarding) |

The command line deletes no account and revokes no invitation: both are in the app
([Delete an Account](../delete.md), [Account Links](../account_links.md#revoke-link)).
