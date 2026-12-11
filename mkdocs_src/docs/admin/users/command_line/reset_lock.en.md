# 🔑 Reset a Password or Lock an Account {: #reset-a-password-or-lock-an-account }

```bash
# Set a new password (same rules as user create)
pipenv run ./dev.py user reset <username> <new_password>

# Lock an account out, then let it back in
pipenv run ./dev.py user deactivate <username>
pipenv run ./dev.py user activate <username>
```

`reset` changes the password at once; `deactivate` refuses the account from its next request.

- ⏱️ `reset` ends the open sessions: every device is signed out at its next request. To lock someone out for good, `deactivate`: activating the account again does not bring its old sessions back.
- 🔗 `reset` also cancels any [reset link](reset_link.md#reset-link) still open for the account, whoever created it.
- 👑 `deactivate` refuses the last active administrator: `User '<username>' is the last active administrator: promote or activate another administrator first`, exit `1`.
- 📏 At the [user limit](../../configuration_accounts/user_limit.md#user-limit), `activate` of a deactivated account warns `… the command line reactivates the account anyway`, then reactivates it. No warning for an account that already holds its place: one waiting for its email with a live link, or the initial administrator waiting for its setup link.
- 📬 With email verification on, `activate` lets an account waiting for its email in at once and `deactivate` ends the wait: either way its verification links stop working (*Email Verification* in [Email](../../email/index.md)).
- 🏁 On the [initial administrator](../../configuration_accounts/initial_admin.md#initial-admin) still waiting for its setup link, `reset` and `activate` set it up without the link and end the wait for good. Its setup links are invalidated, the one of `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` included, and neither [`user setup-link`](setup_link.md#setup-link) nor a new `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` gives it another one.
    - `activate` alone leaves an active account whose password nobody knows, until `reset` or a [reset link](reset_link.md#reset-link) gives it one;
    - `reset` alone leaves it inactive, until you step in with `activate`.
- 🚫 On that same waiting administrator, `deactivate` sets nothing up: it cancels the setup link, as [**Cancel setup link**](../waiting.md#cancel-setup) does in the app. It prints `✅ User '<username>' deactivated`; every setup link of the account is invalidated, the one of `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` included.
    - The account keeps waiting: [`user setup-link`](setup_link.md#setup-link) gives it a new link, and so does a **new** `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` at the next start.
    - The same token, at a restart, does not: the instance has already seen it.
- 💬 The app's **Forgot Password?** screen shows this command for both installations, unless the instance can email a reset link: then it shows only the email form ([Forgotten Passwords](../../email_flows/forgot_password.md#forgot-password)).
    - Docker: `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …`, the line of [`docker exec`](../../docker_advanced/commands.md#docker-exec), run as the server's user, not root;
    - host: `./dev.py user reset …`, after `pipenv shell` or with `pipenv run` in front.
