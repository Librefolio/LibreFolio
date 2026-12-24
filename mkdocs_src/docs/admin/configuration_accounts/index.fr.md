# 👥 Configuration : Comptes et recherche d'actifs

Qui peut **s'inscrire** sur votre LibreFolio, combien de comptes il peut contenir, la limite du nombre d'échecs de connexion,
l'**administrateur initial** et la connexion avec **votre propre fournisseur** ; puis les options de la recherche d'actifs : quels fournisseurs sont actifs, leur ordre dans
les résultats et la recherche web optionnelle.

- **Où l'écrire** : dans le fichier `.env` de LibreFolio ([Configuration](../configuration/index.md), la première page du guide,
  qui explique le fichier et ses autres options). Redémarrez ensuite LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
- **Depuis l'application** : les choix correspondants se trouvent dans les [Paramètres globaux](../settings/index.md)
  (**Paramètres › Administration**). Une variable définie l'emporte : chaque page indique comment.

| Page | Ce qu'elle définit |
| --- | --- |
| 👥 [Comptes et inscriptions](sign_ups.md) | Qui peut s'inscrire, la limite de comptes, les valeurs par défaut d'un nouveau compte, l'adresse utilisée dans les liens |
| 📏 [Quand l'instance est pleine](user_limit.md) | Ce qui se passe à la limite de comptes, et lorsque le nombre de comptes actifs la dépasse |
| 🚦 [Échecs de connexion](login_limit.md) | La limite qui empêche de deviner les mots de passe, son comportement derrière un proxy et sa désactivation |
| 👑 [L'administrateur initial](initial_admin.md) | Un administrateur créé au premier démarrage, avec un lien de configuration |
| 🪪 [Connexion avec votre propre fournisseur (SSO)](sso.md) | Le bouton qui laisse entrer avec votre serveur de connexion, ses variables, que vérifier quand il ne fonctionne pas |
| 🧩 [SSO : exemples par fournisseur](sso_examples.md) | Authelia, Authentik, Keycloak, Rauthy et Pocket ID, pas à pas |
| 👥 [SSO : qui entre depuis le fournisseur](sso_people.md) | Nouveaux comptes, adresses e-mail, personnes qui partent, un autre fournisseur |
| 🔑 [Réserver ou désactiver le mot de passe](password_login.md) | Qui peut encore utiliser un mot de passe à côté du fournisseur, et comment revenir |
| 🔌 [Ordre de recherche et fournisseurs actifs](providers.md) | Quels fournisseurs une instance conserve, et lesquels apparaissent en premier dans la recherche |
| 🔎 [Recherche web pour les nouveaux actifs](web_search.md) | La recherche web qui trouve la page d'un actif lorsqu'aucun fournisseur ne la trouve |

---

## 🔗 Voir aussi {: #related }

- 📄 **[Configuration](../configuration/index.md)** — Créer le fichier `.env`, Options principales, Paramètres définis par les outils, …
- 📄 **[Configuration : Secrets et paramètres des plugins](../configuration_secrets/index.md)** — Secrets, Paramètres des plugins
- 📄 **[Configuration : Vérifications et protections](../configuration_security/index.md)** — Vérifications au démarrage, Protections du navigateur, Arrêt du serveur
