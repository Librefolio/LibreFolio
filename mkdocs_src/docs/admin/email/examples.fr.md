# 💡 Exemples par serveur {: #examples }

**Dans le `.env` de LibreFolio**, dans la section qui commence par `# Email` : le `.env.example` de cette version
la contient. Si votre `.env` n'a pas cette section, ajoutez à sa fin le bloc de l'exemple.
Remplacez `smtp.example.com`, les adresses et le mot de passe par les vôtres, puis redémarrez LibreFolio.

=== "Docker Compose + fichier secret"

    Le mot de passe reste hors de `.env` et hors de l'environnement du conteneur, dans un secret Docker.

    1. **Dans un fichier à côté de `docker-compose.yml`**, par exemple `smtp_password.txt` : enregistrez le mot de passe. Un saut
       de ligne à sa fin ne compte pas ; les espaces, oui.
    2. **Depuis un terminal**, dans le même dossier : le conteneur voit le fichier avec le propriétaire et les permissions qu'il a
       sur l'hôte ; autorisez donc l'utilisateur qui exécute LibreFolio à le lire. Avec l'image officielle, c'est `1000:1000` :

        ```bash
        sudo chown 1000:1000 smtp_password.txt
        sudo chmod 600 smtp_password.txt
        ```

        Une image que vous avez construite vous-même peut utiliser d'autres identifiants : indiquez-les dans la commande `chown`
        ([Docker avancé](../docker_advanced/index.md)).

    3. **Dans `docker-compose.yml`** : ajoutez les lignes marquées et conservez le reste du service tel quel. Si le
       fichier contient déjà des listes `secrets:`, comme l'exemple `JWT_SECRET_FILE` de [Secrets](../configuration_secrets/secrets.md#secrets),
       ajoutez-y les nouvelles lignes :

        ```yaml
        services:
          librefolio:
            secrets:                         # added
              - smtp_password                # added
        secrets:                             # added
          smtp_password:                     # added
            file: ./smtp_password.txt        # added
        ```

    4. **Dans `.env`** : ajoutez les variables. Si une ligne `LIBREFOLIO_SMTP_PASSWORD` a une valeur, supprimez-la :
       elle l'emporterait sur le fichier.

        ```env
        LIBREFOLIO_SMTP_HOST=smtp.example.com
        LIBREFOLIO_SMTP_USER=noreply@example.com
        LIBREFOLIO_SMTP_PASSWORD_FILE=/run/secrets/smtp_password
        LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
        ```

        Ni `LIBREFOLIO_SMTP_TLS` ni port : `starttls` sur le port 587 est la valeur par défaut.

    5. **Depuis un terminal** : exécutez `docker compose up -d`. L'état dans
       [Paramètres › Administration › E-mail](email_tab.md#email-tab) indique **Prêt**.

=== "Fournisseur de messagerie"

    Votre compte sur le serveur SMTP d'un fournisseur de messagerie.

    1. **Dans `.env`**, section `# Email` :

        ```env
        LIBREFOLIO_SMTP_HOST=smtp.example.com
        LIBREFOLIO_SMTP_USER=you@example.com
        LIBREFOLIO_SMTP_PASSWORD=your-app-password
        LIBREFOLIO_SMTP_FROM=LibreFolio <you@example.com>
        ```

        - C'est `starttls` sur le port 587, les valeurs par défaut. Si le fournisseur indique le port 465, ajoutez
          `LIBREFOLIO_SMTP_TLS=tls` : le port suit.
        - Utilisez un **mot de passe d'application**, et non le mot de passe avec lequel vous vous connectez : le fournisseur le crée pour une seule
          application et vous pouvez le révoquer sans toucher à votre compte.
        - Les pages d'aide du fournisseur donnent le nom du serveur, le port et le chiffrement, et indiquent quelles adresses
          d'expéditeur votre compte peut utiliser.
        - Mieux encore, conservez le mot de passe dans un fichier, comme dans l'onglet Docker Compose.

    2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`. L'état dans
       [Paramètres › Administration › E-mail](email_tab.md#email-tab) indique **Prêt**.

=== "Gmail"

    Votre compte Gmail, ou un compte Google Workspace, via le serveur SMTP de Gmail. LibreFolio se connecte uniquement avec
    un utilisateur et un mot de passe, pas avec « Se connecter avec Google » : il vous faut un **mot de passe d'application**, et non le mot de passe de votre
    compte Google.

    1. **Dans votre compte Google** : activez la **validation en deux étapes**, si elle ne l'est pas déjà. Les mots de passe d'application
       n'existent qu'avec elle.
    2. **Sur [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)** : créez un mot de passe
       d'application, avec un nom tel que `LibreFolio`. Google l'affiche sous la forme d'un code de 16 caractères, en quatre groupes
       de quatre : copiez-le.

       Si la page n'offre aucun moyen d'en créer un,
       la [page d'aide de Google](https://support.google.com/accounts/answer/185833) en explique la raison. Un compte professionnel ou
       scolaire peut nécessiter l'intervention de son administrateur.
    3. **Dans `.env`**, section **Email**, ou à sa fin si votre `.env` n'en a pas :

        ```env
        # =============================================================================
        # Email config gmail
        # =============================================================================
        LIBREFOLIO_SMTP_HOST=smtp.gmail.com
        LIBREFOLIO_SMTP_USER=you@gmail.com
        LIBREFOLIO_SMTP_PASSWORD=abcdefghijklmnop
        LIBREFOLIO_SMTP_FROM=LibreFolio <you@gmail.com>
        ```

        - `you@gmail.com` représente votre adresse Gmail complète, ou votre adresse professionnelle avec Google Workspace.
        - `abcdefghijklmnop` représente le mot de passe d'application : ses 16 caractères **sans les espaces**, car LibreFolio
          utilise le mot de passe exactement tel qu'il est écrit, espaces compris. Mieux encore, conservez-le dans un fichier de mot
          de passe, comme dans l'onglet Docker Compose, là aussi sans les espaces.
        - **Les espaces sont acceptés dans l'expéditeur, pas dans le mot de passe.**
        - L'expéditeur est la même adresse, avec ou sans nom devant. Gmail n'envoie qu'à partir de votre adresse, ou
          d'une adresse que vous avez ajoutée et confirmée sous **Envoyer des e-mails en tant que** dans les paramètres de Gmail.
        - Ni `LIBREFOLIO_SMTP_TLS` ni port : `starttls` sur le port 587 est la valeur par défaut, et l'un des deux modes de Gmail.
          Pour l'autre, le port 465, ajoutez `LIBREFOLIO_SMTP_TLS=tls` : le port suit.

    4. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
    5. **Dans LibreFolio**, **Paramètres › Administration › E-mail** : l'état indique **Prêt**. Cliquez sur
       **Envoyer un e-mail de test** : il part vers l'adresse de votre compte ([L'e-mail de test](email_tab.md#test-email)).

    Pour que cela continue de fonctionner :

    - Un compte Gmail personnel envoie environ 500 e-mails par jour : au-delà, Gmail refuse pendant une période de 1 à 24
      heures. Un compte Google Workspace dispose de 2 000 e-mails par jour via `smtp.gmail.com`. Ce sont les
      [limites de Google](https://support.google.com/mail/answer/22839), et Google peut les modifier.

      Lorsque Gmail
      refuse, l'e-mail de test et le journal signalent le refus ([Erreurs d'envoi](../email_troubleshooting/sending.md#sending-errors)).
    - La limite de LibreFolio est de 50 e-mails par heure par défaut : jusqu'à 1 200 par jour. Pour
      rester sous la limite personnelle, **dans `.env`**, ajoutez `LIBREFOLIO_SMTP_MAX_PER_HOUR=20`, soit 480 par
      jour, et redémarrez. Le comptage est effectué par processus serveur : [`LIBREFOLIO_SMTP_MAX_PER_HOUR`](../configuration/email.md#librefolio-smtp-max-per-hour).
    - Google révoque les mots de passe d'application lorsque vous changez le mot de passe de votre compte Google : créez-en un nouveau,
      écrivez-le à la place de l'ancien dans `.env` et redémarrez. Supprimer le mot de passe d'application, sur la page où
      vous l'avez créé, empêche également LibreFolio d'envoyer des e-mails.

=== "Relais local"

    Un relais tel que Postfix, sur la même machine ou sur votre réseau, accepte le courrier sans identifiant et le distribue pour
    LibreFolio. Trois cas ; dans chacun, les variables vont **dans `.env`**, section `# Email`, puis redémarrez.

    **LibreFolio sur l'hôte, le relais sur la même machine :**

    ```env
    LIBREFOLIO_SMTP_HOST=localhost
    LIBREFOLIO_SMTP_TLS=none
    LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
    ```

    **LibreFolio dans Docker, le relais dans un autre conteneur sur le même réseau Docker**, ici un service Compose
    nommé `smtp-relay` :

    ```env
    LIBREFOLIO_SMTP_HOST=smtp-relay
    LIBREFOLIO_SMTP_TLS=none
    LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
    ```

    **LibreFolio dans Docker, le relais sur l'hôte :** à l'intérieur d'un conteneur, `localhost` désigne le conteneur, pas l'hôte.

    1. **Dans `docker-compose.yml`** : ajoutez les lignes marquées.

        ```yaml
        services:
          librefolio:
            extra_hosts:                                # added
              - "host.docker.internal:host-gateway"     # added
        ```

    2. **Dans `.env`** : `LIBREFOLIO_SMTP_HOST=host.docker.internal`, avec `LIBREFOLIO_SMTP_TLS=none` et l'expéditeur
       comme ci-dessus.
    3. **Dans le relais** : autorisez-le à accepter le courrier provenant du réseau Docker (dans Postfix : `inet_interfaces` et `mynetworks`).

    Dans tous les cas :

    - Le port 25 est la valeur par défaut avec `none` : ne définissez `LIBREFOLIO_SMTP_PORT` que si le relais écoute sur un autre port.
    - Ni utilisateur ni mot de passe : un relais sans identifiant n'en demande pas.
    - Le relais distribue le courrier : il doit être autorisé à envoyer pour le domaine de `LIBREFOLIO_SMTP_FROM`.
    - `none` envoie en clair : ne l'utilisez que vers votre propre machine ou votre propre réseau. Vers tout autre serveur,
      Paramètres › Administration › E-mail et le journal de démarrage affichent un [avertissement](../email_troubleshooting/security.md#security).
