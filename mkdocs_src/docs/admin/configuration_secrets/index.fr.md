# 🔐 Configuration : Secrets et paramètres des plugins

Ce qui doit rester privé dans une installation LibreFolio :

| Page | Ce qu’elle contient |
| --- | --- |
| [Secrets](secrets.md) | Les options qui sont des secrets (clés, mots de passe et jetons), également lues depuis des fichiers tels que les secrets Docker |
| [La clé d'instance](instance_key.md) | La clé qui protège ce que LibreFolio stocke, et sa vérification |
| [Paramètres des plugins](plugin_settings.md) | Les paramètres des plugins, clés API comprises : leurs variables et la manière dont les secrets sont conservés |

Vous ne connaissez pas encore le fichier `.env` ? Comment le créer, les principales options et quelle valeur l'emporte : [Configuration](../configuration/index.md).

---

## 🔗 Voir aussi {: #related }

- 📄 **[Configuration](../configuration/index.md)** — Créer le fichier `.env`, options principales, paramètres définis par les outils, …
- 📄 **[Configuration : contrôles et protections](../configuration_security/index.md)** — Contrôles au démarrage, protections du navigateur, arrêt du serveur
- 📄 **[Configuration : comptes et recherche d'actifs](../configuration_accounts/index.md)** — Comptes et inscriptions, l'ordre des fournisseurs de prix dans la recherche, facultatif : recherche web pour les nouveaux actifs
