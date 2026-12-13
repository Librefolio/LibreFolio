# 💡 Examples by Server {: #examples }

**In LibreFolio's `.env`**, in the section that starts with `# Email`: this version's `.env.example`
has it. If your `.env` has no such section, add the block of the example at its end.
Replace `smtp.example.com`, the addresses and the password with your own, then restart LibreFolio.

=== "Docker Compose + secret file"

    The password stays out of `.env` and out of the container's environment, in a Docker secret.

    1. **In a file next to `docker-compose.yml`**, such as `smtp_password.txt`: save the password. A line
       break at its end does not count; spaces do.
    2. **From a terminal**, in the same folder: the container sees the file with the owner and permissions it has
       on the host, so make it readable by the user that runs LibreFolio. With the official image it is `1000:1000`:

        ```bash
        sudo chown 1000:1000 smtp_password.txt
        sudo chmod 600 smtp_password.txt
        ```

        An image you built yourself may use other ids: put them in the `chown` command
        ([Advanced Docker](../docker_advanced/index.md)).

    3. **In `docker-compose.yml`**: add the marked lines and leave the rest of the service as it is. If the
       file already has `secrets:` lists, such as the `JWT_SECRET_FILE` example of [Secrets](../configuration_secrets/secrets.md#secrets),
       add the new lines to those lists:

        ```yaml
        services:
          librefolio:
            secrets:                         # added
              - smtp_password                # added
        secrets:                             # added
          smtp_password:                     # added
            file: ./smtp_password.txt        # added
        ```

    4. **In `.env`**: add the variables. If there is a `LIBREFOLIO_SMTP_PASSWORD` line with a value, remove it:
       it would win over the file.

        ```env
        LIBREFOLIO_SMTP_HOST=smtp.example.com
        LIBREFOLIO_SMTP_USER=noreply@example.com
        LIBREFOLIO_SMTP_PASSWORD_FILE=/run/secrets/smtp_password
        LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
        ```

        No `LIBREFOLIO_SMTP_TLS` and no port: `starttls` on port 587 is the default.

    5. **From a terminal**: run `docker compose up -d`. The state in
       [Settings › Administration › Email](email_tab.md#email-tab) reads **Ready**.

=== "Mail provider"

    Your account on the SMTP server of a mail provider.

    1. **In `.env`**, section `# Email`:

        ```env
        LIBREFOLIO_SMTP_HOST=smtp.example.com
        LIBREFOLIO_SMTP_USER=you@example.com
        LIBREFOLIO_SMTP_PASSWORD=your-app-password
        LIBREFOLIO_SMTP_FROM=LibreFolio <you@example.com>
        ```

        - That is `starttls` on port 587, the defaults. If the provider gives port 465, add
          `LIBREFOLIO_SMTP_TLS=tls`: the port follows.
        - Use an **app password**, not the password you sign in with: the provider creates it for a single
          application and you can revoke it without touching your account.
        - The provider's help pages give the server name, the port and the encryption, and which sender
          addresses your account may use.
        - Better still, keep the password in a file, as in the Docker Compose tab.

    2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`. The state in
       [Settings › Administration › Email](email_tab.md#email-tab) reads **Ready**.

=== "Gmail"

    Your Gmail account, or a Google Workspace one, through Gmail's SMTP server. LibreFolio signs in only with
    a user and a password, not with «Sign in with Google»: you need an **app password**, not the password of your
    Google Account.

    1. **In your Google Account**: turn on **2-Step Verification**, if it is not on yet. App passwords
       exist only with it.
    2. **On [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)**: create an app
       password, with a name such as `LibreFolio`. Google shows it as a code of 16 characters, in four groups
       of four: copy it.

       If the page offers no way to create one,
       [Google's help page](https://support.google.com/accounts/answer/185833) says why. A work or school
       account may need its administrator.
    3. **In `.env`**, section **Email**, or at its end if your `.env` has none:

        ```env
        # =============================================================================
        # Email config gmail
        # =============================================================================
        LIBREFOLIO_SMTP_HOST=smtp.gmail.com
        LIBREFOLIO_SMTP_USER=you@gmail.com
        LIBREFOLIO_SMTP_PASSWORD=abcdefghijklmnop
        LIBREFOLIO_SMTP_FROM=LibreFolio <you@gmail.com>
        ```

        - `you@gmail.com` stands for your full Gmail address, or your work one with Google Workspace.
        - `abcdefghijklmnop` stands for the app password: its 16 characters **without the spaces**, because LibreFolio
          uses the password exactly as written, spaces included. Better still, keep it in a password
          file as in the Docker Compose tab, without the spaces there too.
        - **Spaces are fine in the sender, not in the password.**
        - The sender is the same address, with or without a name in front. Gmail sends only from your address, or
          from one you added and confirmed under **Send mail as** in Gmail's settings.
        - No `LIBREFOLIO_SMTP_TLS` and no port: `starttls` on port 587 is the default and one of Gmail's two
          modes. For the other, port 465, add `LIBREFOLIO_SMTP_TLS=tls`: the port follows.

    4. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.
    5. **In LibreFolio**, **Settings › Administration › Email**: the state reads **Ready**. Click
       **Send a test email**: it goes to the address of your account ([The Test Email](email_tab.md#test-email)).

    To keep it working:

    - A personal Gmail account sends about 500 emails a day: past that, Gmail refuses for a period of 1 to 24
      hours. A Google Workspace account has 2,000 a day through `smtp.gmail.com`. These are
      [Google's limits](https://support.google.com/mail/answer/22839), and Google can change them.

      When Gmail refuses, the test email and the log report the refusal ([Sending Errors](../email_troubleshooting/sending.md#sending-errors)).
    - LibreFolio's limit is 50 emails an hour by default: up to 1,200 in a day. To
      stay under the personal limit, **in `.env`** add `LIBREFOLIO_SMTP_MAX_PER_HOUR=20`, that is 480 a
      day, and restart. The count is per server process: [`LIBREFOLIO_SMTP_MAX_PER_HOUR`](../configuration/email.md#librefolio-smtp-max-per-hour).
    - Google revokes app passwords when you change the password of your Google Account: create a new one,
      write it in place of the old one in `.env` and restart. Removing the app password, on the page where
      you created it, also stops LibreFolio from sending.

=== "Local relay"

    A relay such as Postfix, on the same machine or on your network, takes mail without a login and delivers it for
    LibreFolio. Three cases; in each one the variables go **in `.env`**, section `# Email`, then restart.

    **LibreFolio on the host, relay on the same machine:**

    ```env
    LIBREFOLIO_SMTP_HOST=localhost
    LIBREFOLIO_SMTP_TLS=none
    LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
    ```

    **LibreFolio in Docker, relay in another container on the same Docker network**, here a Compose service
    called `smtp-relay`:

    ```env
    LIBREFOLIO_SMTP_HOST=smtp-relay
    LIBREFOLIO_SMTP_TLS=none
    LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
    ```

    **LibreFolio in Docker, relay on the host:** inside a container, `localhost` is the container, not the host.

    1. **In `docker-compose.yml`**: add the marked lines.

        ```yaml
        services:
          librefolio:
            extra_hosts:                                # added
              - "host.docker.internal:host-gateway"     # added
        ```

    2. **In `.env`**: `LIBREFOLIO_SMTP_HOST=host.docker.internal`, with `LIBREFOLIO_SMTP_TLS=none` and the sender
       as above.
    3. **In the relay**: let it accept mail from the Docker network (in Postfix: `inet_interfaces` and `mynetworks`).

    In every case:

    - Port 25 is the default with `none`: set `LIBREFOLIO_SMTP_PORT` only if the relay listens on another one.
    - No user and no password: a relay without login does not ask for them.
    - The relay delivers the mail: it must be allowed to send for the domain of `LIBREFOLIO_SMTP_FROM`.
    - `none` sends in clear: use it only towards your own machine or your own network. Towards any other server,
      Settings › Administration › Email and the startup log show a [warning](../email_troubleshooting/security.md#security).
