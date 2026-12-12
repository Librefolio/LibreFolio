# 📧 E-mail {: #email-variables }

Les variables de l'e-mail : le serveur SMTP par lequel LibreFolio envoie, son identifiant de connexion, l'expéditeur, les limites horaires. Par où commencer, pas à pas : [E-mail](../email/index.md).

**Dans `.env`**, section `# Email`. `.env.example` les liste, commentées : copiez les lignes dont vous avez besoin.
{: #variables }

**Vide équivaut à non défini** : une valeur vide, ou composée uniquement d'espaces, compte comme non définie.

## `LIBREFOLIO_SMTP_HOST` {: #librefolio-smtp-host }

Le serveur SMTP. Sans lui, l'e-mail est désactivé.

**Valeur par défaut**: non défini : e-mail désactivé.

Un nom d'hôte, tel que `smtp.example.com`, ou une adresse IP, et rien d'autre : pas de `smtp://`, pas de `user@`, pas de `:587`, pas de chemin. Une adresse IPv6 sans crochets, par exemple `fd00::25`.

## `LIBREFOLIO_SMTP_TLS` {: #librefolio-smtp-tls }

La manière dont la connexion au serveur est chiffrée. Voir [Modes de chiffrement](#encryption-modes).

**Valeur par défaut**: `starttls`.

`starttls`, `tls` ou `none`, en majuscules ou non.

## `LIBREFOLIO_SMTP_PORT` {: #librefolio-smtp-port }

Ne le définissez que si le serveur utilise un autre port que celui de son mode.

**Valeur par défaut**: `587` avec `starttls`, `465` avec `tls`, `25` avec `none`.

Un nombre entier de 1 à 65535.

## `LIBREFOLIO_SMTP_USER` {: #librefolio-smtp-user }

L'identifiant de connexion de votre compte sur le serveur SMTP.

**Valeur par défaut**: non défini : pas d'identifiant de connexion.

**L'identifiant de connexion va de pair avec le mot de passe** : `LIBREFOLIO_SMTP_USER` avec un mot de passe, ou ni l'un ni
l'autre pour un serveur qui accepte le courrier sans identifiant.

## `LIBREFOLIO_SMTP_PASSWORD` {: #librefolio-smtp-password }

Le mot de passe de cet identifiant, utilisé exactement tel qu'il est écrit, espaces compris. Ou `LIBREFOLIO_SMTP_PASSWORD_FILE` : le chemin
d'un fichier qui le contient.

**Valeur par défaut**: non défini.

**Le mot de passe dans un fichier** : `LIBREFOLIO_SMTP_PASSWORD_FILE` suit les règles de [Secrets dans des fichiers](../configuration_secrets/secrets.md#secret-files).
Le mot de passe est le texte du fichier tel quel, quels que soient les caractères qu'il contient, sans les sauts de ligne
à sa fin.

Définissez l'un des deux seulement : lorsque les deux sont définis, `LIBREFOLIO_SMTP_PASSWORD` l'emporte, le fichier est
ignoré et le journal de démarrage contient un avertissement. Contrairement à `JWT_SECRET_FILE`, un fichier de mot de passe
illisible n'arrête pas le serveur : l'e-mail reste désactivé jusqu'à ce qu'il soit corrigé.

## `LIBREFOLIO_SMTP_FROM` {: #librefolio-smtp-from }

L'expéditeur : une adresse, avec ou sans nom, par exemple `LibreFolio <noreply@example.com>` ou `noreply@example.com`.

**Valeur par défaut**: requis avec un serveur.

## `LIBREFOLIO_SMTP_REPLY_TO` {: #librefolio-smtp-reply-to }

L'adresse vers laquelle vont les réponses.

**Valeur par défaut**: non défini : les réponses vont à l'expéditeur.

## `LIBREFOLIO_SMTP_MAX_PER_HOUR` {: #librefolio-smtp-max-per-hour }

Combien d'e-mails LibreFolio peut envoyer en une heure, par processus serveur.

**Valeur par défaut**: `50`.

Un nombre entier, au moins 1.

**Les limites horaires sont comptées par processus serveur**, sur les 60 dernières minutes, en mémoire :
`LIBREFOLIO_SMTP_MAX_PER_HOUR` et `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` de la même manière. Un redémarrage
repart de zéro.

`./dev.py server --workers 4` exécute quatre processus, chacun avec son propre compteur :
l'instance peut envoyer jusqu'à quatre fois la limite ([Démarrer le serveur](../cli_tools/server.md#start-the-server)).
L'image Docker exécute un seul processus.

## `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` {: #librefolio-signup-emails-per-address }

Combien d'e-mails d'inscription une adresse cliente peut déclencher en une heure, par processus serveur. Au-delà de la limite, les nouveaux
comptes sont créés et attendent, mais leurs e-mails sont retenus. Voir
[Limites des e-mails de vérification](../email_flows/verification_limits.md#verification-limits).

**Valeur par défaut**: `20`.

Un nombre entier, au moins 1. Ce n'est pas une variable SMTP, mais elle est contrôlée avec elles et lue uniquement lorsqu'un serveur est défini. Elle compte
comme [`LIBREFOLIO_SMTP_MAX_PER_HOUR`](#librefolio-smtp-max-per-hour), par processus serveur.

## 🔑 Modes de chiffrement {: #encryption-modes }

| `LIBREFOLIO_SMTP_TLS` | Ce qu'il fait | Port habituel |
| --- | --- | --- |
| `starttls` (par défaut) | Se connecte, puis passe au chiffrement avant d'envoyer quoi que ce soit. Un serveur qui ne le propose pas est refusé : rien ne sort en clair. | 587 |
| `tls` | Chiffré dès le premier octet, aussi appelé SSL/TLS ou SMTPS. | 465 |
| `none` | Aucun chiffrement : les messages, les liens et le mot de passe circulent en clair. Uniquement pour un relais sur la même machine ou sur votre réseau local. | 25 |

```mermaid
flowchart LR
    L[LibreFolio] -->|"starttls ou tls"| S[Serveur SMTP]
    L -.->|"none : en clair"| R[Relais sur votre réseau]
    S --> M[Boîtes aux lettres]
    R --> M
```

Le mode ne protège que le trajet de LibreFolio au serveur SMTP : ensuite, la livraison est l'affaire du serveur.

- Avec `starttls` et `tls`, LibreFolio vérifie le certificat du serveur : il doit être valide et émis pour le
  nom indiqué dans `LIBREFOLIO_SMTP_HOST`. Écrivez le nom pour lequel le certificat est émis, généralement pas l'adresse IP.
- Le port suit le mode, et non l'inverse : `LIBREFOLIO_SMTP_PORT=465` seul conserve `starttls`, ce qu'un
  serveur sur le port 465 n'attend pas. Pour le port 465, définissez `LIBREFOLIO_SMTP_TLS=tls`.
