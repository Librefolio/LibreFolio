# 👥 Configuration : comptes et recherche d’actifs

Qui peut **s’inscrire** à votre LibreFolio, combien de comptes il peut contenir, la limite sur les connexions échouées et l’**administrateur initial** ; puis deux options de la recherche d’actifs : l’ordre des fournisseurs de cours dans les résultats et la recherche web facultative.

- **Où l’écrire** : dans le fichier `.env` de LibreFolio ([Configuration](../configuration/index.md), la première page du guide, explique le fichier et ses autres options). Redémarrez ensuite LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
- **Depuis l’application** : les choix correspondants se trouvent dans les [Paramètres globaux](../settings/index.md) (**Paramètres › Administration**). Une variable définie l’emporte : chaque page indique comment.

---

## 🔗 Voir aussi {: #related }

- 📄 **[Configuration](../configuration/index.md)** — Créer le fichier `.env`, Options principales, Paramètres définis par les outils, …
- 📄 **[Configuration : secrets et paramètres des plugins](../configuration_secrets/index.md)** — Secrets, Paramètres des plugins
- 📄 **[Configuration : vérifications et protections](../configuration_security/index.md)** — Vérifications au démarrage, Protections du navigateur, Arrêt du serveur
