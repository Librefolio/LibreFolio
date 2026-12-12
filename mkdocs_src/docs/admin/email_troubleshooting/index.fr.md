# 🛠️ Email : quand cela ne fonctionne pas

Page de diagnostic : les e-mails ne partent pas.
Pour chaque erreur, vous trouverez **ce que vous voyez**, **pourquoi** et **que faire**, avec l'endroit où vous agissez.

Comment configurer l'e-mail et son e-mail de test : [Email](../email/index.md).
Les messages que LibreFolio envoie : [Email : liens et messages](../email_flows/index.md).

---

## 🛠️ Quand cela ne fonctionne pas {: #troubleshooting }

Deux types de problème :

| Ce que vous voyez | Pourquoi | Où chercher |
| --- | --- | --- |
| État **Ne fonctionne pas** dès que vous ouvrez l'onglet **Email** | Une variable que LibreFolio ne peut pas utiliser | [Problèmes de configuration](configuration.md#configuration-problems) |
| L'erreur n'apparaît qu'au moment d'envoyer un e-mail | Le serveur SMTP refuse l'e-mail ou ne répond pas | [Erreurs d'envoi](sending.md#sending-errors) |

Une configuration inutilisable ne désactive que l'e-mail : le serveur démarre comme d'habitude et tout le reste fonctionne.

Où intervenir, dans les tableaux de cette page :

| Où | Quoi | Ensuite |
| --- | --- | --- |
| **`.env`** — le fichier `.env` de LibreFolio ([où il se trouve](../email/index.md#where-it-lives)) | Les variables `LIBREFOLIO_SMTP_…` et `LIBREFOLIO_PUBLIC_URL` | Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`. |
| **Serveur SMTP** — le serveur ou le fournisseur | Authentification, expéditeurs autorisés, certificat, relais | Réessayez l'e-mail de test. |
| **Interface** — **Paramètres › Administration › Email**, [Profil](../../user/settings/profile/index.md), [Utilisateurs et invitations](../users/accounts.md#actions) | État, e-mail de test, votre adresse, les comptes | Aucun redémarrage. |
| **Journal** | La réponse exacte du serveur et le code | [Ce que dit le journal](logs.md#logs) : où le lire. |

---

## 🔗 Voir aussi {: #related }

- 📄 **[Email](../email/index.md)** — Où se trouve la configuration, les variables, les exemples, …
- 📄 **[Email : liens et messages](../email_flows/index.md)** — E-mails avec un lien, liens envoyés par un administrateur, mots de passe oubliés, …
