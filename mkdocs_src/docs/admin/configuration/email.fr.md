# 📧 E-mail {: #email-variables }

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
