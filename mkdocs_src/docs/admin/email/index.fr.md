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

    Cette page explique la configuration de l'e-mail : où elle se trouve et ses variables. Le reste du guide :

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

---

## 📋 Les variables {: #variables }

**Dans `.env`**, section `# Email`. `.env.example` les liste, commentées : copiez les lignes dont vous avez besoin.

| Variable | Valeur par défaut | Valeurs acceptées |
| --- | --- | --- |
| `LIBREFOLIO_SMTP_HOST` | _non défini_ : e-mail désactivé | Le serveur SMTP : un nom d'hôte, tel que `smtp.example.com`, ou une adresse IP, et rien d'autre : pas de `smtp://`, pas de `user@`, pas de `:587`, pas de chemin. Une adresse IPv6 sans crochets, par exemple `fd00::25`. |
| `LIBREFOLIO_SMTP_TLS` | `starttls` | `starttls`, `tls` ou `none`, en majuscules ou non : [Modes de chiffrement](#encryption-modes). |
| `LIBREFOLIO_SMTP_PORT` | `587` avec `starttls`, `465` avec `tls`, `25` avec `none` | Un nombre entier de 1 à 65535. Ne le définissez que si le serveur utilise un autre port que celui de son mode. |
| `LIBREFOLIO_SMTP_USER` | _non défini_ : pas d'identifiant de connexion | L'identifiant de connexion de votre compte sur le serveur SMTP. |
| `LIBREFOLIO_SMTP_PASSWORD` | _non défini_ | Le mot de passe de cet identifiant, utilisé exactement tel qu'il est écrit, espaces compris. Ou `LIBREFOLIO_SMTP_PASSWORD_FILE` : le chemin d'un fichier qui le contient. |
| `LIBREFOLIO_SMTP_FROM` | _requis_ avec un serveur | L'expéditeur : une adresse, avec ou sans nom, par exemple `LibreFolio <noreply@example.com>` ou `noreply@example.com`. |
| `LIBREFOLIO_SMTP_REPLY_TO` | _non défini_ : les réponses vont à l'expéditeur | L'adresse vers laquelle vont les réponses. |
| `LIBREFOLIO_SMTP_MAX_PER_HOUR` | `50` | Combien d'e-mails LibreFolio peut envoyer en une heure, par processus serveur : un nombre entier, au moins 1. |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | `20` | Combien d'e-mails d'inscription une adresse cliente peut déclencher en une heure, par processus serveur : un nombre entier, au moins 1. Au-delà de la limite, les nouveaux comptes sont créés et attendent, mais leurs e-mails sont retenus : [Limites des e-mails de vérification](../email_flows/verification_limits.md#verification-limits). Ce n'est pas une variable SMTP (son nom ne commence pas par `LIBREFOLIO_SMTP_`), mais elle est contrôlée avec elles et lue uniquement lorsqu'un serveur est défini. |

- **Vide équivaut à non défini** : une valeur vide, ou composée uniquement d'espaces, compte comme non définie.
- **L'identifiant de connexion va de pair avec le mot de passe** : `LIBREFOLIO_SMTP_USER` avec un mot de passe, ou ni l'un ni
  l'autre pour un serveur qui accepte le courrier sans identifiant.
- **Le mot de passe dans un fichier** : `LIBREFOLIO_SMTP_PASSWORD_FILE` suit les règles de [Secrets dans des fichiers](../configuration_secrets/secrets.md#secret-files).
  Le mot de passe est le texte du fichier tel quel, quels que soient les caractères qu'il contient, sans les sauts de ligne
  à sa fin. Définissez l'un des deux seulement : lorsque les deux sont définis, `LIBREFOLIO_SMTP_PASSWORD` l'emporte, le fichier est
  ignoré et le journal de démarrage contient un avertissement. Contrairement à `JWT_SECRET_FILE`, un fichier de mot de passe
  illisible n'arrête pas le serveur : l'e-mail reste désactivé jusqu'à ce qu'il soit corrigé.
- **Les limites horaires sont comptées par processus serveur**, sur les 60 dernières minutes, en mémoire :
  `LIBREFOLIO_SMTP_MAX_PER_HOUR` et `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` de la même manière. Un redémarrage
  repart de zéro. `./dev.py server --workers 4` exécute quatre processus, chacun avec son propre compteur :
  l'instance peut envoyer jusqu'à quatre fois la limite ([Démarrer le serveur](../cli_tools/server.md#start-the-server)).
  L'image Docker exécute un seul processus.

### 🔑 Modes de chiffrement {: #encryption-modes }

| `LIBREFOLIO_SMTP_TLS` | Ce qu'il fait | Port habituel |
| --- | --- | --- |
| `starttls` (par défaut) | Se connecte, puis passe au chiffrement avant d'envoyer quoi que ce soit. Un serveur qui ne le propose pas est refusé : rien ne sort en clair. | 587 |
| `tls` | Chiffré dès le premier octet, aussi appelé SSL/TLS ou SMTPS. | 465 |
| `none` | Aucun chiffrement : les messages, les liens et le mot de passe circulent en clair. Uniquement pour un relais sur la même machine ou sur votre réseau local. | 25 |

- Avec `starttls` et `tls`, LibreFolio vérifie le certificat du serveur : il doit être valide et émis pour le
  nom indiqué dans `LIBREFOLIO_SMTP_HOST`. Écrivez le nom pour lequel le certificat est émis, généralement pas l'adresse IP.
- Le port suit le mode, et non l'inverse : `LIBREFOLIO_SMTP_PORT=465` seul conserve `starttls`, ce qu'un
  serveur sur le port 465 n'attend pas. Pour le port 465, définissez `LIBREFOLIO_SMTP_TLS=tls`.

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
