# 📧 E-mail

LibreFolio envoie des e-mails via un serveur SMTP que vous indiquez dans quelques variables d'environnement.
L'e-mail est **facultatif** : sans lui, rien ne change, rien n'est envoyé, et les liens d'invitation et de
réinitialisation de mot de passe sont copiés à la main.

Ce que LibreFolio envoie :

- **Un e-mail de test**, qu'un administrateur envoie à sa propre adresse depuis
  **Paramètres › Administration › E-mail**.
- **Les liens d'invitation et de réinitialisation de mot de passe créés par un administrateur**, avec **Envoyer par e-mail** dans
  leurs boîtes de dialogue : [Liens envoyés par un administrateur](../email_flows/admin_links.md#admin-links).
- **Un lien de réinitialisation pour un mot de passe oublié**, à toute personne qui en demande un depuis la page de
  connexion : [Mots de passe oubliés](../email_flows/forgot_password.md#forgot-password).
- **Le lien de configuration de l'administrateur initial**, une seule fois, lorsque LibreFolio crée cet administrateur
  à partir de `LIBREFOLIO_ADMIN_EMAIL` et génère le lien lui-même : [L'administrateur initial](../configuration_accounts/initial_admin.md#initial-admin).
- **Un lien pour confirmer l'adresse e-mail d'un nouveau compte**, lorsque **Vérification Email Requise** est
  activée : [Vérification de l'adresse e-mail](../email_flows/verification.md#verification).
- **Un message à l'ancienne adresse et une confirmation à la nouvelle** lorsqu'une personne modifie l'adresse e-mail de son compte :
  [Changements d'adresse e-mail](../email_flows/email_change.md#email-change-notice).

Les e-mails contenant un lien ont aussi besoin de `LIBREFOLIO_PUBLIC_URL` : [E-mails avec un lien](../email_flows/public_url.md#public-url).

Pour configurer l'e-mail :

1. **Dans le `.env` de LibreFolio**, section `# Email` : écrivez les variables `LIBREFOLIO_SMTP_*`, au moins le serveur et
   l'expéditeur, ainsi que l'identifiant de connexion lorsque le serveur en demande un. Copiez l'[exemple](examples.md#examples) de votre cas.
2. **Dans le même `.env`**, pour les e-mails contenant un lien : `LIBREFOLIO_PUBLIC_URL` ([E-mails avec un lien](../email_flows/public_url.md#public-url)).
3. **Depuis un terminal** : redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
4. **Dans LibreFolio**, **Paramètres › Administration › E-mail** : l'état indique **Prêt**. Envoyez-vous
   un [e-mail de test](email_tab.md#test-email).

!!! info "📚 Ce guide est réparti sur plusieurs pages"

    Cette page explique la configuration de l'e-mail : où elle se trouve. Le reste du guide :

    - [Exemples par serveur](examples.md) : un secret Docker, un fournisseur de messagerie, Gmail, un relais local.
    - [L’onglet E-mail](email_tab.md) : l'état, l'adresse des liens envoyés par e-mail et l'e-mail de test.
    - [E-mail : liens et messages](../email_flows/index.md) : les e-mails contenant un lien, les mots de passe oubliés, leurs limites, la vérification de l'adresse e-mail et le message de changement d'adresse.
    - [E-mail : quand cela ne fonctionne pas](../email_troubleshooting/index.md) : les erreurs, ce que dit le journal et les notes de sécurité de la configuration SMTP.

---

## 🔐 Où se trouve la configuration {: #where-it-lives }

**Uniquement dans des variables d'environnement**, écrites dans `.env` comme les autres [options](../configuration/index.md) : `./dev.py` et
Docker Compose (`env_file: .env`) les transmettent au serveur. Le mot de passe aussi dans un fichier secret.

- **Jamais stockée.** Elle n'est pas dans la base de données, et une sauvegarde de LibreFolio ne la contient pas : conservez votre propre copie de
  `.env` et du fichier de mot de passe.
- **Jamais affichée.** Aucune page de l'interface n'affiche le serveur, le port, l'utilisateur, l'expéditeur ou le mot de passe.
  [Paramètres › Administration › E-mail](email_tab.md#email-tab) indique si l'e-mail fonctionne et, sinon, quelle variable
  corriger ; parmi les valeurs `LIBREFOLIO_SMTP_*`, il n'affiche que la limite horaire.
- **Public : uniquement si l'e-mail est prêt.** `/api/v1/system/instance`, que toute personne pouvant joindre le serveur peut lire,
  indique `"available": true` lorsque l'état est **Prêt** et `"links": true` lorsque, en plus, les e-mails peuvent
  contenir un lien ([E-mails avec un lien](../email_flows/public_url.md#public-url)). Rien d'autre.
- **Redémarrez après une modification.** Avec Docker Compose, exécutez `docker compose up -d`.

Pour désactiver l'e-mail : **dans `.env`**, supprimez `LIBREFOLIO_SMTP_HOST` ou laissez-la vide, puis redémarrez. Les autres
variables peuvent rester : sans serveur, LibreFolio les ignore.

Chaque variable, sa valeur par défaut et les valeurs qu'elle accepte : [Configuration › E-mail](../configuration/email.md#email-variables).

---

## 🔗 Voir aussi {: #related }

- 📄 **[E-mail : liens et messages](../email_flows/index.md)** — E-mails contenant un lien, liens envoyés par un administrateur, mots de passe oubliés, …
- 📄 **[E-mail : quand cela ne fonctionne pas](../email_troubleshooting/index.md)** — Quand cela ne fonctionne pas, notes de sécurité
- 📝 **[Configuration](../configuration/index.md)** — Le fichier `.env` et ses principales options, ainsi que
  `LIBREFOLIO_PUBLIC_URL`
- 🔐 **[Configuration : secrets et paramètres des plugins](../configuration_secrets/index.md)** — Secrets dans des fichiers,
  comme le mot de passe SMTP
- 🩺 **[Configuration : contrôles et protections](../configuration_security/index.md)** — Les contrôles au démarrage
- ⚙️ **[Paramètres globaux](../settings/index.md)** — L'interrupteur **Vérification Email Requise**
- 👥 **[Utilisateurs et invitations](../users/index.md)** — Comptes en attente et comment en laisser entrer un
- 🛠️ **[Outils en ligne de commande](../cli_tools/index.md)** — Liens d'invitation et de réinitialisation de mot de passe depuis la ligne
  de commande
- 🐳 **[Docker avancé](../docker_advanced/index.md)** — Le fichier Compose et l'utilisateur qui exécute LibreFolio
  dans le conteneur
- 📂 **[Structure du système de fichiers](../filesystem.md)** — Où est conservé le journal
- 👤 **[Profil](../../user/settings/profile/index.md)** — L'adresse e-mail de votre compte
- 🧑‍💻 Pour les développeurs : **[Service d'e-mail (SMTP)](../../developer/backend/email/index.md)** — Comment le service
  fonctionne à l'intérieur
