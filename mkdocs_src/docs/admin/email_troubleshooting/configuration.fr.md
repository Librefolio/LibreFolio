# ⚙️ Problèmes de configuration {: #configuration-problems }

**Où : le fichier `.env` de LibreFolio.** L'onglet **Email** indique le nom de la variable ; le code se trouve dans le journal, juste après `Starting LibreFolio`.
Après chaque correction : redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

| Ce que vous voyez (onglet) | Code | Pourquoi | Que faire |
| --- | --- | --- | --- |
| `LIBREFOLIO_SMTP_HOST` n'est pas un nom de serveur valide… | `SMTP_HOST_INVALID` | Ce n'est pas uniquement un nom ou une adresse IP | `smtp.example.com`, pas `smtp://smtp.example.com`, `smtp.example.com:587` ni `user@smtp.example.com`. Le port se met dans `LIBREFOLIO_SMTP_PORT` ; une adresse IPv6 sans crochets. |
| `LIBREFOLIO_SMTP_TLS` doit valoir starttls, tls ou none. | `SMTP_TLS_INVALID` | Mot non autorisé | L'un des trois. Chiffrement dès le premier octet, port 465 : `tls`. |
| `LIBREFOLIO_SMTP_PORT` doit être un nombre entier de 1 à 65535. | `SMTP_PORT_INVALID` | Hors plage ou non numérique | Des chiffres uniquement, ou supprimez la ligne : le port du mode s'applique. |
| Le fichier de mot de passe nommé par `LIBREFOLIO_SMTP_PASSWORD_FILE` ne peut pas être lu. | `SMTP_PASSWORD_UNREADABLE` | Le fichier n'existe pas à ce chemin (avec Docker, le chemin à l'intérieur du conteneur), l'utilisateur qui exécute LibreFolio ne peut pas le lire, il est vide ou ne contient que des blancs, n'est pas en UTF-8, ou dépasse 64 Kio | Le journal indique lequel : système de fichiers ou chemin. |
| `LIBREFOLIO_SMTP_USER` est défini seul… (ou `LIBREFOLIO_SMTP_PASSWORD`) | `SMTP_CREDENTIALS_INCOMPLETE` | Utilisateur sans mot de passe ou l'inverse. Un mot de passe issu de `LIBREFOLIO_SMTP_PASSWORD_FILE` compte comme `LIBREFOLIO_SMTP_PASSWORD` | Les deux, ou aucun. |
| `LIBREFOLIO_SMTP_FROM` est manquant… | `SMTP_FROM_MISSING` | Obligatoire dès que vous définissez un serveur | Ajoutez l'expéditeur. |
| `LIBREFOLIO_SMTP_FROM` doit être une seule adresse… | `SMTP_FROM_INVALID` | Liste ou saut de ligne | Une adresse, avec ou sans nom : `LibreFolio <noreply@example.com>`. |
| `LIBREFOLIO_SMTP_REPLY_TO` doit être une seule adresse. | `SMTP_REPLY_TO_INVALID` | Même règle que l'expéditeur | Une adresse, ou supprimez la ligne. |
| `LIBREFOLIO_SMTP_MAX_PER_HOUR` doit être un nombre entier d'au moins 1. | `SMTP_MAX_PER_HOUR_INVALID` | Pas un nombre entier ≥ 1 | Des chiffres uniquement, au moins `1`. Pour arrêter l'envoi, supprimez plutôt `LIBREFOLIO_SMTP_HOST`. |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` doit être un nombre entier d'au moins 1. | `SIGNUP_EMAILS_PER_ADDRESS_INVALID` | Pas un nombre entier ≥ 1. Comme les autres, elle désactive l'e-mail jusqu'à correction ; le serveur démarre quand même | Des chiffres uniquement, au moins `1`, ou supprimez la ligne : valeur par défaut `20`. |
